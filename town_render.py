"""Render one day of the "YOU build this town" series as a 1080x1920 video.

Usage: python3 town_render.py spec.json out.mp4
A blocky, isometric town. Each day the top comment picks what gets built next.
Voice, music, captions and fonts come from render.py (the fighter series).
"""
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from render import F, make_voice, make_mix, words_timed, text_c, fit, W, H, FPS, SR

INK = "#1b1530"; WHITE = "#ffffff"; GOLD = "#ffd23f"; PINK = "#ff4fa3"; CYAN = "#46e5ff"
K = 2                                   # supersampling
TW, TH, ZH = 54, 27, 46                 # half tile width, half tile height, one block of height (px)
OX, OY = 540, 590                       # screen position of world corner (0, 0)
LOT = {"landmark": (1, 1), "fun": (5, 1), "secret": (7, 1), "home": (1, 5), "travel": (1, 7), "shop": (5, 7), "rescue": (7, 5)}
ORDER = ["shop", "rescue", "fun", "travel", "home", "theme", "secret", "landmark", "name"]   # slot revealed on day 2..10
THEMES = {
    "classic": dict(sky=("#4fc3ff", "#c9f1ff"), grass="#5fd35a", dirt="#9a6a43", road="#4b4f63", line="#ffffff", plot="#b9e07a",
                    tree="cube", glow=False, snow=False, water=None),
    "snow": dict(sky=("#9fc4e8", "#eef6ff"), grass="#f2f8ff", dirt="#8fa6bf", road="#6b7488", line="#ffffff", plot="#dfeaf7",
                 tree="pine", glow=False, snow=True, water=None),
    "beach": dict(sky=("#2fb7ff", "#fff1c1"), grass="#ffe08a", dirt="#d9a95b", road="#6d6f80", line="#ffffff", plot="#ffeab0",
                  tree="palm", glow=False, snow=False, water="#2fa8ff"),
    "neon": dict(sky=("#0b0626", "#2a1263"), grass="#252447", dirt="#151331", road="#101024", line="#ff4fa3", plot="#34305e",
                 tree="lamp", glow=True, snow=False, water=None),
    "candy": dict(sky=("#ffb3e6", "#fff0fa"), grass="#ff9fd2", dirt="#8a4b2e", road="#6b3a22", line="#fff3c4", plot="#ffc6e5",
                  tree="lolly", glow=False, snow=False, water=None),
}

def hx(c): c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
def shade(c, f):
    r, g, b = hx(c)
    if f >= 1: return "#%02x%02x%02x" % tuple(int(v + (255 - v) * (f - 1)) for v in (r, g, b))
    return "#%02x%02x%02x" % tuple(int(v * f) for v in (r, g, b))

# ---------------------------------------------------------------- isometric pen
class Iso:
    def __init__(s, img, theme, ox=OX, oy=OY, scale=1.0):
        s.img = img; s.d = ImageDraw.Draw(img); s.th = theme; s.ox, s.oy, s.sc = ox, oy, scale
    def pt(s, x, y, z=0):
        return ((s.ox + (x - y) * TW * s.sc) * K, (s.oy + (x + y) * TH * s.sc - z * ZH * s.sc) * K)
    def poly(s, pts, fill, ol=INK, w=2):
        q = [s.pt(*p) for p in pts]; s.d.polygon(q, fill=fill)
        if ol: s.d.line(q + [q[0]], fill=ol, width=max(1, int(w * K * s.sc)), joint="curve")
    def box(s, x, y, z, w, d, h, c, top=None, left=None, right=None, ol=INK, snow=True):
        tc = top or shade(c, 1.25)
        if s.th["snow"] and snow and h > .15: tc = "#ffffff"
        s.poly([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)], left or c, ol)
        s.poly([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)], right or shade(c, .78), ol)
        s.poly([(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)], tc, ol)
    def flat(s, x, y, w, d, c, z=0.0, ol=None):
        s.poly([(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)], c, ol)
    def lface(s, Y, x0, x1, z0, z1, c, ol=None):  # rectangle on a front-left face (plane y = Y)
        s.poly([(x0, Y, z0), (x1, Y, z0), (x1, Y, z1), (x0, Y, z1)], c, ol)
    def rface(s, X, y0, y1, z0, z1, c, ol=None):  # rectangle on a front-right face (plane x = X)
        s.poly([(X, y0, z0), (X, y1, z0), (X, y1, z1), (X, y0, z1)], c, ol)
    def gable(s, x, y, z, w, d, h, c):
        s.poly([(x, y, z), (x + w, y, z), (x + w, y + d / 2, z + h), (x, y + d / 2, z + h)], "#ffffff" if s.th["snow"] else shade(c, 1.2))
        s.poly([(x, y + d / 2, z + h), (x + w, y + d / 2, z + h), (x + w, y + d, z), (x, y + d, z)], c)
        s.poly([(x + w, y, z), (x + w, y + d, z), (x + w, y + d / 2, z + h)], shade(c, .7))
    def pyramid(s, x, y, z, w, d, h, c):
        a = (x + w / 2, y + d / 2, z + h)
        s.poly([(x, y + d, z), (x + w, y + d, z), a], c); s.poly([(x + w, y, z), (x + w, y + d, z), a], shade(c, .75))
    def windows(s, x, y, w, d, z0, z1, rows, cols=None, c=None):
        c = c or ("#ffe66d" if s.th["glow"] else "#bfe9ff")
        cols = cols or max(1, int(w * 1.6))
        for r in range(rows):
            za = z0 + (z1 - z0) * (r + .25) / rows; zb = za + (z1 - z0) * .5 / rows
            for i in range(cols):
                xa = x + w * (i + .25) / cols; s.lface(y + d, xa, xa + w * .5 / cols, za, zb, c)
            for i in range(max(1, int(d * 1.6))):
                n = max(1, int(d * 1.6)); ya = y + d * (i + .25) / n; s.rface(x + w, ya, ya + d * .5 / n, za, zb, shade(c, .85))
    def ell(s, x, y, z, rx, ry, c, ol=INK, w=2):
        cx, cy = s.pt(x, y, z); rx *= K * s.sc; ry *= K * s.sc
        s.d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=c, outline=ol, width=int(w * K) if ol else 0)
    def line(s, pts, c, w=4):
        s.d.line([s.pt(*p) for p in pts], fill=c, width=int(w * K * s.sc), joint="curve")
    def text(s, x, y, z, t, size, c=WHITE):
        s.d.text(s.pt(x, y, z), t, font=F("anton.woff", int(size * K * s.sc)), fill=c, anchor="mm", stroke_width=int(3 * K), stroke_fill=INK)

