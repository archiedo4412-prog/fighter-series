"""Render one day of the "YOU build this fighter" series as a 1080x1920 video.

Usage: python3 render.py spec.json out.mp4
The spec describes the fighter so far, what is revealed today, the voiceover
script (as segments) and tomorrow's options. Voice: Kokoro (local, free).
"""
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda *p: os.path.join(HERE, "assets", *p)
W, H, FPS, SR = 1080, 1920, 30, 24000
INK = "#12051f"; PINK = "#ff3fd8"; CYAN = "#46e5ff"; GOLD = "#ffd23f"; WHITE = "#f4eeff"
EL = {"fire": ("#ff5a1f", "#ffd23f"), "lightning": ("#ffe94a", "#46e5ff"), "ice": ("#8fe3ff", "#effcff"),
      "shadow": ("#8a4dff", "#d9c4ff"), "poison": ("#7dff4a", "#e1ffc9"), "gold": ("#ffd23f", "#fff3c4"),
      "steel": ("#c7cde6", "#ffffff"), "plasma": ("#ff3fd8", "#ffd2f6")}
BASE_STATS = {"robot": [40, 60, 30, 20], "beast": [55, 45, 40, 20], "ninja": [45, 30, 65, 20], "wizard": [25, 30, 35, 70]}
F = lambda name, size: ImageFont.truetype(A("fonts", name), size)

# ---------------------------------------------------------------- drawing
class Pen:
    def __init__(s, img, k=2):
        s.d = ImageDraw.Draw(img); s.k = k
    def _b(s, b): return [v * s.k for v in b]
    def e(s, *b, fill, ol=INK, w=6): s.d.ellipse(s._b(b), fill=fill, outline=ol, width=w * s.k if ol else 0)
    def r(s, *b, rad=20, fill, ol=INK, w=6): s.d.rounded_rectangle(s._b(b), radius=rad * s.k, fill=fill, outline=ol, width=w * s.k if ol else 0)
    def p(s, pts, fill, ol=INK, w=6):
        q = [(x * s.k, y * s.k) for x, y in pts]
        s.d.polygon(q, fill=fill)
        if ol: s.d.line(q + [q[0]], fill=ol, width=w * s.k, joint="curve")
    def l(s, pts, fill, w=6): s.d.line([(x * s.k, y * s.k) for x, y in pts], fill=fill, width=w * s.k, joint="curve")
    def arc(s, *b, start, end, fill, w=6): s.d.arc(s._b(b), start, end, fill=fill, width=w * s.k)

mir = lambda pts: [(700 - x, y) for x, y in pts]

def draw_base(P, f):
    b = f["base"]; c = f.get("color")
    if b == "robot":
        m = c or "#dfe3ff"; g = "#9aa0c8"
        for x in (270, 380): P.r(x, 660, x + 50, 790, fill=g)
        for x in (250, 370): P.r(x, 770, x + 80, 812, rad=18, fill=g)
        P.r(320, 395, 380, 440, rad=8, fill=g)
        P.r(220, 430, 480, 690, rad=40, fill=m)
        P.r(280, 480, 420, 600, fill="#1a0b33"); P.e(325, 515, 375, 565, fill=PINK, ol=None)
        return dict(arms=m, hands=g)
    if b == "beast":
        m = c or "#3fcf7a"; belly = "#c4f7d3"; dk = "#239656"
        wing = [(270, 470), (60, 290), (110, 420), (50, 470), (120, 520), (90, 590), (260, 570)]
        P.p(wing, dk); P.p(mir(wing), dk)
        P.p([(430, 690), (610, 740), (680, 640), (640, 760), (440, 760)], m)
        for x in (240, 370): P.e(x, 650, x + 90, 805, fill=m)
        P.e(210, 420, 490, 735, fill=m); P.e(268, 485, 432, 722, fill=belly, w=4)
        return dict(arms=m, hands=m)
    if b == "ninja":
        m = c or "#2b2440"
        P.p([(430, 240), (640, 190), (610, 250), (650, 300), (440, 290)], PINK)
        for x in (270, 375): P.r(x, 650, x + 55, 795, fill=m)
        for x in (250, 368): P.r(x, 775, x + 85, 812, rad=16, fill="#1a1428")
        P.p([(230, 430), (470, 430), (452, 692), (248, 692)], m)
        P.l([(250, 440), (440, 600)], "#4a3f6b", 10); P.l([(450, 440), (260, 600)], "#4a3f6b", 10)
        P.r(240, 580, 460, 622, rad=8, fill=PINK)
        return dict(arms=m, hands="#cfc4ff")
    if b == "wizard":
        m = c or "#5b4bff"
        P.p([(250, 420), (450, 420), (525, 800), (175, 800)], m)
        P.r(175, 780, 525, 808, rad=10, fill=GOLD)
        P.l([(350, 430), (350, 780)], GOLD, 8)
        return dict(arms=m, hands="#f2c6a0", sleeve=True)

