# FinSight ML Architecture

## System overview

```mermaid
flowchart TD
    U[User] --> UI[Browser Dashboard]
    UI --> API[FastAPI Application]

    API --> INPUT[CSV / XLSX Input]
    API --> FORECAST[Forecasting Engine]
    API --> VAL[Valuation Engine]

    INPUT --> FORECAST
    FORECAST --> VAL

    VAL --> DCF[DCF and Sensitivity]
    VAL --> MC[Monte Carlo Simulation]
    VAL --> PROJECT[Project Appraisal]

    DCF --> REPORT[Reporting Engine]
    MC --> REPORT
    PROJECT --> REPORT

    REPORT --> XLSX[Excel Report]
    REPORT --> PDF[PDF Report]

    API --> UI
```

## Components

| Component | Responsibility |
|---|---|
| Dashboard | Financial input, visualizations and interaction |
| FastAPI | API endpoints and request validation |
| Forecasting | Historical analysis, model selection and projections |
| Valuation | UFCF, DCF, sensitivity and Monte Carlo |
| Project appraisal | NPV, IRR and payback |
| Reporting | Excel and PDF generation |

## Data flow

1. Users enter financial data or upload CSV/XLSX files.
2. FastAPI validates and processes the input.
3. The forecasting engine estimates future financial drivers.
4. The valuation engine calculates company and project metrics.
5. The reporting engine generates downloadable reports.
6. Results are returned to the dashboard.
