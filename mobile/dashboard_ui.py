"""Native dashboard and navigation; original artwork pending asset access."""
from threading import Thread
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import get_color_from_hex
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDFlatButton
try:
    from . import theme
    from .dashboard_data import inr, chart_fractions
    from .onboarding_ui import label, panel, button, field
    from .api import APIError
    from .ui_components import title_band, PaymentTile
except ImportError:
    import theme
    from dashboard_data import inr, chart_fractions
    from onboarding_ui import label, panel, button, field
    from api import APIError
    from ui_components import title_band, PaymentTile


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
    current_name = label("Welcome to ARTH", 30, "Subtitle1", theme.SECONDARY_TEXT, align="left")
    menu_name = label("Demo user", 56, "H5")
    balance = label("Loading balance...", 48, "H5", theme.INK, align="left")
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
        if title:
            body.add_widget(title_band(title))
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
        groups = {"home": {"home"}, "payments": {"payments", "send", "scan", "receive", "services"},
                  "transactions": {"transactions", "transaction_receipt"},
                  "profile": {"profile", "menu", "settings", "accounts"}}
        for name, title, icon in (("home", "Home", "home-outline"), ("payments", "Pay", "qrcode-scan"),
                                  ("transactions", "Activity", "history"), ("profile", "Profile", "account-circle-outline")):
            row.add_widget(PaymentTile(title, icon, lambda target=name: go(target),
                                       selected=active in groups[name], compact=True))
        outer.add_widget(row)

    def section(text):
        return label(text, 34, "H6", theme.INK, align="left")

    def update_home(data):
        name = data["display_name"]
        current_name.text = "Hello, " + name
        menu_name.text = name
        balance.text = inr(data["balance_minor"])
        chart.update_values(data["cashflow_minor"])
        recent.clear_widgets()
        for item in data["recent_transactions"][:3]:
            recent.add_widget(label(row_label(item), 68, "Body2", theme.INK, align="left"))
        if not data["recent_transactions"]:
            recent.add_widget(label("No recent transactions.", 44, "Body2", theme.SECONDARY_TEXT, align="left"))

    home, outer, body = make("home")
    top = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(8))
    top.add_widget(label("ARTH", 52, "H4", theme.PRIMARY, align="left"))
    menu_button = button("Menu", lambda: go("menu"), True)
    menu_button.size_hint_x = .35
    top.add_widget(menu_button)
    body.add_widget(top)
    body.add_widget(current_name)
    body.add_widget(label("DEMO MODE • No real money", 24, "Caption", theme.SECONDARY_TEXT, align="left"))
    body.add_widget(section("Make a payment"))
    actions = GridLayout(cols=4, spacing=dp(4), size_hint_y=None)
    actions.bind(minimum_height=actions.setter("height"))
    for name, title, icon in (("scan", "Scan & Pay", "qrcode-scan"), ("send", "Pay contact", "account-arrow-right-outline"),
                              ("receive", "Receive", "qrcode"), ("accounts", "Bank accounts", "bank-outline")):
        actions.add_widget(PaymentTile(title, icon, lambda target=name: go(target)))
    body.add_widget(actions)
    card = MDCard(orientation="vertical", size_hint_y=None, height=dp(166),
                  radius=[dp(22)], padding=dp(14), spacing=dp(4),
                  md_bg_color=get_color_from_hex(theme.SOFT_BLUE), elevation=0)
    card.add_widget(label("Total demo balance", 28, "Body2", theme.SECONDARY_TEXT, align="left"))
    card.add_widget(balance)
    card.add_widget(button("Check bank accounts", lambda: go("accounts"), True))
    body.add_widget(card)
    body.add_widget(section("People & payments"))
    people = GridLayout(cols=3, spacing=dp(4), size_hint_y=None)
    people.bind(minimum_height=people.setter("height"))
    for phone, title in (("9000000001", "Demo One"), ("9000000002", "Demo Two")):
        people.add_widget(PaymentTile(title, "account-circle-outline",
                                     lambda number=phone: manager.open_demo_contact(number)))
    people.add_widget(PaymentTile("Find person", "account-search-outline", lambda: go("send")))
    body.add_widget(people)
    body.add_widget(section("Bills & more"))
    services = GridLayout(cols=3, spacing=dp(4), size_hint_y=None)
    services.bind(minimum_height=services.setter("height"))
    for name, title, icon in (("services", "Bills & recharge", "cellphone"),
                              ("promotions", "Rewards", "gift-outline"),
                              ("analytics", "Insights", "chart-line")):
        services.add_widget(PaymentTile(title, icon, lambda target=name: go(target)))
    body.add_widget(services)
    body.add_widget(section("Recent activity"))
    recent = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
    recent.bind(minimum_height=recent.setter("height"))
    body.add_widget(recent)
    body.add_widget(button("View all transactions", lambda: go("transactions"), True))
    body.add_widget(section("Monthly cashflow"))
    body.add_widget(chart)
    body.add_widget(label("Current month net demo cashflow (UTC)", 28, "Caption", theme.SECONDARY_TEXT))
    body.add_widget(status)
    body.add_widget(button("Refresh", lambda: load(), True))
    nav(outer)
    def load():
        balance.text = "Loading balance..."
        recent.clear_widgets()
        chart.update_values([])
        run(manager.auth_client.dashboard, update_home, status)
    home.bind(on_pre_enter=lambda *_: load())
    home.bind(on_leave=lambda *_: recent.clear_widgets())

    menu, _, body = make("menu", "ARTH")
    body.add_widget(menu_name)
    body.add_widget(label("Your ARTH account", 32, "Caption", theme.SECONDARY_TEXT))
    for name, title in (("home", "Home"), ("payments", "Payments"), ("transactions", "Transactions"),
                        ("accounts", "Bank accounts / My Cards"), ("promotions", "Promotions"),
                        ("savings", "Savings"), ("analytics", "Financial insights"), ("notifications", "Alerts"), ("settings", "Settings"), ("profile", "Profile")):
        body.add_widget(button(title, lambda target=name: go(target), True))
    body.add_widget(button("Sign out", sign_out))

    profile, outer, body = make("profile", "Profile")
    body.add_widget(label("Your profile", 88, "H5", theme.PRIMARY))
    body.add_widget(profile_name)
    body.add_widget(profile_status)
    phone_input = field("Your fictional payment number")
    phone_status = label("", 64)
    body.add_widget(label("Payment number: choose 9000000000 or 9000000003–9000000099. Assigned numbers cannot be changed.", 88))
    body.add_widget(phone_input)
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
    body.add_widget(button("Save", save))
    body.add_widget(button("Sign out", sign_out, True))
    nav(outer)

    accounts_screen, outer, body = make("accounts", "Demo bank accounts")
    body.add_widget(label("Simulated accounts only. No real bank linking.", 72))
    account_summary = label("", 100)
    account_status = label("", 48)
    body.add_widget(account_summary)
    body.add_widget(account_status)
    def show_accounts(data):
        accounts = data["accounts"]
        account_summary.text = "\n".join(a["kind"].title() + ": " + inr(a["balance_minor"]) for a in accounts) or "No demo accounts. Initialize to receive simulated funds."
    def load_accounts():
        account_summary.text = ""
        run(manager.auth_client.accounts, show_accounts, account_status)
    accounts_screen.bind(on_pre_enter=lambda *_: load_accounts())
    body.add_widget(button("Initialize demo accounts", lambda: run(manager.auth_client.initialize_accounts, show_accounts, account_status)))
    body.add_widget(button("Refresh", load_accounts, True))
    body.add_widget(button("Back to home", lambda: go("home"), True))
    nav(outer)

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

    descriptions = {
        "payments": ("Payments", "Select a simulated payment option. No real funds."),
        "notifications": ("Notifications", "No notifications yet."),
        "settings": ("Settings", "Demo mode only. No real banking or payment credentials should be entered."),
    }
    for name, (title, copy) in descriptions.items():
        _, outer, body = make(name, title)
        body.add_widget(label(copy, 110))
        if name == "payments":
            for target, action in (("scan", "Scan & Pay"), ("send", "Send money"), ("receive", "Receive money"), ("services", "Bills and recharge")):
                body.add_widget(button(action, lambda target=target: go(target)))
        body.add_widget(button("Back to home", lambda: go("home"), True))
        nav(outer)
