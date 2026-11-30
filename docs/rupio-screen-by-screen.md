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


## PR #37 — Audit of all nine original ZIP archives and their overview boards

The original archives were reopened, including the large multi-screen overview PNGs rather than only the 31 individual exports. The additional board states were missing from the earlier inventory.

| Reference group | Individual screens / extra board states | Native routes |
|---|---|---|
| 1: Onboarding (8 exports) | Splash, send slide, scan slide, payment review slide, mobile number, OTP, app PIN, permissions | splash, intro_1, intro_2, intro_3, phone, otp, app_pin, permissions |
| 2: Dashboard (1 export) | Balance card, payment actions, quick pay, recent activity, five tabs | home |
| 3: Scan and pay (4 exports) | Scanner, amount entry, PIN, payment success; keypad continuation on board | scan, send_amount, payment_pin, payment_success |
| 4: Send flow (1 export + board states) | Recipient search, ID entry, recipient review, confirmation, processing, success, failure; check-circle icon | send, send_id_entry, send_id_review, payment_confirm, payment_processing, payment_success, payment_failed |
| 5: History (2 exports) | Transaction list and details | transactions, transaction_receipt |
| 6: Bank and IDs (3 exports) | Accounts, payment IDs, add bank | accounts, payment_ids, add_bank |
| 7: Bills (9 exports) | Categories, provider, bill details, entry, retrieved bill, confirmation, processing, success, failure | services, service_providers, service_product, service_details, service_bill, service_confirm, service_processing, service_success, service_failed |
| 8: Offers and rewards (2 exports + board detail) | Offers, reward grid, detail | promotions, rewards, offer_detail, reward_detail |
| 9: Profile (1 export + board states) | Profile, personal information, bank accounts, ID settings, security, notifications, help, logout confirmation | profile, personal_info, accounts, payment_id_settings, security_settings, notification_settings, help, logout_confirm |

Changes: restrained violet gradients and neutral surfaces; clearer heading weight; compact headers and cards; scanner corner overlay; PIN progress dots alongside the accessible input and keypad; native ring for real processing state; bottom-anchored primary actions on eligible routes; fixed feature shortcuts below the balance content; actual earned cashback cards and details. Peer-payment errors use an unconfirmed state with same-reference retry, status check and cancellation; no new payment key is generated for retry.

Adaptations: the references include fictional sample banks, UPI accounts, consumer numbers, contact lists and scratch cards. ARTH retains actual local demo data and safe supported actions instead of showing these samples as functional. Security and notification settings explain unavailable capabilities. Copyable receipts are not downloadable PDFs. The check-circle graphic is recreated with native vector controls. No screen is a static screenshot or a fabricated financial transaction.

Verification: added structural smoke assertions for board-only routes, fixed actions and PIN dots. Rendering, device permissions, full integration and visual comparison against all individual exports and board panels remain pending. Do not treat route inventory coverage as pixel parity. Compare the native app with the original boards at 402x874 and 375x812, in both themes, and capture screenshots before calling the redesign complete.
