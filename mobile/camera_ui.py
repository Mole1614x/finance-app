"""Explicit local camera preview; no frame upload or automatic payment."""
from kivy.clock import Clock
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.utils import platform
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.camera import Camera
try:
    from .qr_decode import decode_rgba
except ImportError:
    from qr_decode import decode_rgba

class DemoScanner(BoxLayout):
    def __init__(self, found, report, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=dp(240), **kwargs)
        self.found, self.report = found, report
        self.camera = self.event = None
        self.request_generation = 0
        with self.canvas.before:
            Color(.13,.10,.35,.65)
            self.backdrop = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(20)])
        with self.canvas.after:
            Color(1,1,1,.95)
            self.corners = [Line(points=[0,0,0,0], width=dp(2.5), cap="round", joint="round") for _ in range(4)]
        self.bind(pos=self.layout_frame, size=self.layout_frame)
        self.layout_frame()

    def layout_frame(self, *_):
        self.backdrop.pos, self.backdrop.size = self.pos, self.size
        side = min(self.width, self.height) * .80
        x, y = self.center_x - side/2, self.center_y - side/2
        right, top, arm = x+side, y+side, side*.19
        for corner, points in zip(self.corners, ([x, y+arm, x, y, x+arm, y],
            [right-arm,y,right,y,right,y+arm], [x,top-arm,x,top,x+arm,top],
            [right-arm,top,right,top,right,top-arm])):
            corner.points = points

    def start(self):
        self.stop()
        generation = self.request_generation
        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                def allowed(_, grants):
                    Clock.schedule_once(lambda dt: self._permission_result(generation, all(grants)),0)
                request_permissions([Permission.CAMERA], allowed)
            except Exception:
                self.report("Camera permission unavailable. Paste a decoded identifier.")
        else:
            self._permission_result(generation, True)

    def _permission_result(self, generation, granted):
        if generation != self.request_generation:
            return
        if not granted:
            self.report("Camera permission denied. Paste a decoded identifier.")
            return
        try:
            import cv2
            self.camera = Camera(index=0, resolution=(640,480), play=True)
            self.add_widget(self.camera)
            self.event = Clock.schedule_interval(self.scan, .7)
            self.report("Point the camera at an ARTH demo QR code.")
        except Exception:
            self.stop()
            self.report("Camera or decoder unavailable. Paste a decoded identifier.")

    def scan(self, _):
        try:
            texture = self.camera.texture if self.camera else None
            if texture is None:
                return
            identifier = decode_rgba(texture.pixels, *texture.size)
            if identifier:
                self.stop()
                self.found(identifier)
                return False
        except ValueError:
            self.report("Only ARTH demo QR identifiers are accepted.")
        except Exception:
            self.stop()
            self.report("Camera decoding unavailable. Paste a decoded identifier.")
            return False

    def stop(self):
        self.request_generation += 1
        if self.event:
            self.event.cancel()
            self.event = None
        if self.camera:
            camera, self.camera = self.camera, None
            camera.play = False
            if camera.parent is self:
                self.remove_widget(camera)