# ---------------------------------------------------------------- people
def avatar(P, x, y, shirt, pants="#2f3b8f", skin="#ffd166", hat=None, sz=1.0, z=0.0):
    u = sz
    P.box(x, y, z, .22 * u, .22 * u, .4 * u, pants, snow=False); P.box(x + .26 * u, y, z, .22 * u, .22 * u, .4 * u, pants, snow=False)
    P.box(x - .14 * u, y, z + .38 * u, .14 * u, .22 * u, .38 * u, skin, snow=False)
    P.box(x, y, z + .4 * u, .48 * u, .22 * u, .4 * u, shirt, snow=False)
    P.box(x + .48 * u, y, z + .38 * u, .14 * u, .22 * u, .38 * u, skin, snow=False)
    hz = z + .8 * u; P.box(x + .06 * u, y - .02 * u, hz, .36 * u, .28 * u, .32 * u, skin, snow=False)
    Y = y + .26 * u
    P.lface(Y, x + .13 * u, x + .19 * u, hz + .15 * u, hz + .23 * u, INK); P.lface(Y, x + .29 * u, x + .35 * u, hz + .15 * u, hz + .23 * u, INK)
    P.line([(x + .14 * u, Y, hz + .09 * u), (x + .24 * u, Y, hz + .06 * u), (x + .34 * u, Y, hz + .09 * u)], INK, 2 * sz)
    if hat == "top":
        P.box(x + .02 * u, y - .06 * u, hz + .32 * u, .44 * u, .36 * u, .05 * u, "#222222", snow=False)
        P.box(x + .1 * u, y + .0 * u, hz + .37 * u, .28 * u, .24 * u, .25 * u, "#222222", snow=False)
    elif hat == "cap":
        P.box(x + .04 * u, y - .04 * u, hz + .3 * u, .4 * u, .32 * u, .1 * u, shirt, snow=False)

def avatar_sprite(shirt, theme, hat=None):
    img = Image.new("RGBA", (120 * K, 160 * K), (0, 0, 0, 0)); P = Iso(img, theme, ox=60, oy=120)
    avatar(P, 0, 0, shirt, hat=hat, sz=1.15)
    return img.resize((120, 160), Image.LANCZOS)

# ---------------------------------------------------------------- scenery
def tree(P, x, y):
    t = P.th["tree"]
    if t == "cube":
        P.box(x + .38, y + .38, 0, .24, .24, .5, "#8a5a33"); P.box(x + .1, y + .1, .45, .8, .8, .75, "#2fb34a")
    elif t == "pine":
        P.box(x + .4, y + .4, 0, .2, .2, .35, "#7a5233")
        for i, s in enumerate((.9, .65, .4)):
            o = (1 - s) / 2; P.box(x + o, y + o, .3 + i * .38, s, s, .38, "#2e8b57")
    elif t == "palm":
        P.box(x + .42, y + .42, 0, .16, .16, 1.3, "#a8743d")
        tx, ty = P.pt(x + .5, y + .5, 1.35)
        for a in range(0, 360, 60):
            ex, ey = tx + math.cos(math.radians(a)) * 55 * K, ty + math.sin(math.radians(a)) * 22 * K + 12 * K
            P.d.line([(tx, ty), ((tx + ex) / 2, min(ty, ey) - 14 * K), (ex, ey)], fill="#2fb34a", width=12 * K, joint="curve")
        P.ell(x + .5, y + .5, 1.35, 9, 9, "#7a4b22")
    elif t == "lamp":
        P.box(x + .45, y + .45, 0, .1, .1, 1.4, "#3a3a5a")
        cx, cy = P.pt(x + .5, y + .5, 1.45)
        P.d.ellipse((cx - 26 * K, cy - 26 * K, cx + 26 * K, cy + 26 * K), fill=(255, 79, 163, 90))
        P.ell(x + .5, y + .5, 1.45, 11, 11, "#ff9ad1")
    elif t == "lolly":
        P.box(x + .46, y + .46, 0, .08, .08, 1.1, "#ffffff")
        P.ell(x + .5, y + .5, 1.3, 26, 26, "#ff4fa3", w=3); P.ell(x + .5, y + .5, 1.3, 15, 15, "#ffd23f", ol=None); P.ell(x + .5, y + .5, 1.3, 6, 6, "#46e5ff", ol=None)

def crate(P, lx, ly):
    P.box(lx + .55, ly + .55, 0, .9, .9, .9, "#c98b4a", snow=False)
    P.line([(lx + .55, ly + 1.45, 0), (lx + 1.45, ly + 1.45, .9)], "#8a5a2b", 3); P.line([(lx + 1.45, ly + .55, 0), (lx + 1.45, ly + 1.45, .9)], "#8a5a2b", 3)
    P.text(lx + 1, ly + 1, 1.7, "?", 70, GOLD)

# ---------------------------------------------------------------- buildings (each fills a 2x2 lot at x, y)
def shop_base(P, x, y, wall, roof, awn):
    P.box(x + .2, y + .2, 0, 1.6, 1.6, 1.4, wall)
    P.lface(y + 1.8, x + .35, x + .75, 0, .8, "#6b3f22"); P.lface(y + 1.8, x + 1.0, x + 1.65, .35, .85, "#bfe9ff" if not P.th["glow"] else "#ffe66d", INK)
    for i in range(6):
        P.poly([(x + .2 + i * .27, y + 1.8, 1.05), (x + .2 + (i + 1) * .27, y + 1.8, 1.05), (x + .2 + (i + 1) * .27, y + 2.05, .85), (x + .2 + i * .27, y + 2.05, .85)],
               awn if i % 2 == 0 else "#ffffff", INK)
    P.box(x + .1, y + .1, 1.4, 1.8, 1.8, .18, roof)

def b_pizza(P, x, y):
    shop_base(P, x, y, "#ffe0a3", "#e63946", "#e63946")
    a, b_, c = P.pt(x + 1, y + 1, 1.7), P.pt(x + .4, y + 1, 2.9), P.pt(x + 1.6, y + 1, 2.9)
    P.d.polygon([a, b_, c], fill="#ffc94a", outline=INK, width=3 * K); P.d.line([b_, c], fill="#c77d2e", width=14 * K)
    for dx, dz in ((.85, 2.5), (1.15, 2.6), (1.0, 2.2)): P.ell(x + dx, y + 1, dz, 9, 9, "#d62828", ol=None)
    P.text(x + 1, y + 1.95, .55, "PIZZA", 26)

