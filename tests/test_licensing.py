import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from app import licensing


class LicensingUnitTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_db = licensing.DB_PATH
        licensing.DB_PATH = Path(self.temp_dir.name) / "licensing.sqlite3"
        licensing.init_licensing_db()
        self.user_id = "test-user"
        with licensing._db() as db:
            db.execute(
                "INSERT INTO users(id,email,password_hash,created_at) VALUES(?,?,?,?)",
                (self.user_id, "student@example.edu", licensing._password_hash("a-long-test-password"), licensing._now()),
            )

    def tearDown(self):
        licensing.DB_PATH = self.old_db
        self.temp_dir.cleanup()

    def test_password_hash_is_salted_and_verifiable(self):
        first = licensing._password_hash("correct horse battery staple")
        second = licensing._password_hash("correct horse battery staple")
        self.assertNotEqual(first, second)
        self.assertTrue(licensing._verify_password("correct horse battery staple", first))
        self.assertFalse(licensing._verify_password("wrong password", first))

    def test_no_license_is_denied(self):
        with self.assertRaises(HTTPException) as caught:
            licensing.require_license({"id": self.user_id, "email": "student@example.edu"})
        self.assertEqual(caught.exception.status_code, 402)

    def test_active_license_grants_access(self):
        now = licensing._now()
        with licensing._db() as db:
            db.execute(
                "INSERT INTO licenses(id,user_id,kind,status,starts_at,expires_at,created_at) VALUES(?,?,?,?,?,?,?)",
                ("license-1", self.user_id, "student_sponsored", "active", now - 1, now + 86400, now),
            )
        result = licensing.require_license({"id": self.user_id, "email": "student@example.edu"})
        self.assertEqual(result["license"]["kind"], "student_sponsored")

    def test_expired_license_is_denied(self):
        now = licensing._now()
        with licensing._db() as db:
            db.execute(
                "INSERT INTO licenses(id,user_id,kind,status,starts_at,expires_at,created_at) VALUES(?,?,?,?,?,?,?)",
                ("license-expired", self.user_id, "individual_paid", "active", now - 86400, now - 1, now - 86400),
            )
        with self.assertRaises(HTTPException) as caught:
            licensing.require_license({"id": self.user_id, "email": "student@example.edu"})
        self.assertEqual(caught.exception.status_code, 402)

    def test_published_plan_prices_and_trial_are_consistent(self):
        data = licensing.plans()
        plans = {item["id"]: item for item in data["plans"]}
        self.assertEqual(plans["individual_monthly"]["amount"], 100)
        self.assertEqual(plans["individual_annual"]["amount"], 999)
        self.assertEqual(data["trial_days"], 7)
        self.assertEqual(data["student"]["duration_years"], 4)
        self.assertTrue(data["student"]["approval_required"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
