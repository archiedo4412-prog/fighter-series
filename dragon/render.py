"""Render one day of "YOU build this dragon" as a 1080x1920, 30 fps Short.

Usage: python3 render.py spec.json out.mp4 [--still t out.png]

Skia vector art, a parallax background per element, a moving camera (slow push, punch
and shake on the reveal), particles, a breath-attack effect, karaoke captions, option
cards that preview each choice on the dragon, a synthesized music bed and sound effects.
Voice: Kokoro (local).
"""
import json, math, os, subprocess, sys
import numpy as np
import skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from art import C, EL, OUT, draw_dragon, draw_egg, smooth, poly, stroke, paint, glow, tube, ink

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, "assets", *p)
W, H, FPS, SR = 1080, 1920, 30, 24000
TF = {n: skia.Typeface.MakeFromFile(A("fonts", f)) for n, f in (("anton", "anton.woff"), ("chakra", "chakra-bold.woff"))}
GOLD, PINK, CYAN, WHITE = "#ffd23f", "#ff3fd8", "#46e5ff", "#ffffff"
GROUND = 1170  # where the dragon's feet stand

THEME = {  # sky top, sky bottom, far hills, near hills, ground, rim, ambient particle kind, particle colour
    "egg":       ("#120630", "#4a1d7a", "#2a1052", "#1c0a3c", "#3a1a66", "#8a5cff", "firefly", "#fff3a6"),
    "fire":      ("#1a0612", "#a8321e", "#5a1420", "#33091a", "#4a1a1a", "#ff8a2a", "ember", "#ffb23f"),
    "ice":       ("#071a3a", "#3b7fd0", "#1d4a8a", "#123264", "#cfeaff", "#ffffff", "snow", "#ffffff"),
    "lightning": ("#0b0a2e", "#3a3a9a", "#24206a", "#171450", "#2e2a6a", "#fff07a", "spark", "#fff07a"),
    "shadow":    ("#0a0418", "#3d1466", "#26103f", "#170828", "#2a1446", "#ff3fd8", "wisp", "#c08cff"),
}

def font(name, size): return skia.Font(TF[name], size)

def text(cv, s, x, y, f, col, sw=0, sc="#12051f", anchor="c", a=255):
    w = f.measureText(s); x0 = x - w / 2 if anchor == "c" else (x - w if anchor == "r" else x)
    m = f.getMetrics(); yb = y - (m.fAscent + m.fDescent) / 2
    if sw: cv.drawString(s, x0, yb, f, skia.Paint(AntiAlias=True, Color=C(sc, a), Style=skia.Paint.kStroke_Style, StrokeWidth=sw, StrokeJoin=skia.Paint.kRound_Join))
    cv.drawString(s, x0, yb, f, skia.Paint(AntiAlias=True, Color=C(col, a)))
    return w

def fit(s, name, size, maxw):
    while size > 24 and font(name, size).measureText(s) > maxw: size -= 3
    return font(name, size)

# ------------------------------------------------------------------ background
def hills(rng, y0, amp, n, w=W + 400):
    pts = [(-200, H + 10)]
    for i in range(n + 1):
        x = -200 + w * i / n; pts.append((x, y0 - amp * (.4 + .6 * rng.random())))
    pts.append((w - 200, H + 10)); return pts

def make_background(theme):
    top, bot, far, near, ground, rim, _, _ = THEME[theme]
    rng = np.random.default_rng(7)
    def layer(draw, w=W + 400):
        s = skia.Surface.MakeRasterN32Premul(w, H); cv = s.getCanvas(); cv.clear(skia.ColorTRANSPARENT); draw(cv); return s.makeImageSnapshot()
    def sky(cv):
        g = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, GROUND)], [C(top), C(bot)])
        cv.drawRect(skia.Rect(0, 0, W + 400, H), skia.Paint(Shader=g))
        if theme in ("egg", "shadow", "ice", "lightning"):
            for _ in range(140):
                x, y, r = rng.random() * (W + 400), rng.random() * 900, rng.random() * 2.6 + .6
                cv.drawCircle(x, y, r, paint("#ffffff", int(90 + 150 * rng.random())))
        orb = {"fire": ("#ffd27a", 150), "ice": ("#ffffff", 120), "lightning": ("#fff07a", 110), "shadow": ("#ff3fd8", 110), "egg": ("#c08cff", 120)}[theme]
        cv.drawCircle(860, 420, 220, skia.Paint(AntiAlias=True, Color=C(orb[0], 70), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 90)))
        cv.drawCircle(860, 420, orb[1], paint(orb[0], 210))
    def farh(cv):
        p = smooth(hills(rng, 900, 260, 9), closed=True); cv.drawPath(p, paint(far))
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=C(rim, 60), Style=skia.Paint.kStroke_Style, StrokeWidth=4))
    def nearh(cv):
        p = smooth(hills(rng, 1060, 180, 7), closed=True); cv.drawPath(p, paint(near))
    def plat(cv):  # the cliff-top the dragon stands on
        g = skia.GradientShader.MakeLinear([skia.Point(0, GROUND - 60), skia.Point(0, H)], [C(ground), C(near)])
        p = smooth([(-200, GROUND + 30), (200, GROUND - 40), (700, GROUND - 50), (1300, GROUND + 10), (1400, H + 10), (-200, H + 10)])
        cv.drawPath(p, skia.Paint(AntiAlias=True, Shader=g))
        cv.drawPath(smooth([(-200, GROUND + 30), (200, GROUND - 40), (700, GROUND - 50), (1300, GROUND + 10)], closed=False), stroke(rim, 6, 150))
        for _ in range(14):
            x, y = rng.random() * (W + 400), GROUND + 40 + rng.random() * 600
            cv.drawOval(skia.Rect(x - 40, y - 12, x + 40, y + 12), paint(near, 150))
    return dict(sky=layer(sky), far=layer(farh), near=layer(nearh), plat=layer(plat))