def b_burger(P, x, y):
    shop_base(P, x, y, "#ff9b47", "#7a3b16", "#ffd23f")
    for z, rx, ry, c in ((1.75, 52, 16, "#e8a33d"), (1.95, 56, 12, "#7a3b16"), (2.12, 58, 8, "#5fd35a"), (2.35, 52, 26, "#f4b340")):
        P.ell(x + 1, y + 1, z, rx, ry, c)
    P.text(x + 1, y + 1.95, .55, "BURGERS", 22)

def b_ice(P, x, y):
    shop_base(P, x, y, "#ffd1ec", "#46c8ff", "#ff6fb5")
    a, b_, c = P.pt(x + 1, y + 1, 1.65), P.pt(x + .7, y + 1, 2.5), P.pt(x + 1.3, y + 1, 2.5)
    P.d.polygon([a, b_, c], fill="#f0b35e", outline=INK, width=3 * K)
    P.ell(x + 1, y + 1, 2.65, 30, 30, "#ff8fc8"); P.ell(x + 1, y + 1, 3.15, 24, 24, "#fff3c4"); P.ell(x + 1, y + 1, 3.55, 9, 9, "#e63946")
    P.text(x + 1, y + 1.95, .55, "ICE CREAM", 20)

def b_toys(P, x, y):
    shop_base(P, x, y, "#8f7bff", "#ffd23f", "#46e5ff")
    P.box(x + .4, y + .4, 1.58, .55, .55, .55, "#e63946"); P.box(x + 1.05, y + .5, 1.58, .5, .5, .5, "#2fb7ff"); P.box(x + .7, y + .5, 2.13, .5, .5, .5, "#5fd35a")
    P.text(x + 1, y + 1.95, .55, "TOYS", 26)

def b_fire(P, x, y):
    P.box(x + .2, y + .2, 0, .6, .6, 3.0, "#c1272d"); P.box(x + .1, y + .1, 3.0, .8, .8, .2, "#7a1418")
    P.box(x + .2, y + .8, 0, 1.6, 1.0, 1.7, "#e63946"); P.box(x + .15, y + .75, 1.7, 1.7, 1.1, .15, "#7a1418")
    for a in (.35, 1.05): P.lface(y + 1.8, x + a, x + a + .6, 0, 1.1, "#f2f2f2", INK)
    P.box(x + .8, y + .2, 0, 1.0, .6, 1.2, "#e63946")
    P.text(x + 1, y + 1.8, 1.45, "FIRE", 26)

def b_police(P, x, y):
    P.box(x + .2, y + .2, 0, 1.6, 1.6, 1.8, "#3a5bd9"); P.windows(x + .2, y + .2, 1.6, 1.6, .9, 1.7, 1)
    P.lface(y + 1.8, x + .75, x + 1.25, 0, .75, "#1b2a6b", INK); P.box(x + .1, y + .1, 1.8, 1.8, 1.8, .15, "#1b2a6b")
    P.box(x + .7, y + .8, 1.95, .3, .3, .25, "#e63946", snow=False); P.box(x + 1.0, y + .8, 1.95, .3, .3, .25, "#2fb7ff", snow=False)
    P.text(x + 1, y + 1.85, 1.55, "POLICE", 22)

def b_hospital(P, x, y):
    P.box(x + .2, y + .2, 0, 1.6, 1.6, 2.6, "#f6f7fb"); P.windows(x + .2, y + .2, 1.6, 1.6, .9, 2.5, 2)
    P.lface(y + 1.8, x + .7, x + 1.3, 0, .7, "#7fd3ff", INK)
    P.box(x + .85, y + .5, 2.6, .3, 1.0, .12, "#e63946", snow=False); P.box(x + .5, y + .85, 2.6, 1.0, .3, .12, "#e63946", snow=False)
    P.text(x + 1, y + 1.85, .95, "HOSPITAL", 20, "#e63946")

def b_hero(P, x, y):
    P.box(x + .3, y + .3, 0, 1.4, 1.4, 3.3, "#4b2bb8"); P.windows(x + .3, y + .3, 1.4, 1.4, .3, 3.0, 4, 2, "#46e5ff")
    P.pyramid(x + .3, y + .3, 3.3, 1.4, 1.4, .8, "#ffd23f")
    P.ell(x + 1, y + 1.7, 2.0, 34, 34, "#ffd23f"); P.text(x + 1, y + 1.7, 2.0, "HQ", 30, "#ffffff")

def b_skate(P, x, y):
    P.flat(x + .05, y + .05, 1.9, 1.9, "#b8bcc8", .02, INK)
    P.box(x + .1, y + .1, 0, 1.8, .45, .7, "#9aa0b4"); P.box(x + .1, y + .55, 0, .45, 1.35, .45, "#9aa0b4")
    P.poly([(x + .55, y + .55, .45), (x + 1.0, y + .55, 0), (x + 1.0, y + 1.9, 0), (x + .55, y + 1.9, .45)], "#c9cdd9", INK)
    P.box(x + 1.2, y + 1.1, 0, .6, .5, .3, "#ff4fa3")
    avatar(P, x + 1.3, y + .9, "#ffd23f", hat="cap", sz=.7, z=.3)
    P.text(x + 1, y + 2.05, .2, "SKATE", 24)

def b_water(P, x, y):
    P.flat(x + .05, y + .05, 1.9, 1.9, "#f2f2f2", .02, INK); P.flat(x + .5, y + .5, 1.35, 1.35, "#2fb7ff", .04, INK)
    P.box(x + .15, y + .15, 0, .4, .4, 2.6, "#ffd23f")
    P.line([(x + .5, y + .45, 2.55), (x + 1.4, y + .4, 2.1), (x + 1.5, y + 1.2, 1.4), (x + .7, y + 1.3, .8), (x + 1.0, y + 1.6, .1)], "#ff4fa3", 14)
    P.line([(x + .5, y + .45, 2.55), (x + 1.4, y + .4, 2.1), (x + 1.5, y + 1.2, 1.4), (x + .7, y + 1.3, .8), (x + 1.0, y + 1.6, .1)], "#ff9ad1", 6)
    P.text(x + 1.2, y + 2.05, .2, "SPLASH!", 22)