def draw_arms(P, f, a):
    if a.get("sleeve"):
        sl = [(255, 440), (150, 590), (235, 640), (290, 520)]
        P.p(sl, a["arms"]); P.p(mir(sl), a["arms"])
    else:
        P.r(165, 450, 232, 612, rad=30, fill=a["arms"]); P.r(468, 450, 535, 612, rad=30, fill=a["arms"])
    P.e(165, 578, 235, 645, fill=a["hands"]); P.e(465, 578, 535, 645, fill=a["hands"])

def draw_head(P, f):
    b = f["base"]; c = f.get("color")
    if b == "robot":
        m = c or "#dfe3ff"
        P.l([(350, 195), (350, 130)], INK, 10); P.e(328, 105, 372, 150, fill=PINK)
        P.r(195, 270, 228, 345, rad=10, fill=PINK); P.r(472, 270, 505, 345, rad=10, fill=PINK)
        P.r(220, 190, 480, 410, rad=60, fill=m)
        P.r(250, 250, 450, 352, rad=40, fill="#1a0b33")
        P.r(285, 280, 335, 322, rad=12, fill=CYAN, ol=None); P.r(365, 280, 415, 322, rad=12, fill=CYAN, ol=None)
    elif b == "beast":
        m = c or "#3fcf7a"
        horn = [(255, 220), (205, 85), (300, 195)]
        P.p(horn, "#fff3c4"); P.p(mir(horn), "#fff3c4")
        P.e(215, 165, 485, 420, fill=m); P.e(280, 300, 420, 425, fill="#c4f7d3", w=4)
        P.e(318, 335, 336, 352, fill=INK, ol=None); P.e(364, 335, 382, 352, fill=INK, ol=None)
        for x in (265, 375):
            P.e(x, 235, x + 60, 295, fill="#ffe94a", w=5); P.r(x + 24, 241, x + 36, 289, rad=6, fill=INK, ol=None)
        for x in (300, 385): P.p([(x, 395), (x + 15, 395), (x + 8, 418)], "#ffffff", w=3)
    elif b == "ninja":
        m = c or "#2b2440"
        P.e(235, 180, 465, 410, fill=m)
        P.r(250, 252, 450, 322, rad=30, fill="#f2c6a0")
        P.r(240, 212, 460, 244, rad=10, fill=PINK)
        P.p([(285, 272), (340, 285), (335, 308), (290, 300)], INK, ol=None)
        P.p([(415, 272), (360, 285), (365, 308), (410, 300)], INK, ol=None)
        P.e(306, 284, 316, 294, fill="#ffffff", ol=None); P.e(374, 284, 384, 294, fill="#ffffff", ol=None)
    elif b == "wizard":
        m = c or "#5b4bff"
        P.e(255, 225, 445, 410, fill="#f2c6a0")
        P.p([(258, 335), (442, 335), (425, 490), (350, 560), (275, 490)], WHITE)
        P.e(330, 305, 370, 348, fill="#e0a880", w=4)
        P.e(298, 280, 326, 308, fill=INK, ol=None); P.e(374, 280, 402, 308, fill=INK, ol=None)
        P.e(195, 215, 505, 282, fill=m)
        P.p([(258, 245), (442, 245), (395, 95), (470, 25), (335, 105)], m)
        for x, y in ((320, 200), (380, 150), (360, 225)): P.p([(x, y - 14), (x + 5, y - 4), (x + 15, y), (x + 5, y + 4), (x, y + 14), (x - 5, y + 4), (x - 15, y), (x - 5, y - 4)], GOLD, ol=None)

def draw_armor(P, f):
    c1, c2 = EL[f["armor"].get("element", "steel")]
    P.p([(232, 440), (468, 440), (452, 600), (350, 652), (248, 600)], c1)
    P.p([(262, 458), (438, 458), (430, 520), (270, 520)], c2, ol=None)
    P.e(168, 415, 262, 492, fill=c1); P.e(438, 415, 532, 492, fill=c1)

