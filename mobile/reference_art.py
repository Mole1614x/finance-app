"""Decorative assets for the PDF-reference UI (no full-screen screenshot backgrounds)."""
from base64 import b64decode
from functools import lru_cache
from io import BytesIO
from math import hypot
from kivy.graphics.texture import Texture
from kivy.core.image import Image as CoreImage
from kivy.uix.image import Image
from kivy.metrics import dp

# Illustration-only crop from the supplied Finance App.pdf, page 1.
OTP_PNG = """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"""

def otp_art():
    tex = CoreImage(BytesIO(b64decode(OTP_PNG)), ext="png").texture
    return Image(texture=tex, size_hint_y=None, height=dp(220), fit_mode="contain")

def mix(a, b, t):
    t = max(0., min(1., t))
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))

@lru_cache(maxsize=8)
def gradient(kind):
    """Generate small reusable RGBA textures for native, scalable backgrounds."""
    n = 192
    buf = bytearray()
    for j in range(n):
        y = j/(n-1)
        for i in range(n):
            x = i/(n-1)
            if kind in ("glass", "glass_dark"):
                # Soft, pre-blurred colour pools; no GPU backdrop sampling.
                c = mix((248,250,255), (229,235,255), y)
                blue = max(0., 1.-hypot((x-.08)*1.25,(y-.86)*1.7))**2
                lilac = max(0., 1.-hypot((x-.98)*1.25,(y-.47)*1.6))**2
                cyan = max(0., 1.-hypot((x-.17)*1.8,(y-.08)*1.7))**2
                c = mix(c, (173,190,255), blue*.65)
                c = mix(c, (223,190,250), lilac*.62)
                c = mix(c, (178,240,235), cyan*.48)
                if kind == "glass_dark":
                    c = mix((14,22,39), (42,39,80), blue*.68 + lilac*.32)
                    c = mix(c, (24,58,70), cyan*.4)
            elif kind == "header":
                # White outside layered curved cyan, indigo and magenta shapes.
                r = hypot((x-.18)/1.05, (y-.99)/.94)
                if r <= .92:
                    c = mix((47,244,226), (56,27,215), (x*.55+y*.65))
                elif r <= 1.02:
                    c = mix((176,123,249), (44,68,250), x)
                elif r <= 1.10:
                    c = mix((241,166,247), (219,32,231), y)
                else:
                    c = (255,255,255)
            else:
                c = mix((79,64,230), (124,50,236), 1-y)
            buf.extend((*c,255))
    tex = Texture.create(size=(n,n), colorfmt="rgba")
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    return tex
