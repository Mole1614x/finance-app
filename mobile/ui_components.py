"""Shared native controls; layout refinement independent of missing artwork."""
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.gridlayout import GridLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.anchorlayout import AnchorLayout
from kivymd.uix.label import MDIcon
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
    # Reference typography scale: 28/24/20 headings, 16/14 body, 12 captions.
    sizes = {"H2": 40, "H3": 36, "H4": 28, "H5": 24, "H6": 20,
             "Subtitle1": 16, "Body1": 14, "Body2": 14, "Caption": 12}
    widget.font_size = sp(sizes.get(size, 14))
    if size in {"H2", "H3", "H4", "H5", "H6", "Subtitle1"}:
        widget.bold = True
    def wrap(*_):
        widget.text_size = (max(dp(1), widget.width), None)
    def fit(*_):
        widget.height = max(dp(height), widget.texture_size[1]+dp(8))
    theme.observe(widget, lambda: setattr(widget, "text_color", get_color_from_hex(theme.ink(color))))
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
    scroll = ScrollView(do_scroll_x=False, bar_width=dp(3), scroll_type=["bars", "content"])
    scroll.add_widget(wrapper)
    return scroll, content

class ArthActionButton(Button):
    def __init__(self, text, callback, flat=False, keypad=False, **kwargs):
        super().__init__(text=text, size_hint_y=None, height=dp(theme.MIN_TOUCH),
                         background_normal="", background_down="", background_disabled_normal="",
                         background_color=(0,0,0,0), halign="center", valign="middle",
                         font_size=sp(15), **kwargs)
        self.flat = flat
        self.keypad = keypad
        self.glass = False
        with self.canvas.before:
            self.tint = Color(1,1,1,1)
            self.shape = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(theme.BUTTON_RADIUS)])
            self.outline_tint = Color(0,0,0,0)
            self.outline = Line(rounded_rectangle=(self.x,self.y,self.width,self.height,dp(theme.BUTTON_RADIUS)), width=1.15)
        self.bind(pos=self.sync, size=self.sync, state=self.sync, disabled=self.sync,
                  texture_size=self.fit)
        self.bind(on_release=lambda *_: callback())
        self.bind(parent=lambda *_: self.refresh_glass())
        theme.observe(self, self.sync)

    def refresh_glass(self):
        self.glass = False
        node = self.parent
        while node is not None:
            if getattr(node, "arth_glass", False):
                self.glass = True
                self.sync()
                return
            node = node.parent

    def fit(self, *_):
        self.height = max(dp(theme.MIN_TOUCH), self.texture_size[1]+dp(16))

    def sync(self, *_):
        self.shape.pos, self.shape.size = self.pos, self.size
        self.text_size = (max(dp(1), self.width-dp(20)), None)
        background = theme.SOFT_BLUE if self.flat else theme.SECONDARY
        foreground = theme.PRIMARY if self.flat else theme.WHITE
        if self.disabled:
            background, foreground = theme.BORDER, theme.SECONDARY_TEXT
        elif self.state == "down":
            background = theme.BORDER if self.flat else theme.PRIMARY
        if self.keypad and not self.disabled:
            background = theme.SOFT_BLUE if self.state == "down" else theme.WHITE
            foreground = theme.INK
        active_gradient = not self.flat and not self.disabled and self.state != "down"
        self.shape.texture = gradient("button") if active_gradient else None
        self.tint.rgba = (1,1,1,1) if active_gradient else get_color_from_hex(theme.fill(background))
        self.outline.rounded_rectangle = (self.x,self.y,max(1,self.width),max(1,self.height),dp(theme.BUTTON_RADIUS))
        if self.glass and self.flat and not self.disabled:
            self.tint.rgba = ((.14,.19,.31,.90) if self.state != "down" else (.23,.27,.43,.95)) if theme.dark() else ((1,1,1,.83) if self.state != "down" else (.84,.88,.98,.95))
            self.outline_tint.rgba = (.60,.65,.90,.30) if theme.dark() else (1,1,1,.95)
        else:
            self.outline_tint.rgba = (0,0,0,0)
        self.color = get_color_from_hex(theme.ink(foreground) if self.flat or self.disabled else foreground)
        self.bold = not self.flat or self.keypad

def fixed_text(text, size=14, color=theme.INK, bold=False, align="left", **kwargs):
    widget = Label(text=text, font_size=sp(size), color=get_color_from_hex(color),
                   bold=bold, halign=align, valign="middle", **kwargs)
    theme.observe(widget, lambda: setattr(widget, "color", get_color_from_hex(theme.ink(color))))
    widget.bind(size=lambda w, value: setattr(w, "text_size", value))
    return widget


