# FinSight ML

**Financial Forecasting | DCF Valuation | Project Appraisal**

FinSight ML is a Python-based financial analysis platform for exploring historical company performance, forecasting financial drivers, performing discounted cash flow valuation, and evaluating investment projects.

It combines a FastAPI backend with an interactive browser dashboard and Excel/PDF reporting.

> **Payments: Coming Soon.** Razorpay integration is planned for a future release. Payment collection, subscriptions, recurring billing and paid-plan activation are not available in this release. Do not submit payment details or transfer money based on this repository.

## Product screenshots

The following images show the FinSight ML analysis workspace. Values shown are illustrative demonstration data, not investment recommendations or verified company forecasts.

### Forecasting workspace
![Forecasting dashboard](docs/screenshots/01-forecast-dashboard.webp)

### Forecast financials
![Forecast financials](docs/screenshots/02-forecast-financials.webp)

### Profitability trend
![Profitability trend](docs/screenshots/03-profitability-trend.webp)

### DCF valuation risk
![DCF valuation risk](docs/screenshots/04-dcf-valuation-risk.webp)

### Monte Carlo assumptions
![Monte Carlo assumptions](docs/screenshots/05-monte-carlo-assumptions.webp)

## Core capabilities

### Financial analysis
- Historical financial statement data entry.
- CSV and XLSX upload and preview.
- Revenue, EBITDA, and operating performance analysis.
- Financial driver forecasting.
- Chronological model validation and baseline comparison.

### Company valuation
- Unlevered Free Cash Flow (UFCF) projections.
- Discounted Cash Flow (DCF) valuation.
- Weighted Average Cost of Capital (WACC).
- Terminal value using the Gordon Growth approach.
- Enterprise value to equity value bridge.
- WACC and terminal growth sensitivity analysis.
- Monte Carlo valuation simulation.

### Project appraisal
- Net Present Value (NPV).
- Internal Rate of Return (IRR).
- Profitability index.
- Simple payback analysis.

### Reporting
- Excel valuation workbook.
- PDF valuation report.
- Historical financial inputs and forecast assumptions.
- Formula-linked forecast and valuation schedules.
- Configurable reporting currency and financial units.
- IFRS / US GAAP reporting preference and accounting-policy review checklist.

## Technology stack

| Component | Technology |
|---|---|
| Backend | Python 3.12, FastAPI |
| Data processing | pandas, NumPy |
| Financial calculations | numpy-financial |
| Excel reporting | openpyxl |
| PDF reporting | ReportLab |
| Dashboard | HTML, CSS, JavaScript |
| Charts | Chart.js |
| Testing | Python unittest |

## Requirements

- Windows 10 or Windows 11.
- Python 3.12.
- Internet connection for the Chart.js CDN used by the dashboard.

## Installation

Clone the repository and enter its directory:

```powershell
git clone https://github.com/RohitKumar-P/finsight-ml.git
cd finsight-ml
```

Create the virtual environment:

```powershell
py -3.12 -m venv .venv
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

Start the application:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open the dashboard:

**http://127.0.0.1:8000**

The server runs locally by default.

## Input data

Historical financial data can be entered through the dashboard or uploaded using CSV/XLSX files.

| Field | Description |
|---|---|
| `year` | Financial reporting year |
| `revenue` | Annual revenue |
| `ebitda` | Earnings before interest, taxes, depreciation and amortization |
| `depreciation` | Depreciation and amortisation |
| `capex` | Capital expenditure |
| `nwc` | Net working capital balance |

Revenue, EBITDA, depreciation, CapEx and NWC must use consistent currency units and scale.

A sample dataset is provided in `sample_financials.csv`.

## Valuation methodology

### Unlevered Free Cash Flow

The model uses:

```text
UFCF = NOPAT + D&A - CapEx - Change in NWC
```

### Discounted Cash Flow

Enterprise value is estimated by discounting projected UFCF and terminal value using WACC.

The terminal value uses the Gordon Growth Model:

```text
Terminal Value = Final Year UFCF × (1 + g) / (WACC - g)
```

Where `g` is the perpetual growth assumption.

### Equity value bridge

```text
Equity Value = Enterprise Value - Debt + Cash
```

### Project appraisal

Project cash flows are evaluated using NPV, IRR, profitability index and simple payback calculations.

## Reporting configuration

The application supports reporting preferences for:

- Accounting framework: IFRS or US GAAP.
- Reporting currency: configurable three-letter currency code.
- Financial units: units, thousands, millions or billions.

**Important:** These settings provide reporting labels and a policy-review framework. They do not constitute a complete accounting conversion engine, automatic currency conversion, or certification of IFRS/US GAAP compliance. Input values must already use the selected currency and scale.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Application health |
| POST | `/api/analyze` | Run financial analysis |
| POST | `/api/preview-file` | Preview uploaded financial data |
| POST | `/api/export/excel` | Generate Excel report |
| POST | `/api/export/pdf` | Generate PDF report |

## Testing

Run the automated test suite:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The current project test suite has passed 32 tests in the recorded release validation. Run the suite in your own environment before relying on a build.

## Important limitations

- Forecasts are estimates and depend on input quality and assumptions.
- Short historical datasets limit meaningful model validation.
- DCF results are sensitive to WACC, terminal growth and forecast assumptions.
- Monte Carlo distributions are illustrative and are not empirically calibrated probability forecasts.
- Tax calculations are simplified and do not model all tax-loss carryforwards or deferred tax effects.
- Project cash flows may use forecast UFCF as a proxy when explicit project cash flows are not supplied.
- Currency and unit settings do not automatically convert or rescale input values.
- IFRS / US GAAP settings do not establish full accounting compliance.
- The platform does not provide investment recommendations or buy/sell signals.

## Disclaimer

FinSight ML is an educational and analytical software project. It is not investment advice, an audit opinion, or a substitute for professional financial, accounting or valuation work.

## License and usage

FinSight ML is **source-available**, not an OSI-approved open-source project. See [LICENSE](LICENSE) for permissions and restrictions.

Individuals may use FinSight ML for their own investment research, portfolio analysis, learning, and business interests. Personal investment gains or income do not create a royalty or revenue share. Organizational deployment, paid client services, hosted access, redistribution, and resale require separate written permission. See [COMMERCIAL_LICENSING.md](COMMERCIAL_LICENSING.md).

- [Terms of Use](TERMS_OF_USE.md)
- [Privacy Policy](PRIVACY_POLICY.md)
- [Commercial Licensing](COMMERCIAL_LICENSING.md)
- [Third-Party Notices](THIRD_PARTY_NOTICES.md)
- [Changelog](CHANGELOG.md)

The current master release runs locally and does not provide payment collection, subscriptions, automated billing, or paid-plan activation. Razorpay is a planned integration only. No payment credentials should be submitted to this release.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system architecture and data flow.
