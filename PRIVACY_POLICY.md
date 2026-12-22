# FinSight ML Privacy Policy

**Version:** 1.1  
**Status:** Project policy draft — legal review pending  
**Effective date:** 22 December 2026  
**Applies to:** Published master branch and its unmodified local application

## 1. Summary
FinSight ML's published master release is designed as a locally run financial-analysis application. This release does not provide user accounts, a payment processor, analytics service, advertising trackers, telemetry pipeline, hosted subscription service, or license-activation server. Razorpay is a planned future integration only; it is not active in this release. This policy describes the published master source, not modified copies, third-party hosting, future versions, or GitHub's own platform.

## 2. Financial data
When you submit financial data or upload CSV/XLSX files, the local FastAPI application receives that data to analyze, preview, or generate a PDF/Excel report. The current application reads uploaded file contents into memory and returns results in the response. Its code does not intentionally write uploaded statements or analysis payloads to a database or persistent application store.

Your operating system, browser, server configuration, reverse proxy, hosting provider, backups, or monitoring tools may create logs, temporary files, or other records outside the application. Review and control those systems separately.

## 3. Network requests and third parties
The dashboard loads Chart.js from a content delivery network. Your browser may connect to that CDN and disclose ordinary connection information such as IP address and request metadata. The CDN provider's privacy terms apply. The local application does not need to send financial inputs to the CDN for analysis. Modified deployments may introduce additional data flows. GitHub's privacy policy and terms govern repository interactions.

## 4. Usage tracking, licensing and payments
The published master release contains no usage analytics, personal investment tracking, profit monitoring, revenue-share calculation, payment collection, subscription billing, or automated license enforcement. The project does not need to know whether an individual's own investments or business activities make money. Personal investment gains and personal income do not create a revenue share or usage fee under the individual-use permission.

Razorpay is planned for a future release but is not connected or collecting payment data in this release. If a future hosted or paid version introduces accounts, analytics, license checks, billing, or usage measurement, its operator must publish an updated notice before collecting that information and provide appropriate disclosures and controls.

## 5. Retention and deletion
The current application code does not maintain a user database or persistent store of uploaded statements. Data in process memory is ordinarily released as requests complete and processes terminate; this is not a guarantee about operating-system memory, browser downloads, server logs, backups, or modified deployments. You control files downloaded to your device. For hosted deployments, contact the operator about access, retention, and deletion.

## 6. Security
The app is intended to run locally on 127.0.0.1 by default. Public exposure changes its risk profile. Before public deployment, implement authentication, authorization, transport encryption, secrets management, request limits, logging controls, backups, patching, and incident response appropriate to the deployment. Do not expose a development server publicly or upload confidential data to a deployment you do not control.

## 7. Children
FinSight ML is not designed as a service for children and does not intentionally collect personal information through an account system in this release.

## 8. Changes and contact
This policy may change when hosting, accounts, payments, analytics, integrations, or other data processing are added. For source-project questions, use the repository issue tracker without posting personal or confidential data. For hosted copies, contact the operator.

This is a project-level disclosure draft, not legal advice or a representation that every deployment complies with every privacy law. Obtain jurisdiction-specific review before commercial hosting or collecting personal data.