def b_arcade(P, x, y):
    P.box(x + .2, y + .2, 0, 1.6, 1.6, 1.8, "#1d1540")
    for i, c in enumerate(("#ff4fa3", "#46e5ff", "#ffd23f")):
        z = .5 + i * .4; P.lface(y + 1.8, x + .2, x + 1.8, z, z + .12, c); P.rface(x + 1.8, y + .2, y + 1.8, z, z + .12, c)
    P.lface(y + 1.8, x + .8, x + 1.2, 0, .45, "#ff4fa3", INK); P.box(x + .1, y + .1, 1.8, 1.8, 1.8, .15, "#ff4fa3")
    P.text(x + 1, y + 1.0, 2.5, "ARCADE", 30, "#46e5ff")

def b_haunted(P, x, y):
    P.box(x + .2, y + .3, 0, 1.4, 1.4, 1.5, "#5b5470"); P.gable(x + .1, y + .2, 1.5, 1.6, 1.6, .8, "#2c2638")
    P.box(x + 1.35, y + 1.25, 0, .5, .5, 2.6, "#4a4360"); P.pyramid(x + 1.3, y + 1.2, 2.6, .6, .6, .7, "#2c2638")
    for a in (.4, 1.0): P.lface(y + 1.7, x + a, x + a + .3, .7, 1.1, "#ffe66d", INK)
    gx, gy = P.pt(x + .3, y + 1.9, 2.4)
    P.d.ellipse((gx - 22 * K, gy - 28 * K, gx + 22 * K, gy + 22 * K), fill="#f4eeff", outline=INK, width=3 * K)
    P.d.rectangle((gx - 22 * K, gy, gx + 22 * K, gy + 22 * K), fill="#f4eeff")
    for e in (-8, 8): P.d.ellipse((gx + e * K - 4 * K, gy - 10 * K, gx + e * K + 4 * K, gy), fill=INK)

def b_train(P, x, y):
    P.flat(x, y + 1.3, 2, .6, "#6b5a4a", .02); P.line([(x, y + 1.45, .04), (x + 2, y + 1.45, .04)], "#cfcfcf", 3); P.line([(x, y + 1.75, .04), (x + 2, y + 1.75, .04)], "#cfcfcf", 3)
    P.box(x + .2, y + .2, 0, 1.6, .9, 1.1, "#e9d8b4"); P.gable(x + .1, y + .1, 1.1, 1.8, 1.1, .6, "#2f6f4f")
    P.lface(y + 1.1, x + .8, x + 1.2, 0, .7, "#6b3f22", INK)
    P.box(x + .05, y + 1.35, .05, .8, .5, .6, "#e63946"); P.box(x + .9, y + 1.35, .05, .8, .5, .55, "#ffd23f"); P.box(x + .2, y + 1.45, .65, .2, .2, .3, "#333333")
    P.text(x + 1, y + .65, 2.05, "STATION", 22)

def b_heli(P, x, y):
    P.box(x + .1, y + .1, 0, 1.8, 1.8, .25, "#7a7f93"); P.ell(x + 1, y + 1, .27, 70, 35, "#f5c518", ol=None); P.ell(x + 1, y + 1, .27, 60, 30, "#7a7f93", ol=None)
    P.text(x + 1, y + 1, .27, "H", 34, "#ffffff")
    P.box(x + .75, y + .7, .25, .6, .45, .4, "#e63946"); P.box(x + 1.35, y + .85, .45, .6, .12, .12, "#e63946")
    P.line([(x + .3, y + .5, .8), (x + 1.75, y + 1.3, .8)], INK, 5); P.line([(x + 1.5, y + .4, .8), (x + .55, y + 1.4, .8)], INK, 5)
    P.text(x + 1, y + 1.95, 1.2, "HELIPAD", 22)

def b_dock(P, x, y):
    P.flat(x, y, 2, 2, "#2fa8ff", .01, INK)
    for i in range(5): P.box(x + .1 + i * .18, y + .1, .05, .16, 1.0, .12, "#a8743d", snow=False)
    P.box(x + .9, y + 1.0, .02, 1.0, .5, .25, "#ffffff", snow=False); P.box(x + .95, y + 1.05, .27, .9, .4, .05, "#a8743d", snow=False)
    a, b_, c = P.pt(x + 1.4, y + 1.25, .35), P.pt(x + 1.4, y + 1.25, 1.6), P.pt(x + 1.8, y + 1.25, .4)
    P.d.polygon([a, b_, c], fill="#ff4fa3", outline=INK, width=3 * K)
    P.text(x + .55, y + .6, 1.0, "DOCK", 26)

def b_race(P, x, y):
    P.flat(x + .02, y + .02, 1.96, 1.96, "#3fae4a", .01)
    pts = [(x + 1 + .85 * math.cos(a), y + 1 + .85 * math.sin(a), .02) for a in np.linspace(0, 2 * math.pi, 40)]
    P.poly(pts, "#333744", INK); pts2 = [(x + 1 + .45 * math.cos(a), y + 1 + .45 * math.sin(a), .03) for a in np.linspace(0, 2 * math.pi, 40)]
    P.poly(pts2, "#3fae4a", INK)
    P.box(x + .25, y + 1.0, .03, .35, .22, .18, "#e63946"); P.box(x + 1.2, y + 1.65, .03, .35, .22, .18, "#2fb7ff")
    P.box(x + 1.85, y + .9, 0, .05, .05, 1.1, "#ffffff")
    fx, fy = P.pt(x + 1.88, y + .92, 1.05)
    for i in range(3):
        for j in range(2):
            P.d.rectangle((fx + i * 10 * K, fy + j * 10 * K, fx + (i + 1) * 10 * K, fy + (j + 1) * 10 * K), fill=INK if (i + j) % 2 else "#ffffff")
    P.text(x + 1, y + 1, 1.1, "RACE", 28)

def b_mansion(P, x, y):
    P.box(x + .1, y + .3, 0, 1.8, 1.3, 1.5, "#fff7e6"); P.gable(x, y + .2, 1.5, 2.0, 1.5, .7, "#264d8c")
    P.windows(x + .1, y + .3, 1.8, 1.3, .2, 1.4, 2, 4)
    for a in (.55, .85, 1.15, 1.45): P.box(x + a, y + 1.65, 0, .1, .1, 1.45, "#ffffff")
    P.lface(y + 1.6, x + .9, x + 1.1, 0, .6, "#6b3f22", INK)
    P.text(x + 1, y + 1, 2.7, "MANSION", 22)

