"""Desktop graphical smoke test; run under a display server (Xvfb in CI)."""
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.screenmanager import NoTransition
from mobile.main import ArthApp
from mobile.ui_components import ArthActionButton, PaymentTile, ActionRow, GlassCard, DemoPinPad
from mobile.reference_art import gradient
from kivymd.uix.textfield import MDTextField

def run():
    app = ArthApp()
    errors = []
    def inspect(_):
        try:
            manager = app.root
            manager.transition = NoTransition()
            required = {"splash", "intro_1", "intro_2", "intro_3", "welcome", "signin", "signup", "phone", "otp", "app_pin", "permissions",
                        "home", "menu", "accounts", "send", "receive", "scan",
                        "transactions", "transaction_receipt", "services",
                        "promotions", "analytics", "savings", "assistant", "payment_pin", "send_amount", "payment_ids", "add_bank", "service_providers", "service_product", "service_details", "service_bill", "service_confirm", "service_processing", "service_success", "service_failed", "personal_info", "rewards", "expense_calendar", "feature_hub", "smart_search", "invoice_preview", "active_sessions", "send_id_entry", "send_id_review", "payment_processing", "payment_failed", "offer_detail", "reward_detail", "payment_id_settings", "security_settings", "notification_settings"}
            assert required <= set(manager.screen_names)
            assert gradient("header").size == (192,192)
            assert gradient("button").size == (192,192)
            home = manager.get_screen("home")
            assert len([w for w in home.walk() if isinstance(w, PaymentTile)]) >= 15
            from kivy.uix.scrollview import ScrollView
            home_outer = home.children[0]
            strip = next(w for w in home_outer.children if getattr(w, "arth_feature_strip", False))
            scroll = next(w for w in home_outer.children if isinstance(w, ScrollView))
            assert strip.parent is home_outer and scroll.parent is home_outer
            assert home_outer.children.index(strip) < home_outer.children.index(scroll)
            assert strip.size_hint_y is None and strip.height > 0
            assert {"expense_calendar", "assistant", "smart_search", "feature_hub"} <= {
                getattr(w, "arth_target", None) for w in strip.walk()
            }
            assert app.title == "ARTH | Rupio refinement v3"
            for name in ("send", "send_id_entry", "send_id_review", "payment_success", "service_bill", "service_success", "personal_info"):
                screen = manager.get_screen(name)
                assert any(getattr(w, "arth_fixed_action", None) for w in screen.arth_outer.children), name
            targets = {getattr(w, "arth_target", None) for w in home.walk()}
            assert {"expense_calendar", "assistant", "smart_search", "feature_hub"} <= targets
            hub_targets = {getattr(w, "arth_target", None) for w in manager.get_screen("feature_hub").walk()}
            assert {"scan", "invoice_preview", "active_sessions", "expense_calendar", "smart_search"} <= hub_targets
            assert hub_targets - {None} <= set(manager.screen_names)
            # Route checks without network or ledger mutation.
            manager.auth_client.access = "smoke-only"
            try:
                next(w for w in home.walk() if getattr(w, "arth_target", None) == "feature_hub").dispatch("on_release")
                assert manager.current == "feature_hub"
                next(w for w in manager.current_screen.walk() if getattr(w, "arth_target", None) == "smart_search").dispatch("on_release")
                assert manager.current == "smart_search"
            finally:
                manager.auth_client.access = None
                manager.current = "splash"
            assert any(isinstance(w, ArthActionButton) and w.text == "Choose QR image from gallery"
                       for w in manager.get_screen("scan").walk())
            assert len([w for w in home.walk() if isinstance(w, ActionRow)]) >= 5
            assert gradient("glass").size == (192,192)
            for name in ("send", "receive", "payment_confirm", "transactions", "transaction_receipt",
                         "accounts", "profile", "service_providers", "promotions", "analytics", "savings", "assistant"):
                internal = manager.get_screen(name)
                assert any(isinstance(w, GlassCard) for w in internal.walk()), name
            assert any(isinstance(w, GlassCard) for w in home.walk())
            from mobile import theme
            original_mode = theme.mode
            app.apply_mode("dark", persist=False)
            assert theme.dark() and theme.ink(theme.TEXT) != theme.TEXT
            assert gradient("glass_dark").size == (192,192)
            app.apply_mode("light", persist=False)
            assert not theme.dark() and theme.ink(theme.TEXT) == theme.TEXT
            app.apply_mode(original_mode, persist=False)
            for name, title in (("app_pin", "Confirm PIN"), ("payment_pin", "Confirm PIN & pay")):
                pad = next(w for w in manager.get_screen(name).walk() if isinstance(w, DemoPinPad))
                assert pad.entry.password and not pad.entry.multiline
                assert pad.confirm.text == title and pad.confirm.disabled
                for digit in "1234":
                    next(w for w in pad.walk()
                         if isinstance(w, ArthActionButton) and w.text == digit).dispatch("on_release")
                assert pad.entry.text == "1234" and not pad.confirm.disabled
                assert pad.indicator.text.count("●") == 4
                pad.key("5")
                assert pad.entry.text == "1234"
                pad.reset()
                assert pad.confirm.disabled
            accepted = []
            pad = DemoPinPad(lambda: accepted.append(True))
            pad.entry.text = "1111"
            pad.submit()
            assert not accepted and pad.status.text
            pad.entry.text = "1234"
            pad.submit()
            assert accepted == [True] and not pad.entry.text
            send = manager.get_screen("send_amount")
            keys = {w.text for w in send.walk() if isinstance(w, ArthActionButton)}
            assert {"0","1","2","3","4","5","6","7","8","9",".","⌫","Review transfer"} <= keys
            def tap(text):
                next(w for w in manager.current_screen.walk()
                     if isinstance(w, ArthActionButton) and w.text == text).dispatch("on_release")
            manager.current = "splash"
            tap("Continue")
            assert manager.current == "intro_1"
            tap("Next")
            assert manager.current == "intro_2"
            tap("Back")
            assert manager.current == "intro_1"
            tap("Next")
            tap("Next")
            assert manager.current == "intro_3"
            tap("Get Started")
            assert manager.current == "phone"
            tap("Continue")
            assert manager.current == "phone"
            number = next(w for w in manager.current_screen.walk() if isinstance(w, MDTextField))
            number.text = "9000000000"
            tap("Continue")
            assert manager.current == "welcome"
            manager.current = "otp"
            cells = sorted(
                (w for w in manager.current_screen.walk() if isinstance(w, MDTextField)),
                key=lambda cell: cell.hint_text,
            )
            assert len(cells) == 4
            cells[0].text = "1234"
            assert [cell.text for cell in cells] == list("1234")
            tap("Back to sign in")
            assert manager.current == "welcome"
            assert all(not cell.text and not cell.focus for cell in cells)
            signin = next(w for w in manager.current_screen.walk()
                          if isinstance(w, ArthActionButton) and w.text == "Sign in")
            signin.dispatch("on_release")
            assert manager.current == "signin"
            Clock.schedule_once(check_layout, .3)
        except Exception as exc:
            errors.append(exc)
            app.stop()

    def check_layout(_):
        try:
            assert app.root.current == "signin"
            buttons = [w for w in app.root.current_screen.walk() if isinstance(w, ArthActionButton)]
            assert buttons and all(w.width > 0 and w.height >= 48 for w in buttons)
            next(w for w in buttons if w.text == "Back").dispatch("on_release")
            assert app.root.current == "welcome"
        except Exception as exc:
            errors.append(exc)
        finally:
            app.stop()
    def set_test_viewport(_):
        # ArthApp.build sets the default desktop size during startup.
        Window.size = (375, 812)
        Clock.schedule_once(inspect, .4)

    Clock.schedule_once(set_test_viewport, 0)
    try:
        app.run()
    except BaseException:
        import traceback
        traceback.print_exc()
        raise
    if errors:
        raise errors[0]
    print("ARTH desktop UI smoke passed")

if __name__ == "__main__":
    run()
