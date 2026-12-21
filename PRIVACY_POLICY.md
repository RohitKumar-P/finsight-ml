# FinSight ML - Privacy Policy

**Version:** 2.0  
**Publication date:** 21 December 2026  
**Applies to:** The public source repository and the unmodified, locally run application described in this repository.

## 1. Purpose and scope

This Policy describes the data practices intended by the current FinSight ML source code. It does not automatically apply to forks, modified copies, third-party hosting, deployments operated by another person, GitHub's platform, or future versions that introduce additional services.

The project owner does not operate a hosted FinSight ML account service through this repository. A person who deploys or modifies the application is responsible for assessing and documenting that deployment's own data practices.

## 2. Information submitted to the local application

The application accepts historical financial information through its analysis interface and CSV/XLSX preview endpoint. Depending on the feature used, submitted information may include financial years, revenue, EBITDA, depreciation, capital expenditure, net working capital, valuation assumptions, company labels, and project cash flows.

The application processes submitted information to produce forecasts, valuation calculations, previews, and PDF or Excel reports. In the current source, these operations are performed by the local application. The application code does not intentionally write uploaded financial statements or analysis payloads to an application-managed database.

This statement is limited to the application source. It is not a guarantee that the surrounding computer or deployment creates no records. Browsers, operating systems, antivirus software, server processes, reverse proxies, hosting platforms, backup systems, monitoring tools, or user-installed extensions may create logs, temporary files, caches, crash reports, or other copies.

## 3. Local processing and deployment

The documented development command binds the application to 127.0.0.1, which is the local loopback interface. This is intended for use on the same computer. A deployment exposed to a network or the public internet has a different risk profile and may involve additional operators and data processors.

Do not assume that a modified or hosted deployment follows this Policy. Before uploading sensitive information to a hosted instance, identify the operator, hosting location, access controls, retention practices, and applicable privacy notice.

## 4. Network requests and third-party services

The dashboard loads the Chart.js library from a public content delivery network. A browser loading that resource may connect to the CDN and disclose ordinary connection information, such as an IP address, browser metadata, and the requested resource. The CDN provider's terms and privacy practices apply to that connection.

The dashboard does not need to transmit financial inputs to the Chart.js CDN to render charts. GitHub separately processes information when visitors browse, clone, fork, or interact with this repository; GitHub's own terms and privacy notice govern those activities.

Modified deployments may add external APIs, analytics, authentication, logging, or other third-party services. Those services are outside the scope of this Policy unless expressly identified in a later revision.

## 5. Accounts, payments, analytics, and licensing

The current repository does not implement a FinSight ML user-account system, payment gateway, subscription billing, advertising tracker, product analytics service, telemetry pipeline, personal investment tracker, profit-monitoring service, revenue-share calculator, or automated license-enforcement service.

The project does not need to monitor an individual's personal investment returns, salary, income, or profits to determine whether that individual owes a royalty under the personal-use permission described in the LICENSE. Personal earnings are not collected or assessed as a licensing metric under that permission.

UPI is identified in the commercial licensing policy as a preferred method for a separately invoiced commercial arrangement. This is a business preference only; it is not an integrated payment feature.

If a future release or deployment introduces accounts, billing, analytics, telemetry, external integrations, or other collection of personal information, the responsible operator should update the applicable privacy notice before or when the new processing begins, as required by law.

## 6. Retention and deletion

The current application source does not provide a user account database or an application-managed persistent financial-statement store. Data held in process memory is ordinarily released as request processing completes, but this does not guarantee deletion from operating-system memory, swap, browser caches, downloaded reports, logs, backups, temporary directories, or other infrastructure.

Users control files downloaded to their own devices. For a hosted or modified deployment, contact that deployment's operator for information about retention, access, correction, and deletion.

## 7. Security

The local development configuration is not a substitute for a production security design. Before exposing an instance to a network or the internet, the operator should assess and implement appropriate authentication, authorization, transport encryption, request-size and rate limits, secure configuration, secrets management, logging controls, patching, backups, access reviews, and incident-response procedures.

Do not expose a development server publicly or submit confidential financial information to an instance that you do not control or trust.

## 8. Children's information

The current release is not designed as an account-based service for children and does not intentionally collect personal information through a user-account system. Operators of modified or hosted deployments must assess their own obligations relating to children and age-appropriate design.

## 9. Your choices and responsibilities

Use only information you are authorized to process. Avoid placing sensitive personal, financial, customer, or employer data in public GitHub issues. Protect local reports and source files using the security controls available on your device.

For questions about a hosted copy, contact the operator of that copy. For non-confidential source-project questions, use the repository's public issue tracker or the GitHub profile associated with the project.

## 10. Changes to this Policy

This Policy may be revised when application functionality, hosting arrangements, integrations, or data practices change. The version and publication date above identify the current published text. Review the repository for later versions.

## 11. Legal status

This is a project-level privacy disclosure draft. It is not a legal opinion, a privacy compliance certification, or a representation that every deployment complies with every applicable privacy or data-protection law. Obtain jurisdiction-specific legal and technical review before operating a hosted service or processing personal or sensitive information at scale.