def b_tree(P, x, y):
    P.box(x + .75, y + .75, 0, .5, .5, 2.2, "#8a5a33")
    P.box(x + .1, y + .1, 2.6, 1.8, 1.8, .9, "#2fb34a"); P.box(x + .4, y + .4, 3.5, 1.2, 1.2, .6, "#3fcf5a")
    P.box(x + .35, y + .7, 1.6, 1.1, .9, .2, "#a8743d"); P.box(x + .5, y + .8, 1.8, .8, .7, .7, "#d99a52"); P.gable(x + .45, y + .75, 2.5, .9, .8, .1, "#a8743d")
    P.lface(y + 1.5, x + .8, x + 1.1, 1.85, 2.3, "#6b3f22")
    for i in range(6): P.line([(x + .45, y + 1.65, i * .27), (x + .7, y + 1.65, i * .27)], "#a8743d", 4)
    P.line([(x + .45, y + 1.65, 0), (x + .45, y + 1.65, 1.6)], "#a8743d", 4); P.line([(x + .7, y + 1.65, 0), (x + .7, y + 1.65, 1.6)], "#a8743d", 4)

def b_castle(P, x, y):
    g = "#a7adbf"; P.box(x + .3, y + .3, 0, 1.4, 1.4, 1.3, g)
    for cx, cy in ((.1, .1), (1.4, .1), (.1, 1.4), (1.4, 1.4)):
        P.box(x + cx, y + cy, 0, .5, .5, 2.0, shade(g, .95)); P.pyramid(x + cx - .05, y + cy - .05, 2.0, .6, .6, .6, "#3a5bd9")
    P.box(x + .7, y + .7, 1.3, .6, .6, 1.3, g); P.pyramid(x + .65, y + .65, 2.6, .7, .7, .8, "#e63946")
    P.lface(y + 1.7, x + .8, x + 1.2, 0, .6, "#6b3f22", INK)
    fx, fy = P.pt(x + 1, y + 1, 3.4); P.d.line([(fx, fy), (fx, fy - 40 * K)], fill=INK, width=3 * K); P.d.polygon([(fx, fy - 40 * K), (fx + 30 * K, fy - 32 * K), (fx, fy - 24 * K)], fill="#ffd23f", outline=INK)

def b_sky(P, x, y):
    P.box(x + .35, y + .35, 0, 1.3, 1.3, 5.4, "#4aa3df", top="#9fd6ff"); P.windows(x + .35, y + .35, 1.3, 1.3, .3, 5.2, 9, 3, "#d9f2ff" if not P.th["glow"] else "#ffe66d")
    P.box(x + .85, y + .85, 5.4, .1, .1, .6, "#cccccc"); P.ell(x + .9, y + .9, 6.05, 6, 6, "#e63946")
    P.text(x + 1, y + 1.65, .45, "PENTHOUSE", 18)

def b_volcano(P, x, y):
    for i, s in enumerate((2.0, 1.6, 1.2, .85)):
        o = (2 - s) / 2; P.box(x + o, y + o, i * .55, s, s, .55, "#7a4b2e" if i % 2 == 0 else "#6a3f25", snow=False)
    P.flat(x + .7, y + .7, .6, .6, "#ff6a00", 2.21); P.flat(x + .8, y + .8, .4, .4, "#ffd23f", 2.22)
    P.poly([(x + .75, y + 1.3, 2.2), (x + .95, y + 1.3, 2.2), (x + .95, y + 1.6, 1.4), (x + .85, y + 1.8, .9), (x + .75, y + 1.8, .9)], "#ff6a00", None)
    for i, (dx, dz, r) in enumerate(((1.0, 2.9, 22), (.8, 3.4, 28), (1.1, 3.95, 34))): P.ell(x + dx, y + dx, dz, r, r * .8, "#8d8a99", ol=None)

def b_ufo(P, x, y):
    P.ell(x + 1, y + 1, 0, 95, 45, "#4d3b2a", ol=None); P.ell(x + 1, y + 1, 0, 70, 32, "#2a1f16", ol=None)
    cx, cy = P.pt(x + 1, y + 1, .5)
    tilt = Image.new("RGBA", (260 * K, 160 * K), (0, 0, 0, 0)); d = ImageDraw.Draw(tilt)
    d.ellipse((40 * K, 30 * K, 120 * K + 100 * K, 110 * K), fill="#7dff8a", outline=INK, width=3 * K)
    d.ellipse((10 * K, 70 * K, 250 * K, 125 * K), fill="#b8bcc8", outline=INK, width=3 * K)
    for i in range(5): d.ellipse(((40 + i * 42) * K, 92 * K, (52 + i * 42) * K, 104 * K), fill="#ffd23f")
    tilt = tilt.rotate(-18, resample=Image.BICUBIC, expand=False)
    P.img.alpha_composite(tilt, (int(cx - 130 * K), int(cy - 100 * K)))
    P.text(x + 1, y + 1.9, .3, "UFO!", 26, "#7dff8a")

def b_mine(P, x, y):
    for i, s in enumerate((2.0, 1.5, 1.0)):
        o = (2 - s) / 2; P.box(x + o, y + o * .6, i * .55, s, s, .55, "#8b8fa3", snow=True)
    P.lface(y + 1.8, x + .75, x + 1.25, 0, .55, "#1a1428", INK)
    P.box(x + .65, y + 1.75, .5, .7, .1, .1, "#a8743d"); P.box(x + 1.3, y + 1.8, 0, .35, .2, .2, "#555a6b")
    for dx in (1.35, 1.48): P.box(x + dx, y + 1.82, .2, .1, .1, .1, "#ffd23f", snow=False)
    P.text(x + 1, y + 1, 2.2, "GOLD", 28, GOLD)

def b_robot(P, x, y):
    m = "#c7cde6"
    P.box(x + .45, y + .7, 0, .4, .5, 1.3, m); P.box(x + 1.15, y + .7, 0, .4, .5, 1.3, m)
    P.box(x + .3, y + .6, 1.3, 1.4, .7, 1.4, "#e63946"); P.lface(y + 1.3, x + .8, x + 1.2, 1.75, 2.15, "#46e5ff", INK)
    P.box(x + .0, y + .65, 1.3, .3, .6, 1.3, m); P.box(x + 1.7, y + .65, 1.3, .3, .6, 1.3, m)
    P.box(x + .6, y + .65, 2.7, .8, .6, .7, m); P.lface(y + 1.25, x + .7, x + .9, 3.05, 3.2, "#ffd23f"); P.lface(y + 1.25, x + 1.1, x + 1.3, 3.05, 3.2, "#ffd23f")
    P.box(x + .97, y + .9, 3.4, .06, .06, .4, INK); P.ell(x + 1.0, y + .93, 3.85, 8, 8, "#ff4fa3")

