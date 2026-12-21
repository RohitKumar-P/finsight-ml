from __future__ import annotations

import io
from typing import Any, Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile, Depends, Request
from fastapi.responses import HTMLResponse, Response, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .forecasting import forecast_series
from .valuation import dcf_valuation, monte_carlo_dcf, project_metrics, sensitivity_grid
from .reporting import build_excel_report, build_pdf_report
from .licensing import router as licensing_router, init_on_startup, current_user, require_license

app = FastAPI(title="FinSight ML", version="1.0.0", description="Financial forecasting, DCF and project appraisal")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(licensing_router)


@app.on_event("startup")
def initialize_licensing():
    init_on_startup()


class HistoricalRow(BaseModel):
    year: int
    revenue: float = Field(ge=0)
    ebitda: float
    depreciation: float = Field(default=0, ge=0)
    capex: float = Field(default=0, ge=0)
    nwc: float = Field(default=0, description="Net working capital balance; negative balances are permitted")


class Assumptions(BaseModel):
    forecast_years: int = Field(default=5, ge=1, le=15)
    tax_rate: float = Field(default=0.25, ge=0, le=1)
    wacc: float = Field(default=0.12, gt=-0.99, lt=2)
    terminal_growth: float = Field(default=0.03, ge=-0.5, lt=1)
    debt: float = Field(default=0, ge=0)
    cash: float = Field(default=0, ge=0)
    initial_investment: float = Field(default=0, ge=0)
    project_cash_flows: list[float] | None = None
    accounting_framework: Literal["IFRS", "US GAAP"] = "IFRS"
    reporting_currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    financial_units: Literal["units", "thousands", "millions", "billions"] = "millions"



class AnalysisRequest(BaseModel):
    company_name: str = "Untitled Company"
    history: list[HistoricalRow]
    assumptions: Assumptions = Assumptions()


def _validate_history(rows: list[HistoricalRow]) -> list[HistoricalRow]:
    rows = sorted(rows, key=lambda r: r.year)
    if len(rows) < 3:
        raise ValueError("Provide at least 3 years of historical data; 5+ years is recommended for model comparison.")
    if len({r.year for r in rows}) != len(rows):
        raise ValueError("Historical years must be unique.")
    for r in rows:
        if r.ebitda > r.revenue * 5 + 1e-9:
            raise ValueError(f"EBITDA for {r.year} looks unusually high relative to revenue; verify the input.")
    return rows