def ambient(cv, kind, col, t, n=46):
    rng = np.random.default_rng(3)
    for i in range(n):
        x0, y0, sp, ph, sz = rng.random() * W, rng.random() * H, .4 + rng.random(), rng.random() * 6.28, 2 + rng.random() * 5
        if kind == "ember": x, y = x0 + math.sin(t * 1.3 + ph) * 30, (y0 - t * 90 * sp) % H
        elif kind == "snow": x, y = (x0 + math.sin(t + ph) * 40) % W, (y0 + t * 70 * sp) % H
        elif kind == "spark": x, y = x0, y0; sz *= .6 + .8 * abs(math.sin(t * 7 * sp + ph))
        elif kind == "wisp": x, y = (x0 + t * 25 * sp) % W, (y0 - t * 30 * sp) % H; sz *= 2.2
        else: x, y = x0 + math.sin(t * .8 + ph) * 40, y0 + math.cos(t * .7 + ph) * 30
        a = int(140 + 110 * math.sin(t * 3 + ph))
        cv.drawCircle(x, y, sz * 2.4, skia.Paint(AntiAlias=True, Color=C(col, a // 3), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sz * 1.5)))
        cv.drawCircle(x, y, sz, paint(col, a))

# ------------------------------------------------------------------ effects
BREATH_COL = {"fire": ["#ffffff", "#fff3a6", "#ffb23f", "#ff5a1f"], "ice": ["#ffffff", "#e0fbff", "#7fdcff", "#2a7ad8"],
              "lightning": ["#ffffff", "#fff9c4", "#fff07a", "#46e5ff"], "shadow": ["#ffffff", "#ffc4f2", "#ff3fd8", "#6b2fd0"]}

def breath(cv, kind, element, x, y, t, k=1.0):
    if k <= 0: return
    cols = BREATH_COL.get(element, BREATH_COL["fire"])
    if kind in ("flames", None):
        for i in range(72):
            p = (t * 1.5 + i / 72) % 1; h = (math.sin(i * 12.9898) * 43758.5453) % 1 - .5
            ang = .2 + h * (.25 + .6 * p); dist = p * 900 * k
            px = x + dist * math.cos(ang); py = y + dist * math.sin(ang) + math.sin(t * 9 + i) * 22 * p - 60 * p * p
            r = (26 + 150 * p) * k; ci = 0 if p < .1 else (1 if p < .3 else (2 if p < .6 else 3))
            cv.drawCircle(px, py, r, skia.Paint(AntiAlias=True, Color=C(cols[ci], int(235 * (1 - p) ** .8 * k)), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5 + 16 * p)))
        cv.drawCircle(x + 10, y, 46 * k, skia.Paint(AntiAlias=True, Color=C(cols[1], int(240 * k)), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 12)))
    elif kind == "laser":
        w = (44 + 10 * math.sin(t * 30)) * k; L = 1400
        cv.drawRect(skia.Rect(x, y - w * 1.6, x + L, y + w * 1.6), skia.Paint(AntiAlias=True, Color=C(cols[3], 170), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30)))
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x, y - w / 2, x + L, y + w / 2), w / 2, w / 2), paint(cols[2]))
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x, y - w / 5, x + L, y + w / 5), w / 5, w / 5), paint(cols[0]))
        cv.drawCircle(x + 6, y, 70 * k, skia.Paint(AntiAlias=True, Color=C(cols[1], 220), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 20)))
        for i in range(10):
            p = (t * 2.5 + i / 10) % 1; cv.drawCircle(x + p * 900, y + math.sin(i * 7.1) * w * 1.4, 6 * (1 - p) + 2, paint(cols[0], int(255 * (1 - p))))
    elif kind == "bubbles":
        for i in range(26):
            p = (t * .9 + i / 26) % 1; px = x + p * 820 * k; py = y + math.sin(i * 4.1) * 160 * p + math.sin(t * 4 + i) * 14 - p * 80
            r = 14 + 42 * ((i * 37) % 10) / 10 + 20 * p
            cv.drawCircle(px, py, r, paint(cols[1], int(60 * (1 - p * .6))))
            cv.drawCircle(px, py, r, stroke(cols[2], 4, int(230 * (1 - p * .6))))
            cv.drawCircle(px - r * .35, py - r * .35, r * .22, paint("#ffffff", int(220 * (1 - p * .6))))
    elif kind == "blackhole":
        bx, by = min(x + 330, 900), y + 20; R = 110 * k
        for i in range(30):
            p = (t * 1.2 + i / 30) % 1; px = x + (bx - x) * p; py = y + (by - y) * p + math.sin(i * 3 + t * 6) * 40 * (1 - p)
            cv.drawCircle(px, py, 10 * (1 - p) + 3, paint(cols[2], int(220 * (1 - p))))
        cv.drawCircle(bx, by, R * 1.9, skia.Paint(AntiAlias=True, Color=C(cols[3], 150), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 40)))
        cv.save(); cv.translate(bx, by); cv.rotate(t * 220)
        for j in range(5):
            r = R * (1.75 - j * .16); cv.drawArc(skia.Rect(-r, -r * .55, r, r * .55), j * 70, 220, False, stroke(cols[2 if j % 2 else 1], 9 - j, 230))
        cv.restore()
        cv.drawCircle(bx, by, R * .8, paint("#000000")); cv.drawCircle(bx, by, R * .8, stroke(cols[1], 5))

