from __future__ import annotations

import hashlib
import hmac
from contextlib import contextmanager
import json
import os
import secrets
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request as FastAPIRequest, UploadFile
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api", tags=["accounts-and-licensing"])
DB_PATH = Path(os.getenv("FINSIGHT_LICENSE_DB", "./data/finsight_licensing.sqlite3"))
PRIVATE_UPLOAD_DIR = Path(os.getenv("FINSIGHT_PRIVATE_UPLOAD_DIR", "./private/student-evidence"))
TRIAL_DAYS = 7
PLANS = {
    "individual_monthly": {"amount": 10000, "period": "monthly", "interval": 1, "total_count": 120, "label": "Individual Monthly"},
    "individual_annual": {"amount": 99900, "period": "yearly", "interval": 1, "total_count": 10, "label": "Individual Annual"},
}
RAZORPAY_BASE = "https://api.razorpay.com/v1"


@contextmanager
def _db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_licensing_db() -> None:
    with _db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,created_at INTEGER NOT NULL,is_active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires_at INTEGER NOT NULL,created_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS legal_acceptances(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,terms_version TEXT NOT NULL,billing_terms_version TEXT NOT NULL,privacy_addendum_version TEXT NOT NULL,accepted_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS licenses(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,kind TEXT NOT NULL,status TEXT NOT NULL,starts_at INTEGER NOT NULL,expires_at INTEGER NOT NULL,source_id TEXT,created_at INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_licenses_user ON licenses(user_id,status,expires_at);
        CREATE TABLE IF NOT EXISTS subscriptions(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,plan_key TEXT NOT NULL,provider_subscription_id TEXT UNIQUE NOT NULL,provider_plan_id TEXT,status TEXT NOT NULL,paid_through INTEGER,trial_days INTEGER NOT NULL DEFAULT 7,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS payments(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,subscription_id TEXT,provider_payment_id TEXT UNIQUE,amount INTEGER,currency TEXT,status TEXT NOT NULL,created_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS webhook_events(event_id TEXT PRIMARY KEY,event_type TEXT NOT NULL,received_at INTEGER NOT NULL,payload TEXT NOT NULL,processed INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS student_verifications(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,institution TEXT NOT NULL,institution_email TEXT,evidence_path TEXT,status TEXT NOT NULL,reviewer_note TEXT,submitted_at INTEGER NOT NULL,reviewed_at INTEGER);
        CREATE TABLE IF NOT EXISTS commercial_requests(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,organization TEXT NOT NULL,contact_email TEXT NOT NULL,intended_use TEXT NOT NULL,estimated_users INTEGER,status TEXT NOT NULL,agreement_reference TEXT,fee_amount_paise INTEGER,payment_reference TEXT,created_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS provider_plans(plan_key TEXT PRIMARY KEY,provider_plan_id TEXT NOT NULL,created_at INTEGER NOT NULL);
        """)


def _now() -> int:
    return int(time.time())


def _four_years_from(timestamp: int) -> int:
    start = datetime.fromtimestamp(timestamp, timezone.utc)
    try:
        end = start.replace(year=start.year + 4)
    except ValueError:
        end = start.replace(year=start.year + 4, day=28)
    return int(end.timestamp())


def _password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return salt.hex() + "$" + digest.hex()


def _verify_password(password: str, encoded: str) -> bool:
    try:
        salt_hex, digest_hex = encoded.split("$", 1)
        candidate = _password_hash(password, bytes.fromhex(salt_hex)).split("$", 1)[1]
        return hmac.compare_digest(candidate, digest_hex)
    except (ValueError, TypeError):
        return False


def _session_cookie_settings() -> dict[str, Any]:
    return {"httponly": True, "secure": os.getenv("FINSIGHT_COOKIE_SECURE", "true").lower() == "true", "samesite": "strict", "path": "/", "max_age": 60 * 60 * 24 * 30}


def _new_session(db: sqlite3.Connection, user_id: str) -> str:
    token = secrets.token_urlsafe(36)
    db.execute("INSERT INTO sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), user_id, _now() + 30 * 86400, _now()))
    return token


def current_user(request: FastAPIRequest) -> dict[str, Any]:
    token = request.cookies.get("finsight_session")
    if not token:
        raise HTTPException(status_code=401, detail="Sign in to use FinSight ML.")
    with _db() as db:
        row = db.execute("SELECT u.id,u.email FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>? AND u.is_active=1", (hashlib.sha256(token.encode()).hexdigest(), _now())).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Session expired. Sign in again.")
    return dict(row)


def require_license(user: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
    now = _now()
    with _db() as db:
        row = db.execute("SELECT id,kind,status,starts_at,expires_at FROM licenses WHERE user_id=? AND status='active' AND starts_at<=? AND expires_at>? ORDER BY expires_at DESC LIMIT 1", (user["id"], now, now)).fetchone()
    if not row:
        raise HTTPException(status_code=402, detail="No active FinSight ML license. Visit /account to start a trial or apply for a license.")
    return {**user, "license": dict(row)}


class RegisterBody(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)
    accepted_terms: bool = False


class LoginBody(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=128)


class CheckoutBody(BaseModel):
    plan: str


class VerifyCheckoutBody(BaseModel):
    razorpay_subscription_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class StudentBody(BaseModel):
    institution: str = Field(min_length=2, max_length=200)
    institution_email: str | None = None


class CommercialBody(BaseModel):
    organization: str = Field(min_length=2, max_length=200)
    contact_email: str
    intended_use: str = Field(min_length=20, max_length=4000)
    estimated_users: int | None = Field(default=None, ge=1, le=100000)


def _razorpay_credentials() -> tuple[str, str]:
    key_id, key_secret = os.getenv("RAZORPAY_KEY_ID", ""), os.getenv("RAZORPAY_KEY_SECRET", "")
    if not key_id or not key_secret:
        raise HTTPException(status_code=503, detail="Payments are not configured. Add Razorpay test credentials to the server environment.")
    if key_id.startswith("rzp_live_") and os.getenv("FINSIGHT_ALLOW_LIVE_PAYMENTS", "false").lower() != "true":
        raise HTTPException(status_code=503, detail="Live payments are disabled. Complete test-mode validation before enabling live payments.")
    return key_id, key_secret


def _razorpay_request(method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    key_id, key_secret = _razorpay_credentials()
    import base64
    auth = base64.b64encode((key_id + ":" + key_secret).encode()).decode()
    body = json.dumps(payload or {}).encode() if payload is not None else None
    req = Request(RAZORPAY_BASE + path, data=body, method=method, headers={"Authorization": "Basic " + auth, "Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise HTTPException(status_code=502, detail="Payment provider rejected the request: " + detail) from exc
    except (URLError, TimeoutError) as exc:
        raise HTTPException(status_code=502, detail="Payment provider is temporarily unreachable.") from exc


def _provider_plan(plan_key: str) -> str:
    with _db() as db:
        cached = db.execute("SELECT provider_plan_id FROM provider_plans WHERE plan_key=?", (plan_key,)).fetchone()
        if cached:
            return str(cached["provider_plan_id"])
    plan = PLANS[plan_key]
    created = _razorpay_request("POST", "/plans", {"period": plan["period"], "interval": plan["interval"], "item": {"name": plan["label"], "amount": plan["amount"], "currency": "INR", "description": "FinSight ML individual subscription"}})
    with _db() as db:
        db.execute("INSERT OR IGNORE INTO provider_plans(plan_key,provider_plan_id,created_at) VALUES(?,?,?)", (plan_key, created["id"], _now()))
        cached = db.execute("SELECT provider_plan_id FROM provider_plans WHERE plan_key=?", (plan_key,)).fetchone()
    return str(cached["provider_plan_id"])


@router.post("/auth/register", status_code=201)
def register(body: RegisterBody):
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    if not body.accepted_terms:
        raise HTTPException(status_code=400, detail="Accept the Terms of Use, Billing Terms and Privacy Policy to create an account.")
    with _db() as db:
        if db.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            raise HTTPException(status_code=409, detail="An account with this email already exists.")
        user_id = str(uuid.uuid4())
        db.execute("INSERT INTO users(id,email,password_hash,created_at) VALUES(?,?,?,?)", (user_id, email, _password_hash(body.password), _now()))
        db.execute("INSERT INTO legal_acceptances(id,user_id,terms_version,billing_terms_version,privacy_addendum_version,accepted_at) VALUES(?,?,?,?,?,?)", (str(uuid.uuid4()), user_id, "1.0", "1.0", "1.0", _now()))
        token = _new_session(db, user_id)
    from fastapi.responses import JSONResponse
    response = JSONResponse({"id": user_id, "email": email})
    response.set_cookie("finsight_session", token, **_session_cookie_settings())
    return response


@router.post("/auth/login")
def login(body: LoginBody):
    email = body.email.strip().lower()
    with _db() as db:
        row = db.execute("SELECT id,password_hash FROM users WHERE email=? AND is_active=1", (email,)).fetchone()
        if not row or not _verify_password(body.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password.")
        token = _new_session(db, row["id"])
    from fastapi.responses import JSONResponse
    response = JSONResponse({"id": row["id"], "email": email})
    response.set_cookie("finsight_session", token, **_session_cookie_settings())
    return response


@router.post("/auth/logout")
def logout(request: FastAPIRequest):
    token = request.cookies.get("finsight_session")
    if token:
        with _db() as db:
            db.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))
    from fastapi.responses import JSONResponse
    response = JSONResponse({"status": "signed_out"})
    response.delete_cookie("finsight_session", path="/", httponly=True, samesite="strict")
    return response


@router.get("/auth/me")
def me(user: dict[str, Any] = Depends(current_user)):
    with _db() as db:
        license_row = db.execute("SELECT kind,status,starts_at,expires_at FROM licenses WHERE user_id=? ORDER BY created_at DESC LIMIT 1", (user["id"],)).fetchone()
    return {"user": user, "license": dict(license_row) if license_row else None}


@router.get("/licensing/plans")
def plans():
    return {"currency": "INR", "trial_days": TRIAL_DAYS, "plans": [{"id": "individual_monthly", "name": "Individual Monthly", "amount": 100, "interval": "month"}, {"id": "individual_annual", "name": "Individual Annual", "amount": 999, "interval": "year"}], "student": {"price": 0, "duration_years": 4, "availability": "sponsored", "approval_required": True}, "commercial": {"pricing": "quotation", "approval_required": True}}


@router.post("/billing/subscribe")
def create_subscription(body: CheckoutBody, user: dict[str, Any] = Depends(current_user)):
    if body.plan not in PLANS:
        raise HTTPException(status_code=400, detail="Choose a supported individual plan.")
    with _db() as db:
        existing = db.execute("SELECT id FROM subscriptions WHERE user_id=? AND status IN ('created','authenticated','active','pending')", (user["id"],)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="You already have a subscription in progress or active.")
    with _db() as db:
        prior_subscription = db.execute("SELECT 1 FROM subscriptions WHERE user_id=? LIMIT 1", (user['id'],)).fetchone()
    trial_days = 0 if prior_subscription else TRIAL_DAYS
    provider_plan_id = _provider_plan(body.plan)
    start_at = _now() + trial_days * 86400
    plan = PLANS[body.plan]
    created = _razorpay_request("POST", "/subscriptions", {"plan_id": provider_plan_id, "total_count": plan["total_count"], "quantity": 1, "customer_notify": True, "start_at": start_at, "notes": {"finsight_user_id": user["id"], "finsight_plan": body.plan}})
    local_id = str(uuid.uuid4())
    with _db() as db:
        db.execute("INSERT INTO subscriptions(id,user_id,plan_key,provider_subscription_id,provider_plan_id,status,trial_days,created_at,updated_at) VALUES(?,?,?,?,?,'created',?,?,?)", (local_id, user["id"], body.plan, created["id"], provider_plan_id, trial_days, _now(), _now()))
    key_id, _ = _razorpay_credentials()
    return {"subscription_id": created["id"], "key_id": key_id, "name": "FinSight ML", "description": plan["label"] + (" - 7 day free trial" if trial_days else " - subscription"), "amount_paise": plan["amount"], "trial_days": trial_days}


@router.post("/billing/verify")
def verify_checkout(body: VerifyCheckoutBody, user: dict[str, Any] = Depends(current_user)):
    with _db() as db:
        sub = db.execute("SELECT * FROM subscriptions WHERE provider_subscription_id=? AND user_id=?", (body.razorpay_subscription_id, user["id"])).fetchone()
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found.")
    _, secret = _razorpay_credentials()
    message = (body.razorpay_payment_id + "|" + body.razorpay_subscription_id).encode()
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, body.razorpay_signature):
        raise HTTPException(status_code=400, detail="Payment authorisation signature is invalid.")
    if sub["status"] != "created":
        with _db() as db:
            existing_license = db.execute("SELECT expires_at FROM licenses WHERE user_id=? AND source_id=? AND status='active' ORDER BY created_at DESC LIMIT 1", (user["id"], sub["id"])).fetchone()
        return {"status": "trial_active" if existing_license else "authorisation_already_processed", "trial_expires_at": existing_license["expires_at"] if existing_license else None}
    now = _now()
    trial_end = now + int(sub["trial_days"]) * 86400
    with _db() as db:
        db.execute("UPDATE subscriptions SET status='authenticated',updated_at=? WHERE id=?", (now, sub["id"]))
        if int(sub["trial_days"]) > 0:
            db.execute("INSERT INTO licenses(id,user_id,kind,status,starts_at,expires_at,source_id,created_at) VALUES(?,?,'individual_trial','active',?,?,?,?)", (str(uuid.uuid4()), user["id"], now, trial_end, sub["id"], now))
        db.execute("INSERT OR IGNORE INTO payments(id,user_id,subscription_id,provider_payment_id,amount,currency,status,created_at) VALUES(?,?,?,?,?,'INR','authorised',?)", (str(uuid.uuid4()), user["id"], sub["id"], body.razorpay_payment_id, None, now))
    return {"status": "trial_active" if int(sub["trial_days"]) else "authorisation_verified_waiting_for_first_charge", "trial_expires_at": trial_end if int(sub["trial_days"]) else None}


def _grant_paid_license(db: sqlite3.Connection, user_id: str, subscription_row: sqlite3.Row, paid_through: int) -> None:
    now = _now()
    db.execute("UPDATE subscriptions SET status='active',paid_through=?,updated_at=? WHERE id=?", (paid_through, now, subscription_row["id"]))
    db.execute("UPDATE licenses SET status='expired' WHERE user_id=? AND kind IN ('individual_trial','individual_paid') AND status='active'", (user_id,))
    db.execute("INSERT INTO licenses(id,user_id,kind,status,starts_at,expires_at,source_id,created_at) VALUES(?,?,'individual_paid','active',?,?,?,?)", (str(uuid.uuid4()), user_id, now, paid_through, subscription_row["id"], now))


@router.post("/billing/webhook")
async def razorpay_webhook(request: FastAPIRequest, x_razorpay_signature: str | None = Header(default=None), x_razorpay_event_id: str | None = Header(default=None)):
    secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
    if not secret:
        raise HTTPException(status_code=503, detail="Webhook secret is not configured.")
    raw = await request.body()
    expected = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    if not x_razorpay_signature or not hmac.compare_digest(expected, x_razorpay_signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature.")
    try:
        payload, event_type = json.loads(raw), json.loads(raw)["event"]
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=400, detail="Malformed webhook payload.") from exc
    event_id = x_razorpay_event_id or hashlib.sha256(raw).hexdigest()
    with _db() as db:
        inserted = db.execute("INSERT OR IGNORE INTO webhook_events(event_id,event_type,received_at,payload) VALUES(?,?,?,?)", (event_id, event_type, _now(), raw.decode("utf-8"))).rowcount
        if not inserted:
            return {"status": "duplicate_ignored"}
        entity = payload.get("payload", {}).get("subscription", {}).get("entity", {})
        provider_id = entity.get("id")
        sub = db.execute("SELECT * FROM subscriptions WHERE provider_subscription_id=?", (provider_id,)).fetchone() if provider_id else None
        if sub:
            status = entity.get("status", "")
            current_end = int(entity.get("current_end") or entity.get("end_at") or 0)
            if event_type == "subscription.authenticated":
                db.execute("UPDATE subscriptions SET status='authenticated',updated_at=? WHERE id=?", (_now(), sub["id"]))
                if int(sub["trial_days"]) > 0:
                    already_granted = db.execute("SELECT 1 FROM licenses WHERE user_id=? AND source_id=? AND kind='individual_trial' LIMIT 1", (sub["user_id"], sub["id"])).fetchone()
                    if not already_granted:
                        now = _now()
                        db.execute("INSERT INTO licenses(id,user_id,kind,status,starts_at,expires_at,source_id,created_at) VALUES(?,?,'individual_trial','active',?,?,?,?)", (str(uuid.uuid4()), sub["user_id"], now, now + int(sub["trial_days"]) * 86400, sub["id"], now))
            elif event_type == "subscription.activated":
                db.execute("UPDATE subscriptions SET status='active',updated_at=? WHERE id=?", (_now(), sub["id"]))
            elif event_type == "subscription.charged":
                _grant_paid_license(db, sub["user_id"], sub, current_end or (_now() + (365 if sub["plan_key"].endswith("annual") else 30) * 86400))
                payment = payload.get("payload", {}).get("payment", {}).get("entity", {})
                if payment.get("id"):
                    db.execute("INSERT OR IGNORE INTO payments(id,user_id,subscription_id,provider_payment_id,amount,currency,status,created_at) VALUES(?,?,?,?,?,?,?,?)", (str(uuid.uuid4()), sub["user_id"], sub["id"], payment["id"], payment.get("amount"), payment.get("currency", "INR"), "captured", _now()))
            elif event_type in ("subscription.pending", "subscription.halted", "subscription.cancelled", "subscription.completed"):
                db.execute("UPDATE subscriptions SET status=?,updated_at=? WHERE id=?", (status or event_type.split(".")[1], _now(), sub["id"]))
                if event_type in ("subscription.halted", "subscription.cancelled", "subscription.completed"):
                    db.execute("UPDATE licenses SET status='expired' WHERE user_id=? AND kind IN ('individual_trial','individual_paid') AND expires_at<=?", (sub["user_id"], _now()))
        db.execute("UPDATE webhook_events SET processed=1 WHERE event_id=?", (event_id,))
    return {"status": "accepted"}


@router.post("/student/apply", status_code=201)
async def student_apply(institution: str = Form(...), institution_email: str | None = Form(default=None), evidence: UploadFile = File(...), user: dict[str, Any] = Depends(current_user)):
    institution = institution.strip()
    if len(institution) < 2 or len(institution) > 200:
        raise HTTPException(status_code=422, detail="Institution name must be between 2 and 200 characters.")
    filename = (evidence.filename or "").lower()
    if not filename.endswith((".pdf", ".png", ".jpg", ".jpeg")):
        raise HTTPException(status_code=400, detail="Upload a PDF, PNG or JPEG student document.")
    data = await evidence.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Student evidence must be 5 MB or smaller.")
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded document is empty.")
    with _db() as db:
        active_student = db.execute("SELECT 1 FROM licenses WHERE user_id=? AND kind='student_sponsored' AND status='active' AND expires_at>? LIMIT 1", (user["id"], _now())).fetchone()
        if active_student:
            raise HTTPException(status_code=409, detail="You already have an active four-year student license.")
    PRIVATE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    evidence_id = str(uuid.uuid4())
    extension = ".pdf" if filename.endswith(".pdf") else (".png" if filename.endswith(".png") else ".jpg")
    stored = PRIVATE_UPLOAD_DIR / (evidence_id + extension)
    valid_content = (
        (extension == ".pdf" and data.startswith(b"%PDF-"))
        or (extension == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n"))
        or (extension == ".jpg" and data.startswith(b"\xff\xd8\xff"))
    )
    if not valid_content:
        raise HTTPException(status_code=400, detail="The file content does not match its declared PDF, PNG or JPEG type.")
    stored.write_bytes(data)
    with _db() as db:
        pending = db.execute("SELECT 1 FROM student_verifications WHERE user_id=? AND status='pending'", (user["id"],)).fetchone()
        if pending:
            stored.unlink(missing_ok=True)
            raise HTTPException(status_code=409, detail="You already have a student application awaiting review.")
        db.execute("INSERT INTO student_verifications(id,user_id,institution,institution_email,evidence_path,status,submitted_at) VALUES(?,?,?,?,?,'pending',?)", (evidence_id, user["id"], institution, institution_email, str(stored), _now()))
    return {"application_id": evidence_id, "status": "pending_review"}


def _require_admin(token: str | None) -> None:
    expected = os.getenv("FINSIGHT_ADMIN_TOKEN", "")
    if not expected or not token or not hmac.compare_digest(expected, token):
        raise HTTPException(status_code=403, detail="Administrator access is not configured or authorised.")


@router.post("/admin/students/{application_id}/decision")
def review_student(application_id: str, approved: bool, x_admin_token: str | None = Header(default=None), note: str = ""):
    _require_admin(x_admin_token)
    now = _now()
    with _db() as db:
        application = db.execute("SELECT * FROM student_verifications WHERE id=?", (application_id,)).fetchone()
        if not application or application["status"] != "pending":
            raise HTTPException(status_code=404, detail="Pending student application not found.")
        db.execute("UPDATE student_verifications SET status=?,reviewer_note=?,reviewed_at=? WHERE id=?", ("approved" if approved else "rejected", note[:1000], now, application_id))
        if approved:
            db.execute("UPDATE licenses SET status='expired' WHERE user_id=? AND kind='student_sponsored' AND status='active'", (application["user_id"],))
            db.execute("INSERT INTO licenses(id,user_id,kind,status,starts_at,expires_at,source_id,created_at) VALUES(?,?,'student_sponsored','active',?,?,?,?)", (str(uuid.uuid4()), application["user_id"], now, _four_years_from(now), application_id, now))
    return {"application_id": application_id, "status": "approved" if approved else "rejected"}


@router.post("/commercial/request", status_code=201)
def commercial_request(body: CommercialBody, user: dict[str, Any] = Depends(current_user)):
    request_id = str(uuid.uuid4())
    with _db() as db:
        db.execute("INSERT INTO commercial_requests(id,user_id,organization,contact_email,intended_use,estimated_users,status,created_at) VALUES(?,?,?,?,?,?,'pending',?)", (request_id, user["id"], body.organization, body.contact_email, body.intended_use, body.estimated_users, _now()))
    return {"request_id": request_id, "status": "pending_quote"}


@router.post("/admin/commercial/{request_id}/grant")
def grant_commercial_license(request_id: str, agreement_reference: str, payment_reference: str, duration_days: int = 365, fee_amount_paise: int = 0, x_admin_token: str | None = Header(default=None)):
    _require_admin(x_admin_token)
    if duration_days < 1 or duration_days > 3650:
        raise HTTPException(status_code=400, detail="duration_days must be between 1 and 3650.")
    if not agreement_reference.strip() or len(agreement_reference) > 200:
        raise HTTPException(status_code=400, detail="A signed commercial agreement reference is required.")
    if not payment_reference.strip() or len(payment_reference) > 200:
        raise HTTPException(status_code=400, detail="A verified commercial payment reference is required.")
    if fee_amount_paise <= 0:
        raise HTTPException(status_code=400, detail="A positive commercial fee amount is required.")
    now = _now()
    with _db() as db:
        item = db.execute("SELECT * FROM commercial_requests WHERE id=?", (request_id,)).fetchone()
        if not item or item["status"] != "pending":
            raise HTTPException(status_code=404, detail="Pending commercial request not found.")
        db.execute("UPDATE commercial_requests SET status='approved',agreement_reference=?,fee_amount_paise=?,payment_reference=? WHERE id=?", (agreement_reference.strip(), fee_amount_paise, payment_reference.strip(), request_id))
        db.execute("INSERT INTO licenses(id,user_id,kind,status,starts_at,expires_at,source_id,created_at) VALUES(?,?,'commercial','active',?,?,?,?)", (str(uuid.uuid4()), item["user_id"], now, now + duration_days * 86400, request_id, now))
    return {"request_id": request_id, "status": "commercial_license_active", "expires_at": now + duration_days * 86400}


def init_on_startup() -> None:
    init_licensing_db()


@router.post("/billing/cancel")
def cancel_subscription(user: dict[str, Any] = Depends(current_user)):
    with _db() as db:
        sub = db.execute(
            "SELECT * FROM subscriptions WHERE user_id=? AND status IN ('authenticated','active','pending') ORDER BY created_at DESC LIMIT 1",
            (user["id"],),
        ).fetchone()
    if not sub:
        raise HTTPException(status_code=404, detail="No cancellable subscription was found.")
    cancel_at_cycle_end = 1 if sub["paid_through"] and int(sub["paid_through"]) > _now() else 0
    result = _razorpay_request("POST", "/subscriptions/" + sub["provider_subscription_id"] + "/cancel", {"cancel_at_cycle_end": cancel_at_cycle_end})
    with _db() as db:
        db.execute("UPDATE subscriptions SET status='cancel_requested',updated_at=? WHERE id=?", (_now(), sub["id"]))
    return {"status": "cancellation_requested", "provider_status": result.get("status")}


@router.get("/admin/students/pending")
def pending_students(x_admin_token: str | None = Header(default=None)):
    _require_admin(x_admin_token)
    with _db() as db:
        rows = db.execute(
            "SELECT id,user_id,institution,institution_email,status,submitted_at FROM student_verifications WHERE status='pending' ORDER BY submitted_at",
        ).fetchall()
    return {"applications": [dict(row) for row in rows]}


@router.get("/admin/students/{application_id}/evidence")
def student_evidence(application_id: str, x_admin_token: str | None = Header(default=None)):
    _require_admin(x_admin_token)
    from fastapi.responses import FileResponse
    with _db() as db:
        row = db.execute("SELECT evidence_path FROM student_verifications WHERE id=?", (application_id,)).fetchone()
    if not row or not row["evidence_path"] or not Path(row["evidence_path"]).is_file():
        raise HTTPException(status_code=404, detail="Student evidence not found.")
    return FileResponse(row["evidence_path"], filename="student-evidence" + Path(row["evidence_path"]).suffix)


@router.get("/admin/commercial/pending")
def pending_commercial_requests(x_admin_token: str | None = Header(default=None)):
    _require_admin(x_admin_token)
    with _db() as db:
        rows = db.execute(
            "SELECT id,user_id,organization,contact_email,intended_use,estimated_users,status,created_at FROM commercial_requests WHERE status='pending' ORDER BY created_at",
        ).fetchall()
    return {"requests": [dict(row) for row in rows]}
