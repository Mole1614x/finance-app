# PR 34 — ARTH demo release checks

## Start the demo

Run `sh scripts/start-demo.sh` from the repository root to bring up the API and its local services. In a second terminal, run `sh scripts/start-mobile.sh` for the native desktop preview. See [Android packaging](android.md) for the debug build and installation workflow.

Register a fictional `@example.com` account, use demo mobile number `9000000000` during onboarding, and use the demo OTP displayed by the app. The optional walkthrough PIN is `1234`. Initialize demo bank accounts before making a simulated payment.

Stop Compose with `docker compose down` to keep its volumes. Follow the [migration and backup guidance](release.md) before changing an existing database.

## Verify a release candidate

| Check | Command or evidence |
| --- | --- |
| Backend routes, ownership and payment ledger | `python -m pytest backend/tests` in the backend Python 3.11 environment |
| PostgreSQL migration, Redis worker and Compose startup | PostgreSQL/Redis and Compose jobs in the Foundation checks workflow |
| Focused mobile regressions | `python -m unittest -v mobile.test_qr_gallery mobile.test_expense_calendar mobile.test_transparency` in the mobile environment |
| Native navigation | `python -m mobile.smoke` with a graphical display |
| Model evaluation on synthetic data | `python -m scripts.evaluate_anomaly_model` in the backend environment |
| Light, dark and reduced-transparency views | Capture running app screenshots at representative mobile sizes and check text, inputs, navigation and scrolling |
| Android APK and emulator | Successful build and emulator jobs with the APK and checksum from the same commit |
| Physical Android verification | Install the verified APK and check launch, camera permissions, gallery access and available native security features |

## Advanced roadmap status

The roadmap PRs landed in increments. Verify the features below on the release candidate before using them in a demo.

| Phase | Implemented increment | Outstanding work |
| --- | --- | --- |
| 25 | OTP paste handling and smoke test coverage | Full visual and interaction audit |
| 26 | PNG/JPEG QR gallery handling | Device verification, requests, favourites, payment notes, self transfers and PDF receipts |
| 27 | Shared expense and settlement calculations | Groups, native screens and ledger-backed settlement |
| 28 | Expense calendar and day-level history | Remaining budgeting, category, goals, net worth and report features |
| 29 | Recurrence calculations and occurrence keys | Persistent schedules, worker execution, subscriptions and AutoPay |
| 30 | Filtered natural-language transaction search API | Native search, category comparisons and remaining ML and OCR expansions |
| 31 | Active session listing and revocation APIs | Native session management, app lock, biometrics and privacy workflows |
| 32 | Simulated invoice preview API | Merchant accounts, saved invoices, refunds, dashboards and reconciliation |
| 33 | Reduced-transparency preference | Remaining UX, accessibility, localization and screenshot verification |

A successful run of the focused mobile checks covers file handling, date boundaries and opacity state. The full runtime checks above cover native rendering, database behavior and packaging. This PR does not publish a release tag or an APK.
