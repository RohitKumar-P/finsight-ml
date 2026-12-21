# FinSight ML

**Financial forecasting | DCF valuation | Project appraisal**

FinSight ML is a locally runnable financial-analysis application for reviewing historical company performance, forecasting operating drivers, estimating intrinsic value using a discounted cash flow (DCF) model, and evaluating project cash flows.

The application combines a FastAPI backend with a browser-based dashboard and PDF/Excel reporting.

> **Important:** FinSight ML is an analytical tool, not investment advice, an audit opinion, or a certified valuation. Results are estimates and require independent review.

## 1. Capabilities

### Financial analysis
- Manual historical financial statement entry.
- CSV and XLSX upload and preview.
- Revenue, EBITDA, and operating performance analysis.
- Forecasting of revenue and selected operating drivers.
- Chronological walk-forward validation and naive-baseline comparison.

### Company valuation
- Unlevered free cash flow (UFCF) projections.
- Discounted cash flow valuation using weighted average cost of capital (WACC).
- Gordon Growth terminal value.
- Enterprise-value-to-equity-value bridge.
- WACC and terminal-growth sensitivity analysis.
- Illustrative Monte Carlo valuation scenarios.

### Project appraisal
- Net present value (NPV).
- Internal rate of return (IRR).
- Profitability index.
- Simple payback period.

### Reporting
- PDF valuation report.
- Excel valuation workbook.
- Historical inputs, assumptions, forecasts, and valuation schedules.
- Configurable reporting currency and financial-unit labels.
- IFRS / US GAAP reporting preference and accounting-policy review checklist.

## 2. Technology

| Layer | Technology |
|---|---|
| Runtime | Python 3.12 |
| API | FastAPI and Uvicorn |
| Data processing | pandas and NumPy |
| Financial calculations | numpy-financial |
| Excel output | openpyxl |
| PDF output | ReportLab |
| Dashboard | HTML, CSS, JavaScript |
| Charts | Chart.js |
| Tests | Python unittest |

## 3. System requirements

- Windows 10 or Windows 11.
- Python 3.12.
- Internet access for the dashboard's Chart.js CDN dependency.

## 4. Installation

Clone the repository:

```powershell
git clone https://github.com/RohitKumar-P/finsight-ml.git
Set-Location finsight-ml
```

Create a virtual environment and install dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 5. Run the application

Start the local development server:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open the dashboard at:

**http://127.0.0.1:8000**

The command binds to the local loopback interface. Do not expose the development server directly to the public internet.

## 6. Historical input data

Historical financial information can be entered through the dashboard or uploaded as a CSV or XLSX file.

| Field | Meaning |
|---|---|
| `year` | Financial reporting year |
| `revenue` | Annual revenue |
| `ebitda` | Earnings before interest, taxes, depreciation, and amortization |
| `depreciation` | Depreciation and amortisation |
| `capex` | Capital expenditure |
| `nwc` | Net working capital balance |

Use consistent currency units and scale across all financial inputs, including debt and cash. A sample dataset is provided in `sample_financials.csv`.

## 7. Valuation methodology

### Unlevered free cash flow

```text
UFCF = NOPAT + D&A - CapEx - Change in NWC
```

### Discounted cash flow

The model discounts projected UFCF at the supplied WACC and adds the present value of terminal value.

```text
Terminal Value = Final Year UFCF * (1 + g) / (WACC - g)
```

Here, `g` is the perpetual growth assumption. The model requires WACC to exceed the terminal growth rate.

### Equity value bridge

```text
Equity Value = Enterprise Value - Debt + Cash
```

### Project appraisal

Project cash flows are evaluated using NPV, IRR, profitability index, and simple payback. If explicit project cash flows are not supplied, forecast UFCF may be used as a proxy; review the output warning and confirm that this proxy is appropriate before relying on it.

## 8. Reporting configuration

The application provides the following reporting preferences:

- Accounting framework: IFRS or US GAAP.
- Reporting currency: configurable three-letter currency code.
- Financial units: units, thousands, millions, or billions.

These settings control report labels and a policy-review checklist. They do not perform automatic currency conversion, rescale financial inputs, convert accounting policies, or certify compliance with IFRS or US GAAP. Input amounts must already use the selected currency and scale.

## 9. API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Application health |
| POST | `/api/analyze` | Run financial analysis |
| POST | `/api/preview-file` | Preview an uploaded CSV/XLSX file |
| POST | `/api/export/excel` | Generate an Excel report |
| POST | `/api/export/pdf` | Generate a PDF report |

The interactive API documentation is available at `/docs` while the local server is running.

## 10. Tests

Run the automated test suite:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The project previously recorded a passing run of 32 tests. Run the command above against the current checkout to verify the present state.

## 11. Model limitations

- Forecasts depend on input quality, historical length, model assumptions, and economic conditions.
- Short historical datasets provide limited evidence for model selection and out-of-sample validation.
- DCF results are sensitive to forecast assumptions, WACC, and terminal growth.
- The Gordon Growth method assumes a sustainable perpetual growth rate and requires WACC to exceed that rate.
- Monte Carlo distributions are illustrative and are not empirically calibrated probability forecasts or statistical confidence intervals.
- Tax calculations are simplified and do not model all tax-loss carryforwards or deferred-tax effects.
- Debt and cash must use the same currency and scale as the historical financial statements.
- Currency and unit settings do not automatically convert or rescale inputs.
- IFRS / US GAAP settings do not establish full accounting compliance.
- The application does not provide personalized investment recommendations or buy/sell signals.

## 12. License and permitted use

FinSight ML is **source-available**, not an OSI-approved open-source project. The [LICENSE](LICENSE) governs the permissions and restrictions.

An individual may use the Software within the personal-use permission for the individual's own investment research, learning, assets, projects, and business interests. Personal salary, income, investment returns, realized gains, trading profits, or profits from the individual's own activities do not, by themselves, create a royalty or revenue-share obligation.

Organizational deployment, paid services to third parties, hosted access, resale, sublicensing, and redistribution require separate written permission. See [Commercial Licensing](COMMERCIAL_LICENSING.md).

Project policies:
- [Terms of Use](TERMS_OF_USE.md)
- [Privacy Policy](PRIVACY_POLICY.md)
- [Commercial Licensing Policy](COMMERCIAL_LICENSING.md)
- [Third-Party Notices](THIRD_PARTY_NOTICES.md)
- [Changelog](CHANGELOG.md)
- [Architecture](ARCHITECTURE.md)

The current local application does not implement user accounts, payment collection, subscription billing, analytics, telemetry, personal-profit monitoring, or automated license enforcement. The UPI preference described in the commercial policy is not an integrated payment feature.

## 13. Legal and financial notice

This repository and its documentation are project materials, not legal advice or a legal opinion. The licensing and privacy documents are project policy drafts and should be reviewed by qualified counsel before commercial deployment, redistribution, or reliance in a dispute. Users remain responsible for independently validating financial inputs, assumptions, calculations, and decisions.