def draw_weapon(P, f):
    wpn = f["weapon"]; c1, c2 = EL[wpn.get("element", "steel")]; k = wpn["kind"]
    if k == "sword":
        P.p([(505, 585), (545, 585), (615, 175), (585, 160)], c1)
        P.l([(528, 575), (598, 185)], c2, 6)
        P.r(462, 580, 590, 612, rad=10, fill=GOLD); P.r(510, 612, 542, 690, rad=8, fill="#3a2a1a")
    elif k == "claws":
        for hx in (200, 500):
            for j in (-1, 0, 1):
                x = hx + j * 26
                P.p([(x - 8, 640), (x + 8, 640), (x + j * 30 + 4, 760)], c1, w=4)
    elif k == "hammer":
        P.r(493, 300, 527, 705, rad=10, fill="#6b4b2a")
        P.r(410, 205, 610, 330, rad=22, fill=c1); P.r(425, 218, 595, 245, rad=10, fill=c2, ol=None)
    elif k == "bow":
        P.arc(380, 260, 640, 960, start=-75, end=75, fill=INK, w=24)
        P.arc(380, 260, 640, 960, start=-75, end=75, fill=c1, w=14)
        P.l([(544, 236), (544, 984)], c2, 4)
    elif k == "staff":
        P.r(491, 190, 509, 805, rad=8, fill="#6b4b2a")
        P.e(455, 120, 545, 210, fill=c1); P.e(475, 135, 505, 165, fill=c2, ol=None)