def surface(widget, fill, radius=20):
    with widget.canvas.before:
        tint = Color(*get_color_from_hex(theme.fill(fill)))
        bg = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radius)])
    def sync(*_):
        bg.pos, bg.size = widget.pos, widget.size
    widget.bind(pos=sync, size=sync)
    theme.observe(widget, lambda: setattr(tint, "rgba", get_color_from_hex(theme.fill(fill))))
    return widget


def glass_background(widget):
    """Soft static gradient beneath native controls; no fake live blur claim."""
    with widget.canvas.before:
        tint = Color(1, 1, 1, 1)
        bg = Rectangle(pos=widget.pos, size=widget.size, texture=gradient("glass"))
    def sync(*_):
        bg.pos, bg.size = widget.pos, widget.size
    widget.bind(pos=sync, size=sync)
    def recolor():
        if theme.reduce_transparency:
            bg.texture = None
            tint.rgba = get_color_from_hex(theme.fill(theme.SURFACE))
        else:
            bg.texture = gradient("glass_dark" if theme.dark() else "glass")
            tint.rgba = (1, 1, 1, 1)
    theme.observe(widget, recolor)
    return widget


def glass_surface(widget, radius=18, opacity=.90):
    """Translucent panel, restrained shadow and a fine specular edge."""
    r = dp(radius)
    with widget.canvas.before:
        Color(.23, .32, .58, .045)
        shadow = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[r])
        tint = Color(1, 1, 1, opacity)
        fill = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[r])
        shine = Color(1, 1, 1, .95)
        edge = Line(rounded_rectangle=(widget.x, widget.y, max(1,widget.width), max(1,widget.height), r), width=1.15)
    def sync(*_):
        shadow.pos = (widget.x, widget.y-dp(2))
        shadow.size = widget.size
        fill.pos, fill.size = widget.pos, widget.size
        edge.rounded_rectangle = (widget.x, widget.y, max(1,widget.width), max(1,widget.height), r)
    widget.bind(pos=sync, size=sync)
    def recolor():
        alpha = theme.panel_opacity(opacity)
        tint.rgba = (.12,.17,.27,alpha) if theme.dark() else (1,1,1,alpha)
        if theme.reduce_transparency:
            shine.rgba = get_color_from_hex(theme.fill(theme.BORDER))
        else:
            shine.rgba = (.65,.70,.95,.30) if theme.dark() else (1,1,1,.95)
    theme.observe(widget, recolor)
    sync()
    return widget


class GlassCard(BoxLayout):
    def __init__(self, *widgets, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None,
                         padding=dp(14), spacing=dp(8), **kwargs)
        self.arth_glass = True
        self.bind(minimum_height=self.setter("height"))
        glass_surface(self)
        for widget in widgets:
            self.add_widget(widget)

    def add_widget(self, widget, *args, **kwargs):
        super().add_widget(widget, *args, **kwargs)
        for child in widget.walk(restrict=True):
            if isinstance(child, ArthActionButton):
                child.refresh_glass()


def icon_widget(icon, color=theme.ACTION, **kwargs):
    item = MDIcon(icon=icon, theme_text_color="Custom",
                  text_color=get_color_from_hex(color), **kwargs)
    theme.observe(item, lambda: setattr(item, "text_color", get_color_from_hex(theme.ink(color))))
    return item

def brand_surface(widget, radius=24):
    with widget.canvas.before:
        Color(1,1,1,1)
        bg = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radius)], texture=gradient("button"))
    def sync(*_):
        bg.pos, bg.size = widget.pos, widget.size
    widget.bind(pos=sync, size=sync)
    sync()
    return widget

class ActionRow(ButtonBehavior, BoxLayout):
    """Quiet list action with an icon, clear label and optional live subtitle."""
    def __init__(self, text, icon, callback, subtitle="", pill=False, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None,
                         height=dp(54 if pill else 68 if subtitle else 56), spacing=dp(12),
                         padding=[dp(14 if pill else 4), dp(4)], **kwargs)
        if pill:
            surface(self, theme.SOFT_BLUE, 28)
        glyph = icon_widget(icon, size_hint=(None, 1), width=dp(30))
        self.add_widget(glyph)
        stack = BoxLayout(orientation="vertical")
        stack.add_widget(fixed_text(text, 15, theme.INK))
        self.subtitle = fixed_text(subtitle, 12, theme.SECONDARY_TEXT)
        if subtitle:
            stack.add_widget(self.subtitle)
        self.add_widget(stack)
        if not pill:
            self.add_widget(icon_widget("chevron-right", theme.SECONDARY_TEXT, size_hint=(None, 1), width=dp(24)))
        self.bind(on_release=lambda *_: callback())


