#!/usr/bin/env python3
"""Draw the plan's `stage` scenes: cartoon characters that act and talk, props that move, a set and a camera.
Each stage scene becomes a silent clip, assets/stage/<scene-id>.mp4, which every renderer then plays like a video.

  pip install pillow numpy
  python3 render_stage.py plan.json                    # all stage scenes
  python3 render_stage.py plan.json --only s3          # one scene
  python3 render_stage.py plan.json --frame s3 1.2     # one PNG frame (out/stage-s3-1.2.png) to look at
  python3 render_stage.py plan.json --fast             # no anti-aliasing, for quick drafts

Characters lip-sync to audio/voice.wav: the actor with "talk": true opens its mouth with the voice's loudness.
The format of a stage scene is in references/characters-and-stage.md. Needs ffmpeg.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import zlib

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    np = None

FALLBACK_FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]
OUTLINE = (30, 30, 40)


# ---------------------------------------------------------------- helpers
def rgb(c, default=(255, 255, 255)):
    if c is None:
        return default
    if isinstance(c, (list, tuple)):
        return tuple(int(v) for v in c[:3])
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, k):
    """k < 1 darker, k > 1 lighter."""
    c = rgb(c)
    if k < 1:
        return tuple(int(v * k) for v in c)
    return tuple(int(v + (255 - v) * (k - 1)) for v in c)


def ease(p):
    p = max(0.0, min(1.0, p))
    return p * p * (3 - 2 * p)


def seed_of(s):
    return zlib.crc32(str(s).encode()) % 1000 / 1000.0


def mat_mul(a, b):
    """2x3 affine matrices as (a, b, c, d, e, f): x' = a x + b y + c ; y' = d x + e y + f."""
    return (a[0] * b[0] + a[1] * b[3], a[0] * b[1] + a[1] * b[4], a[0] * b[2] + a[1] * b[5] + a[2],
            a[3] * b[0] + a[4] * b[3], a[3] * b[1] + a[4] * b[4], a[3] * b[2] + a[4] * b[5] + a[5])


def translate(x, y):
    return (1, 0, x, 0, 1, y)


def scale(sx, sy=None):
    return (sx, 0, 0, 0, sx if sy is None else sy, 0)


def rotate(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (c, -s, 0, s, c, 0)


def apply(m, pts):
    return [(m[0] * x + m[1] * y + m[2], m[3] * x + m[4] * y + m[5]) for x, y in pts]


def ellipse_pts(cx, cy, rx, ry, n=28, a0=0, a1=360):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + (0 if a1 - a0 >= 360 else 1))]


def round_rect_pts(x0, y0, x1, y1, r, n=6):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    pts = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        pts += [(cx + r * math.cos(math.radians(a + 90 * i / n)), cy + r * math.sin(math.radians(a + 90 * i / n)))
                for i in range(n + 1)]
    return pts


# ---------------------------------------------------------------- painter
class Painter:
    """Draws local-coordinate shapes through a matrix stack onto a supersampled canvas."""

    def __init__(self, img, ss, font_path):
        self.img, self.d, self.ss, self.font_path = img, ImageDraw.Draw(img), ss, font_path
        self.stack = [scale(ss)]
        self._fonts = {}

    @property
    def m(self):
        return self.stack[-1]

    def push(self, m):
        self.stack.append(mat_mul(self.m, m))

    def pop(self):
        self.stack.pop()

    def unit(self):
        return math.hypot(self.m[0], self.m[3])

    def poly(self, pts, fill, outline=OUTLINE, width=4):
        p = apply(self.m, pts)
        w = max(1, int(width * self.unit())) if outline else 0
        self.d.polygon(p, fill=rgb(fill), outline=rgb(outline) if outline else None, width=w)

    def ellipse(self, cx, cy, rx, ry, fill, outline=OUTLINE, width=4):
        self.poly(ellipse_pts(cx, cy, rx, ry), fill, outline, width)

    def rect(self, x0, y0, x1, y1, fill, outline=OUTLINE, width=4, r=0):
        pts = round_rect_pts(x0, y0, x1, y1, r) if r else [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.poly(pts, fill, outline, width)

    def line(self, pts, color, width, outline=OUTLINE, ow=4):
        """thick line with round joints; an outline is drawn underneath."""
        p = apply(self.m, pts)
        u = self.unit()
        for col, w in (((outline, width + 2 * ow),) if outline else ()) + ((color, width),):
            wpx = max(1, int(w * u))
            self.d.line(p, fill=rgb(col), width=wpx, joint="curve")
            r = wpx / 2
            for x, y in (p[0], p[-1]):
                self.d.ellipse((x - r, y - r, x + r, y + r), fill=rgb(col))

    def font(self, px):
        px = max(8, int(px))
        if px not in self._fonts:
            self._fonts[px] = ImageFont.truetype(self.font_path, px) if self.font_path else ImageFont.load_default(px)
        return self._fonts[px]

    def text(self, x, y, s, size, color, anchor="mm"):
        (px, py), = apply(self.m, [(x, y)])
        self.d.text((px, py), str(s), font=self.font(size * self.unit()), fill=rgb(color), anchor=anchor)


# ---------------------------------------------------------------- characters
HAIR_STYLES = ("short", "long", "bun", "curly", "spiky", "none")


def arm_points(shoulder, upper_deg, elbow_deg, upper=78, fore=70):
    """angles: 0 = hanging down, positive = forward (towards facing direction)."""
    sx, sy = shoulder
    a = math.radians(upper_deg)
    ex, ey = sx + upper * math.sin(a), sy + upper * math.cos(a)
    b = math.radians(upper_deg + elbow_deg)
    hx, hy = ex + fore * math.sin(b), ey + fore * math.cos(b)
    return [(sx, sy), (ex, ey), (hx, hy)]


def leg_points(hip, deg, knee=0, length=88):
    hx, hy = hip
    a = math.radians(deg)
    kx, ky = hx + length * math.sin(a), hy + length * math.cos(a)
    b = math.radians(deg - knee)
    return [(hx, hy), (kx, ky), (kx + length * math.sin(b), ky + length * math.cos(b))]


def pose_for(act, t, phase, params):
    """returns dict of joint angles and offsets for an action at local time t."""
    breathe = math.sin(t * 2.2 + phase * 6) * 3
    p = dict(front=(10, 12), back=(-10, 12), legs=(0, 0), knees=(0, 0), lift=breathe, lean=0, mouth_auto=0.0)
    if act == "talk":
        g = math.sin(t * 3.1 + phase * 4)
        p["front"] = (28 + 14 * g, 55 + 15 * g)
        p["back"] = (-6, 18)
    elif act == "wave":
        p["front"] = (165, -15 + 35 * math.sin(t * 11))
    elif act == "point":
        up = {"up": 140, "down": 45}.get(params.get("dir"), 92)
        p["front"] = (up, 0)
    elif act == "cheer":
        w = math.sin(t * 8) * 10
        p["front"] = (165 + w, 0)
        p["back"] = (-165 - w, 0)
        p["lift"] = abs(math.sin(t * 8)) * 12
    elif act == "shrug":
        p["front"] = (35, 110)
        p["back"] = (-35, -110)
        p["lift"] = 4
    elif act in ("walk", "march"):
        cyc = t * (2.0 if act == "walk" else 2.4) * 2 * math.pi + phase * 2 * math.pi
        s = math.sin(cyc)
        p["legs"] = (28 * s, -28 * s)
        p["knees"] = (max(0, -s) * 30, max(0, s) * 30)
        p["front"] = (-26 * s, 18)
        p["back"] = (26 * s, 18)
        p["lift"] = abs(math.cos(cyc)) * 9
    elif act == "jump":
        k = (t * 1.6) % 1.0
        p["lift"] = 120 * 4 * k * (1 - k)
        p["front"] = (150, 10)
        p["back"] = (-150, -10)
        p["legs"] = (10, -10)
        p["knees"] = (40 * (1 - 4 * k * (1 - k)), 40 * (1 - 4 * k * (1 - k)))
    elif act == "scared":
        j = math.sin(t * 40) * 3
        p["front"] = (150 + j, 40)
        p["back"] = (-150 - j, -40)
        p["lean"] = -6
    elif act == "think":
        p["front"] = (150, 145)
        p["back"] = (-10, 10)
    elif act == "sit":
        p["legs"] = (85, 85)
        p["knees"] = (90, 90)
        p["lift"] = -80
    return p


def draw_actor(P, look, pose, t, mouth_open, blink, face_mood):
    skin, hair = look.get("skin", "#E0AC69"), look.get("hair", "#3B2416")
    shirt, pants = look.get("shirt", "#3B82F6"), look.get("pants", "#1F2937")
    shoes = look.get("shoes", "#222222")
    style = look.get("hairStyle", "short")
    hat = look.get("hat")
    lift = pose["lift"]
    P.push(translate(0, -lift))
    P.push(rotate(pose["lean"]))

    # back arm and back leg first (darker), then body, then front leg and arm
    hip_b, hip_f = (-14, -178), (14, -178)
    back_leg = leg_points(hip_b, pose["legs"][1], pose["knees"][1])
    front_leg = leg_points(hip_f, pose["legs"][0], pose["knees"][0])
    P.line(back_leg, shade(pants, 0.8), 38)
    P.ellipse(back_leg[-1][0] + 14, back_leg[-1][1] + 4, 27, 13, shade(shoes, 0.8))
    back_arm = arm_points((-40, -318), pose["back"][0], pose["back"][1])
    P.line(back_arm, shade(shirt, 0.8), 30)
    P.ellipse(*back_arm[-1], 16, 16, shade(skin, 0.9))

    P.rect(-56, -340, 56, -168, shirt, r=40)                     # torso
    P.rect(-54, -205, 54, -160, pants, r=16)                     # hips
    P.line(front_leg, pants, 38)
    P.ellipse(front_leg[-1][0] + 14, front_leg[-1][1] + 4, 27, 13, shoes)
    P.rect(-14, -356, 14, -334, skin, width=3)                   # neck

    # head
    hx, hy, r = 8, -418, 74
    if style == "long":
        P.poly(round_rect_pts(hx - 64, hy - 50, hx + 40, hy + 78, 40), hair)
    P.ellipse(hx, hy, r, r * 1.02, skin)
    P.ellipse(hx - 62, hy + 6, 13, 18, skin, width=3)            # ear (back side of the face)
    if style in ("short", "bun", "long", "spiky"):
        top = ellipse_pts(hx, hy, r + 4, r + 4, 16, 180, 360) + [(hx + r - 6, hy - 18), (hx - 30, hy - 30),
                                                                   (hx - r - 2, hy + 6)]
        P.poly(top, hair)
    if style == "bun":
        P.ellipse(hx - 28, hy - r - 12, 22, 20, hair)
    if style == "spiky":
        for i in range(5):
            x = hx - 48 + i * 22
            P.poly([(x - 12, hy - r + 12), (x + 4, hy - r - 26), (x + 14, hy - r + 10)], hair)
    if style == "curly":
        for i in range(9):
            a = math.radians(190 + i * 20)
            P.ellipse(hx + (r - 2) * math.cos(a), hy + (r - 2) * math.sin(a), 20, 20, hair, width=3)
    if hat == "shako":   # tall soldier's hat
        P.rect(hx - 46, hy - r - 74, hx + 46, hy - r + 14, look.get("hatColor", "#1F2937"), r=6)
        P.rect(hx - 46, hy - r - 6, hx + 46, hy - r + 14, "#C9A227", width=3)
        P.rect(hx + 20, hy - r + 8, hx + 64, hy - r + 18, look.get("hatColor", "#1F2937"), width=3)
    elif hat == "cap":
        P.poly(ellipse_pts(hx, hy - 12, r + 2, r - 6, 14, 180, 360), look.get("hatColor", "#DC2626"))
        P.rect(hx + 20, hy - 22, hx + 86, hy - 10, look.get("hatColor", "#DC2626"), width=3, r=5)

    # face (3/4 view, looking towards +x)
    ex1, ex2, ey = hx + 6, hx + 42, hy - 8
    P.ellipse(hx + 52, hy + 20, 12, 8, shade(skin, 0.88), outline=None)   # cheek
    if blink:
        P.line([(ex1 - 7, ey), (ex1 + 7, ey)], OUTLINE, 4, outline=None)
        P.line([(ex2 - 7, ey), (ex2 + 7, ey)], OUTLINE, 4, outline=None)
    else:
        for ex in (ex1, ex2):
            P.ellipse(ex, ey, 10, 14, "#FFFFFF", width=3)
            P.ellipse(ex + 3, ey + 1, 6, 8, OUTLINE, outline=None)
            P.ellipse(ex + 5, ey - 2, 2, 2, "#FFFFFF", outline=None)
    brow = -6 if face_mood == "surprised" else (4 if face_mood == "angry" else 0)
    P.line([(ex1 - 9, ey - 20 + brow), (ex1 + 8, ey - 22 + brow)], hair, 5, outline=None)
    P.line([(ex2 - 8, ey - 22 + brow), (ex2 + 9, ey - 20 + brow)], hair, 5, outline=None)
    mx, my = hx + 28, hy + 34
    if mouth_open > 0.08:
        h = 4 + 20 * mouth_open
        P.ellipse(mx, my, 13, h / 2 + 2, "#7A1F2B", width=3)
        P.ellipse(mx, my + h / 4, 7, h / 5, "#E66A7A", outline=None)
    elif face_mood == "sad":
        P.line(ellipse_pts(mx, my + 8, 12, 6, 8, 200, 340), OUTLINE, 4, outline=None)
    elif face_mood == "surprised":
        P.ellipse(mx, my, 7, 9, "#7A1F2B", width=3)
    else:
        P.line(ellipse_pts(mx, my - 6, 13, 8, 8, 20, 160), OUTLINE, 4, outline=None)

    front_arm = arm_points((40, -318), pose["front"][0], pose["front"][1])
    P.line(front_arm, shirt, 30)
    P.ellipse(*front_arm[-1], 16, 16, skin)
    P.pop()
    P.pop()


# ---------------------------------------------------------------- props
def draw_prop(P, pr, t, ctx):
    kind = pr.get("type")
    col = pr.get("color")
    if kind == "bridge":
        w = pr.get("width", 900)
        h = w / 2
        stone = col or "#9CA3AF"
        for x in (-h, h - 60):
            P.rect(x, -330, x + 60, 30, stone, r=4)
            P.rect(x - 8, -350, x + 68, -322, shade(stone, 0.85), r=4)
        sag = pr.get("sag", 120)
        chain = [(-h + 30 + (w - 60) * i / 20, -330 + sag * 4 * (i / 20) * (1 - i / 20) * 1.0 + 0) for i in range(21)]
        for x, y in chain[2:-2:2]:
            P.line([(x, y), (x, -40)], "#4B5563", 4, outline=None)
        P.line(chain, "#374151", 10, outline=None)
        P.rect(-h + 30, -44, h - 30, -14, col and shade(col, 0.7) or "#8B5A2B", r=4)
        P.line([(-h + 30, -88), (h - 30, -88)], "#6B4423", 6, outline=None)
        for i in range(int((w - 60) / 70) + 1):
            x = -h + 30 + i * 70
            P.line([(x, -88), (x, -44)], "#6B4423", 6, outline=None)
    elif kind == "water":
        w, depth = pr.get("width", 1400), pr.get("depth", 500)
        P.rect(-w / 2, 0, w / 2, depth, col or "#2F80C0", outline=None)
        for row in range(5):
            y = 30 + row * 70
            pts = [(-w / 2 + i * 20, y + 8 * math.sin(i * 0.5 + t * 3 + row)) for i in range(int(w / 20) + 1)]
            P.line(pts, shade(col or "#2F80C0", 1.35), 5, outline=None)
    elif kind == "tree":
        P.rect(-18, -170, 18, 0, "#7C4A24")
        g = col or "#3FA34D"
        for dx, dy, rr in ((-55, -200, 70), (55, -200, 70), (0, -270, 85), (0, -190, 80)):
            P.ellipse(dx, dy, rr, rr, g)
    elif kind == "bush":
        g = col or "#4CAF50"
        for dx, rr in ((-45, 45), (0, 58), (45, 45)):
            P.ellipse(dx, -rr + 8, rr, rr, g)
    elif kind == "house":
        c = col or "#F2C57C"
        P.rect(-130, -230, 130, 0, c)
        P.poly([(-155, -225), (0, -360), (155, -225)], pr.get("roof", "#B5452E"))
        P.rect(-30, -120, 30, 0, "#7C4A24")
        for x in (-100, 50):
            P.rect(x, -190, x + 50, -140, "#BFE3F5", r=4)
    elif kind == "sun":
        P.push(rotate(t * 20))
        for i in range(12):
            a = math.radians(i * 30)
            P.line([(70 * math.cos(a), 70 * math.sin(a)), (105 * math.cos(a), 105 * math.sin(a))], "#FFC93C", 10, outline=None)
        P.pop()
        P.ellipse(0, 0, 58, 58, col or "#FFD54A")
    elif kind == "moon":
        P.ellipse(0, 0, 55, 55, col or "#F4F1DE")
        P.ellipse(22, -12, 12, 12, "#DCD7C0", outline=None)
    elif kind == "cloud":
        for dx, dy, rr in ((-60, 0, 45), (0, -25, 60), (60, 0, 48), (0, 15, 50)):
            P.ellipse(dx, dy, rr * 1.3, rr, col or "#FFFFFF", outline=None)
    elif kind == "ground":   # a strip of near ground in front of other things (e.g. a riverbank)
        P.rect(-3000, 0, 3000, pr.get("depth", 1200), col or "#6DBE5A", outline=None)
        P.rect(-3000, 0, 3000, 16, shade(col or "#6DBE5A", 0.85), outline=None)
    elif kind == "hill":
        P.poly(ellipse_pts(0, 0, pr.get("width", 700) / 2, pr.get("height", 220), 32, 180, 360), col or "#6DBE5A", outline=None)
    elif kind == "sign":
        txt = str(pr.get("text", ""))
        size = pr.get("size", 58)
        tw = max(180, P.font(size * P.unit()).getlength(txt) / max(0.01, P.unit()) + 110)
        P.rect(-10, -260, 10, 0, "#7C4A24")
        P.rect(-tw / 2, -380, tw / 2, -250, col or "#F7E7C6", r=14)
        P.text(0, -315, txt, size, pr.get("textColor", "#2B2B2B"))
    elif kind == "arrow":
        c = col or ctx["accent"]
        P.poly([(-70, -22), (20, -22), (20, -55), (85, 0), (20, 55), (20, 22), (-70, 22)], c)
    elif kind == "bolt":
        P.rect(-14, -10, 14, 150, "#9CA3AF", r=4)
        for i in range(7):
            P.line([(-14, 20 + i * 18), (14, 12 + i * 18)], "#6B7280", 4, outline=None)
        P.poly([(-46, -40), (-23, -62), (23, -62), (46, -40), (23, -18), (-23, -18)], "#BAC1CC")
    elif kind == "box":
        c = col or "#C68E4E"
        P.rect(-70, -140, 70, 0, c)
        P.line([(-70, -140), (70, 0)], shade(c, 0.75), 6, outline=None)
        P.line([(70, -140), (-70, 0)], shade(c, 0.75), 6, outline=None)
    elif kind == "star":
        pts = []
        for i in range(10):
            a = math.radians(-90 + i * 36)
            rr = 50 if i % 2 == 0 else 22
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        P.poly(pts, col or "#FFD54A")
    elif kind == "coin":
        P.ellipse(0, 0, 45, 45, col or "#F5C542")
        P.ellipse(0, 0, 30, 30, shade(col or "#F5C542", 0.85), width=3)
    elif kind == "flag":
        P.line([(0, 0), (0, -260)], "#6B7280", 8)
        wv = math.sin(t * 6) * 8
        P.poly([(0, -260), (110, -245 + wv), (100, -205 - wv), (0, -190)], col or ctx["accent"])
    elif kind == "splash":
        at = float(pr.get("at", 0))
        k = t - at
        if 0 <= k <= 1.2:
            rnd = seed_of(pr.get("id", "splash"))
            for i in range(14):
                a = math.radians(200 + i * 10 + rnd * 7)
                v = 380 + (i * 37 % 120)
                x = math.cos(a) * v * k * (1 if i % 2 else -1)
                y = -abs(math.sin(a)) * v * k + 700 * k * k
                P.ellipse(x, y, 14 * (1.2 - k), 18 * (1.2 - k), col or "#BFE3F5", outline=None)
    elif kind == "image":
        src = pr.get("src")
        im = ctx["images"].get(src)
        if im is None:
            path = os.path.join(ctx["root"], src)
            im = Image.open(path).convert("RGBA")
            ctx["images"][src] = im
        u = P.unit()
        w, h = int(im.width * u), int(im.height * u)
        if w > 0 and h > 0:
            (px, py), = apply(P.m, [(0, 0)])
            tile = im.resize((w, h), Image.LANCZOS)
            P.img.alpha_composite(tile, (int(px - w / 2), int(py - h)))
    else:
        P.rect(-60, -120, 60, 0, "#EF4444")
        P.text(0, -60, kind or "?", 26, "#FFFFFF")


def prop_matrix(pr, t):
    """position, scale and the prop's animation as a matrix (origin at the prop's anchor)."""
    x, y, s = float(pr.get("x", 540)), float(pr.get("y", 1400)), float(pr.get("scale", 1))
    rot = float(pr.get("angle", 0))
    anims = pr.get("anim", [])
    anims = [anims] if isinstance(anims, (str, dict)) else anims
    flip = -1 if pr.get("flip") else 1
    k = 1.0
    for an in anims:
        an = {"type": an} if isinstance(an, str) else an
        typ, at = an.get("type"), float(an.get("at", 0))
        amp, speed = float(an.get("amp", 0) or 0), float(an.get("speed", 1))
        if typ == "swing":
            rot += (amp or 4) * math.sin((t - at) * 2 * math.pi * 0.9 * speed) * (1 if t >= at else 0)
        elif typ == "grow-swing":   # swing that gets bigger, like resonance
            if t >= at:
                rot += min(float(an.get("max", 10)), (t - at) * (amp or 3)) * math.sin((t - at) * 2 * math.pi * 1.1 * speed)
        elif typ == "bob":
            y += (amp or 12) * math.sin(t * 2.4 * speed + seed_of(pr) * 6)
        elif typ == "sway":
            rot += (amp or 3) * math.sin(t * 1.5 * speed + seed_of(pr) * 6)
        elif typ == "drift":
            x += (amp or 40) * t * speed
        elif typ == "spin":
            rot += 120 * t * speed
        elif typ == "shake":
            dur = float(an.get("dur", 0.6))
            if at <= t <= at + dur:
                x += (amp or 10) * math.sin(t * 70)
        elif typ == "pop":
            k *= ease((t - at) / 0.35) * (1 + 0.12 * math.sin(min(1, max(0, (t - at) / 0.35)) * math.pi))
        elif typ == "drop":
            p = (t - at) / 0.5
            if p < 1:
                y -= (1 - ease(p)) * 1400
        elif typ == "fall":
            if t >= at:
                q = t - at
                y += 900 * q * q
                rot += (amp or 25) * q
        elif typ == "slide":
            dx = float(an.get("dx", 0))
            dy = float(an.get("dy", 0))
            p = ease((t - at) / float(an.get("dur", 1.0)))
            x += dx * p
            y += dy * p
    m = translate(x, y)
    m = mat_mul(m, rotate(rot))
    return mat_mul(m, scale(s * k * flip, s * k))


# ---------------------------------------------------------------- sets
def draw_set(P, setspec, W, H, t, ctx):
    spec = {"name": setspec} if isinstance(setspec, str) else (setspec or {})
    name = spec.get("name", "day")
    ground = float(spec.get("ground", H * 0.74))
    skies = {"day": ("#7EC8F2", "#D6F0FF"), "sunset": ("#F08A5D", "#FBD38D"), "night": ("#0B1D3A", "#24426E"),
             "room": None, "plain": None, "space": ("#05060F", "#141A33")}
    top, bottom = skies.get(name) or (spec.get("wall", "#EFE6DA"), spec.get("wall", "#EFE6DA"))
    if name == "plain":
        top = bottom = ctx["bg"]
    top, bottom = rgb(spec.get("skyTop", top)), rgb(spec.get("skyBottom", bottom))
    # gradient sky (in screen space, ignoring camera, so it never shows an edge)
    grad = np.linspace(0, 1, P.img.height)[:, None]
    sky = (np.array(top)[None, None, :] * (1 - grad[..., None]) + np.array(bottom)[None, None, :] * grad[..., None])
    sky = np.broadcast_to(sky, (P.img.height, P.img.width, 3)).astype(np.uint8)
    P.img.paste(Image.fromarray(np.ascontiguousarray(sky)).convert("RGBA"), (0, 0))
    if name in ("night", "space"):
        for i in range(60):
            sx, sy = seed_of(f"x{i}") * W, seed_of(f"y{i}") * ground * 0.9
            tw = 2 + 1.5 * math.sin(t * 3 + i)
            P.ellipse(sx, sy, tw, tw, "#FFFFFF", outline=None)
    if name == "space":
        return
    if name == "room":
        P.rect(-2000, ground, W + 2000, H + 2000, spec.get("floor", "#B88A5A"), outline=None)
        P.rect(-2000, ground - 14, W + 2000, ground, shade(spec.get("floor", "#B88A5A"), 0.8), outline=None)
    elif name != "plain":
        g = spec.get("groundColor", "#6DBE5A" if name != "night" else "#2E5A3A")
        P.rect(-2000, ground, W + 2000, H + 2000, g, outline=None)
        P.rect(-2000, ground, W + 2000, ground + 16, shade(g, 0.85), outline=None)


# ---------------------------------------------------------------- scene
def actor_state(a, t):
    """position, facing and current action of an actor at local time t."""
    x, y = float(a.get("x", 540)), float(a.get("y", 1500))
    facing = a.get("facing", "right")
    act, params, act_t = a.get("act", "idle"), {}, t
    for step in sorted(a.get("do", []), key=lambda s: float(s.get("at", 0))):
        at = float(step.get("at", 0))
        if t < at:
            break
        act, params, act_t = step.get("act", "idle"), step, t - at
        if act == "walk" and "to" in step:
            dur = float(step.get("dur", 1.5))
            x0 = x
            x1 = float(step["to"])
            facing = "right" if x1 >= x0 else "left"
            p = min(1.0, (t - at) / dur)
            x = x0 + (x1 - x0) * p
            if p >= 1:
                act = step.get("then", "idle")
        if "facing" in step:
            facing = step["facing"]
        if "y" in step:
            y = float(step["y"])
        if step.get("fall"):
            y += 900 * (t - at) ** 2
    return x, y, facing, act, params, act_t


def render_scene(plan, root, sc, out_path, ss, voice_env, frame_at=None):
    W, H, fps = plan["format"]["width"], plan["format"]["height"], plan["format"]["fps"]
    st = plan.get("style", {})
    font = st.get("fontFile")
    font = os.path.join(root, font) if font and not os.path.isabs(font) else font
    font = font if font and os.path.exists(font) else next((f for f in FALLBACK_FONTS if os.path.exists(f)), None)
    ctx = {"root": root, "images": {}, "accent": st.get("accent", "#FFD23F"), "bg": st.get("background", "#11151C")}
    d = float(sc["end"]) - float(sc["start"])
    n = max(1, int(round(d * fps)))
    cam = sc.get("camera", {})

    def lerp_pair(v, p, default):
        if v is None:
            return default
        if isinstance(v, (int, float)):
            return float(v)
        return float(v[0]) + (float(v[1]) - float(v[0])) * p

    proc = None
    if frame_at is None:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        proc = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo",
                                 "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                                 "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", out_path],
                                stdin=subprocess.PIPE)
    frames = [int(round(frame_at * fps))] if frame_at is not None else range(n)
    layers = sorted(
        [("prop", pr) for pr in sc.get("props", [])] + [("actor", a) for a in sc.get("actors", [])],
        key=lambda kv: (float(kv[1].get("z", 0)), float(kv[1].get("y", 1500))))
    for f in frames:
        t = f / fps
        p = ease(t / d) if cam.get("ease", True) else t / d
        zoom = lerp_pair(cam.get("zoom"), p, 1.0)
        cx, cy = lerp_pair(cam.get("x"), p, W / 2), lerp_pair(cam.get("y"), p, H / 2)
        for sh in cam.get("shake", []):
            at, dur, amp = float(sh.get("at", 0)), float(sh.get("dur", 0.5)), float(sh.get("amp", 12))
            if at <= t <= at + dur:
                fade = 1 - (t - at) / dur
                cx += amp * fade * math.sin(t * 61)
                cy += amp * fade * math.cos(t * 47)
        img = Image.new("RGBA", (W * ss, H * ss))
        P = Painter(img, ss, font)
        world = mat_mul(translate(W / 2, H / 2), mat_mul(scale(zoom), translate(-cx, -cy)))
        P.push(world)
        draw_set(P, sc.get("set", "day"), W, H, t, ctx)
        for kind, obj in layers:
            if kind == "prop":
                P.push(prop_matrix(obj, t))
                draw_prop(P, obj, t, ctx)
                P.pop()
                continue
            copies = int(obj.get("repeat", 1))
            for c in range(copies):
                a = dict(obj)
                a["x"] = float(obj.get("x", 540)) + c * float(obj.get("spacing", 110))
                x, y, facing, act, params, act_t = actor_state(a, t)
                if params.get("act") == "walk" and "to" in params and c:
                    # the whole group walks together: shift the target by the same spacing
                    tgt = dict(params)
                    tgt["to"] = float(params["to"]) + c * float(obj.get("spacing", 110))
                    a["do"] = [tgt if s is params else s for s in obj.get("do", [])]
                    x, y, facing, act, params, act_t = actor_state(a, t)
                phase = (c * float(obj.get("stagger", 0.0))) + seed_of(obj.get("id", "")) * 0.1
                pose = pose_for(act, act_t, phase, params)
                talk = 0.0
                if obj.get("talk") and voice_env is not None:
                    idx = int((float(sc["start"]) + t) * fps)
                    talk = float(voice_env[idx]) if 0 <= idx < len(voice_env) else 0.0
                elif act == "talk" and not obj.get("talk"):
                    talk = max(0.0, math.sin(act_t * 14)) * 0.7
                bseed = seed_of(f"{obj.get('id', '')}{c}")
                blink = ((t + bseed * 3.7) % 3.6) < 0.12
                P.push(translate(x, y))
                P.push(scale(float(obj.get("scale", 1)) * (-1 if facing == "left" else 1), float(obj.get("scale", 1))))
                draw_actor(P, obj.get("look", {}), pose, act_t, talk, blink, params.get("mood", obj.get("mood")))
                P.pop()
                P.pop()
        P.pop()
        frame = img.convert("RGB")
        if ss > 1:
            frame = frame.reduce(ss)
        if proc:
            proc.stdin.write(frame.tobytes())
        else:
            frame.save(out_path)
    if proc:
        proc.stdin.close()
        if proc.wait() != 0:
            sys.exit("ffmpeg failed while writing " + out_path)


def voice_envelope(path, fps):
    """loudness of the voice per video frame, 0..1, for lip-sync."""
    if not path or not os.path.exists(path):
        return None
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    hop = int(16000 / fps)
    nfr = len(a) // hop
    rms = np.sqrt(np.mean(a[:nfr * hop].reshape(nfr, hop) ** 2, axis=1)) if nfr else np.zeros(1)
    ref = np.percentile(rms[rms > 0.005], 90) if np.any(rms > 0.005) else 1.0
    env = np.clip(rms / max(ref, 1e-4), 0, 1)
    env[env < 0.12] = 0
    # a little smoothing so the mouth doesn't flicker
    return np.convolve(env, np.ones(2) / 2, mode="same")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--only", help="scene id")
    ap.add_argument("--frame", nargs=2, metavar=("SCENE", "SECONDS"), help="write one PNG frame and stop")
    ap.add_argument("--fast", action="store_true", help="no anti-aliasing (2-3x faster, jagged edges)")
    a = ap.parse_args()
    if np is None:
        sys.exit("needs Pillow and numpy: pip install pillow numpy")

    root = os.path.dirname(os.path.abspath(a.plan))
    plan = json.load(open(a.plan, encoding="utf-8"))
    fps = plan["format"]["fps"]
    env = voice_envelope(os.path.join(root, plan["audio"].get("voice", "")), fps)
    ss = 1 if a.fast else 2
    scenes = [s for s in plan["scenes"] if s.get("layout") == "stage"]
    if a.frame:
        sid, sec = a.frame
        sc = next((s for s in scenes if s.get("id") == sid), None)
        if not sc:
            sys.exit(f"no stage scene with id {sid}")
        out = os.path.join(root, "out", f"stage-{sid}-{sec}.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        render_scene(plan, root, sc, out, ss, env, frame_at=float(sec))
        print("wrote", os.path.relpath(out))
        return
    if a.only:
        scenes = [s for s in scenes if s.get("id") == a.only]
    if not scenes:
        sys.exit("no stage scenes to draw")
    for sc in scenes:
        rel = sc.get("clip") or f"assets/stage/{sc['id']}.mp4"
        render_scene(plan, root, sc, os.path.join(root, rel), ss, env)
        print(f"wrote {rel} ({float(sc['end']) - float(sc['start']):.2f} s)")


if __name__ == "__main__":
    main()
