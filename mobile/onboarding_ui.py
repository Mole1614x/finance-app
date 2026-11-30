"""Provisional native onboarding, pending original Figma asset integration."""
from threading import Thread
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import get_color_from_hex
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDRaisedButton, MDFlatButton
from kivymd.uix.textfield import MDTextField
try:
    from . import theme, onboarding as demo
    from .api import AuthClient, APIError
except ImportError:  # Buildozer entry point
    import theme
    import onboarding as demo
    from api import AuthClient, APIError


try:
    from .ui_components import label, panel, button, field, glass_background, brand_surface, GlassCard
    from .reference_art import gradient, otp_art
except ImportError:
    from ui_components import label, panel, button, field, glass_background, brand_surface, GlassCard
    from reference_art import gradient, otp_art


class Header(BoxLayout):
    def __init__(self, height=250, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None,
                         height=dp(height), padding=dp(20), **kwargs)
        with self.canvas.before:
            Color(1,1,1,1)
            self.bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(0)], texture=gradient("button"))
        self.bind(pos=self.sync, size=self.sync)
        self.add_widget(label("ARTH", 62, "H4", theme.WHITE, align="left"))
        self.add_widget(label("Fast. Simple. Demo payments.", 56, "H5", theme.WHITE, align="left"))
        self.add_widget(Widget())

    def sync(self, *_):
        self.bg.pos, self.bg.size = self.pos, self.size


def install_onboarding(manager):
    api = AuthClient()
    manager.auth_client = api
    busy = False

    def run(operation, success, error):
        nonlocal busy
        if busy:
            return
        busy = True
        error.text = "Working..."
        def finish(value, problem):
            nonlocal busy
            busy = False
            error.text = problem or ""
            if not problem:
                success(value)
        def task():
            try:
                value = operation()
                Clock.schedule_once(lambda _: finish(value, None), 0)
            except APIError as exc:
                message = str(exc)
                Clock.schedule_once(lambda _: finish(None, message), 0)
        Thread(target=task, daemon=True).start()

    def go(name):
        if not busy:
            manager.current = name

    def make(name):
        screen = Screen(name=name)
        scroll, body = panel()
        glass_background(screen)
        screen.add_widget(scroll)
        manager.add_widget(screen)
        return body

    splash = make("splash")
    splash.add_widget(Widget(size_hint_y=None, height=dp(250)))
    splash.add_widget(label("ARTH", 80, "H2", theme.PRIMARY))
    splash.add_widget(label("Pay. Manage. Prosper."))
    splash.add_widget(button("Continue", lambda: go("welcome")))

    welcome = make("welcome")
    welcome.add_widget(Header(240))
    welcome.add_widget(label("Send money in seconds", 48, "H5", theme.PRIMARY))
    welcome.add_widget(label("Scan ARTH QR codes and explore simulated payments.", 54))
    welcome.add_widget(button("Sign in", lambda: go("signin")))
    welcome.add_widget(button("Sign up", lambda: go("signup"), True))
    from kivymd.app import MDApp
    welcome.add_widget(button("Light mode", lambda: MDApp.get_running_app().apply_mode("light"), True))
    welcome.add_widget(button("Dark mode", lambda: MDApp.get_running_app().apply_mode("dark"), True))
    welcome.add_widget(label("Demo only. Do not enter real credentials.", 60))

    for name, title in (("signin", "Sign in"), ("signup", "Sign up")):
        body = make(name)
        body.add_widget(Header(200))
        body.add_widget(label(title, 52, "H5", align="left"))
        body.add_widget(label("Use a fictional @example.com address and demo password", 48))
        email, password = field("Email address"), field("Password", True)
        body.add_widget(GlassCard(email, password))
        error = label("", 60)
        body.add_widget(error)
        def submit(e=email, p=password, msg=error, mode=name):
            if busy:
                return
            address, secret = e.text.strip(), p.text
            if not address.lower().endswith("@example.com") or len(secret) < 8:
                msg.text = "Use an @example.com email and a password of at least 8 characters."
                return
            p.text = ""
            run(lambda: api.credentials(mode, address, secret), lambda _: go("phone"), msg)
        password.bind(on_text_validate=lambda *_, action=submit: action())
        body.add_widget(button(title, submit))
        body.add_widget(button("Back", lambda: go("welcome"), True))
        manager.get_screen(name).bind(on_leave=lambda *_, p=password: setattr(p, "text", ""))

    phone = make("phone")
    phone.add_widget(Widget(size_hint_y=None, height=dp(42)))
    phone.add_widget(otp_art())
    phone.add_widget(label("OTP Verification", 50, "H5"))
    phone.add_widget(label("Demo verification only. No SMS is sent.", 64))
    number = field("+91 demo number", numeric=True)
    phone.add_widget(GlassCard(number))
    phone.add_widget(label("Use 9000000000 for demo OTP only"))
    phone_error = label("", 48)
    phone.add_widget(phone_error)
    def request_code():
        if not demo.demo_phone(number.text):
            phone_error.text = "Use the provided demo number."
            return
        def received(value):
            number.text = ""
            demo_hint.text = "Demo code: " + value
            go("otp")
        run(api.request_code, received, phone_error)
    phone.add_widget(button("Get OTP", request_code))
    phone.add_widget(button("Back", lambda: go("welcome"), True))

    otp = make("otp")
    otp.add_widget(Widget(size_hint_y=None, height=dp(42)))
    otp.add_widget(otp_art())
    otp.add_widget(label("OTP Verification", 50, "H5"))
    demo_hint = label("Request a demo code")
    otp.add_widget(demo_hint)
    code = field("Enter four-digit demo code", numeric=True)
    otp.add_widget(GlassCard(code))
    otp_error = label("", 48)
    otp.add_widget(otp_error)
    def verify():
        if busy:
            return
        value = code.text.strip()
        if len(value) != 4 or not value.isascii() or not value.isdigit():
            otp_error.text = "Enter the four-digit demo code."
            return
        code.text = ""
        run(lambda: api.verify(value), lambda _: go("home"), otp_error)
    otp.add_widget(button("Verify", verify))
    otp.add_widget(button("Restart verification", lambda: go("welcome"), True))
    manager.get_screen("otp").bind(on_leave=lambda *_: setattr(demo_hint, "text", "Request a demo code"))
    otp.add_widget(button("Back", lambda: go("welcome"), True))
    manager.current = "splash"
    Clock.schedule_once(lambda _: go("welcome") if manager.current == "splash" else None, 1.5)