def b_wheel(P, x, y):
    P.box(x + .3, y + .6, 0, 1.4, .8, .3, "#7a7f93")
    cx, cy = P.pt(x + 1, y + 1, 2.4); R = 120 * K
    P.d.line([P.pt(x + .5, y + 1, .3), (cx, cy), P.pt(x + 1.5, y + 1, .3)], fill="#555a6b", width=8 * K)
    P.d.ellipse((cx - R, cy - R, cx + R, cy + R), outline="#ffffff", width=8 * K)
    for i in range(8):
        a = i * math.pi / 4; ex, ey = cx + math.cos(a) * R, cy + math.sin(a) * R
        P.d.line([(cx, cy), (ex, ey)], fill="#ffffff", width=4 * K)
        c = ("#e63946", "#ffd23f", "#2fb7ff", "#5fd35a")[i % 4]
        P.d.rounded_rectangle((ex - 16 * K, ey, ex + 16 * K, ey + 26 * K), 6 * K, fill=c, outline=INK, width=3 * K)
    P.d.ellipse((cx - 14 * K, cy - 14 * K, cx + 14 * K, cy + 14 * K), fill="#ff4fa3", outline=INK, width=3 * K)

def b_statue(P, x, y):
    P.box(x + .4, y + .4, 0, 1.2, 1.2, .6, "#d8d2c4")
    avatar(P, x + .6, y + .75, GOLD, pants="#e0b32a", skin="#ffe27a", hat="top", sz=2.6, z=.6)

def b_clock(P, x, y):
    P.box(x + .5, y + .5, 0, 1.0, 1.0, 4.2, "#b5553c"); P.box(x + .4, y + .4, 4.2, 1.2, 1.2, .2, "#7a3423"); P.pyramid(x + .4, y + .4, 4.4, 1.2, 1.2, 1.2, "#2f6f4f")
    cx, cy = P.pt(x + 1, y + 1.5, 3.5)
    P.d.ellipse((cx - 30 * K, cy - 34 * K, cx + 30 * K, cy + 26 * K), fill="#fff7e6", outline=INK, width=3 * K)
    P.d.line([(cx, cy - 4 * K), (cx, cy - 26 * K)], fill=INK, width=4 * K); P.d.line([(cx, cy - 4 * K), (cx + 16 * K, cy + 2 * K)], fill=INK, width=4 * K)
    P.windows(x + .5, y + .5, 1.0, 1.0, .5, 2.6, 3, 1)

