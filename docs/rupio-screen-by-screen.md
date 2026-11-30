# ARTH: Rupio screen-by-screen redesign

Nine original ZIPs contain 31 screen exports, including a duplicate peer-payment success reference, plus nine overview boards and a standalone check-circle asset. This is a native Kivy adaptation; raster exports are not executable layouts. Existing demo payment logic, light/dark themes and translucent glass components remain.

| Stage | ZIP | Reference exports | ARTH screen IDs / implementation |
|---|---|---|---|
| 1 | Unnumbered | Splash, slides 1–3, mobile number, OTP, app PIN, permissions | splash, intro_1, intro_2, intro_3, phone, otp, app_pin, permissions; welcome/signin/signup authentication bridge |
| 2 | (1) | Home & Dashboard | home: balance, Scan & Pay, quick actions, real demo contact shortcuts, recent transaction rows, five-tab nav |
| 3 | (2) | Scan & Pay, Send Money, PIN, Payment Success | scan, send_amount, payment_pin, payment_success; send and payment_confirm support selection and review |
| 4 | (3) | Payment Success, Check Circle asset | shared payment_success and native success_badge, structured demo receipt and clipboard copying |
| 5 | (4) | Transactions, Transaction Details | transactions, transaction_receipt; search loaded history, date grouping, sent/received filter shortcuts, signed amounts, receipt details |
| 6 | (5) | Bank Accounts, UPI IDs, Add Bank Account | accounts, payment_ids, add_bank; immutable ARTH ID and local demo account initialization |
| 7 | (6) | Pay Bills, Select Biller, Bill Details, Enter Details, Bill Details-1, Confirm Payment, Confirm Payment Process, Payment Success, Payment Failed | services, service_providers, service_product, service_details, service_bill, service_confirm, service_processing, service_success, service_failed |
| 8 | (7) | Offers, Rewards | promotions, rewards; separate screens, actual demo offer and earned cashback |
| 9 | (8) | Profile | profile, personal_info, settings, notifications, help, logout_confirm |

All nine groups have implementation coverage; this does not mean pixel parity or verified end-to-end acceptance. Unsupported reference features are adapted or omitted: no real UPI IDs, bank linking, PIN security, biometric security, SMS, contact import, live biller lookup, real consumer numbers, scratch cards, gallery upload or fake failed transaction history. Receipts are copyable text, not generated PDFs. Failed/uncertain service outcomes use an explicit not-confirmed state and same-key retry within the current session. A new service payment is not sent automatically. The existing peer-payment persisted recovery path remains unchanged. Bill-service recovery across app restart is not provided.

## Acceptance checklist (pending execution)
- Run desktop smoke on the exact PR head. Confirm screen construction, intro navigation, OTP cells, and light/dark switching.
- Use the actual running local backend to verify all onboarding steps; the four-cell server-issued OTP is authoritative. The PIN walkthrough uses sample 1234 and is not authentication.
- Verify home action navigation, recipient review and PIN confirmation, QR camera opt-in, success and receipt, history filtering, account initialization and ID copying.
- Walk all nine bill screens; verify processing, completed response, API error and same-reference retry without double charge. Verify separate rewards and profile views.
- Visually compare every reference at 375x812 and 402x874 in both themes; check keyboard, scrolling, clipping, focus, contrast, and smaller displays.
- Do not claim a physical-device or live payment test until performed.

Glass is static alpha-composited gradients and translucent native controls, not real optical refraction. Reference-specific differences must be reviewed against the actual running application.