def run_analysis(request: AnalysisRequest) -> dict[str, Any]:
    rows = _validate_history(request.history)
    a = request.assumptions
    if a.wacc <= a.terminal_growth:
        raise ValueError("WACC must be greater than terminal growth.")
    years = [r.year for r in rows]
    revenue = [r.revenue for r in rows]
    # Forecast business drivers as ratios as well as the revenue line.
    def ratio(num: list[float], den: list[float]) -> list[float]:
        return [float(n / d) if d else 0.0 for n, d in zip(num, den)]

    jobs = {
        "revenue": (years, revenue, a.forecast_years, "Revenue"),
        "ebitda_margin": (years, ratio([r.ebitda for r in rows], revenue), a.forecast_years, "EBITDA margin"),
        "depreciation_ratio": (years, ratio([r.depreciation for r in rows], revenue), a.forecast_years, "Depreciation / revenue"),
        "capex_ratio": (years, ratio([r.capex for r in rows], revenue), a.forecast_years, "CapEx / revenue"),
        "nwc_ratio": (years, ratio([r.nwc for r in rows], revenue), a.forecast_years, "NWC / revenue"),
    }

    # These short NumPy workloads are cheaper to run directly than to
    # create a new thread pool for every API request. Sequential execution
    # also avoids multiplying worker threads under concurrent web traffic.
    series = {
        name: forecast_series(*args)
        for name, args in jobs.items()
    }


    forecast = []
    previous_nwc = rows[-1].nwc
    for i, year in enumerate(series["revenue"]["forecast_years"]):
        rev = max(0.0, series["revenue"]["forecast"][i])
        ebitda_margin = float(np.clip(series["ebitda_margin"]["forecast"][i], -1.0, 1.0))
        da_ratio = max(0.0, float(series["depreciation_ratio"]["forecast"][i]))
        capex_ratio = max(0.0, float(series["capex_ratio"]["forecast"][i]))
        nwc_ratio = float(series["nwc_ratio"]["forecast"][i])
        ebitda = rev * ebitda_margin
        da = rev * da_ratio
        ebit = ebitda - da
        cash_taxes = max(0.0, ebit * a.tax_rate)
        nopat = ebit - cash_taxes
        capex = rev * capex_ratio
        nwc = rev * nwc_ratio
        delta_nwc = nwc - previous_nwc
        ufcf = nopat + da - capex - delta_nwc
        forecast.append({
            "year": year, "revenue": rev, "ebitda_margin_pct": ebitda_margin * 100,
            "ebitda": ebitda, "depreciation": da, "ebit": ebit,
            "cash_taxes": cash_taxes, "nopat": nopat, "capex": capex,
            "nwc": nwc, "change_in_nwc": delta_nwc, "ufcf": ufcf,
        })
        previous_nwc = nwc

    ufcf = [x["ufcf"] for x in forecast]

    # Historical profitability, calculated using the same operating definitions.
    historical_profitability = []
    previous_nwc = None
    for row in rows:
        ebit = row.ebitda - row.depreciation
        taxes = max(0.0, ebit * a.tax_rate)
        nopat = ebit - taxes
        delta_nwc = None if previous_nwc is None else row.nwc - previous_nwc
        historical_ufcf = None if delta_nwc is None else nopat + row.depreciation - row.capex - delta_nwc
        historical_profitability.append({
            "year": row.year,
            "ebitda": row.ebitda,
            "ebit": ebit,
            "nopat": nopat,
            "ufcf": historical_ufcf,
        })
        previous_nwc = row.nwc

    # Keep per-request execution bounded: the sensitivity grid is tiny and
    # Monte Carlo is vectorized, so per-request thread pools add overhead.
    company_value = dcf_valuation(
        ufcf, a.wacc, a.terminal_growth, a.debt, a.cash
    )
    sensitivity = sensitivity_grid(ufcf, a.wacc, a.terminal_growth)
    monte_carlo = monte_carlo_dcf(ufcf, a.wacc, a.terminal_growth)

    company_value["currency_unit"] = f"{a.reporting_currency} {a.financial_units}"

    project_flows = a.project_cash_flows if a.project_cash_flows is not None else ufcf
    project = None
    if a.initial_investment > 0:
        if len(project_flows) == 0:
            raise ValueError("Provide project cash flows or at least one forecast year.")
        project = project_metrics(a.initial_investment, project_flows, a.wacc)

    # A valuation conclusion is not a share-price recommendation.
    verdict_reasons = []
    if len(rows) < 5:
        verdict_reasons.append("Fewer than five historical years: model selection has limited evidence.")
    if any(not result["validation"] for result in series.values()):
        verdict_reasons.append("Some forecast drivers have insufficient out-of-sample validation.")
    if ufcf[-1] <= 0:
        verdict_reasons.append("Final forecast UFCF is non-positive; the Gordon Growth terminal value needs review.")
    terminal_share = company_value.get("terminal_value_share_pct")
    if terminal_share is not None and terminal_share > 85:
        verdict_reasons.append("More than 85% of enterprise value comes from terminal value.")
    if company_value["enterprise_value"] <= 0:
        verdict_label = "Negative DCF enterprise value"
    elif company_value["equity_value"] <= 0:
        verdict_label = "DCF equity value is non-positive"
    else:
        verdict_label = "Positive DCF equity value"

    confidence = "Low" if verdict_reasons else ("Moderate" if len(rows) < 8 else "Model-dependent")
    verdict = {
        "label": verdict_label,
        "confidence": confidence,
        "interpretation": (
            "This is an intrinsic valuation under the supplied assumptions, not a buy/sell signal. "
            "A market-price comparison and diluted share count are required for per-share upside."
        ),
        "reasons": verdict_reasons,
    }

    warnings = [
        "Forecasts are model-assisted estimates, not guaranteed outcomes.",
        "With fewer than five historical observations, model ranking is weak; collect more history where possible.",
        "Cash taxes are floored at zero; tax-loss carryforwards and deferred taxes are not modelled.",
        "Debt and cash are assumed to be supplied in the same currency units as the historical statements.",
        "The project NPV/IRR uses supplied project cash flows; if none are supplied, forecast UFCF is used as a proxy.",
    ]
    warnings.extend(verdict_reasons)

    return {
        "company_name": request.company_name,
        "historical_period": [years[0], years[-1]],
        "historical_financials": [row.model_dump() for row in rows],
        "reporting_settings": {
            "accounting_framework": a.accounting_framework,
            "reporting_currency": a.reporting_currency,
            "financial_units": a.financial_units,
        },
        "historical_profitability": historical_profitability,
        "forecast": forecast,
        "model_results": series,
        "company_valuation": company_value,
        "project_valuation": project,
        "verdict": verdict,
        "sensitivity": sensitivity,
        "monte_carlo": monte_carlo,
        "assumptions": a.model_dump(),
        "warnings": warnings,
    }