def b_light(P, x, y):
    P.box(x + .2, y + .2, 0, 1.6, 1.6, .4, "#8b8fa3")
    for i in range(6):
        s = 1.0 - i * .07; o = (2 - s) / 2; P.box(x + o, y + o, .4 + i * .6, s, s, .6, "#e63946" if i % 2 == 0 else "#ffffff")
    P.box(x + .7, y + .7, 4.0, .6, .6, .5, "#ffe66d", snow=False); P.pyramid(x + .65, y + .65, 4.5, .7, .7, .5, "#e63946")
    cx, cy = P.pt(x + 1, y + 1, 4.25); g = Image.new("RGBA", P.img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.polygon([(cx, cy), (cx - 360 * K, cy - 90 * K), (cx - 360 * K, cy + 40 * K)], fill=(255, 238, 120, 120)); P.img.alpha_composite(g)

BUILD = {"pizza": b_pizza, "burger": b_burger, "icecream": b_ice, "toys": b_toys, "fire": b_fire, "police": b_police, "hospital": b_hospital, "hero": b_hero,
         "skate": b_skate, "waterpark": b_water, "arcade": b_arcade, "haunted": b_haunted, "train": b_train, "helipad": b_heli, "dock": b_dock, "race": b_race,
         "mansion": b_mansion, "treehouse": b_tree, "castle": b_castle, "skyscraper": b_sky, "volcano": b_volcano, "ufo": b_ufo, "goldmine": b_mine, "robot": b_robot,
         "ferris": b_wheel, "statue": b_statue, "clock": b_clock, "lighthouse": b_light}
STATS = {"pizza": (15, 0, 0, 10), "burger": (15, 0, 0, 10), "icecream": (20, 0, 0, 10), "toys": (25, 0, 0, 5),
         "fire": (0, 30, 5, 5), "police": (0, 30, 5, 5), "hospital": (0, 35, 0, 5), "hero": (5, 30, 5, 15),
         "skate": (30, 0, 0, 10), "waterpark": (35, 0, 0, 5), "arcade": (30, 0, 0, 10), "haunted": (25, 0, 0, 15),
         "train": (0, 0, 35, 5), "helipad": (0, 5, 30, 10), "dock": (5, 0, 30, 10), "race": (15, 0, 25, 10),
         "mansion": (0, 0, 0, 25), "treehouse": (10, 0, 0, 20), "castle": (0, 10, 0, 25), "skyscraper": (0, 0, 5, 25),
         "volcano": (10, 0, 0, 15), "ufo": (15, 0, 0, 15), "goldmine": (5, 0, 0, 15), "robot": (10, 15, 0, 10),
         "ferris": (15, 0, 0, 15), "statue": (0, 0, 0, 25), "clock": (0, 5, 0, 20), "lighthouse": (0, 10, 5, 15)}
THEME_STYLE = {"classic": 0, "snow": 10, "beach": 10, "neon": 15, "candy": 10}

def stats(town):
    s = [0, 0, 0, 0]
    for slot in ORDER:
        v = town.get(slot)
        if slot in LOT and v: s = [a + b for a, b in zip(s, STATS[v])]
    if town.get("theme"): s[3] += THEME_STYLE[town["theme"]]
    if town.get("name"): s = [a + 5 for a in s]
    return [min(100, int(v * 1.4)) for v in s]

# ---------------------------------------------------------------- town image
def town_img(town, crate_slot=None, skip=None):
    th = THEMES[town.get("theme") or "classic"]
    img = Image.new("RGBA", (W * K, 1200 * K), (0, 0, 0, 0)); P = Iso(img, th)
    if th["water"]:
        P.flat(-1.5, -1.5, 12, 12, th["water"], -.45)
        for i in range(-1, 11, 2): P.line([(i, 10.2, -.45), (i + .6, 10.2, -.45)], "#bfe9ff", 3); P.line([(10.2, i, -.45), (10.2, i + .6, -.45)], "#bfe9ff", 3)
    P.box(0, 0, -.45, 9, 9, .45, th["grass"], top=th["grass"], left=th["dirt"], right=shade(th["dirt"], .8), snow=False)
    P.flat(4, 0, 1, 9, th["road"], .01); P.flat(0, 4, 9, 1, th["road"], .01)
    for i in range(9):
        if i != 4:
            P.flat(4.45, i + .3, .1, .4, th["line"], .02); P.flat(i + .3, 4.45, .4, .1, th["line"], .02)
    if th["glow"]:
        P.line([(4, 0, .02), (4, 9, .02)], "#46e5ff", 3); P.line([(5, 0, .02), (5, 9, .02)], "#46e5ff", 3)
        P.line([(0, 4, .02), (9, 4, .02)], "#46e5ff", 3); P.line([(0, 5, .02), (9, 5, .02)], "#46e5ff", 3)
    items = []
    for slot, (lx, ly) in LOT.items():
        P.flat(lx + .05, ly + .05, 1.9, 1.9, th["plot"], .015)
        v = town.get(slot)
        if v and slot != skip: items.append((lx + ly + 2, lambda lx=lx, ly=ly, v=v: BUILD[v](P, lx, ly)))
        elif slot == crate_slot: items.append((lx + ly + 2, lambda lx=lx, ly=ly: crate(P, lx, ly)))
    for tx, ty in ((0, 0), (3, 0), (0, 3), (3, 3), (5, 3), (8, 3), (8, 0), (3, 5), (3, 8), (5, 5), (8, 8), (6, 5)):
        if not any(lx <= tx < lx + 2 and ly <= ty < ly + 2 for lx, ly in LOT.values()): items.append((tx + ty + 1, lambda tx=tx, ty=ty: tree(P, tx, ty)))
    items.append((9.4, lambda: avatar(P, 4.25, 4.35, "#ff4fa3", hat="top", sz=1.1)))
    for _, fn in sorted(items, key=lambda t: t[0]): fn()
    if town.get("name"):
        sx, sy = P.pt(8.6, 8.6, 1.6); fnt = F("anton.woff", 44 * K); t = f"WELCOME TO {town['name'].upper()}"
        w = P.d.textlength(t, font=fnt) + 50 * K
        P.d.line([(sx - w / 2 + 30 * K, sy), (sx - w / 2 + 30 * K, sy + 120 * K)], fill="#6b3f22", width=8 * K)
        P.d.line([(sx + w / 2 - 30 * K, sy), (sx + w / 2 - 30 * K, sy + 120 * K)], fill="#6b3f22", width=8 * K)
        P.d.rounded_rectangle((sx - w / 2, sy - 40 * K, sx + w / 2, sy + 40 * K), 14 * K, fill="#ffd23f", outline=INK, width=4 * K)
        P.d.text((sx, sy), t, font=fnt, fill=INK, anchor="mm")
    return img.resize((W, 1200), Image.LANCZOS)

def building_sprite(town, slot):
    th = THEMES[town.get("theme") or "classic"]; lx, ly = LOT[slot]
    img = Image.new("RGBA", (W * K, 1200 * K), (0, 0, 0, 0)); BUILD[town[slot]](Iso(img, th), lx, ly)
    return img.resize((W, 1200), Image.LANCZOS)

def sky(theme):
    th = THEMES[theme]; a, b = hx(th["sky"][0]), hx(th["sky"][1])
    img = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(img)
    for y in range(H):
        t = min(1, y / 1300); d.line([(0, y), (W, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    rng = np.random.default_rng(3)
    if th["glow"]:
        for _ in range(120):
            x, y = rng.uniform(0, W), rng.uniform(0, 1100); r = rng.uniform(1, 3); d.ellipse((x - r, y - r, x + r, y + r), fill="#ffffff")
    else:
        for cx, cy, s in ((180, 520, 1.0), (860, 430, .8), (620, 640, .6)):
            for dx, dy, r in ((0, 0, 50), (55, -20, 60), (115, 0, 48), (60, 18, 50)):
                d.ellipse((cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s), fill=(255, 255, 255, 230))
    return img

# ---------------------------------------------------------------- render
def render(spec, out):
    town = spec["town"]; slot = spec["reveal"]["slot"]; nxt = spec.get("next_slot")
    before = dict(town)
    if slot: before[slot] = None
    if slot == "theme": before["theme"] = None
    theme_b, theme_a = before.get("theme") or "classic", town.get("theme") or "classic"
    T_before = town_img(before, crate_slot=slot if slot in LOT else (nxt if not slot else None))
    T_after = town_img(town, crate_slot=None)
    T_next = town_img(town, crate_slot=nxt if nxt in LOT else None)
    T_skip = town_img(town, skip=slot) if slot in LOT else None
    sprite = building_sprite(town, slot) if slot in LOT else None
    SKY_b, SKY_a = sky(theme_b), sky(theme_a)
    walkers = [(avatar_sprite(c, THEMES[theme_a]), p, sp) for c, p, sp in (("#46e5ff", 0, .35), ("#ffd23f", .4, .28), ("#5fd35a", .75, .32))]
    voice, segs = make_voice(spec)
    t_rev = next((s["t0"] for s in segs if s.get("reveal")), None)
    t_opt = next((s["t0"] for s in segs if s.get("options")), 1e9)
    ol = next((s for s in segs if s.get("optlist")), None)
    total = len(voice) / SR + 1.6
    mix = make_mix(voice, total, t_rev)
    wav = out + ".wav"; import soundfile as sf; sf.write(wav, mix, SR)
    caps = words_timed(segs)
    st_b, st_a = stats(before), stats(town)
    fL = F("chakra-bold.woff", 40); fS = F("chakra-bold.woff", 46)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                           "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    snow = np.random.default_rng(5).uniform(0, 1, (90, 3))
    conf = np.random.default_rng(6).uniform(0, 1, (140, 4))
    N = int(total * FPS)
    for i in range(N):
        t = i / FPS; revealed = t_rev is not None and t >= t_rev and not spec.get("mystery")
        th_now = theme_a if revealed else theme_b
        fr = (SKY_a if revealed else SKY_b).copy(); d = ImageDraw.Draw(fr)
        zoom = 1 + .05 * t / total
        if not revealed: T = T_before
        elif t >= t_opt: T = T_next
        else: T = T_after
        drop = None
        if revealed and sprite is not None and t - t_rev < .45:
            T = T_skip; ph = (t - t_rev) / .45; drop = -700 * (1 - ph) ** 2
        Tz = T.resize((int(W * zoom), int(1200 * zoom)), Image.BILINEAR) if zoom != 1 else T
        x0, y0 = (W - Tz.width) // 2, int(70 - (Tz.height - 1200) * .55)
        shake = 0
        if revealed and .45 <= t - t_rev < .75: shake = int(math.sin((t - t_rev) * 90) * 10 * (1 - (t - t_rev - .45) / .3))
        fr.alpha_composite(Tz, (x0 + shake, y0))
        if drop is not None:
            Sz = sprite.resize(Tz.size, Image.BILINEAR) if zoom != 1 else sprite
            fr.alpha_composite(Sz, (x0, int(y0 + drop)))
        if revealed and sprite is not None and .45 <= t - t_rev < 1.1:  # dust puff
            lx, ly = LOT[slot]; px = OX + (lx - ly) * TW; py = OY + (lx + ly + 2) * TH
            px = x0 + (px - W / 2) * zoom + W / 2 - (Tz.width - W) / 2 * 0; py = y0 + py * zoom
            k = (t - t_rev - .45) / .65; dd = ImageDraw.Draw(fr)
            for j in range(10):
                a = j * math.pi / 5; r = 30 + 150 * k
                dd.ellipse((px + math.cos(a) * r - 26, py + math.sin(a) * r * .45 - 26, px + math.cos(a) * r + 26, py + math.sin(a) * r * .45 + 26),
                           fill=(240, 230, 210, int(220 * (1 - k))))
        for img, p0, sp in walkers:  # people walking on the front roads
            u = (p0 + t * sp / 4) % 1; wx, wy = (4.2, 5.2 + u * 3.6) if p0 < .5 else (5.2 + u * 3.6, 4.2)
            sx = OX + (wx - wy) * TW; sy = OY + (wx + wy) * TH; hop = abs(math.sin(t * 9 + p0 * 7)) * 6
            fr.alpha_composite(img, (int(x0 + (sx - 60 - W / 2) * zoom + W / 2 - (Tz.width - W) / 2 + (Tz.width - W) / 2), int(y0 + (sy - 120) * zoom - hop)))
        if THEMES[th_now]["snow"]:
            for sx_, sy_, sz in snow:
                y = (sy_ * H + t * (60 + 60 * sz)) % H; x = sx_ * W + math.sin(t + sy_ * 9) * 20; r = 3 + 4 * sz
                d.ellipse((x - r, y - r, x + r, y + r), fill="#ffffff")
        if spec["reveal"]["slot"] == "name" and revealed:
            for cx_, cy_, c_, s_ in conf:
                y = (cy_ * -H + (t - t_rev) * (300 + 300 * s_)); x = cx_ * W + math.sin(t * 3 + cy_ * 9) * 30
                if 0 < y < H: d.rectangle((x - 7, y - 4, x + 7, y + 4), fill=(PINK, CYAN, GOLD, "#5fd35a")[int(c_ * 4)])
        # title
        dt = min(1, t / .35); ts = F("anton.woff", int(150 + 60 * (1 - dt)))
        text_c(d, (546, 196), f"DAY {spec['day']}/10", ts, PINK); text_c(d, (540, 190), f"DAY {spec['day']}/10", ts, WHITE, stroke=6)
        nm = town.get("name") if revealed else before.get("name")
        text_c(d, (540, 300), nm.upper() if nm else "YOU BUILD THIS TOWN", fS, GOLD, stroke=5)
        # reveal chip
        if revealed and slot and t < t_opt:
            k = min(1, (t - t_rev) / .25); s = F("anton.woff", int(64 * (.6 + .4 * k)))
            lab = spec["reveal"]["label"].upper(); w = d.textlength(lab, font=s) + 70
            d.rounded_rectangle((540 - w / 2, 1170, 540 + w / 2, 1256), 30, fill=GOLD, outline=INK, width=6)
            text_c(d, (540, 1213), lab, s, INK)
        # caption
        cap = next((c for c in caps if c[1] <= t < c[2] + .15), None)
        if cap: text_c(d, (540, 1310), cap[0].upper(), fit(d, cap[0].upper(), "anton.woff", 92, 960), WHITE, stroke=8)
        # panel
        if t < t_opt and spec.get("mystery"): pass
        elif t < t_opt:
            labels = ["Fun", "Safety", "Travel", "Style"]; cols = [PINK, CYAN, "#5fd35a", GOLD]
            p = min(1, max(0, (t - (t_rev or 0)) / .8)) if revealed else 0
            d.rounded_rectangle((70, 1380, 1010, 1700), 30, fill=(20, 16, 48, 200))
            for j, lab in enumerate(labels):
                y = 1400 + j * 72; v = st_b[j] + (st_a[j] - st_b[j]) * p
                d.text((110, y + 26), lab, font=fL, fill=WHITE, anchor="lm")
                d.rounded_rectangle((330, y + 8, 960, y + 44), 18, fill="#2a2458")
                if v > 0: d.rounded_rectangle((330, y + 8, 330 + 630 * v / 100, y + 44), 18, fill=cols[j])
        else:
            k = (t - t_opt) / .3; opts = spec["options"]; hi = -1
            if ol and ol["t0"] <= t < ol["t1"]: hi = min(len(opts) - 1, int((t - ol["t0"]) / (ol["t1"] - ol["t0"]) * len(opts)))
            for j, o in enumerate(opts):
                x = 100 + (j % 2) * 450; y = 1385 + (j // 2) * 160 + int(max(0, 1 - k) * 60); c1 = o.get("color", PINK)
                d.rounded_rectangle((x, y, x + 430, y + 140), 26, fill="#2e2470" if j == hi else "#1b1540", outline=WHITE if j == hi else c1, width=6)
                d.ellipse((x + 22, y + 32, x + 98, y + 108), fill=c1, outline=INK, width=4)
                text_c(d, (x + 60, y + 72), o["key"], F("anton.woff", 52), INK)
                d.text((x + 116, y + 72), o["label"], font=fit(d, o["label"], "chakra-bold.woff", 40, 295), fill=WHITE, anchor="lm")
        if t_rev is not None and 0 <= t - t_rev < .25 and slot in ("theme", "name"):
            fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(220 * (1 - (t - t_rev) / .25)))))
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("wrote", out, f"{total:.1f}s")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--still":  # python3 town_render.py --still spec.json out.png : quick look at the finished town
        sp = json.load(open(a[1])); fr = sky(sp["town"].get("theme") or "classic"); fr.alpha_composite(town_img(sp["town"], crate_slot=sp.get("next_slot")), (0, 70))
        fr.convert("RGB").save(a[2]); print("wrote", a[2])
    else:
        render(json.load(open(a[0])), a[1])