class Burst:
    """A one-shot particle burst (reveal confetti, egg-shell pieces)."""
    def __init__(s, x, y, t0, cols, n=70, shells=False, seed=1):
        rng = np.random.default_rng(seed); s.t0 = t0; s.shells = shells
        s.p = [(x, y, math.cos(a) * v, math.sin(a) * v - 500, cols[i % len(cols)], 6 + rng.random() * 12, rng.random() * 6.28, (rng.random() - .5) * 14)
               for i, (a, v) in enumerate(zip(rng.random(n) * 6.28, 400 + rng.random(n) * 900))]
    def draw(s, cv, t):
        dt = t - s.t0
        if dt < 0 or dt > 2.2: return
        for x, y, vx, vy, c, r, a0, spin in s.p:
            px, py = x + vx * dt, y + vy * dt + 900 * dt * dt; al = int(255 * max(0, 1 - dt / 2.2))
            cv.save(); cv.translate(px, py); cv.rotate(math.degrees(a0 + spin * dt))
            if s.shells: cv.drawPath(poly([(-r * 2.4, -r), (r * 2, -r * 1.4), (r * 2.4, r), (-r * 1.6, r * 1.3)]), paint("#efe6ff", al)); cv.drawPath(poly([(-r * 2.4, -r), (r * 2, -r * 1.4), (r * 2.4, r), (-r * 1.6, r * 1.3)]), stroke(OUT, 4, al))
            else: cv.drawRect(skia.Rect(-r, -r * .45, r, r * .45), paint(c, al))
            cv.restore()

def fit_dragon(d, g, maxw=960, maxh=740, cx=540):
    """Scale and x-offset that make this dragon fill the stage without leaving the frame."""
    s = skia.Surface.MakeRasterN32Premul(2400, 1800); cv = s.getCanvas(); xs, ys = [], []
    for t in (0, .15, .3, .45):
        cv.clear(skia.ColorTRANSPARENT); cv.save(); cv.translate(1300, 1600); draw_dragon(cv, d, g, dict(t=t)); cv.restore()
        a = s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[:, :, 3]
        yy, xx = np.nonzero(a > 20); xs += [xx.min(), xx.max()]; ys += [yy.min()]
    x0, x1, y0 = min(xs) - 1300, max(xs) - 1300, 1600 - min(ys)
    sc = min(maxw / (x1 - x0), maxh / y0, 1.6)
    return sc, cx - (x0 + x1) / 2 * sc