@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    try:
        require_license(current_user(request))
    except HTTPException:
        return RedirectResponse(url="/account", status_code=303)
    with open("app/static/index.html", encoding="utf-8") as f:
        return f.read()


@app.get("/account", response_class=HTMLResponse)
def account_page():
    with open("app/static/account.html", encoding="utf-8") as f:
        return f.read()


@app.get("/api/health")
def health():
    return {"status": "ok", "app": "FinSight ML", "version": app.version}


@app.post("/api/analyze")
def analyze(payload: AnalysisRequest, _license=Depends(require_license)):
    try:
        return run_analysis(payload)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc




def _report_filename(company_name: str, extension: str) -> str:
    import re
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", company_name).strip("_")
    return f"{slug or 'company'}_valuation.{extension}"


@app.post("/api/export/pdf")
def export_pdf(payload: AnalysisRequest, _license=Depends(require_license)):
    try:
        result = run_analysis(payload)
        content = build_pdf_report(result)
        filename = _report_filename(payload.company_name, "pdf")
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/export/excel")
def export_excel(payload: AnalysisRequest, _license=Depends(require_license)):
    try:
        result = run_analysis(payload)
        content = build_excel_report(result)
        filename = _report_filename(payload.company_name, "xlsx")
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@app.post("/api/preview-file")
async def preview_file(file: UploadFile = File(...), _license=Depends(require_license)):
    name = (file.filename or "").lower()
    try:
        content = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise ValueError("File exceeds the 10 MB upload limit.")
        if name.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        elif name.endswith(".xlsx"):
            df = pd.read_excel(io.BytesIO(content))
        else:
            raise ValueError("Upload a CSV or Excel workbook (.xlsx).")
        df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
        aliases = {"year": ["year", "fiscal_year", "fy"], "revenue": ["revenue", "sales", "turnover"], "ebitda": ["ebitda", "operating_ebitda"], "depreciation": ["depreciation", "da", "depreciation_amortization"], "capex": ["capex", "capital_expenditure", "capital_expenditures"], "nwc": ["nwc", "net_working_capital", "working_capital"]}
        rename = {}
        for target, choices in aliases.items():
            found = next((c for c in choices if c in df.columns), None)
            if found:
                rename[found] = target
        df = df.rename(columns=rename)
        required = ["year", "revenue", "ebitda"]
        missing = [c for c in required if c not in df.columns]
        if missing:
            raise ValueError("Missing required columns: " + ", ".join(missing) + ". Required: year, revenue, ebitda. Optional: depreciation, capex, nwc.")
        for col in ["depreciation", "capex", "nwc"]:
            if col not in df:
                df[col] = 0.0
        df = df[required + ["depreciation", "capex", "nwc"]].dropna(subset=required)
        return {"rows": df.to_dict(orient="records"), "columns": list(df.columns), "row_count": len(df)}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
