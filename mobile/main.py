"""ARTH mobile application — development demo only."""
from threading import Thread
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager
from kivymd.app import MDApp
try:
    from . import theme
    from .onboarding_ui import install_onboarding
    from .dashboard_ui import install_dashboard
except ImportError:
    import theme
    from onboarding_ui import install_onboarding
    from dashboard_ui import install_dashboard

class ArthApp(MDApp):
    def build_config(self, config):
        config.setdefaults("appearance", {"mode": "light", "reduce_transparency": "0"})

    def apply_mode(self, value, persist=True):
        theme.set_mode(value)
        self.theme_cls.theme_style = "Dark" if theme.dark() else "Light"
        Window.clearcolor = (.055,.086,.153,1) if theme.dark() else (.94,.96,.98,1)
        self.refresh_appearance()
        if persist and self.config:
            self.config.set("appearance", "mode", theme.mode)
            self.config.write()

    def refresh_appearance(self):
        if self.root:
            # ScreenManager detaches inactive screens; refresh every screen.
            for screen in self.root.screens:
                theme.refresh(screen)

    def apply_reduce_transparency(self, enabled):
        theme.set_reduce_transparency(enabled)
        self.refresh_appearance()
        if self.config:
            self.config.set("appearance", "reduce_transparency", "1" if enabled else "0")
            self.config.write()

    def sign_out(self):
        if getattr(self.root, "dashboard_busy", False):
            return
        client = self.root.auth_client
        # Snapshot the old session so a later login cannot be cleared by logout.
        from copy import copy
        old = copy(client)
        client.access = client.refresh = client.challenge = None
        def revoke():
            try:
                old.logout()
            except Exception:
                pass
        Thread(target=revoke, daemon=True).start()
        self.root.current = "welcome"

    def on_start(self):
        # Explicit ADB opt-in, never on ordinary launches.
        from kivy.utils import platform
        if platform == "android":
            from jnius import autoclass
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            if activity.getIntent().getBooleanExtra("arth_smoke", False):
                from kivy.clock import Clock
                try:
                    from .android_smoke import check
                except ImportError:
                    from android_smoke import check
                Clock.schedule_once(lambda *_: check(self.root), 3)

    def on_pause(self):
        if self.root and hasattr(self.root, "stop_demo_camera"):
            self.root.stop_demo_camera()
        return True

    def on_stop(self):
        if self.root and hasattr(self.root, "stop_demo_camera"):
            self.root.stop_demo_camera()

    def build(self):
        self.title = "ARTH | Rupio refinement v3"
        from kivy.logger import Logger
        Logger.info("ARTH: Rupio refinement v3 - reference boards and native premium controls")
        from kivy.utils import platform
        if platform in ("macosx", "linux", "win"):
            Window.size = theme.REFERENCE_SIZE
        self.theme_cls.primary_palette = "DeepPurple"
        self.apply_mode(self.config.get("appearance", "mode") if self.config else "light", persist=False)
        theme.set_reduce_transparency(
            self.config.getboolean("appearance", "reduce_transparency") if self.config else False
        )
        manager = ScreenManager()
        install_onboarding(manager)
        install_dashboard(manager, self.sign_out)
        return manager

if __name__ == "__main__":
    ArthApp().run()