# ------------------------------------------------------------------ previews for the option cards
def preview(ask, opt, dragon, g, element):
    """A 200x200 picture of this option on the dragon."""
    slot = ask["slot"]; s = skia.Surface.MakeRasterN32Premul(200, 200); cv = s.getCanvas(); cv.clear(skia.ColorTRANSPARENT)
    if slot == "name": return None
    d = dict(dragon); d[slot] = opt["value"]
    if slot == "breath":
        cv.save(); cv.translate(-10, 100); cv.scale(.25, .25); breath(cv, opt["value"], element, 0, 0, 1.3, 1.0); cv.restore()
        return s.makeImageSnapshot()
    if slot == "buddy":
        from art import buddy
        pal = dict(EL[element]); pal["name"] = element
        cv.save(); cv.translate(100, 178); cv.scale(1.05, 1.05); buddy(cv, opt["value"], pal, 0); cv.restore(); return s.makeImageSnapshot()
    if slot == "tail":
        from art import tail
        pal = dict(EL[element]); pal["name"] = element
        big = skia.Surface.MakeRasterN32Premul(1200, 1200); bc = big.getCanvas(); bc.clear(skia.ColorTRANSPARENT)
        bc.save(); bc.translate(850, 650); tail(bc, pal, opt["value"], 0, 0); bc.restore()
        img = big.makeImageSnapshot(); a = img.toarray()[:, :, 3]
        ys, xs = np.nonzero(a > 20); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        # frame the tip end (left part) so the option is easy to see
        size = max(x1 - x0, y1 - y0) * .62; cx = x0 + size * .5 - 10; cy = (y0 + y1) / 2 - (y1 - y0) * .12
        cv.drawImageRect(img, skia.Rect(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2), skia.Rect(0, 0, 200, 200), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
        return s.makeImageSnapshot()
    big = skia.Surface.MakeRasterN32Premul(1400, 1400); bc = big.getCanvas(); bc.clear(skia.ColorTRANSPARENT)
    bc.save(); bc.translate(800, 1150); gg = g if slot != "element" else 0
    an = draw_dragon(bc, d, gg, dict(t=.6)); bc.restore()
    k = an["scale"]
    cx, cy, size = {"element": (an["body"][0] + 40, an["body"][1] - 80, 620 * k), "horns": (an["head"][0] - 10, an["head"][1] - 50, 420 * k * 1.3),
                    "wings": (an["wing"][0] + 20, an["wing"][1] + 40, 660 * k), "tail": (an["tail"][0], an["tail"][1], 430 * k),
                    "armor": (an["body"][0] + 20, an["body"][1] - 20, 480 * k), "eyes": (an["eye"][0], an["eye"][1], 230 * k * 1.3)}[slot]
    img = big.makeImageSnapshot()
    cv.drawImageRect(img, skia.Rect(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2), skia.Rect(0, 0, 200, 200), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
    return s.makeImageSnapshot()

# ------------------------------------------------------------------ audio
def make_voice(spec):
    from kokoro_onnx import Kokoro
    k = Kokoro(A("voice", "kokoro-v1.0.int8.onnx"), A("voice", "voices-v1.0.bin"))
    v = spec.get("voice", "am_michael"); parts, t, segs = [np.zeros(int(.25 * SR), np.float32)], .25, []
    for sg in spec["segments"]:
        a, _ = k.create(sg["text"], voice=v, speed=spec.get("speed", 1.1), lang="en-us")
        a = np.asarray(a, np.float32); d = len(a) / SR
        segs.append(dict(sg, t0=t, t1=t + d)); parts.append(a)
        gap = sg.get("pause", .18); parts.append(np.zeros(int(gap * SR), np.float32)); t += d + gap
    v = np.concatenate(parts); return v / (np.abs(v).max() + 1e-6) * .92, segs

def tone(f, dur, kind="sine", decay=6.0):
    tt = np.arange(int(dur * SR)) / SR; ph = 2 * np.pi * f * tt
    w = np.sin(ph) if kind == "sine" else (2 * (tt * f % 1) - 1 if kind == "saw" else np.sign(np.sin(ph)) * .6)
    return w * np.exp(-tt * decay)

def make_mix(voice, total, cues):
    n = int(total * SR); out = np.zeros(n, np.float32); mus = np.zeros(n, np.float32)
    def add(buf, sig, t, g):
        s = int(t * SR); e = min(n, s + len(sig))
        if 0 <= s < n: buf[s:e] += (sig[:e - s] * g).astype(np.float32)
    bpm = 112; beat = 60 / bpm; prog = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]  # Am F C G
    hz = lambda m: 440 * 2 ** ((m - 69) / 12); rng = np.random.default_rng(2)
    tt = np.arange(int(.3 * SR)) / SR; kick = np.sin(2 * np.pi * (48 + 120 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 10)
    hat = rng.standard_normal(int(.04 * SR)) * np.exp(-np.arange(int(.04 * SR)) / SR * 90)
    clap = rng.standard_normal(int(.15 * SR)) * np.exp(-np.arange(int(.15 * SR)) / SR * 28)
    b = 0
    while b * beat < total:
        bar = int(b // 4) % 4; ch = prog[bar]; t0 = b * beat
        add(mus, kick, t0, .55)
        if b % 2 == 1: add(mus, clap, t0, .16)
        add(mus, hat, t0 + beat / 2, .12)
        if b % 2 == 0: add(mus, tone(hz(ch[0] - 24), beat * 1.9, "saw", 2.2), t0, .16)
        for j in range(2):  # plucky arpeggio in eighths
            add(mus, tone(hz(ch[(b * 2 + j) % 3] + 12), .35, "square", 9), t0 + j * beat / 2, .045)
        b += 1
    env = np.convolve(np.abs(voice), np.ones(2400) / 2400, mode="same"); duck = 1 - .45 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    m = min(n, len(duck)); mus[:m] *= duck[:m]
    out += mus * .55; out[:len(voice)] += voice[:n]
    for kind, t in cues:
        if kind == "whoosh":
            L = int(.5 * SR); nz = rng.standard_normal(L); sm = np.convolve(nz, np.ones(9) / 9, mode="same")
            add(out, sm * np.sin(np.linspace(0, np.pi, L)) ** 2, t, .5)
        elif kind == "boom":
            tb = np.arange(int(1.3 * SR)) / SR
            add(out, np.sin(2 * np.pi * (40 + 60 * np.exp(-tb * 8)) * tb) * np.exp(-tb * 3) + rng.standard_normal(len(tb)) * np.exp(-tb * 16) * .3, t, .6)
        elif kind == "sparkle":
            for j, f in enumerate((1568, 1976, 2349, 3136)): add(out, tone(f, .4, "sine", 8), t + j * .06, .07)
        elif kind == "pop":
            tp = np.arange(int(.12 * SR)) / SR; add(out, np.sin(2 * np.pi * (900 * np.exp(-tp * 18) + 220) * tp) * np.exp(-tp * 30), t, .2)
        elif kind == "roll":
            k = 0.0
            while k < .9: add(out, clap[:int(.05 * SR)], t + k, .12 + .12 * k); k += .11 - .08 * k
        elif kind == "crack":
            add(out, rng.standard_normal(int(.08 * SR)) * np.exp(-np.arange(int(.08 * SR)) / SR * 50), t, .35)
        elif kind == "roar":
            tr = np.arange(int(1.1 * SR)) / SR; f = 90 + 40 * np.sin(tr * 9)
            sig = (np.sin(2 * np.pi * np.cumsum(f) / SR) * .5 + np.convolve(rng.standard_normal(len(tr)), np.ones(14) / 14, mode="same") * 2.5) * np.minimum(1, tr * 8) * np.exp(-tr * 2.2)
            add(out, sig, t, .45)
    return np.clip(out / max(1, np.abs(out).max() / .97), -1, 1)

# ------------------------------------------------------------------ captions
def words_timed(segs):
    out = []
    for sg in segs:
        ws = sg["text"].split(); wt = [len(w) + 2 + (3 if w[-1] in ".,!?" else 0) for w in ws]; tot = sum(wt); t = sg["t0"]
        for w, x in zip(ws, wt):
            d = (sg["t1"] - sg["t0"]) * x / tot; out.append((w, t, t + d)); t += d
    chunks, cur = [], []
    for w in out:
        cur.append(w)
        if len(cur) == 3 or w[0][-1] in ".,!?": chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    return chunks

def draw_caption(cv, chunk, t, y):
    words = [w.upper() for w, _, _ in chunk]; s = " ".join(words)
    f = fit(s, "anton", 104, 930); sp = f.measureText(" "); ws = [f.measureText(w) for w in words]
    pop = 1 + .22 * max(0, 1 - (t - chunk[0][1]) / .12)
    cv.save(); cv.translate(540, y); cv.scale(pop, pop)
    x = -(sum(ws) + sp * 1.35 * (len(ws) - 1)) / 2
    for (w, t0, t1), wd, ww in zip(chunk, words, ws):
        on = t0 <= t < t1 + .05
        cv.save(); cv.translate(x + ww / 2, 0)
        if on: cv.scale(1.1, 1.1)
        text(cv, wd, 0, 0, f, GOLD if on else WHITE, sw=14)
        cv.restore(); x += ww + sp * 1.35
    cv.restore()

# ------------------------------------------------------------------ render
def ease(x): x = max(0., min(1., x)); return 1 - (1 - x) ** 3
def back_ease(x): x = max(0., min(1., x)); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def render(spec, out, still=None):
    day = spec["day"]; before, after = spec["before"], spec["after"]; reveal = spec.get("reveal"); ask = spec.get("ask")
    element = after.get("element"); theme_b = before.get("element") or "egg"; theme_a = element or "egg"
    voice, segs = make_voice(spec)
    S = lambda key: next((s for s in segs if s.get(key)), None)
    hook, rev, opts_s, optl, cta, fol, brs, fin = (S(k) for k in ("hook", "reveal", "options", "optlist", "cta", "follow", "breathe", "final"))
    t_rev = rev["t0"] if rev else None; t_opt = opts_s["t0"] if opts_s else 1e9
    total = len(voice) / SR + .9
    cues = []
    if t_rev is not None: cues += [("roll", max(0, t_rev - 1.0)), ("whoosh", t_rev - .35), ("boom", t_rev), ("sparkle", t_rev + .05)]
    if day == 1: cues += [("crack", 1.2), ("crack", 3.1), ("crack", 5.0)]
    if brs: cues += [("roar", brs["t0"])]
    if opts_s: cues += [("pop", t_opt + j * .12) for j in range(4)]
    if t_rev is not None and day == 2: cues += [("crack", t_rev - .8), ("crack", t_rev - .45)]
    mix = make_mix(voice, total, cues)
    bgs = {th: make_background(th) for th in {theme_b, theme_a}}
    caps = words_timed(segs)
    thumbs = []
    if ask:
        for o in ask["options"]:
            el = o["value"] if ask["slot"] == "element" else element
            thumbs.append(preview(ask, o, after if ask["slot"] != "element" else {"element": o["value"]}, spec["g1"], el))
    burst = None
    if t_rev is not None:
        pal = EL.get(element or "fire")
        burst = Burst(540, 760, t_rev, [pal["base"], pal["light"], GOLD, WHITE, PINK], n=90, seed=day)
    shells = Burst(540, 860, t_rev, ["#efe6ff"], n=16, shells=True, seed=5) if day == 2 and t_rev is not None else None
    fits = {}
    if before.get("element"): fits["b"] = fit_dragon(before, spec["g0"])
    if element: fits["a"] = fit_dragon(after, spec["g1"], *((740, 700, 360) if brs else ()))
    surface = skia.Surface.MakeRasterN32Premul(W, H); cv = surface.getCanvas()
    if still is None:
        import soundfile as sf; wav = out + ".wav"; sf.write(wav, mix, SR)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                               "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    frames = [int(t * FPS) for t in still] if still else range(int(total * FPS))
    shots = []
    for i in frames:
        t = i / FPS
        after_rev = t_rev is None or t >= t_rev
        d = after if after_rev else before; theme = theme_a if after_rev else theme_b
        g = spec["g1"] if after_rev else spec["g0"]
        bg = bgs[theme]
        # camera: slow push, a punch and shake on the reveal
        zoom = 1 + .05 * t / total; sx = sy = 0
        if t_rev is not None and t >= t_rev - .35:
            k = t - t_rev
            if k < 0: zoom *= 1 + .06 * ease((k + .35) / .35)
            else:
                zoom *= 1 + .14 * math.exp(-k * 5)
                amp = 18 * math.exp(-k * 7); sx, sy = amp * math.sin(k * 61), amp * math.cos(k * 47)
        drift = math.sin(t * .35) * 30
        cv.clear(skia.ColorBLACK)
        cv.drawImage(bg["sky"], -200 + drift * .1, 0)
        cv.save(); cv.translate(540 + sx, GROUND + sy); cv.scale(zoom, zoom); cv.translate(-540, -GROUND)
        cv.drawImage(bg["far"], -200 + drift * .35, 0); cv.drawImage(bg["near"], -200 + drift * .6, 0)
        cv.drawImage(bg["plat"], -200 + drift, 0)
        # the star of the show
        cv.save(); cv.translate(drift, 0)
        cv.drawOval(skia.Rect(200, GROUND - 22, 880, GROUND + 26), skia.Paint(AntiAlias=True, Color=C("#000000", 110), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10)))
        egg_time = day == 1 or (day == 2 and not after_rev)
        if egg_time:
            crack = (.25 + .2 * int((t - .9) / 1.9)) if day == 1 else min(1, .5 + .5 * max(0, (t - (t_rev - 1.0)) / 1.0))
            wob = 1.0 if (day == 2 or (t % 1.9) > 1.2) else .15
            ec = math.sin(t * 2.2) * 6
            cv.save(); cv.translate(540, GROUND + 8); cv.scale(1.6, 1.6 + .015 * math.sin(t * 2.4)); draw_egg(cv, t, crack=max(0, min(1, crack)), wobble=wob); cv.restore()
            anchors = None
        else:
            sc, ox = fits["a" if after_rev else "b"]
            pop = back_ease((t - t_rev) / .45) if (day == 2 and t_rev is not None and t - t_rev < .45) else 1
            cv.save(); cv.translate(ox, GROUND); cv.translate(540 - ox, 0); cv.scale(pop, pop); cv.translate(ox - 540, 0); cv.scale(sc, sc)
            mouth = 0
            if brs and brs["t0"] - .2 <= t < brs["t1"] + 1.0: mouth = ease((t - brs["t0"] + .2) / .25)
            pose = dict(t=t, mouth=mouth, blink=(t % 3.3) < .12 and not mouth)
            anchors = draw_dragon(cv, d, g, pose)
            cv.restore()
            if brs and mouth > 0:
                kk = min(1, (t - brs["t0"]) / .3) * (1 if t < brs["t1"] + .7 else max(0, 1 - (t - brs["t1"] - .7) / .3))
                breath(cv, after.get("breath") or "flames", element, anchors["mouth"][0], anchors["mouth"][1], t, max(0, kk))
        cv.restore()
        if shells: shells.draw(cv, t)
        if burst: burst.draw(cv, t)
        cv.restore()
        ambient(cv, THEME[theme][6], THEME[theme][7], t)
        if t_rev is not None and 0 <= t - t_rev < .3:
            cv.drawRect(skia.Rect(0, 0, W, H), paint("#ffffff", int(220 * (1 - (t - t_rev) / .3))))
        # ---------------- UI
        vg = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, 420)], [C("#000000", 150), C("#000000", 0)])
        cv.drawRect(skia.Rect(0, 0, W, 420), skia.Paint(Shader=vg))
        tin = back_ease(t / .4)
        cv.save(); cv.translate(540, 150); cv.scale(tin, tin)
        pill = skia.RRect.MakeRectXY(skia.Rect(-150, -88, 150, -22), 33, 33)
        cv.drawRRect(pill, paint(GOLD)); cv.drawRRect(pill, stroke(OUT, 6))
        text(cv, f"DAY {day}/10", 0, -55, font("anton", 50), "#12051f")
        text(cv, "YOU BUILD THIS DRAGON", 0, 40, fit("YOU BUILD THIS DRAGON", "anton", 92, 960), WHITE, sw=14)
        cv.restore()
        for j in range(10):  # progress pips
            x = 540 + (j - 4.5) * 46; on = j < day
            cv.drawCircle(x, 262, 14 if j == day - 1 else 11, paint(GOLD if on else "#ffffff", 255 if on else 70))
            if j == day - 1: cv.drawCircle(x, 262, 14 + 5 * abs(math.sin(t * 4)), stroke(GOLD, 3, 160))
        # hook banner
        if hook and t < hook["t1"] + .25:
            k = back_ease(t / .3); y = 395
            cv.save(); cv.translate(540, y); cv.scale(k, k); cv.rotate(-3)
            msg = "YOU DECIDE WHAT HATCHES" if day == 1 else ("THE EGG IS HATCHING..." if day == 2 else "YOUR VOTE WON...")
            f = fit(msg, "anton", 74, 820); w = f.measureText(msg) + 70
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2, -54, w / 2, 54), 28, 28), paint(PINK)); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2, -54, w / 2, 54), 28, 28), stroke(OUT, 7))
            text(cv, msg, 0, 0, f, WHITE, sw=8)
            cv.restore()
        # reveal label
        if t_rev is not None and t_rev <= t < t_opt:
            k = back_ease((t - t_rev) / .35); lab = reveal["label"].upper() + "!"
            if day == 2: lab = f"{reveal['label'].upper()} DRAGON!"
            f = fit(lab, "anton", 150, 940)
            cv.save(); cv.translate(540, 400); cv.scale(k, k); cv.rotate(-2 * math.sin(t * 3))
            gp = skia.Paint(AntiAlias=True, Color=C(EL.get(element or "fire")["glow"], 200), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26))
            w = f.measureText(lab); m = f.getMetrics(); cv.drawString(lab, -w / 2, -(m.fAscent + m.fDescent) / 2, f, gp)
            text(cv, lab, 0, 0, f, GOLD, sw=18)
            cv.restore()
        # option cards
        if ask and t >= t_opt:
            hi = -1
            if optl and optl["t0"] <= t < optl["t1"]: hi = min(3, int((t - optl["t0"]) / (optl["t1"] - optl["t0"]) * 4))
            q = "PICK ITS " + ask["thing"].upper() + "!"
            k = back_ease((t - t_opt) / .3)
            cv.save(); cv.translate(540, 1212); cv.scale(k, k); text(cv, q, 0, 0, fit(q, "anton", 80, 900), WHITE, sw=14); cv.restore()
            for j, o in enumerate(ask["options"]):
                kj = back_ease((t - t_opt - j * .12) / .35)
                if kj <= 0: continue
                x = 60 + (j % 2) * 440; y = 1262 + (j // 2) * 186; w_, h_ = 420, 170; on = j == hi
                cv.save(); cv.translate(x + w_ / 2, y + h_ / 2); s_ = kj * (1.06 if on else 1); cv.scale(s_, s_); cv.translate(-w_ / 2, -h_ / 2)
                rr = skia.RRect.MakeRectXY(skia.Rect(0, 0, w_, h_), 30, 30)
                cv.drawRRect(rr, paint("#2a1650" if not on else "#4a2a8a", 240)); cv.drawRRect(rr, stroke(WHITE if on else "#9a7cff", 6))
                th = thumbs[j]
                if th is not None:
                    cv.save(); cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect(12, 12, 158, 158), 22, 22), True)
                    cv.drawRect(skia.Rect(12, 12, 158, 158), paint("#14082c")); cv.drawImageRect(th, skia.Rect(0, 0, 200, 200), skia.Rect(12, 12, 158, 158), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kNone)); cv.restore()
                    lx, lw, bx, by = 172, 236, 22, 22
                else: lx, lw, bx, by = 110, 296, 60, 85
                cv.drawCircle(bx, by, 30, paint(GOLD)); cv.drawCircle(bx, by, 30, stroke(OUT, 5)); text(cv, o["key"], bx, by, font("anton", 40), "#12051f")
                words = o["label"].upper().split(); one = " ".join(words)
                lines = [one] if font("anton", 50).measureText(one) <= lw or len(words) == 1 else [words[0], " ".join(words[1:])]
                for li, ln in enumerate(lines):
                    text(cv, ln, lx + lw / 2, 85 + (li - (len(lines) - 1) / 2) * 52, fit(ln, "anton", 50, lw), WHITE)
                cv.restore()
        # CTA and follow
        if cta and t >= cta["t0"]:
            k = back_ease((t - cta["t0"]) / .3); pulse = 1 + .04 * math.sin(t * 9)
            cv.save(); cv.translate(540, 410); cv.scale(k * pulse, k * pulse); cv.rotate(-2)
            rr = skia.RRect.MakeRectXY(skia.Rect(-400, -78, 400, 78), 40, 40)
            cv.drawRRect(rr, paint(CYAN)); cv.drawRRect(rr, stroke(OUT, 7))
            text(cv, "COMMENT A, B, C OR D", 0, -16, fit("COMMENT A, B, C OR D", "anton", 70, 740), "#12051f")
            text(cv, "MOST LIKED COMMENT WINS", 0, 44, font("anton", 38), "#12051f")
            cv.restore()
        if fol and t >= fol["t0"]:
            k = back_ease((t - fol["t0"]) / .3)
            cv.save(); cv.translate(540, 560); cv.scale(k, k)
            rr = skia.RRect.MakeRectXY(skia.Rect(-280, -50, 280, 50), 50, 50)
            cv.drawRRect(rr, paint(PINK)); cv.drawRRect(rr, stroke(OUT, 6))
            text(cv, "FOLLOW TO WATCH IT GROW" if day > 1 else "FOLLOW TO SEE IT HATCH", 0, 0, fit("FOLLOW TO WATCH IT GROW", "anton", 50, 500), WHITE)
            cv.restore()
        if fin and t >= fin["t0"]:
            k = back_ease((t - fin["t0"]) / .3)
            cv.save(); cv.translate(540, 1400); cv.scale(k, k)
            rr = skia.RRect.MakeRectXY(skia.Rect(-430, -120, 430, 120), 50, 50)
            cv.drawRRect(rr, paint(CYAN)); cv.drawRRect(rr, stroke(OUT, 7))
            text(cv, "WHAT SHOULD WE BUILD NEXT?", 0, -30, fit("WHAT SHOULD WE BUILD NEXT?", "anton", 70, 800), "#12051f")
            text(cv, "COMMENT YOUR IDEA!", 0, 50, font("anton", 52), "#12051f")
            cv.restore()
        # captions (hidden while the cards are up, which already say it)
        chunk = next((c for c in caps if c[0][1] <= t < c[-1][2] + .12), None)
        if chunk and t < t_opt and not (fin and t >= fin["t0"]): draw_caption(cv, chunk, t, 1320)
        elif chunk and opts_s and t >= t_opt and (not cta or t < cta["t0"]): pass
        arr = surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
        if still is None: ff.stdin.write(arr.tobytes())
        else: shots.append(arr)
    if still is not None: return shots
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("wrote", out, f"{total:.1f}s")

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    if len(sys.argv) > 3 and sys.argv[3] == "--still":
        from PIL import Image
        ts = [float(x) for x in sys.argv[4].split(",")]
        shots = render(spec, None, still=ts)
        ims = [Image.fromarray(a).convert("RGB").resize((360, 640)) for a in shots]
        sheet = Image.new("RGB", (360 * len(ims), 640))
        for i, im in enumerate(ims): sheet.paste(im, (i * 360, 0))
        sheet.save(sys.argv[5])
    else:
        render(spec, sys.argv[2])