def fighter_img(f, silhouette=False):
    img = Image.new("RGBA", (1400, 1700), (0, 0, 0, 0)); P = Pen(img)
    P.e(200, 780, 500, 835, fill=(0, 0, 0, 110), ol=None)
    a = draw_base(P, f)
    if f.get("armor"): draw_armor(P, f)
    draw_arms(P, f, a)
    draw_head(P, f)
    if f.get("weapon"): draw_weapon(P, f)
    img = img.resize((700, 850), Image.LANCZOS)
    if silhouette:
        al = img.split()[3]
        sil = Image.new("RGBA", img.size, "#1a0b33"); sil.putalpha(al)
        edge = al.filter(ImageFilter.MaxFilter(9))
        glow = Image.new("RGBA", img.size, PINK); glow.putalpha(edge.point(lambda v: v // 2))
        img = Image.alpha_composite(glow, sil)
        d = ImageDraw.Draw(img); d.text((350, 430), "?", font=F("anton.woff", 300), fill=PINK, anchor="mm")
    return img

def sidekick_img(sk):
    img = Image.new("RGBA", (280, 280), (0, 0, 0, 0)); P = Pen(img); k = sk["kind"]
    if k == "drone":
        P.l([(40, 40), (100, 40)], INK, 6); P.l([(40, 40), (100, 40)], CYAN, 3)
        P.r(15, 45, 125, 100, rad=22, fill="#dfe3ff"); P.e(52, 55, 88, 90, fill=CYAN)
    elif k == "pup":
        P.p([(25, 40), (45, 0), (65, 35)], "#e08a2e"); P.p([(75, 35), (95, 0), (115, 40)], "#e08a2e")
        P.e(20, 25, 120, 120, fill="#ffb35c"); P.e(45, 55, 60, 72, fill=INK, ol=None); P.e(80, 55, 95, 72, fill=INK, ol=None)
        P.e(62, 80, 78, 92, fill=INK, ol=None)
    elif k == "ghost":
        P.p([(25, 70), (30, 30), (70, 10), (110, 30), (115, 70), (115, 125), (95, 110), (80, 128), (60, 110), (45, 128), (25, 112)], "#f4eeff")
        P.e(48, 50, 64, 70, fill=INK, ol=None); P.e(76, 50, 92, 70, fill=INK, ol=None)
    else:
        c1, c2 = EL[sk.get("element", "plasma")]
        P.e(20, 20, 120, 120, fill=c1); P.e(40, 35, 70, 62, fill=c2, ol=None)
    return img.resize((140, 140), Image.LANCZOS)

def aura_img(power):
    c1, _ = EL[power.get("element", "plasma")]
    img = Image.new("RGBA", (900, 1050), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.ellipse((130, 120, 770, 1000), fill=c1)
    return img.filter(ImageFilter.GaussianBlur(70))

def stats(f):
    s = list(BASE_STATS[f["base"]])
    if f.get("weapon"): s[0] += 20 if f["weapon"]["kind"] in ("sword", "claws", "hammer") else 10; s[3] += 0 if f["weapon"]["kind"] in ("sword", "claws", "hammer") else 10
    if f.get("armor"): s[1] += 25
    if f.get("power"): s[3] += 25
    if f.get("sidekick"): s[2] += 15
    if f.get("move"): s[0] += 10
    if f.get("cry"): s[2] += 10
    if f.get("name"): s = [v + 5 for v in s]
    return [min(v, 100) for v in s]

# ---------------------------------------------------------------- audio
def make_voice(spec):
    from kokoro_onnx import Kokoro
    k = Kokoro(A("voice", "kokoro-v1.0.int8.onnx"), A("voice", "voices-v1.0.bin"))
    v = spec.get("voice", "am_michael"); lang = "en-gb" if v.startswith("b") else "en-us"
    parts, t, segs = [], 0.35, []
    parts.append(np.zeros(int(.35 * SR), np.float32))
    for sg in spec["segments"]:
        a, sr = k.create(sg["text"], voice=v, speed=spec.get("speed", 1.05), lang=lang)
        a = np.asarray(a, np.float32); d = len(a) / SR
        segs.append(dict(sg, t0=t, t1=t + d)); parts.append(a)
        gap = sg.get("pause", .22); parts.append(np.zeros(int(gap * SR), np.float32)); t += d + gap
    v = np.concatenate(parts); v = v / (np.abs(v).max() + 1e-6) * .9
    return v, segs

def make_mix(voice, total, t_reveal):
    n = int(total * SR); out = np.zeros(n, np.float32); out[:len(voice)] += voice
    beat = 60 / 100; tt = np.arange(int(.3 * SR)) / SR
    kick = np.sin(2 * np.pi * (45 + 110 * np.exp(-tt * 25)) * tt) * np.exp(-tt * 12)
    rng = np.random.default_rng(1); hat = np.diff(rng.standard_normal(int(.05 * SR) + 1)) * np.exp(-np.arange(int(.05 * SR)) / SR * 70) * .25
    i = 0
    while i * beat < total:
        s = int(i * beat * SR); e = min(n, s + len(kick)); out[s:e] += kick[:e - s] * .13
        s2 = int((i + .5) * beat * SR); e2 = min(n, s2 + len(hat))
        if s2 < n: out[s2:e2] += hat[:e2 - s2] * .5
        i += 1
    if t_reveal is not None:
        tb = np.arange(int(1.2 * SR)) / SR
        boom = np.sin(2 * np.pi * 55 * tb) * np.exp(-tb * 3) * .55 + rng.standard_normal(len(tb)) * np.exp(-tb * 18) * .25
        s = int(t_reveal * SR); e = min(n, s + len(boom)); out[s:e] += boom[:e - s]
    out = np.clip(out, -1, 1)
    return out

# ---------------------------------------------------------------- frames
def bg():
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H; c = (int(14 + 30 * math.sin(t * math.pi)), int(5 + 8 * t), int(28 + 45 * math.sin(t * math.pi)))
        d.line([(0, y), (W, y)], fill=c)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse((90, 450, 990, 1250), fill=(255, 63, 216, 70)); glow = glow.filter(ImageFilter.GaussianBlur(120))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    d = ImageDraw.Draw(img); hz = 1140
    for i in range(-14, 15):
        d.line([(540 + i * 40, hz), (540 + i * 260, H)], fill=(255, 63, 216, 60), width=2)
    for j in range(12):
        y = hz + (j ** 1.8) * 9
        d.line([(0, y), (W, y)], fill=(255, 63, 216, 50), width=2)
    return img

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
    return [(" ".join(w for w, _, _ in c), c[0][1], c[-1][2]) for c in chunks]

def text_c(d, xy, s, font, fill, stroke=0, sf=INK):
    d.text(xy, s, font=font, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=sf)

def fit(d, s, font_name, size, maxw):
    while size > 20:
        f = F(font_name, size)
        if d.textlength(s, font=f) <= maxw: return f
        size -= 4
    return F(font_name, size)

def render(spec, out):
    f_after = spec["fighter"]; slot = spec["reveal"]["slot"]
    f_before = dict(f_after)
    if slot != "base": f_before[slot] = None
    img_before = fighter_img(f_after, silhouette=True) if slot == "base" else fighter_img(f_before)
    img_after = fighter_img(f_after)
    aura = aura_img(f_after["power"]) if f_after.get("power") else None
    side = sidekick_img(f_after["sidekick"]) if f_after.get("sidekick") else None
    voice, segs = make_voice(spec)
    t_rev = next((s["t0"] for s in segs if s.get("reveal")), None)
    t_opt = next((s["t0"] for s in segs if s.get("options")), 1e9)
    ol = next((s for s in segs if s.get("optlist")), None)
    t_fol = next((s["t0"] for s in segs if s.get("follow")), None); idea = next((s for s in segs if s.get("idea")), None)
    t_hook = next((s for s in segs if s.get("hook")), None)
    pk = {s["perk"]: s for s in segs if "perk" in s}; part = f_after.get(slot); perks = (spec.get("perks") or (part.get("perks", []) if isinstance(part, dict) else [])) if pk else []
    total = len(voice) / SR + 1.6
    mix = make_mix(voice, total, t_rev)
    wav = out + ".wav"
    import soundfile as sf; sf.write(wav, mix, SR)
    caps = words_timed(segs); BG = bg()
    st_b, st_a = stats(f_before) if slot != "base" else [0, 0, 0, 0], stats(f_after)
    fT, fS, fC, fL = F("anton.woff", 150), F("chakra-bold.woff", 46), F("anton.woff", 92), F("chakra-bold.woff", 40)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                           "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    N = int(total * FPS)
    for i in range(N):
        t = i / FPS; fr = BG.copy(); d = ImageDraw.Draw(fr)
        revealed = (t_rev is None or t >= t_rev) and not spec.get("mystery"); fimg = img_after if revealed else img_before
        bob = math.sin(t * 2 * math.pi * .7) * 10
        sc = 1.0
        if t_rev is not None and 0 <= t - t_rev < .35: sc = 1 + .25 * (1 - (t - t_rev) / .35) ** 2
        if revealed and aura is not None:
            a = aura.copy(); a.putalpha(a.split()[3].point(lambda v, p=.75 + .25 * math.sin(t * 6): int(v * p)))
            fr.alpha_composite(a, (540 - 450, 340))
        fw, fh = int(700 * sc), int(850 * sc); im = fimg if sc == 1 else fimg.resize((fw, fh), Image.BILINEAR)
        if 1 in pk and pk[1]["t0"] <= t < pk[1]["t1"]:  # shadow walk: sink into a shadow and rise again
            k = (t - pk[1]["t0"]) / max(.1, pk[1]["t1"] - pk[1]["t0"]); a = abs(math.sin(k * math.pi * 2))
            d.ellipse((240, 1150, 840, 1230), fill=(10, 0, 25))
            im = im.copy(); im.putalpha(im.split()[3].point(lambda v, a=a: int(v * (1 - .85 * a))))
        fr.alpha_composite(im, (540 - fw // 2, int(370 + bob - (fh - 850) / 2)))
        if 0 in pk and pk[0]["t0"] <= t < pk[0]["t1"]:  # shadow strike: arrow flies into a shadow on the floor
            k = ((t - pk[0]["t0"]) % 1.2) / 1.2; x = int(-100 + k * 1300)
            d.ellipse((760, 1140, 1060, 1200), fill=(10, 0, 25)); d.line([(x - 220, 1060 + k * 110), (x, 1080 + k * 110)], fill=(170, 90, 255), width=14)
            d.polygon([(x + 30, 1080 + k * 110), (x - 10, 1060 + k * 110), (x - 10, 1100 + k * 110)], fill=(210, 160, 255))
        if 2 in pk and pk[2]["t0"] <= t < pk[2]["t1"] + .4:  # life-drain explosion every tenth shot
            k = ((t - pk[2]["t0"]) % 1.0); r = int(60 + 520 * k)
            ring = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(ring)
            rd.ellipse((540 - r, 780 - r, 540 + r, 780 + r), outline=(160, 60, 255, int(230 * (1 - k))), width=40)
            rd.ellipse((540 - r // 3, 780 - r // 3, 540 + r // 3, 780 + r // 3), fill=(120, 255, 140, int(120 * (1 - k))))
            fr.alpha_composite(ring)
            text_c(d, (900, 520), "x10", F("anton.woff", 90), (190, 120, 255), stroke=6)
        if revealed and side is not None:
            fr.alpha_composite(side, (800, int(420 + math.sin(t * 3) * 18)))
        # title
        dt = min(1, t / .35); ts = F("anton.woff", int(150 + 60 * (1 - dt)))
        text_c(d, (546, 196), f"DAY {spec['day']}/10", ts, PINK); text_c(d, (540, 190), f"DAY {spec['day']}/10", ts, WHITE)
        fn = (f_after if revealed else f_before).get("name")
        text_c(d, (540, 300), f"{spec['platform'].upper()}'S {fn.upper()}" if fn else f"{spec['platform'].upper()} BUILDS A FIGHTER", fS, CYAN)
        ff_ = f_after if revealed else f_before
        chips = [x for x in (ff_.get("move"), ("“" + ff_["cry"] + "”") if ff_.get("cry") else None) if x]
        if chips: text_c(d, (540, 352), "   ·   ".join(chips), F("chakra-bold.woff", 34), GOLD)
        # caption
        cap = next((c for c in caps if c[1] <= t < c[2] + .15), None)
        if cap:
            fc = fit(d, cap[0].upper(), "anton.woff", 92, 960)
            text_c(d, (540, 1240), cap[0].upper(), fc, WHITE, stroke=8)
        # panel
        if t < t_opt and spec.get("mystery"):
            pass
        elif t < t_opt and pk and t >= pk[0]["t0"]:
            for j, pp in enumerate(perks):
                if j not in pk or t < pk[j]["t0"]: continue
                y = 1330 + j * 112 + int(max(0, 1 - (t - pk[j]["t0"]) / .25) * 50); on = pk[j]["t0"] <= t < pk[j]["t1"]
                d.rounded_rectangle((90, y, 990, y + 96), 24, fill="#3a1a66" if on else "#1d0c3a", outline=WHITE if on else "#9a5cff", width=6)
                d.text((130, y + 48), "POWER " + str(j + 1), font=F("anton.woff", 40), fill=(190, 120, 255), anchor="lm")
                lf = fit(d, pp["name"].upper(), "anton.woff", 52, 400 if pp.get("from") else 600); d.text((340, y + 48), pp["name"].upper(), font=lf, fill=WHITE, anchor="lm")
                if pp.get("from"):
                    d.rounded_rectangle((770, y + 24, 970, y + 72), 16, fill=GOLD); text_c(d, (870, y + 48), "VIEWER IDEA", F("anton.woff", 30), INK)
        elif t < t_opt:
            labels = ["Attack", "Defence", "Speed", "Magic"]
            p = min(1, max(0, (t - (t_rev or 0)) / .8)) if revealed else 0
            for j, lab in enumerate(labels):
                y = 1340 + j * 74; v = st_b[j] + (st_a[j] - st_b[j]) * p
                d.text((110, y + 26), lab, font=fL, fill=WHITE, anchor="lm")
                d.rounded_rectangle((330, y + 8, 930, y + 44), 18, fill="#2a1650")
                if v > 0: d.rounded_rectangle((330, y + 8, 330 + 600 * v / 100, y + 44), 18, fill=PINK if j % 2 == 0 else CYAN)
        else:
            k = (t - t_opt) / .3; opts = spec["options"]
            hi = -1
            if ol and ol["t0"] <= t < ol["t1"]: hi = min(len(opts) - 1, int((t - ol["t0"]) / (ol["t1"] - ol["t0"]) * len(opts)))
            for j, o in enumerate(opts):
                x = 100 + (j % 2) * 430; y = 1330 + (j // 2) * 165 + int(max(0, 1 - k) * 60)
                c1, c2 = EL.get(o.get("element", "plasma"), EL["plasma"])
                d.rounded_rectangle((x, y, x + 400, y + 140), 26, fill="#3a1a66" if j == hi else "#1d0c3a", outline=WHITE if j == hi else c1, width=6)
                d.ellipse((x + 22, y + 32, x + 98, y + 108), fill=c1)
                text_c(d, (x + 60, y + 72), o["key"], F("anton.woff", 52), INK)
                lf = fit(d, o["label"], "chakra-bold.woff", 40, 270)
                d.text((x + 116, y + 72), o["label"], font=lf, fill=WHITE, anchor="lm")
        if t_hook and t < t_hook["t1"] + .2:  # opening hook
            k = min(1, t / .25); y = int(1060 - 40 * (1 - k))
            d.rounded_rectangle((170, y - 50, 910, y + 50), 30, fill=GOLD); text_c(d, (540, y), "BUILT BY YOU", F("anton.woff", 80), INK)
        if idea and idea["t0"] <= t < (t_fol or 1e9):  # "should we add this as well?"
            k = min(1, (t - idea["t0"]) / .25)
            ov = Image.new("RGBA", (W, H), (10, 4, 24, int(190 * k))); fr.alpha_composite(ov); d = ImageDraw.Draw(fr)
            y0 = 560 + int(60 * (1 - k))
            d.rounded_rectangle((70, y0, 1010, y0 + 820), 50, fill="#1d0c3a", outline=GOLD, width=8)
            d.rounded_rectangle((330, y0 - 40, 750, y0 + 40), 30, fill=GOLD); text_c(d, (540, y0), "VIEWER IDEA", F("anton.woff", 52), INK)
            fq = F("anton.woff", 76); words, lines, cur = ("“" + idea["idea"].upper() + "”").split(), [], ""
            for w_ in words:
                tt = (cur + " " + w_).strip()
                if d.textlength(tt, font=fq) <= 820: cur = tt
                else: lines.append(cur); cur = w_
            lines.append(cur); lines = lines[:5]; yy = y0 + 330 - (len(lines) - 1) * 46
            for l_ in lines: text_c(d, (540, yy), l_, fq, WHITE); yy += 92
            text_c(d, (540, y0 + 640), "SHOULD WE ADD THIS TOO?", F("anton.woff", 66), GOLD)
            for j_, (lab, col) in enumerate((("YES", CYAN), ("NO", PINK))):
                x_ = 330 + j_ * 420; d.rounded_rectangle((x_ - 150, y0 + 690, x_ + 150, y0 + 780), 30, fill=col); text_c(d, (x_, y0 + 735), lab, F("anton.woff", 60), INK)
        if t_fol is not None and t >= t_fol:  # follow ask
            k = min(1, (t - t_fol) / .25); pulse = 1 + .04 * math.sin((t - t_fol) * 8)
            ov = Image.new("RGBA", (W, H), (10, 4, 24, int(170 * k))); fr.alpha_composite(ov); d = ImageDraw.Draw(fr)
            bw, bh = int(820 * pulse), int(220 * pulse); y = 1500
            d.rounded_rectangle((540 - bw // 2, y - bh // 2, 540 + bw // 2, y + bh // 2), 50, fill=PINK, outline=WHITE, width=8)
            nxt = "THE FINAL FIGHT" if spec["day"] == 9 else f"DAY {spec['day'] + 1}"
            text_c(d, (540, y - 38), "FOLLOW", F("anton.woff", 110), WHITE, stroke=6); text_c(d, (540, y + 62), f"DON'T MISS {nxt}", F("anton.woff", 56), WHITE, stroke=4)
        if t_rev is not None and 0 <= t - t_rev < .25:
            fl = Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - (t - t_rev) / .25)))); fr.alpha_composite(fl)
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("wrote", out, f"{total:.1f}s")

# ---------------------------------------------------------------- day 10 fight
def fight_plan(fa, fb, seed):
    """Deterministic fight from stats: returns hits [(attacker 0/1, damage)] and winner."""
    rng = np.random.default_rng(seed); sa, sb = stats(fa), stats(fb); hp = [100.0, 100.0]; hits = []
    pw = [sa[0] + sa[3] * .8, sb[0] + sb[3] * .8]; df = [sa[1], sb[1]]; sp = [sa[2], sb[2]]
    turn = 0 if sp[0] >= sp[1] else 1
    while min(hp) > 0 and len(hits) < 12:
        dmg = max(6, pw[turn] * .32 - df[1 - turn] * .12 + rng.uniform(-4, 7))
        dmg = min(dmg, hp[1 - turn]); hp[1 - turn] -= dmg; hits.append((turn, dmg)); turn = 1 - turn
    win = 0 if hp[1] <= hp[0] else 1
    return hits, win

def render_fight(spec, out):
    fa, fb = spec["fighters"][0]["fighter"], spec["fighters"][1]["fighter"]
    na, nb = spec["fighters"][0]["label"], spec["fighters"][1]["label"]
    ia, ib = fighter_img(fa).resize((440, 534), Image.LANCZOS), fighter_img(fb).resize((440, 534), Image.LANCZOS).transpose(Image.FLIP_LEFT_RIGHT)
    hits, win = fight_plan(fa, fb, spec.get("seed", 10))
    voice, segs = make_voice(spec)
    t_fight = next((s["t0"] for s in segs if s.get("fight")), 3.0)
    t_win = next((s["t0"] for s in segs if s.get("winner")), None)
    gap = .9; t_end_fight = t_fight + len(hits) * gap
    if t_win is None or t_win < t_end_fight + .4:  # keep the winner line after the last hit
        shift = (t_end_fight + .4) - (t_win or 0)
        pad = np.zeros(int(max(0, shift) * SR), np.float32); k = next(i for i, s in enumerate(segs) if s.get("winner"))
        cut = int(segs[k]["t0"] * SR); voice = np.concatenate([voice[:cut], pad, voice[cut:]])
        for s in segs[k:]: s["t0"] += shift; s["t1"] += shift
        t_win = segs[k]["t0"]
    total = len(voice) / SR + 2.0
    mix = make_mix(voice, total, t_win)
    for j, (who, dmg) in enumerate(hits):  # impact sounds
        tb = np.arange(int(.35 * SR)) / SR; hit = (np.random.default_rng(j).standard_normal(len(tb)) * np.exp(-tb * 25) * .35 + np.sin(2 * np.pi * 90 * tb) * np.exp(-tb * 14) * .4)
        s0 = int((t_fight + j * gap + .35) * SR); e0 = min(len(mix), s0 + len(hit)); mix[s0:e0] = np.clip(mix[s0:e0] + hit[:e0 - s0], -1, 1)
    wav = out + ".wav"; import soundfile as sf; sf.write(wav, mix, SR)
    caps = words_timed(segs); BG = bg()
    fS = F("chakra-bold.woff", 40)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                           "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    for i in range(int(total * FPS)):
        t = i / FPS; fr = BG.copy(); d = ImageDraw.Draw(fr)
        hp = [100.0, 100.0]; lunge = [0, 0]; flash = None
        for j, (who, dmg) in enumerate(hits):
            th = t_fight + j * gap
            if t >= th + .35: hp[1 - who] -= dmg
            if th <= t < th + .5:
                ph = (t - th) / .5; lunge[who] = math.sin(ph * math.pi) * 110 * (1 if who == 0 else -1)
                if .6 < ph < .8: flash = (1 - who, dmg)
        over = t_win is not None and t >= t_win
        for k, (img, x0) in enumerate(((ia, 40), (ib, 600))):
            bob = math.sin(t * 2 * math.pi * .9 + k) * 8; im = img; ox = oy = 0
            if over and k != win:
                fall = min(1, (t - t_win) / .5); ang = (35 if k == 0 else -35) * fall
                im = img.rotate(ang, expand=True, resample=Image.BICUBIC)
                im.putalpha(im.split()[3].point(lambda v, f_=fall: int(v * (1 - .55 * f_))))
                ox = (img.width - im.width) // 2; oy = (img.height - im.height) // 2 + int(60 * fall)
            fr.alpha_composite(im, (int(x0 + lunge[k] + ox), int(660 + bob + oy)))
            if flash and flash[0] == k:
                d.text((x0 + 220, 680), f"-{int(flash[1])}", font=F("anton.woff", 110), fill=GOLD, anchor="mm", stroke_width=6, stroke_fill=INK)
        dt = min(1, t / .35)
        text_c(d, (546, 166), "DAY 10/10", F("anton.woff", int(130 + 50 * (1 - dt))), PINK); text_c(d, (540, 160), "DAY 10/10", F("anton.woff", int(130 + 50 * (1 - dt))), WHITE)
        text_c(d, (540, 268), "THE FINAL FIGHT", F("chakra-bold.woff", 46), CYAN)
        for k, (nm, x0) in enumerate(((na, 60), (nb, 560))):
            d.text((x0, 360), nm.upper(), font=fit(d, nm.upper(), "chakra-bold.woff", 40, 460), fill=WHITE, anchor="lm")
            d.rounded_rectangle((x0, 395, x0 + 460, 435), 18, fill="#2a1650")
            w_ = 460 * max(0, hp[k]) / 100
            if w_ > 0: d.rounded_rectangle((x0, 395, x0 + w_, 435), 18, fill=PINK if k == 0 else CYAN)
        text_c(d, (540, 470), "VS", F("anton.woff", 90), GOLD, stroke=6)
        cap = next((c for c in caps if c[1] <= t < c[2] + .15), None)
        if cap: text_c(d, (540, 1380), cap[0].upper(), fit(d, cap[0].upper(), "anton.woff", 92, 960), WHITE, stroke=8)
        if over:
            k = min(1, (t - t_win) / .3); nm = (na, nb)[win]
            text_c(d, (540, 1520), "WINNER", F("anton.woff", int(70 + 30 * (1 - k))), GOLD, stroke=6)
            text_c(d, (540, 1610), nm.upper(), fit(d, nm.upper(), "anton.woff", 100, 960), WHITE, stroke=8)
            if t - t_win < .25: fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - (t - t_win) / .25)))))
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("wrote", out, f"{total:.1f}s winner:", (na, nb)[win])

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    (render_fight if spec.get("fight") else render)(spec, sys.argv[2])
