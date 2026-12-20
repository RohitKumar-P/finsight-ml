# FinSight ML
### Financial Forecasting, Valuation and Project Appraisal

FinSight ML is a local financial analysis platform built with Python and FastAPI. It combines historical financial data analysis, statistical forecasting, discounted cash flow valuation and project appraisal in an interactive dashboard.

## Features

- Historical financial data entry and CSV/XLSX upload.
- Financial driver forecasting.
- Chronological model validation and forecast diagnostics.
- Revenue, EBITDA and unlevered free cash flow projections.
- Discounted Cash Flow (DCF) valuation.
- Enterprise value and equity value calculations.
- WACC and terminal growth sensitivity analysis.
- Monte Carlo valuation simulation.
- Project NPV, IRR, profitability index and payback calculations.
- Interactive dashboard with financial charts and tables.

## Technology

- Python 3.12
- FastAPI
- NumPy
- pandas
- NumPy Financial
- Chart.js
- HTML and CSS

## Requirements

- Windows 10 or Windows 11
- Python 3.12
- Internet connection for the Chart.js dashboard CDN

## Installation

Open PowerShell in the project directory.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run the application

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open:

http://127.0.0.1:8000

## Input data

FinSight ML accepts historical financial data through CSV, XLSX or the dashboard input interface.

Required fields:

| Field | Description |
|---|---|
| year | Fiscal year |
| revenue | Annual revenue |
| ebitda | Earnings before interest, taxes, depreciation and amortization |

Optional fields:

| Field | Description |
|---|---|
| depreciation | Depreciation and amortization |
| capex | Capital expenditure |
| nwc | Net working capital balance |

All financial figures must use consistent currency units.

A sample dataset is included in `sample_financials.csv`.

## Valuation methodology

The application calculates unlevered free cash flow using:

UFCF = NOPAT + D&A - CapEx - Change in NWC

DCF enterprise value is calculated by discounting projected UFCF and terminal value using WACC.

Equity value is calculated as:

Equity Value = Enterprise Value - Debt + Cash

Project appraisal includes NPV, IRR, profitability index and simple payback.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Application health |
| POST | /api/analyze | Financial analysis |
| POST | /api/preview-file | CSV/XLSX preview |

## Testing

Run the test suite using Python's built-in unittest:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_valuation tests.test_forecasting -v
```

## Important limitations

- Forecasts are estimates, not guaranteed outcomes.
- Model validation on short historical datasets is inherently limited.
- DCF outputs depend heavily on WACC, terminal growth and forecast assumptions.
- Monte Carlo results are illustrative and are not calibrated probability forecasts.
- Tax calculations are simplified.
- The application does not generate investment recommendations or buy/sell signals.

## Disclaimer

FinSight ML is an educational and analytical software project. Its outputs should not be treated as investment advice or a substitute for independent financial analysis.