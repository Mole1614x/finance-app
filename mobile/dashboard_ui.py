"""Native dashboard and navigation; original artwork pending asset access."""
from threading import Thread
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import get_color_from_hex
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget
from kivy.core.clipboard import Clipboard
from kivy.graphics import Color, RoundedRectangle, Line
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDFlatButton
from kivymd.app import MDApp
try:
    from . import theme
    from .dashboard_data import inr, chart_fractions
    from .onboarding_ui import label, panel, button, field
    from .api import APIError
    from .ui_components import title_band, PaymentTile, ActionRow, fixed_text, surface, glass_background, glass_surface, GlassCard, brand_surface, TransactionRow
except ImportError:
    import theme
    from dashboard_data import inr, chart_fractions
    from onboarding_ui import label, panel, button, field
    from api import APIError
    from ui_components import title_band, PaymentTile, ActionRow, fixed_text, surface, glass_background, glass_surface, GlassCard, brand_surface, TransactionRow


class CashflowChart(Widget):
    def __init__(self, **kwargs):
        super().__init__(size_hint_y=None, height=dp(160), **kwargs)
        self.values = []
        self.bind(pos=self.draw, size=self.draw)

    def update_values(self, values):
        self.values = chart_fractions(values)
        self.draw()

    def draw(self, *_):
        self.canvas.clear()
        if not self.values:
            return
        mid = self.center_y
        gap = self.width / len(self.values)
        bar = min(dp(9), gap * .65)
        with self.canvas:
            Color(.86, .88, .92, 1)
            Line(points=[self.x, mid, self.right, mid], width=1)
            for i, value in enumerate(self.values):
                if not value:
                    continue
                height = abs(value) * (self.height / 2 - dp(7))
                Color(*get_color_from_hex(theme.PRIMARY if value > 0 else "#F04444"))
                RoundedRectangle(pos=(self.x + gap*(i+.5)-bar/2, mid if value > 0 else mid-height),
                                 size=(bar, height), radius=[dp(3)])


