# ARTH — Rupio reference adaptation

The supplied nine ZIP archives contain raster PNG references rather than editable layouts. The reference boards cover onboarding, dashboard, QR/send/PIN/payment outcomes, recipient selection, transaction history/details, account/ID management, bills and recharge, offers/rewards, profile and settings. The design-system image supplies violet primary colors, neutral slate tones, semantic status colors and a 28/24/20/16/14/12 typography hierarchy.

## Implemented adaptation
- ARTH branding; violet gradient balance header, Scan & Pay entry, quick actions, Quick Pay contacts, recent transactions and five-slot bottom navigation with Scan in the center.
- Theme-aware native text, inputs, buttons, translucent panels and gradient backgrounds; Light/Dark controls in welcome and Profile > Appearance & security; preference persisted in Kivy app config.
- Separate recipient and amount/keypad screens, followed by existing server-side recipient resolution, confirmation and idempotent payment recovery. QR receive and optional camera scan remain supported.
- Transaction search over loaded results, date grouping (UTC), receipt copying; account balance cards; category-filtered demo bills and separate Offers/Rewards views.
- Profile settings, help and logout confirmation; existing insights, savings and assistant inherit the shared appearance.
- No real UPI, bank linking, actual PIN/biometric authentication, SMS/contact permission access, gallery QR upload, real biller/customer ID lookup, reward scratch cards or production notification service. The reference's unsupported features are not represented as functional. Demo OTP remains server-issued and displayed in-app. A network error is not necessarily a failed payment; recovery actions remain available.

Glass is an alpha-composited native approximation, not live optical backdrop blur. Raster references are used for layout guidance, not placed over the UI. Pixel parity, full interaction and dark-mode device verification require running the application.

## Local preview
From repository root, start the demo API with `sh scripts/start-demo.sh`. In another terminal activate the existing mobile environment and run `python -B -m mobile.main`. The existing database volume and local dependency edits should be retained. Run `python -m mobile.smoke` on a graphical display for construction, navigation and theme-switch checks.
