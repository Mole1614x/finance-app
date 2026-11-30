"""Shared native controls; layout refinement independent of missing artwork."""
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.metrics import dp, sp
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.utils import get_color_from_hex
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField
try:
    from . import theme
    from .reference_art import gradient
except ImportError:
    import theme
    from reference_art import gradient

def label(text, height=48, size="Body1", color=theme.TEXT, align="center"):
    widget = MDLabel(text=text, font_style=size, size_hint_y=None,
                     height=dp(height), theme_text_color="Custom",
                     text_color=get_color_from_hex(color), halign=align,
                     markup=False)
    def wrap(*_):
        widget.text_size = (max(dp(1), widget.width), None)
    def fit(*_):
        widget.height = max(dp(height), widget.texture_size[1]+dp(8))
    widget.bind(width=wrap, texture_size=fit)
    wrap()
    fit()
    return widget

def panel():
    content = BoxLayout(orientation="vertical", padding=dp(theme.PADDING),
                        spacing=dp(theme.GAP), size_hint=(None,None))
    content.bind(minimum_height=content.setter("height"))
    # Horizontal centering with a readable maximum width on desktop/tablet.
    wrapper = BoxLayout(orientation="horizontal", size_hint_y=None)
    from kivy.uix.widget import Widget
    wrapper.add_widget(Widget())
    wrapper.add_widget(content)
    wrapper.add_widget(Widget())
    content.bind(height=wrapper.setter("height"))
    wrapper.bind(width=lambda w, value: setattr(content, "width", min(value, dp(theme.MAX_CONTENT))))
    scroll = ScrollView(do_scroll_x=False)
    scroll.add_widget(wrapper)
    return scroll, content

class ArthActionButton(Button):
    def __init__(self, text, callback, flat=False, **kwargs):
        super().__init__(text=text, size_hint_y=None, height=dp(theme.MIN_TOUCH),
                         background_normal="", background_down="", background_disabled_normal="",
                         background_color=(0,0,0,0), halign="center", valign="middle",
                         font_size=sp(15), **kwargs)
        self.flat = flat
        with self.canvas.before:
            self.tint = Color(1,1,1,1)
            self.shape = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(theme.BUTTON_RADIUS)])
            self.outline_tint = Color(0,0,0,0)
            self.outline = Line(rounded_rectangle=(self.x,self.y,self.width,self.height,dp(theme.BUTTON_RADIUS)), width=1.15)
        self.bind(pos=self.sync, size=self.sync, state=self.sync, disabled=self.sync,
                  texture_size=self.fit)
        self.bind(on_release=lambda *_: callback())
        self.sync()

    def fit(self, *_):
        self.height = max(dp(theme.MIN_TOUCH), self.texture_size[1]+dp(16))

    def sync(self, *_):
        self.shape.pos, self.shape.size = self.pos, self.size
        self.text_size = (max(dp(1), self.width-dp(20)), None)
        background = theme.SURFACE if self.flat else theme.SECONDARY
        foreground = theme.PRIMARY if self.flat else theme.WHITE
        if self.disabled:
            background, foreground = theme.BORDER, theme.SECONDARY_TEXT
        elif self.state == "down":
            background = theme.BORDER if self.flat else theme.PRIMARY
        active_gradient = not self.flat and not self.disabled and self.state != "down"
        self.shape.texture = gradient("button") if active_gradient else None
        self.tint.rgba = (1,1,1,1) if active_gradient else get_color_from_hex("#FFFFFF" if self.flat and not self.disabled and self.state != "down" else background)
        self.outline.rounded_rectangle = (self.x,self.y,max(1,self.width),max(1,self.height),dp(theme.BUTTON_RADIUS))
        self.outline_tint.rgba = get_color_from_hex(theme.PRIMARY) if self.flat and not self.disabled else (0,0,0,0)
        self.color = get_color_from_hex(foreground)

def title_band(text):
    box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(76), padding=dp(8))
    with box.canvas.before:
        Color(*get_color_from_hex(theme.SECONDARY))
        shape = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(0),dp(0),dp(26),dp(26)])
    def sync(*_):
        shape.pos, shape.size = box.pos, box.size
    box.bind(pos=sync, size=sync)
    box.add_widget(label(text, 54, "H6", theme.WHITE))
    return box

def success_badge():
    box = BoxLayout(size_hint_y=None, height=dp(138))
    with box.canvas.before:
        Color(*get_color_from_hex(theme.SUCCESS))
        circle = Ellipse(size=(dp(100),dp(100)))
        Color(1,1,1,1)
        check = Line(width=dp(3.5), cap="round", joint="round")
    def sync(*_):
        x,y = box.center
        circle.pos = (x-dp(50),y-dp(50))
        check.points = [x-dp(23),y,x-dp(6),y-dp(15),x+dp(24),y+dp(20)]
    box.bind(pos=sync,size=sync)
    sync()
    return box

def button(text, callback, flat=False):
    return ArthActionButton(text, callback, flat)

def field(hint, password=False, numeric=False):
    return MDTextField(hint_text=hint, password=password, multiline=False,
                       input_filter="int" if numeric else None,
                       size_hint_y=None, height=dp(64), mode="line", line_color_normal=get_color_from_hex("#B8B9F7"), line_color_focus=get_color_from_hex(theme.PRIMARY))