def install_dashboard(manager: ScreenManager, sign_out):
    busy = False
    manager.dashboard_busy = False
    current_name = label("Welcome to ARTH", 32, "Subtitle1", theme.WHITE, align="left")
    menu_name = label("Demo user", 56, "H5")
    status = label("", 48)
    chart = CashflowChart()
    profile_name = field("Display name")
    profile_status = label("", 48)

    def go(name):
        if busy:
            return
        if manager.auth_client.access:
            manager.current = name
        else:
            manager.current = "welcome"

    def run(action, done, message):
        nonlocal busy
        if busy:
            return
        busy = True
        manager.dashboard_busy = True
        token = manager.auth_client.access
        message.text = "Loading..."
        def finish(value, error):
            nonlocal busy
            busy = False
            manager.dashboard_busy = False
            if token != manager.auth_client.access:
                return
            message.text = error or ""
            if not error:
                done(value)
        def task():
            try:
                value = action()
                Clock.schedule_once(lambda _: finish(value, None), 0)
            except (APIError, ValueError, KeyError) as exc:
                problem = str(exc)
                Clock.schedule_once(lambda _: finish(None, problem), 0)
        Thread(target=task, daemon=True).start()

    def make(name, title=None):
        screen = Screen(name=name)
        outer = BoxLayout(orientation="vertical")
        scroll, body = panel()
        outer.add_widget(scroll)
        screen.add_widget(outer)
        manager.add_widget(screen)
        screen.arth_body = body
        screen.arth_outer = outer
        glass_background(outer)
        if title:
            outer.arth_glass = True
            body.arth_glass = True
            # Keep the title in a compact frosted header, above scrolling content.
            heading = BoxLayout(size_hint_y=None, height=dp(58), padding=[dp(16),dp(3)])
            glass_surface(heading, radius=18, opacity=.85)
            if name not in {"payment_confirm", "payment_pin", "payment_processing", "payment_failed", "service_confirm", "service_processing", "service_failed"}:
                back = button("‹", lambda: go("home"), True)
                back.size_hint_x = None
                back.width = dp(48)
                heading.add_widget(back)
            heading.add_widget(label(title, 50, "H6", theme.INK))
            outer.add_widget(heading, index=len(outer.children))
        return screen, outer, body

    def nav(outer):
        row = BoxLayout(size_hint_y=None, height=dp(68), spacing=dp(2), padding=[dp(8), 0])
        with row.canvas.before:
            Color(*get_color_from_hex(theme.BORDER))
            separator = Line(points=[row.x, row.top, row.right, row.top], width=1)
        def sync(*_):
            separator.points = [row.x, row.top, row.right, row.top]
        row.bind(pos=sync, size=sync)
        active = outer.parent.name
        surface(row, theme.NAV, 20)
        groups = {"home": {"home"}, "payments": {"payments", "send", "send_amount", "receive", "services", "service_providers", "service_product", "service_details", "service_bill"},
                  "transactions": {"transactions", "transaction_receipt"},
                  "profile": {"profile", "personal_info", "menu", "settings", "accounts", "payment_ids", "add_bank"}}
        for name, title, icon in (("home", "Home", "home-outline"), ("payments", "Pay", "swap-horizontal"), ("scan", "Scan", "qrcode-scan"),
                                  ("transactions", "History", "history"), ("profile", "Profile", "account-circle-outline")):
            row.add_widget(PaymentTile(title, icon, lambda target=name: go(target),
                                       selected=active in groups.get(name, {name}), compact=True, branded=name == "scan"))
        outer.add_widget(row)
        row.arth_bottom_nav = True

    def section(text):
        return fixed_text(text, 19, theme.INK, True, size_hint_y=None, height=dp(32))

    def tiles(entries):
        grid = GridLayout(cols=4, spacing=dp(3), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for title, icon, callback in entries:
            grid.add_widget(PaymentTile(title, icon, callback, branded=True))
        return grid

    def shortcut_grid(entries, cols=4):
        grid = GridLayout(cols=cols, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for target, title, icon in entries:
            tile = PaymentTile(title, icon, lambda target=target: go(target), branded=True)
            tile.arth_target = target
            grid.add_widget(tile)
        return grid

    primary_features = (
        ("expense_calendar", "Expense\ncalendar", "calendar-month-outline"),
        ("assistant", "AI assistant", "robot-outline"),
        ("smart_search", "Smart search", "magnify"),
        ("feature_hub", "All features", "apps"),
    )

    def update_home(data):
        name = data["display_name"]
        current_name.text = "Hello, " + name
        menu_name.text = name
        balance.text = inr(data["balance_minor"])
        balance_row.subtitle.text = inr(data["balance_minor"]) + " • simulated"
        chart.update_values(data["cashflow_minor"])
        recent.clear_widgets()
        for item in data["recent_transactions"][:3]:
            recent.add_widget(TransactionRow(item, lambda: go("transactions")))
        if not data["recent_transactions"]:
            recent.add_widget(label("No recent transactions yet.", 40, "Body2", theme.SECONDARY_TEXT, align="left"))

    home, outer, body = make("home")
    # A fixed shortcut strip sits above the bottom nav, below the home content.
    # This remains accessible even when the balance/history content is scrolled.
    home_features = BoxLayout(orientation="vertical", size_hint_y=None,
                              height=dp(136), padding=[dp(12), dp(4)], spacing=dp(2))
    home_features.arth_feature_strip = True
    glass_surface(home_features, radius=18, opacity=.95)
    home_features.add_widget(section("Explore ARTH"))
    home_features.add_widget(shortcut_grid(primary_features))
    outer.add_widget(home_features)
    body.spacing = dp(8)
    header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(190),
                       spacing=dp(4), padding=[dp(18),dp(12)])
    brand_surface(header, 26)
    top = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
    top.add_widget(fixed_text("ARTH", 22, theme.WHITE, True))
    alerts = button("Alerts", lambda: go("notifications"), True)
    alerts.size_hint_x = None
    alerts.width = dp(74)
    top.add_widget(alerts)
    header.add_widget(top)
    header.add_widget(current_name)
    header.add_widget(fixed_text("Available demo balance", 12, theme.WHITE, size_hint_y=None, height=dp(20)))
    balance = label("—", 46, "H4", theme.WHITE, align="left")
    header.add_widget(balance)
    header.add_widget(fixed_text("Simulated funds · No real money", 12, theme.WHITE))
    body.add_widget(header)
    body.add_widget(GlassCard(ActionRow("Scan & Pay", "qrcode-scan", lambda: go("scan"), "Pay any ARTH demo QR")))
    body.add_widget(tiles((
        ("Send", "send", lambda: go("send")),
        ("Receive", "qrcode", lambda: go("receive")),
        ("Pay bills", "receipt", lambda: go("services")),
        ("Recharge", "cellphone", lambda: go("services")),
    )))
    body.add_widget(section("Quick pay"))
    people = GridLayout(cols=4, spacing=dp(3), size_hint_y=None)
    people.bind(minimum_height=people.setter("height"))
    for phone, title, initials, color in (("9000000001", "Demo One", "D1", "#5376AE"),
                                         ("9000000002", "Demo Two", "D2", "#8460B2")):
        people.add_widget(PaymentTile(title, "account", lambda number=phone: manager.open_demo_contact(number),
                                      initials=initials, avatar_color=color))
    people.add_widget(PaymentTile("New person", "account-plus-outline", lambda: go("send")))
    body.add_widget(people)
    body.add_widget(section("Recent transactions"))
    recent = GlassCard()
    body.add_widget(recent)
    body.add_widget(ActionRow("View all transactions", "history", lambda: go("transactions")))
    body.add_widget(section("More services"))
    body.add_widget(tiles((
        ("Bills &\nrecharge", "cellphone", lambda: go("services")),
        ("Rewards", "gift-outline", lambda: go("promotions")),
        ("Savings", "wallet-outline", lambda: go("savings")),
        ("Insights", "chart-line", lambda: go("analytics")),
    )))
    body.add_widget(section("Manage your money"))
    balance_row = ActionRow("Check demo balance", "bank-outline", lambda: go("accounts"), "Loading…")
    body.add_widget(balance_row)
    body.add_widget(ActionRow("See transaction history", "history", lambda: go("transactions")))
    body.add_widget(ActionRow("Account & settings", "cog-outline", lambda: go("menu")))
    body.add_widget(section("Monthly cashflow"))
    body.add_widget(chart)
    body.add_widget(label("Current month net demo cashflow (UTC)", 28, "Caption", theme.SECONDARY_TEXT))
    body.add_widget(status)
    body.add_widget(ActionRow("Refresh home", "refresh", lambda: load()))
    nav(outer)
    def load():
        balance.text = "—"
        balance_row.subtitle.text = "Loading…"
        recent.clear_widgets()
        chart.update_values([])
        run(manager.auth_client.dashboard, update_home, status)
    home.bind(on_pre_enter=lambda *_: load())
    home.bind(on_leave=lambda *_: recent.clear_widgets())

    _, hub_outer, hub_body = make("feature_hub", "All features")
    for title, entries in (
        ("Payments", (("send", "Send money", "send"), ("receive", "Receive", "qrcode"),
                       ("scan", "Scan / gallery", "qrcode-scan"), ("services", "Pay bills", "receipt"))),
        ("Personal finance", (("expense_calendar", "Expense\ncalendar", "calendar-month-outline"),
                              ("analytics", "Insights &\nbudget", "chart-line"), ("savings", "Savings goal", "wallet-outline"),
                              ("smart_search", "Smart search", "magnify"), ("assistant", "AI assistant", "robot-outline"),
                              ("risk_review", "Anomaly\nreview", "shield-search"), ("transactions", "History", "history"))),
        ("Accounts & business", (("accounts", "Bank accounts", "bank-outline"), ("payment_ids", "Payment IDs", "qrcode"),
                                 ("invoice_preview", "Invoice\npreview", "file-document-outline"),
                                 ("active_sessions", "Sessions", "devices"), ("promotions", "Offers", "gift-outline"),
                                 ("rewards", "Rewards", "star-outline"), ("settings", "Appearance", "cog-outline"))),
    ):
        hub_body.add_widget(section(title))
        hub_body.add_widget(shortcut_grid(entries, cols=3))
    hub_body.add_widget(label("Split bills and scheduled payments are not yet available as complete modules.", 52, "Caption"))
    nav(hub_outer)

    menu, _, body = make("menu", "ARTH")
    body.add_widget(GlassCard(menu_name, label("Your ARTH account", 32, "Caption", theme.SECONDARY_TEXT)))
    body.add_widget(GlassCard(ActionRow("All features", "apps", lambda: go("feature_hub"))))
    for name, title in (("home", "Home"), ("payments", "Payments"), ("transactions", "Transactions"),
                        ("accounts", "Bank accounts / My Cards"), ("promotions", "Promotions"),
                        ("savings", "Savings"), ("analytics", "Financial insights"), ("notifications", "Alerts"), ("settings", "Settings"), ("profile", "Profile")):
        body.add_widget(button(title, lambda target=name: go(target), True))
    body.add_widget(button("Logout", lambda: go("logout_confirm")))

    profile, outer, body = make("personal_info", "Personal info")
    body.add_widget(GlassCard(label("Your profile", 48, "H5", theme.PRIMARY), profile_name))
    body.add_widget(profile_status)
    phone_input = field("Your fictional payment number")
    phone_status = label("", 64)
    body.add_widget(label("Payment number: choose 9000000000 or 9000000003–9000000099. Assigned numbers cannot be changed.", 88))
    body.add_widget(GlassCard(phone_input))
    body.add_widget(phone_status)
    def phone_loaded(data):
        phone_input.text = data["phone"] or ""
        phone_status.text = "Your number is registered." if data["phone"] else "No payment number registered."
    body.add_widget(button("Show my payment number", lambda: run(manager.auth_client.demo_phone, phone_loaded, phone_status), True))
    def save_phone():
        value = phone_input.text.strip()
        run(lambda: manager.auth_client.claim_demo_phone(value), phone_loaded, phone_status)
    body.add_widget(button("Register payment number", save_phone))
    profile.bind(on_leave=lambda *_: (setattr(phone_input, "text", ""), setattr(phone_status, "text", "")))
    def profile_loaded(data):
        profile_name.text = data["display_name"]
    profile.bind(on_pre_enter=lambda *_: run(manager.auth_client.profile, profile_loaded, profile_status))
    profile.bind(on_leave=lambda *_: setattr(profile_name, "text", ""))
    def save():
        value = profile_name.text
        run(lambda: manager.auth_client.update_profile(value),
            lambda data: setattr(profile_status, "text", "Profile saved."), profile_status)
    body.add_widget(button("Save profile", save))
    body.add_widget(button("Back to profile", lambda: go("profile"), True))
    nav(outer)

    profile_overview, outer, body = make("profile", "Profile")
    display_name = label("", 48, "H5", align="left")
    overview_status = label("", 42)
    body.add_widget(GlassCard(display_name, label("ARTH demo account", 30, "Caption", align="left")))
    body.add_widget(overview_status)
    def load_profile():
        display_name.text = ""
        run(manager.auth_client.profile, lambda data: setattr(display_name, "text", data["display_name"]), overview_status)
    profile_overview.bind(on_pre_enter=lambda *_: load_profile())
    body.add_widget(GlassCard(ActionRow("Personal info", "account-circle-outline", lambda: go("personal_info"))))
    for target, title, icon in (("accounts","Bank accounts","bank-outline"), ("payment_id_settings","Payment ID settings","qrcode"), ("settings","Appearance & security","cog-outline")):
        body.add_widget(GlassCard(ActionRow(title, icon, lambda target=target: go(target))))
    body.add_widget(GlassCard(ActionRow("Security settings", "shield-lock-outline", lambda: go("security_settings"))))
    body.add_widget(GlassCard(ActionRow("Notification settings", "bell-cog-outline", lambda: go("notification_settings"))))
    body.add_widget(GlassCard(ActionRow("Active sessions", "devices", lambda: go("active_sessions"))))
    body.add_widget(GlassCard(ActionRow("All features", "apps", lambda: go("feature_hub"))))
    body.add_widget(GlassCard(ActionRow("Help & support", "help-circle-outline", lambda: go("help"))))
    body.add_widget(button("Logout", lambda: go("logout_confirm")))
    nav(outer)

    _, _, help_body = make("help", "Help & support")
    help_body.add_widget(GlassCard(label("Payment pending?", 36, "H6", align="left"), label("Open Send money and recover the existing reference. Do not create a second payment for an uncertain result.", 92, align="left")))
    help_body.add_widget(GlassCard(label("Transaction status", 36, "H6", align="left"), label("History shows completed demo transactions. ARTH does not move real funds.", 72, align="left")))
    help_body.add_widget(button("Back to profile", lambda: go("profile"), True))
    _, _, logout_body = make("logout_confirm", "Logout")
    logout_body.add_widget(GlassCard(label("Are you sure you want to logout?", 104, "H5")))
    logout_actions = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(10))
    logout_actions.add_widget(button("Cancel", lambda: go("profile"), True))
    logout_actions.add_widget(button("Logout", sign_out))
    logout_body.add_widget(logout_actions)

    accounts_screen, outer, body = make("accounts", "Demo bank accounts")
    body.add_widget(label("Simulated accounts only. No real bank linking.", 72))
    account_status = label("", 48)
    account_cards = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
    account_cards.bind(minimum_height=account_cards.setter("height"))
    body.add_widget(GlassCard(account_cards))
    body.add_widget(account_status)
    def show_accounts(data):
        accounts = data["accounts"]
        account_cards.clear_widgets()
        for account in accounts:
            account_cards.add_widget(GlassCard(label(account["kind"].title() + " account", 34, "H6", align="left"), label(inr(account["balance_minor"]), 48, "H5", align="left")))
        if not accounts:
            account_cards.add_widget(GlassCard(label("No demo accounts. Initialize simulated funds.", 64)))
    def load_accounts():
        account_cards.clear_widgets()
        run(manager.auth_client.accounts, show_accounts, account_status)
    accounts_screen.bind(on_pre_enter=lambda *_: load_accounts())
    body.add_widget(button("Add demo bank account", lambda: go("add_bank")))
    body.add_widget(button("Refresh", load_accounts, True))
    body.add_widget(button("Back to home", lambda: go("home"), True))
    nav(outer)

    _, bank_outer, bank_body = make("add_bank", "Add bank account")
    bank_body.add_widget(label("Only the local ARTH simulated bank is available.", 64))
    bank_search = field("Search available demo bank")
    bank_body.add_widget(GlassCard(bank_search))
    bank_listing = BoxLayout(orientation="vertical", size_hint_y=None)
    bank_listing.bind(minimum_height=bank_listing.setter("height"))
    bank_body.add_widget(bank_listing)
    def filter_bank(*_):
        bank_listing.clear_widgets()
        if bank_search.text.strip().casefold() in "arth demo bank":
            bank_listing.add_widget(GlassCard(ActionRow("ARTH Demo Bank", "bank-outline", lambda: add_bank(), "Checking and savings • demo")))
        else:
            bank_listing.add_widget(label("No matching demo bank.", 48))
    bank_search.bind(text=filter_bank)
    filter_bank()
    bank_status = label("", 56)
    bank_body.add_widget(bank_status)
    def add_bank():
        run(manager.auth_client.initialize_accounts, lambda _: go("accounts"), bank_status)
    bank_body.add_widget(button("Initialize demo accounts", add_bank))
    bank_body.add_widget(button("Back to accounts", lambda: go("accounts"), True))
    nav(bank_outer)

    ids, ids_outer, ids_body = make("payment_ids", "ARTH payment IDs")
    payment_id = label("", 80, "Subtitle1")
    id_status = label("", 52)
    ids_body.add_widget(GlassCard(label("Primary demo ID", 30, "Caption", theme.PRIMARY), payment_id))
    ids_body.add_widget(id_status)
    def load_id():
        payment_id.text = ""
        run(manager.auth_client.receive_payment, lambda data: setattr(payment_id, "text", data["payment_id"]), id_status)
    ids.bind(on_pre_enter=lambda *_: load_id())
    ids.bind(on_leave=lambda *_: setattr(payment_id, "text", ""))
    ids_body.add_widget(button("Copy ARTH ID", lambda: Clipboard.copy(payment_id.text) if payment_id.text else None, True))
    ids_body.add_widget(button("Show my QR", lambda: go("receive")))
    ids_body.add_widget(button("Register demo number", lambda: go("personal_info"), True))
    ids_body.add_widget(label("One immutable ARTH ID per account. Additional UPI IDs are not supported.", 72, "Caption"))
    nav(ids_outer)

    try:
        from .payment_ui import install_payment_screens
    except ImportError:
        from payment_ui import install_payment_screens
    install_payment_screens(manager, make, nav, go, run)

    try:
        from .transaction_ui import install_transaction_screens
        from .transaction_data import row_label
    except ImportError:
        from transaction_ui import install_transaction_screens
        from transaction_data import row_label
    install_transaction_screens(manager, make, nav, go, run)

    try:
        from .service_ui import install_service_screens
    except ImportError:
        from service_ui import install_service_screens
    install_service_screens(manager, make, nav, go, run)

    try:
        from .analytics_ui import install_analytics_screens
    except ImportError:
        from analytics_ui import install_analytics_screens
    install_analytics_screens(manager, make, nav, go, run)

    try:
        from .feature_ui import install_feature_screens
    except ImportError:
        from feature_ui import install_feature_screens
    install_feature_screens(manager, make, nav, go, run, sign_out)

    _, id_settings_outer, id_settings_body = make("payment_id_settings", "Payment ID settings")
    id_settings_body.add_widget(GlassCard(ActionRow("Manage ARTH payment ID", "qrcode", lambda: go("payment_ids"), "One immutable demo payment ID")))
    id_settings_body.add_widget(GlassCard(ActionRow("Show my receiving QR", "qrcode-scan", lambda: go("receive"))))
    nav(id_settings_outer)
    _, security_outer, security_body = make("security_settings", "Security settings")
    security_body.add_widget(GlassCard(ActionRow("Manage active sessions", "devices", lambda: go("active_sessions"))))
    security_body.add_widget(GlassCard(label("App PIN and biometrics", 36, "H6", align="left"),
        label("The current PIN is a demo walkthrough only. Device authentication and biometric lock are not available.", 70, align="left")))
    nav(security_outer)

    _, notice_outer, notice_body = make("notification_settings", "Notification settings")
    notice_body.add_widget(GlassCard(ActionRow("View in-app alerts", "bell-outline", lambda: go("notifications"))))
    notice_body.add_widget(GlassCard(label("Payment alerts and reminders", 36, "H6", align="left"),
        label("Push notifications and scheduled reminders are not enabled in this demo.", 64, align="left")))
    nav(notice_outer)

    descriptions = {
        "payments": ("Payments", "Select a simulated payment option. No real funds."),
        "notifications": ("Notifications", "No notifications yet."),
        "settings": ("Settings", "Demo mode only. No real banking or payment credentials should be entered."),
    }
    for name, (title, copy) in descriptions.items():
        _, outer, body = make(name, title)
        body.add_widget(label(copy, 110))
        if name == "settings":
            body.add_widget(section("Appearance"))
            modes = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
            for mode in ("light", "dark"):
                modes.add_widget(button(mode.title() + " mode", lambda value=mode: MDApp.get_running_app().apply_mode(value), True))
            body.add_widget(GlassCard(modes))
            transparency = button("", lambda: toggle_transparency(), True)

            def refresh_transparency():
                state = "On" if theme.reduce_transparency else "Off"
                transparency.text = f"Reduce transparency · {state}"

            def toggle_transparency():
                MDApp.get_running_app().apply_reduce_transparency(not theme.reduce_transparency)

            theme.observe(transparency, refresh_transparency)
            body.add_widget(GlassCard(transparency))
            body.add_widget(GlassCard(ActionRow("Active sessions", "devices", lambda: go("active_sessions"))))
        if name == "payments":
            for target, action in (("scan", "Scan & Pay"), ("send", "Send money"), ("receive", "Receive money"), ("services", "Bills and recharge")):
                body.add_widget(GlassCard(ActionRow(action, {"scan":"qrcode-scan", "send":"cellphone", "receive":"qrcode", "services":"wallet-outline"}[target], lambda target=target: go(target))))
        body.add_widget(button("Back to home", lambda: go("home"), True))
        nav(outer)

    # Keep reference-style primary actions anchored above the bottom navigation.
    # The original widget (and its existing callback) is moved, not duplicated.
    primary_actions = {
        "accounts": "Add demo bank account", "payment_ids": "Register demo number",
        "add_bank": "Initialize demo accounts", "send": "Continue to amount",
        "send_amount": "Review transfer", "payment_success": "Done",
        "transaction_receipt": "Copy receipt", "service_details": "Fetch demo bill",
        "service_bill": "Review payment", "service_confirm": "Pay now",
        "service_success": "Done", "service_failed": "Retry same payment",
        "personal_info": "Save profile", "send_id_entry": "Verify demo ID",
        "send_id_review": "Continue to amount", "payment_failed": "Retry same payment",
    }
    for name, caption in primary_actions.items():
        screen = manager.get_screen(name)
        source = screen.arth_body
        action = next((w for w in source.children if getattr(w, "text", None) == caption), None)
        if action is None:
            continue
        source.remove_widget(action)
        footer = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(68),
                           padding=[dp(16), dp(8)])
        footer.arth_fixed_action = caption
        glass_surface(footer, radius=16, opacity=.96)
        footer.add_widget(action)
        frame = screen.arth_outer
        frame.add_widget(footer, index=1 if any(getattr(w, "arth_bottom_nav", False) for w in frame.children) else 0)
