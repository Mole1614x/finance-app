"""ARTH tokens adapted from the supplied Rupio visual reference."""
PRIMARY = "#4F40E6"
SECONDARY = "#4338CA"
PURPLE = "#7C32EC"
CYAN = "#32EADB"
SUCCESS = "#16A34A"
ERROR = "#DC2626"
WARNING = "#F59E0B"
INFO = "#0284C7"
TEXT = "#334155"
INK = "#101828"
SECONDARY_TEXT = "#64748B"
MUTED = "#CBD5E1"
WHITE = "#FFFFFF"
SURFACE = "#F0F3F9"
BORDER = "#D6DDEF"
SOFT_BLUE = "#DCE1FA"
SUBTLE = "#F7F9FD"
ACTION = PRIMARY
NAV = "#3730A3"
REFERENCE_SIZE = (402, 874)
BALANCE_RADIUS = 24
BUTTON_RADIUS = 14
PADDING = 16
GAP = 12
MIN_TOUCH = 48
MAX_CONTENT = 440
mode = "light"
reduce_transparency = False

def set_mode(value):
    global mode
    mode = "dark" if value == "dark" else "light"

def set_reduce_transparency(enabled):
    global reduce_transparency
    reduce_transparency = enabled


def panel_opacity(default):
    return 1 if reduce_transparency else default


def dark():
    return mode == "dark"

def ink(color):
    if not dark():
        return color
    return {TEXT:"#E2E8F0", INK:"#F8FAFC", SECONDARY_TEXT:"#B9C5D8",
            PRIMARY:"#C4B5FD", SECONDARY:"#C4B5FD", SUCCESS:"#6EE7A0",
            ERROR:"#FCA5A5", "#19243A":"#F8FAFC", "#0FA85B":"#6EE7A0"}.get(color, color)

def fill(color):
    if not dark():
        return color
    return {WHITE:"#1E293B", SURFACE:"#101827", BORDER:"#44516B",
            SOFT_BLUE:"#30345B", SUBTLE:"#202B42"}.get(color, color)

def observe(widget, callback):
    if not hasattr(widget, "_arth_theme_callbacks"):
        widget._arth_theme_callbacks = []
    widget._arth_theme_callbacks.append(callback)
    callback()

def refresh(root):
    for widget in root.walk():
        for callback in getattr(widget, "_arth_theme_callbacks", ()):
            callback()
