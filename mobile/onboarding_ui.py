"""Stage 01: eight Rupio onboarding reference screens, adapted to demo auth."""
from threading import Thread
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget
from kivy.uix.switch import Switch
from kivy.graphics import Color, Ellipse
from kivymd.app import MDApp
try:
    from . import theme, onboarding as demo
    from .api import AuthClient, APIError
    from .ui_components import (label, panel, button, field, glass_background,
                                brand_surface, surface, GlassCard, ArthActionButton)
except ImportError:
    import theme
    import onboarding as demo
    from api import AuthClient, APIError
    from ui_components import (label, panel, button, field, glass_background,
                               brand_surface, surface, GlassCard, ArthActionButton)


class IntroButton(ArthActionButton):
    """Outlined glass control on the full-bleed violet introduction."""
    def sync(self, *_):
        super().sync()
        self.shape.texture = None
        self.tint.rgba = (1,1,1,.20 if self.state == "down" else .07)
        self.outline_tint.rgba = (1,1,1,.65)
        self.color = (1,1,1,1)


def install_onboarding(manager):
    api = AuthClient()
    manager.auth_client = api
    manager.demo_camera_enabled = True
    busy = False
    resend_until = 0
    from time import monotonic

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

    def full_screen(name, color=None):
        screen = Screen(name=name)
        body = BoxLayout(orientation="vertical", padding=[dp(22),dp(24)], spacing=dp(14))
        if color:
            surface(body, color, 0)
        else:
            brand_surface(body, 0)
        screen.add_widget(body)
        manager.add_widget(screen)
        return body

    def outline_next(text, callback):
        # White frosted CTA on the dark violet reference slides.
        return IntroButton(text, callback, True)

    # Reference 1: branded full-bleed splash.
    splash = full_screen("splash")
    splash.add_widget(Widget())
    splash.add_widget(label("ARTH", 82, "H2", theme.WHITE))
    splash.add_widget(label("FAST. SIMPLE. DEMO PAYMENTS.", 32, "Caption", theme.WHITE))
    splash.add_widget(Widget())
    splash.add_widget(outline_next("Continue", lambda: go("intro_1")))
    splash.add_widget(label("Pay. Manage. Prosper.", 24, "Caption", theme.WHITE))

    # References 2–4: three individually navigable onboarding slides.
    slides = (
        ("intro_1", "Send Money\nin Seconds", "Transfer simulated money to an ARTH demo ID or contact.", "#3730A3", "intro_2", "Next"),
        ("intro_2", "Scan & Pay\nAnywhere", "Scan ARTH demo QR codes or enter a decoded identifier.", "#4338CA", "intro_3", "Next"),
        ("intro_3", "Review Every\nPayment", "Confirm the recipient and amount before sending simulated funds.", "#4F40E6", "phone", "Get Started"),
    )
    for index, (name, title, description, color, target, cta) in enumerate(slides):
        body = full_screen(name, color)
        body.add_widget(Widget())
        body.add_widget(label(title, 112, "H3", theme.WHITE))
        body.add_widget(label(description, 68, "Body1", theme.WHITE))
        body.add_widget(Widget())
        body.add_widget(label(" ".join("●" if i == index else "○" for i in range(3)), 28, "Caption", theme.WHITE))
        body.add_widget(outline_next(cta, lambda target=target: go(target)))
        body.add_widget(outline_next("Back", lambda target=("splash" if index == 0 else slides[index-1][0]): go(target)))

    # Reference 5: mobile entry. The existing backend still requires fictional email/password.
    phone = make("phone")
    phone.add_widget(Widget(size_hint_y=None, height=dp(126)))
    phone.add_widget(label("Enter\nMobile Number", 92, "H3", theme.PRIMARY, align="left"))
    phone.add_widget(label("Use the fictional demo number to continue.", 48, "Body1", align="left"))
    number = field("Demo number (9000000000)", numeric=True)
    phone.add_widget(GlassCard(number))
    phone_error = label("", 44)
    phone.add_widget(phone_error)
    def continue_phone():
        if not demo.demo_phone(number.text):
            phone_error.text = "Enter the demo number 9000000000."
            return
        phone_error.text = ""
        number.text = ""
        go("welcome")
    phone.add_widget(button("Continue", continue_phone))
    phone.add_widget(button("Back", lambda: go("intro_3"), True))
    phone.add_widget(label("No SMS or real phone verification is performed.", 48, "Caption"))

    # ARTH-specific bridge: retain real backend demo account authentication.
    welcome = make("welcome")
    welcome.add_widget(label("ARTH", 72, "H3", theme.PRIMARY))
    welcome.add_widget(GlassCard(label("Your demo account", 52, "H5"),
                                 label("Register or sign in with a fictional email and password.", 64)))
    welcome.add_widget(button("Sign in", lambda: go("signin")))
    welcome.add_widget(button("Sign up", lambda: go("signup"), True))
    welcome.add_widget(button("Light mode", lambda: MDApp.get_running_app().apply_mode("light"), True))
    welcome.add_widget(button("Dark mode", lambda: MDApp.get_running_app().apply_mode("dark"), True))
    welcome.add_widget(button("Back to mobile number", lambda: go("phone"), True))
    welcome.add_widget(label("Demo only. Never enter real banking credentials.", 48, "Caption"))

    def request_otp():
        if busy or not api.challenge:
            return
        if monotonic() < resend_until:
            return
        def received(value):
            nonlocal resend_until
            demo_hint.text = "Demo code: " + value
            resend_until = monotonic() + 30
            update_resend()
        run(api.request_code, received, otp_error)

    def start_otp():
        nonlocal resend_until
        resend_until = 0
        demo_hint.text = "Requesting demo code..."
        go("otp")
        request_otp()

    for name, title in (("signin", "Sign in"), ("signup", "Sign up")):
        body = make(name)
        body.add_widget(label("ARTH", 64, "H3", theme.PRIMARY))
        body.add_widget(label(title, 52, "H5", align="left"))
        body.add_widget(label("Use a fictional @example.com address and a demo password.", 48, align="left"))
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
            run(lambda: api.credentials(mode, address, secret), lambda _: start_otp(), msg)
        password.bind(on_text_validate=lambda *_, action=submit: action())
        body.add_widget(button(title, submit))
        body.add_widget(button("Back", lambda: go("welcome"), True))
        manager.get_screen(name).bind(on_leave=lambda *_, p=password: setattr(p, "text", ""))

    # Reference 6: four individual OTP cells, matching the actual four-digit server OTP.
    otp = make("otp")
    otp.add_widget(Widget(size_hint_y=None, height=dp(115)))
    otp.add_widget(label("Verify OTP", 64, "H3", theme.PRIMARY, align="left"))
    otp.add_widget(label("Enter the four-digit demo code shown below.", 44, align="left"))
    demo_hint = label("Request a demo code", 36, "Subtitle1", theme.PRIMARY)
    otp.add_widget(demo_hint)
    cells = []
    row = GridLayout(cols=4, spacing=dp(8), size_hint_y=None, height=dp(64))
    for i in range(4):
        cell = field(str(i+1), numeric=True)
        row.add_widget(cell)
        cells.append(cell)
    def advance(cell, value, index):
        if len(value) > 1:
            cell.text = value[-1:]
            return
        if value and index < 3 and manager.current == "otp":
            cells[index+1].focus = True
    for i, cell in enumerate(cells):
        cell.bind(text=lambda w, value, i=i: advance(w, value, i))
    otp.add_widget(GlassCard(row))
    otp_error = label("", 44)
    otp.add_widget(otp_error)
    def verify():
        if busy:
            return
        value = "".join(cell.text for cell in cells)
        if len(value) != 4 or not value.isascii() or not value.isdigit():
            otp_error.text = "Enter all four digits."
            return
        run(lambda: api.verify(value), lambda _: go("app_pin"), otp_error)
    otp.add_widget(button("Verify", verify))
    resend = button("Resend OTP", request_otp, True)
    otp.add_widget(resend)
    def update_resend(*_):
        remaining = max(0, int(resend_until-monotonic()+.999))
        resend.disabled = remaining > 0 or busy
        resend.text = "Resend OTP in 00:%02d" % remaining if remaining else "Resend OTP"
    Clock.schedule_interval(update_resend, .5)
    def back_from_otp():
        if not busy:
            api.challenge = None
            go("welcome")
    otp.add_widget(button("Back to sign in", back_from_otp, True))
    def clear_otp(*_):
        for cell in cells:
            cell.text = ""
            cell.focus = False
        demo_hint.text = "Request a demo code"
    manager.get_screen("otp").bind(on_leave=clear_otp)

    # Reference 7: demo keypad walkthrough, deliberately not a real app/UPI lock.
    pin = make("app_pin")
    pin.add_widget(Widget(size_hint_y=None, height=dp(64)))
    pin.add_widget(label("Set Your App PIN", 60, "H3", theme.PRIMARY))
    pin.add_widget(label("Demo walkthrough only. Enter 1234; never enter your real PIN.", 60))
    dots = label("○  ○  ○  ○", 60, "H4", theme.PRIMARY)
    pin.add_widget(dots)
    pin_value = []
    pin_message = label("", 44)
    def finish_pin():
        if not api.access:
            go("welcome")
            return
        if "".join(pin_value) != "1234":
            pin_message.text = "Use the sample code 1234."
            return
        pin_value.clear()
        go("permissions")
    def press_pin(value):
        if value == "⌫":
            if pin_value:
                pin_value.pop()
        elif value == "✓":
            finish_pin()
            return
        elif len(pin_value) < 4:
            pin_value.append(value)
        dots.text = "  ".join("●" if i < len(pin_value) else "○" for i in range(4))
        pin_message.text = ""
    keys = GridLayout(cols=3, spacing=dp(10), size_hint_y=None)
    keys.bind(minimum_height=keys.setter("height"))
    for value in ("1","2","3","4","5","6","7","8","9","⌫","0","✓"):
        keys.add_widget(button(value, lambda value=value: press_pin(value), True, keypad=True))
    pin.add_widget(GlassCard(keys))
    pin.add_widget(pin_message)
    pin.add_widget(button("Skip demo PIN", lambda: go("permissions") if api.access else go("welcome"), True))
    def clear_pin(*_):
        pin_value.clear()
        dots.text = "○  ○  ○  ○"
        pin_message.text = ""
    manager.get_screen("app_pin").bind(on_leave=clear_pin)

    # Reference 8: explicit permission preferences; unsupported permissions are disabled.
    permissions = make("permissions")
    permissions.add_widget(Widget(size_hint_y=None, height=dp(52)))
    permissions.add_widget(label("Enable\nPermissions", 92, "H3", theme.PRIMARY, align="left"))
    permissions.add_widget(label("Choose optional demo access. Nothing is granted automatically.", 58, align="left"))
    camera = Switch(active=True, size_hint=(None,1), width=dp(58))
    for title, description, toggle in (
        ("Allow Camera Access", "Only when you start the QR scanner.", camera),
        ("Access Your Contacts", "Not used; demo contacts only.", Switch(active=False, disabled=True, size_hint=(None,1), width=dp(58))),
        ("SMS", "No SMS is sent or read.", Switch(active=False, disabled=True, size_hint=(None,1), width=dp(58))),
        ("Notifications", "System notifications not available.", Switch(active=False, disabled=True, size_hint=(None,1), width=dp(58))),
    ):
        line = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(8))
        stack = BoxLayout(orientation="vertical", spacing=dp(1))
        stack.add_widget(label(title, 28, "Subtitle1", align="left"))
        stack.add_widget(label(description, 34, "Caption", align="left"))
        line.add_widget(stack)
        line.add_widget(toggle)
        permissions.add_widget(GlassCard(line))
    def complete_permissions():
        if not api.access:
            go("welcome")
            return
        manager.demo_camera_enabled = camera.active
        go("home")
    permissions.add_widget(button("Continue", complete_permissions))
    permissions.add_widget(button("Skip optional access", lambda: (setattr(camera, "active", False), complete_permissions()), True))
    manager.current = "splash"
    Clock.schedule_once(lambda _: go("intro_1") if manager.current == "splash" else None, 1.5)