class PaymentTile(ButtonBehavior, BoxLayout):
    """Large, keyboard-independent touch target with a familiar Material icon."""
    def __init__(self, text, icon, callback, selected=False, compact=False, initials=None, avatar_color=None, branded=False, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None,
                         height=dp(64 if compact else 94), spacing=dp(2),
                         padding=[dp(2), dp(4), dp(2), dp(4)], **kwargs)
        anchor = AnchorLayout(size_hint_y=None, height=dp(32 if compact else 54))
        circle = AnchorLayout(size_hint=(None, None),
                              size=(dp(46 if compact else 54), dp(30 if compact else 54)))
        if compact and branded:
            circle.size = (dp(48), dp(40))
        with circle.canvas.before:
            circle_color = avatar_color or (theme.PRIMARY if branded or selected else theme.SOFT_BLUE if not compact else theme.NAV)
            self.tint = Color(*get_color_from_hex(theme.fill(circle_color)))
            shape = RoundedRectangle(pos=circle.pos, size=circle.size, radius=[dp(16 if branded and not compact else 27)])
        def sync(*_):
            shape.pos, shape.size = circle.pos, circle.size
        circle.bind(pos=sync, size=sync)
        theme.observe(self, lambda: setattr(self.tint, "rgba", get_color_from_hex(theme.fill(circle_color))))
        glyph = icon_widget(icon, theme.WHITE if branded or compact or selected else theme.ACTION) if not initials else fixed_text(initials, 20, theme.WHITE, True, "center")
        circle.add_widget(glyph)
        anchor.add_widget(circle)
        self.add_widget(anchor)
        self.add_widget(fixed_text(text, 12, theme.WHITE if compact else theme.ACTION if selected else theme.INK, align="center"))
        self.bind(on_release=lambda *_: callback())

def title_band(text):
    box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(54), padding=[dp(0),dp(4)])
    with box.canvas.before:
        Color(*get_color_from_hex(theme.WHITE))
        shape = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(16)])
    def sync(*_):
        shape.pos, shape.size = box.pos, box.size
    box.bind(pos=sync, size=sync)
    box.add_widget(label(text, 48, "H6", theme.INK, align="left"))
    return box

def success_badge(failed=False):
    box = BoxLayout(size_hint_y=None, height=dp(138))
    with box.canvas.before:
        Color(*get_color_from_hex("#F3A6A6" if failed else "#8BCFA4"))
        circle = Ellipse(size=(dp(100),dp(100)))
        Color(*get_color_from_hex(theme.ERROR if failed else theme.SUCCESS))
        check = Line(width=dp(3.5), cap="round", joint="round")
        cross = Line(width=dp(3.5), cap="round")
    def sync(*_):
        x,y = box.center
        circle.pos = (x-dp(50),y-dp(50))
        if failed:
            check.points = [x-dp(15),y-dp(15),x+dp(15),y+dp(15)]
            cross.points = [x-dp(15),y+dp(15),x+dp(15),y-dp(15)]
        else:
            check.points = [x-dp(23),y,x-dp(6),y-dp(15),x+dp(24),y+dp(20)]
    box.bind(pos=sync,size=sync)
    sync()
    return box

class TransactionRow(ButtonBehavior, BoxLayout):
    """Reference-style avatar, counterparty, time and signed amount."""
    def __init__(self, data, callback, **kwargs):
        try:
            from .transaction_data import NAMES, time_label
            from .dashboard_data import inr
        except ImportError:
            from transaction_data import NAMES, time_label
            from dashboard_data import inr
        super().__init__(size_hint_y=None, height=dp(68), spacing=dp(8), padding=[dp(4),dp(4)], **kwargs)
        kind = data["kind"]
        name = data.get("counterparty_name") or NAMES.get(kind, "Transaction")
        avatar = fixed_text(name[:1].upper(), 18, theme.PRIMARY, True, "center", size_hint_x=None, width=dp(44))
        surface(avatar, theme.SOFT_BLUE, 12)
        self.add_widget(avatar)
        details = BoxLayout(orientation="vertical")
        details.add_widget(fixed_text(name, 14, theme.INK, True))
        details.add_widget(fixed_text(time_label(data["created_at"]), 11, theme.SECONDARY_TEXT))
        self.add_widget(details)
        incoming = kind in {"received", "opening", "reward"}
        outgoing = kind in {"sent", "service"}
        prefix = "+" if incoming else "−" if outgoing else ""
        self.add_widget(fixed_text(prefix + inr(abs(data["amount_minor"])), 13,
                                   theme.SUCCESS if incoming else theme.INK, True, "right",
                                   size_hint_x=None, width=dp(96)))
        self.bind(on_release=lambda *_: callback())


def button(text, callback, flat=False, **kwargs):
    return ArthActionButton(text, callback, flat, **kwargs)

