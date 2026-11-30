# Rupio screen-by-screen migration

The nine original ZIPs were reopened and individually inspected. They contain 31 screen PNGs (including repeated payment-success exports), one standalone check-circle icon and nine overview boards. These are raster references, not editable Figma source. ARTH branding and local simulated ledger are retained. Each stage is separate; this PR implements stage 01 only, not the remaining reference screens.

| Stage | ZIP | Individual screen exports | Status in this PR |
|---|---|---|---|
| 01 | Unnumbered | Splash Screen; Slide 1 Screen; Slide 2 Screen; Slide 3 Screen; Mobile Number Entry Screen; OTP Verification Screen; Set UPI PIN / App PIN Screen; Permissions Screen | Eight separate screen implementations |
| 02 | (1) | Home & Dashboard Screen | Prior broad adaptation; exact screen pass pending |
| 03 | (2) | Scan & Pay Screen; Send Money Screen; PIN Screen; Payment Success Screen | Pending reference-specific pass |
| 04 | (3) | Payment Success Screen; standalone Check Circle asset (not a separate screen) | Pending receipt and icon pass |
| 05 | (4) | Transactions Screen; Transaction Details Screen | Pending reference-specific pass |
| 06 | (5) | Bank Accounts Screen; UPI IDs Screen; Add Bank Account Screen | Pending reference-specific pass |
| 07 | (6) | Pay Bills Screen; Select Biller Screen; Bill Details Screen; Enter Details Screen; Bill Details Screen-1; Confirm Payment Screen; Confirm Payment Process Screen; Payment Success Screen; Payment Failed Screen | Pending separate bill-flow states |
| 08 | (7) | Offers Screen; Rewards Screen | Pending reference-specific pass |
| 09 | (8) | Profile Screen | Pending reference-specific pass |

## Stage 01 sequence
Splash -> intro_1 -> intro_2 -> intro_3 -> phone -> welcome -> signin/signup -> otp -> app_pin -> permissions -> home.

The existing backend requires fictional email/password credentials, so there is an explicit account bridge between mobile-number entry and OTP. The demo number is a local placeholder, not verified phone ownership. The backend returns four-digit demo OTP; the reference copy says six digits while showing four cells, so ARTH uses four cells to match the backend. The 30-second resend timer is a UI cooldown, not a promise of server acceptance. The app-PIN screen uses sample 1234 or skip, does not store a PIN, and is not a security mechanism. Camera preference controls whether Start camera may open the existing scanner; actual permission is requested only when that control is tapped. Contact/SMS/notification switches are disabled because those features are not implemented. Intro slide 3 replaces the reference's unsupported "100% Secure Payments" promise with "Review Every Payment".

## Acceptance
- Intro screens follow source order and Next/Back work.
- Invalid demo number rejected; valid placeholder reaches existing account login.
- Successful backend OTP reaches PIN walkthrough, then permission preferences, then dashboard.
- Theme selection persists as before; test both modes on device.
- PIN is never sent to backend; opt-out of camera remains effective until manually enabled on scanner screen.
- Desktop smoke covers screen construction, slide traversal, invalid and valid mobile entry, OTP cell count and existing sign-in navigation. Android smoke accepts intro_1.
- CI and rendered device verification remain required; no real UPI/PIN or bank integrations are claimed.
