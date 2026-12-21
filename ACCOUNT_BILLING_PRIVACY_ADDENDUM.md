# FinSight ML - Account and Billing Privacy Addendum

**Version:** 1.0  
**Publication date:** 21 December 2026

This Addendum supplements the project's Privacy Policy for the account, payment, student-verification, and commercial-quotation features on the licensing branch. If the hosted licensing features are deployed, this Addendum must be presented alongside the main Privacy Policy before account registration.

## 1. Account information

The service processes the email address and password supplied at registration. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes; plaintext passwords are not stored. Session tokens are random values stored as SHA-256 hashes in the local licensing database and delivered in an HttpOnly, SameSite=Strict cookie.

## 2. Subscription and payment information

When a user subscribes, the application stores its internal user and subscription identifiers, the Razorpay subscription and plan identifiers, plan selection, subscription status, payment references, amount, currency, timestamps, and webhook event records. Razorpay Checkout handles payment credentials. FinSight ML does not request or store card numbers or CVV.

Razorpay, banks, card networks, and other payment participants independently process information under their own terms and privacy notices.

## 3. Student verification information

A student applicant may submit institution name, optional institutional email, and a current enrollment document in PDF, PNG, or JPEG format. The uploaded file is stored in a private directory outside the public static web root. It is accessible only through an administrator-authenticated evidence endpoint.

The current implementation does not yet include an automated deletion schedule or a self-service deletion workflow for student evidence. Before public launch, the operator must establish a documented retention period, deletion process, access audit, and secure backup policy. Do not submit Aadhaar or unrelated identity documents.

## 4. Commercial enquiries

Commercial requests may include organization name, contact email, intended use, estimated user count, and internal agreement/payment references recorded by an administrator. Do not submit confidential customer data or sensitive financial records in the enquiry form.

## 5. Logs, hosting, and deployment

The application stores licensing data in a local SQLite database by default and student evidence in a private local directory. A hosted operator may have additional infrastructure logs, backups, monitoring, network records, or service providers. The operator must disclose those practices and configure access controls, encryption, backups, retention, and incident response appropriate to the deployment.

The default development configuration is not a production security design. Production deployments must use HTTPS, secure cookies, restricted database and evidence storage, administrator secret rotation, rate limiting, monitoring, and a documented incident-response process.

## 6. Legal status

This Addendum is a technical disclosure draft, not a legal opinion or privacy compliance certification. Before collecting real student evidence or processing live payments, obtain jurisdiction-specific privacy and consumer-law review and publish a complete retention, deletion, grievance, and contact process.