def field(hint, password=False, numeric=False):
    widget = MDTextField(hint_text=hint, password=password, multiline=False,
                       input_filter="int" if numeric else None,
                       size_hint_y=None, height=dp(58), mode="rectangle",
                       line_color_normal=get_color_from_hex(theme.BORDER), line_color_focus=get_color_from_hex(theme.PRIMARY))
    def recolor():
        for attr, color in (("text_color_normal", theme.TEXT), ("text_color_focus", theme.INK),
                            ("hint_text_color_normal", theme.SECONDARY_TEXT), ("hint_text_color_focus", theme.PRIMARY),
                            ("line_color_normal", theme.BORDER), ("line_color_focus", theme.PRIMARY)):
            if hasattr(widget, attr):
                setattr(widget, attr, get_color_from_hex(theme.ink(color) if "line" not in attr else theme.fill(color)))
    theme.observe(widget, recolor)
    return widget


class DemoPinInput(TextInput):
    """Editable masked input shared by the native keypad and physical keyboard."""
    def insert_text(self, substring, from_undo=False):
        digits = "".join(c for c in substring if c in "0123456789")
        remaining = 4 - len(self.text) + len(self.selection_text)
        return super().insert_text(digits[:max(0, remaining)], from_undo=from_undo)


class DemoPinPad(GlassCard):
    """Explicit demo confirmation; never stores or transmits a real PIN."""
    def __init__(self, on_confirm, action_text="Confirm PIN", **kwargs):
        super().__init__(**kwargs)
        self.on_confirm = on_confirm
        self.add_widget(label("Demo PIN", 26, "Subtitle1", align="left"))
        self.entry = DemoPinInput(multiline=False, password=True, hint_text="Enter 4 digits",
                                  input_type="number", size_hint_y=None, height=dp(52),
                                  font_size=sp(24), padding=[dp(14), dp(10)],
                                  background_normal="", background_active="",
                                  write_tab=False)
        def recolor():
            self.entry.background_color = get_color_from_hex(theme.fill(theme.SURFACE))
            self.entry.foreground_color = get_color_from_hex(theme.ink(theme.INK))
            self.entry.hint_text_color = get_color_from_hex(theme.ink(theme.SECONDARY_TEXT))
            self.entry.cursor_color = get_color_from_hex(theme.ink(theme.PRIMARY))
        theme.observe(self.entry, recolor)
        self.add_widget(self.entry)
        self.indicator = label("○   ○   ○   ○", 36, "H5", theme.PRIMARY)
        self.add_widget(self.indicator)
        self.status = label("", 28, "Caption", theme.ERROR)
        self.add_widget(self.status)
        self.confirm = button(action_text, self.submit)
        self.confirm.disabled = True
        self.add_widget(self.confirm)
        self.entry.bind(text=self.changed, on_text_validate=lambda *_: self.submit())
        keypad = GridLayout(cols=3, spacing=dp(6), size_hint_y=None)
        keypad.bind(minimum_height=keypad.setter("height"))
        for value in ("1","2","3","4","5","6","7","8","9","Clear","0","⌫"):
            keypad.add_widget(button(value, lambda value=value: self.key(value), True, keypad=True))
        self.add_widget(keypad)

    def changed(self, _, value):
        self.confirm.disabled = len(value) != 4
        self.indicator.text = "   ".join("●" if i < len(value) else "○" for i in range(4))
        self.status.text = ""

    def key(self, value):
        self.entry.focus = False
        if value == "Clear":
            self.entry.text = ""
        elif value == "⌫":
            self.entry.text = self.entry.text[:-1]
        elif len(self.entry.text) < 4:
            self.entry.text += value

    def submit(self):
        if self.entry.text != "1234":
            self.status.text = "Enter the sample PIN 1234."
            return
        self.reset()
        self.on_confirm()

    def reset(self, *_):
        self.entry.focus = False
        self.entry.text = ""
        self.status.text = ""

class ProcessingRing(AnchorLayout):
    """Reference-style status ring with the live, real demo amount in the center."""
    def __init__(self, amount, **kwargs):
        super().__init__(size_hint_y=None, height=dp(190), **kwargs)
        amount.size_hint = (1, None)
        self.add_widget(amount)
        with self.canvas.before:
            Color(*get_color_from_hex(theme.BORDER))
            self.track = Line(circle=(0, 0, 1), width=dp(4))
            Color(*get_color_from_hex(theme.SUCCESS))
            self.upper = Line(circle=(0, 0, 1, 0, 180), width=dp(4))
            Color(*get_color_from_hex(theme.PRIMARY))
            self.lower = Line(circle=(0, 0, 1, 180, 360), width=dp(4))
        self.bind(pos=self.sync, size=self.sync)
        self.sync()

    def sync(self, *_):
        x, y = self.center
        r = min(self.width, self.height) * .40
        self.track.circle = (x, y, r)
        self.upper.circle = (x, y, r, 0, 180)
        self.lower.circle = (x, y, r, 180, 360)
