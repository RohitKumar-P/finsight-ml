# FinSight ML

**Financial Forecasting | DCF Valuation | Project Appraisal**

FinSight ML is a Python-based financial analysis platform for exploring historical company performance, forecasting financial drivers, performing discounted cash flow valuation, and evaluating investment projects.

It combines a FastAPI backend with an interactive browser dashboard and Excel/PDF reporting.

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
Terminal Value = Final Year UFCF Ã— (1 + g) / (WACC - g)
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

The current project test suite has passed 32 tests in the recorded release validation.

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

The current local application does not implement accounts, payments, analytics, telemetry, or automated license enforcement. These documents do not mean billing or usage tracking is operational.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system architecture and data flow.


## 14. Accounts, subscriptions, and licensing (feature branch)

The licensing implementation is being introduced on the feature/licensing-payments branch. It is not enabled on master unless and until this work is reviewed and merged.

Related drafts: [Billing Terms](BILLING_TERMS.md) and [Account and Billing Privacy Addendum](ACCOUNT_BILLING_PRIVACY_ADDENDUM.md).

Proposed individual plans:
- Individual Monthly: INR 100 per month, with a seven-day trial.
- Individual Annual: INR 999 per year, with a seven-day trial.

The trial requires a Razorpay subscription authorisation. The first recurring charge is scheduled after the seven-day trial, subject to the payment provider's mandate and applicable recurring-payment rules. The annual price is a proposed discounted plan.

Student sponsorship:
- Free four-year student license, subject to sponsorship availability and manual approval.
- Applicants submit current enrollment evidence. Evidence is stored outside the public static directory.
- Administrator review uses the FINSIGHT_ADMIN_TOKEN server secret.

Commercial licensing:
- Organizations and professional service providers submit a quotation request.
- An administrator must record a signed agreement reference before granting a commercial entitlement.
- No fixed commercial price is published by the application.

### Configure payment test mode

Copy .env.example to .env and add Razorpay test-mode credentials and a webhook secret. Never commit .env or real credentials.

\`\`\`powershell
Copy-Item .env.example .env
\`\`\`

Set a long random FINSIGHT_ADMIN_TOKEN. For local HTTP development, FINSIGHT_COOKIE_SECURE=false; for an HTTPS deployment, set it to true. Keep the licensing SQLite database and student evidence directories private and outside the static web root.

Start the app as usual and visit http://127.0.0.1:8000/account. Configure the Razorpay webhook endpoint as:

\`\`\`text
https://YOUR-HTTPS-HOST/api/billing/webhook
\`\`\`

Subscribe to the subscription lifecycle events, including subscription.charged, subscription.pending, subscription.halted, subscription.cancelled, and subscription.completed. The webhook secret must match RAZORPAY_WEBHOOK_SECRET.

### Important deployment limitations

- Live Razorpay keys are blocked unless FINSIGHT_ALLOW_LIVE_PAYMENTS=true is explicitly set after test validation.
- The code does not include a production admin dashboard, email delivery, automated student-document deletion schedule, password-reset flow, account MFA, or a formal tax invoice system.
- Configure HTTPS, secure cookies, backups, database access controls, rate limiting, monitoring, retention/deletion procedures, and incident response before public deployment.
- Student evidence is sensitive personal information. Restrict administrator access and establish a documented retention schedule.
- Razorpay account approval, subscription product availability, card mandate authentication, and recurring-payment compliance must be confirmed in the merchant dashboard.
- A public source repository cannot technically prevent users from running a copy of the source. Backend entitlement checks protect the hosted service, not every redistributed local copy.
- The application does not store card numbers or CVV; payment credentials are handled by Razorpay.

Run tests with:

\`\`\`powershell
.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v
\`\`\`


### Administrator review operations

Generate a strong random administrator token locally and store it only in the server environment:

\`\`\`powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
\`\`\`

Use the X-Admin-Token HTTP header with the configured FINSIGHT_ADMIN_TOKEN. The initial implementation exposes these administrator endpoints:

- GET /api/admin/students/pending - list pending student applications.
- GET /api/admin/students/{application_id}/evidence - retrieve private evidence for review.
- POST /api/admin/students/{application_id}/decision?approved=true - approve or reject a student application.
- GET /api/admin/commercial/pending - list quotation requests.
- POST /api/admin/commercial/{request_id}/grant - grant access after entering the signed agreement reference, verified payment reference, positive fee in paise, and license duration.

These endpoints are operational scaffolding, not a full admin console. Protect the admin token as a production secret, rotate it, restrict access at the network layer, and record review actions in a controlled operational process.

## Product screenshots

The following screenshots show the FinSight ML analysis workspace. Values shown are illustrative demonstration data, not investment recommendations or verified company forecasts.

### Forecasting workspace
![Forecasting dashboard](docs/screenshots/01-forecast-dashboard.webp)

### Forecast financials
![Forecast financials table](docs/screenshots/02-forecast-financials.webp)

### Historical versus forecast profitability
![Profitability trend](docs/screenshots/03-profitability-trend.webp)

### DCF sensitivity and risk simulation
![DCF valuation and risk simulation](docs/screenshots/04-dcf-valuation-risk.webp)

### Monte Carlo assumptions
![Monte Carlo assumptions](docs/screenshots/05-monte-carlo-assumptions.webp)
