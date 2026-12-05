"""Render one episode of the UNIT 7 story series as a 1080x1920 Short.

Usage: python3 story.py <episode number> <out.mp4>   (script in unit7/episodes.json)
Each line is [speaker, scene, fx, text]. Speakers: N narrator, O the Overseer, U Unit Three.
"""
import json, math, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter
from render import F, Pen, fighter_img, words_timed, text_c, fit, A, W, H, FPS, SR, INK, CYAN, PINK, WHITE

HERE = os.path.dirname(os.path.abspath(__file__))
SW, SH = 1188, 2112  # scene canvas, 10% bigger than the frame for slow camera moves
RED = "#ff2a4d"; METAL = "#2a1f45"; DARK = "#0d0718"
VOICE = {"N": ("bm_george", 1.0, "en-gb"), "O": ("am_fenrir", .88, "en-us"), "U": ("am_onyx", .95, "en-us")}
CAPC = {"N": WHITE, "O": RED, "U": "#ffb35c"}
WORD = ["zero", "one", "two", "three", "four", "five", "six"]

# ------------------------------------------------------------ scenes
def canvas(top="#120821", bot="#05020b"):
    img = Image.new("RGBA", (SW, SH)); d = ImageDraw.Draw(img)
    a, b = Image.new("RGB", (1, 1), top).getpixel((0, 0)), Image.new("RGB", (1, 1), bot).getpixel((0, 0))
    for y in range(SH):
        t = y / SH; d.line([(0, y), (SW, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    return img

def glow(img, xy, r, color, blur=60):
    g = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse((xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r), fill=color)
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(blur)))

def robot(w, dark=False, color=None):
    f = {"base": "robot"}
    if color: f["color"] = color
    im = fighter_img(f).resize((w, int(w * 850 / 700)), Image.LANCZOS)
    if dark:
        al = im.split()[3]; im = Image.new("RGBA", im.size, "#1c1430"); im.putalpha(al)
    return im

def wall(img):
    d = ImageDraw.Draw(img)
    for y in range(0, 1450, 160):
        for x in range(-40, SW, 220):
            d.rounded_rectangle((x + 10, y + 10, x + 200, y + 140), 14, fill="#170d2b", outline="#22163d", width=3)
    d.rectangle((0, 1450, SW, SH), fill="#0a0613"); d.line([(0, 1450), (SW, 1450)], fill="#3a2470", width=6)
    for i in range(1, 8): d.line([(594 - i * 160, 1450), (594 - i * 520, SH)], fill="#1a1030", width=3); d.line([(594 + i * 160, 1450), (594 + i * 520, SH)], fill="#1a1030", width=3)

def eye_small(img, x, y, r=70):
    glow(img, (x, y), r * 2, (255, 42, 77, 110), 50); d = ImageDraw.Draw(img)
    d.ellipse((x - r, y - r, x + r, y + r), fill=METAL, outline="#4a3a70", width=8)
    d.ellipse((x - r * .55, y - r * .55, x + r * .55, y + r * .55), fill=RED); d.ellipse((x - r * .2, y - r * .2, x + r * .2, y + r * .2), fill="#000")

def scene(name):
    if name.startswith("arm:"):
        text = name[4:]; img = canvas("#1a1230", "#0b0716"); d = ImageDraw.Draw(img)
        d.rounded_rectangle((60, 420, SW - 60, 1580), 80, fill="#8f93b5", outline="#5b5f80", width=14)
        d.rounded_rectangle((110, 470, SW - 110, 1530), 60, fill="#a7abcc")
        for x, y in ((170, 530), (SW - 170, 530), (170, 1470), (SW - 170, 1470)): d.ellipse((x - 22, y - 22, x + 22, y + 22), fill="#6a6e90")
        rng = np.random.default_rng(len(text))
        for _ in range(60):
            x, y = rng.uniform(150, SW - 150), rng.uniform(560, 1440); d.line([(x, y), (x + rng.uniform(-60, 60), y + rng.uniform(-8, 8))], fill="#8a8eae", width=3)
        f = fit(d, text, "anton.woff", 190, 900); words = text.split(); lines = [text] if len(text) <= 10 else [" ".join(words[i:i + 3]) for i in range(0, len(words), 3)]
        for j, l in enumerate(lines):
            y = 1000 - (len(lines) - 1) * 90 + j * 180
            for k in range(3): d.text((594 + rng.uniform(-5, 5), y + rng.uniform(-5, 5)), l, font=f, fill=(30, 22, 48, 255 - k * 70), anchor="mm")
        return img
    img = canvas(); d = ImageDraw.Draw(img)
    if name in ("factory_dark", "factory_u7"):
        wall(img); eye_small(img, 594, 330, 80)
        for i, x in enumerate(range(100, SW, 200)):
            if name == "factory_u7" and abs(x - 594) < 120: continue
            img.alpha_composite(robot(210, dark=True), (x - 105, 1450 - 250))
        if name == "factory_u7":
            glow(img, (594, 1250), 260, (70, 229, 255, 80), 80); img.alpha_composite(robot(400), (594 - 200, 1480 - 486))
    elif name == "conveyor":
        wall(img); eye_small(img, 594, 300, 70)
        d.rectangle((0, 1470, SW, 1620), fill="#1d1533"); d.rectangle((0, 1470, SW, 1488), fill="#3a2a60")
        for x in range(0, SW, 60): d.line([(x, 1500), (x + 30, 1610)], fill="#2a1f45", width=8)
    elif name == "chamber":
        wall(img); glow(img, (594, 1040), 420, (230, 240, 255, 160), 90); d = ImageDraw.Draw(img)
        d.rounded_rectangle((394, 640, 794, 1450), 30, fill="#e8f4ff", outline="#9fdcff", width=14)
        rng = np.random.default_rng(3)
        for _ in range(6):
            x = 594 + rng.uniform(-150, 150); pts = [(x, 680)]
            for k in range(6): pts.append((pts[-1][0] + rng.uniform(-50, 50), pts[-1][1] + 100))
            d.line(pts, fill=CYAN, width=5)
        d.rectangle((0, 1470, SW, 1620), fill="#1d1533")
    elif name == "grate":
        wall(img); d.rectangle((0, 1470, SW, 1620), fill="#1d1533")
        d.rounded_rectangle((430, 1000, 1000, 1400), 24, fill="#05030a", outline="#5b4a8a", width=12)
        for y in range(1040, 1380, 50): d.rectangle((460, y, 970, y + 20), fill="#3a2a60")
        img.alpha_composite(robot(320), (80, 1480 - 389))
    elif name in ("vent", "old_robot"):
        cx, cy = 594, 1000
        for k in range(14, 0, -1):
            s = k / 14; w, h = 560 * s ** 1.4 + 40, 460 * s ** 1.4 + 30
            c = int(14 + 26 * s); d.rectangle((cx - w, cy - h, cx + w, cy + h), fill=(c, c - 6, c + 18), outline=(c + 20, c + 10, c + 40), width=4)
        glow(img, (cx, cy), 60, (70, 229, 255, 160), 30)
        if name == "old_robot":
            img.alpha_composite(robot(400, color="#9a6a45"), (594 - 440, 1000))
            img.alpha_composite(robot(360).transpose(Image.FLIP_LEFT_RIGHT), (594 + 60, 1050))
    elif name in ("door", "door_open"):
        wall(img); d = ImageDraw.Draw(img)
        if name == "door_open": glow(img, (594, 850), 420, (255, 240, 220, 220), 90); d = ImageDraw.Draw(img)
        d.rectangle((300, 560, 888, 1450), fill="#fff4e0" if name == "door_open" else "#3a2f55", outline="#6b5a9a", width=16)
        if name == "door": d.line([(594, 560), (594, 1450)], fill="#241a3d", width=10)
        d.rounded_rectangle((440, 450, 748, 530), 14, fill="#05030a"); d.text((594, 490), "EXIT", font=F("anton.woff", 64), fill="#46ff8a", anchor="mm")
        d.rounded_rectangle((930, 880, 1080, 1100), 16, fill="#140a27", outline="#6b5a9a", width=6)
        for r in range(3):
            for c in range(3): d.rounded_rectangle((950 + c * 42, 905 + r * 62, 984 + c * 42, 950 + r * 62), 6, fill=CYAN if (r + c) % 4 == 0 else "#3a2a60")
        img.alpha_composite(robot(340), (594 - 170, 1480 - 413))
    elif name == "city":
        img = canvas("#ff8a5c", "#3a0d4a"); d = ImageDraw.Draw(img)
        glow(img, (594, 1050), 260, (255, 220, 120, 255), 40); d = ImageDraw.Draw(img); d.ellipse((474, 930, 714, 1170), fill="#ffe08a")
        rng = np.random.default_rng(5)
        for layer, (col, base) in enumerate((("#7a2a6a", 1050), ("#4a1650", 1150), ("#24082e", 1260))):
            x = -40
            while x < SW:
                w = rng.uniform(70, 150); h = rng.uniform(150, 420) - layer * 40
                d.rectangle((x, base - h, x + w, SH), fill=col); x += w + rng.uniform(0, 20)
        d.rectangle((0, 1380, SW, SH), fill="#12041a")
        sil = robot(240, dark=True); img.alpha_composite(sil, (594 - 120, 1380 - 290))
    elif name == "eye":
        img = canvas("#0a0410", "#000000"); glow(img, (594, 1000), 520, (255, 42, 77, 120), 120); d = ImageDraw.Draw(img)
        d.ellipse((594 - 420, 1000 - 420, 594 + 420, 1000 + 420), fill=METAL, outline="#4a3a70", width=24)
        d.ellipse((594 - 280, 1000 - 280, 594 + 280, 1000 + 280), fill="#8a0f25")
        d.ellipse((594 - 200, 1000 - 200, 594 + 200, 1000 + 200), fill=RED)
        d.ellipse((594 - 90, 1000 - 90, 594 + 90, 1000 + 90), fill="#000"); d.ellipse((594 - 150, 860, 594 - 90, 920), fill="#ffd0d8")
    return img

# ------------------------------------------------------------ audio
def voices(lines):
    from kokoro_onnx import Kokoro
    k = Kokoro(A("voice", "kokoro-v1.0.int8.onnx"), A("voice", "voices-v1.0.bin"))
    parts, segs, t = [np.zeros(int(.4 * SR), np.float32)], [], .4
    for sp, sc, fx, text in lines:
        v, speed, lang = VOICE[sp]; a, _ = k.create(text, voice=v, speed=speed, lang=lang); a = np.asarray(a, np.float32)
        if sp == "O":  # robotic Overseer: ring modulation plus a short echo
            tt = np.arange(len(a)) / SR; a = a * (.65 + .35 * np.sin(2 * np.pi * 60 * tt)); e = np.zeros_like(a); e[int(.06 * SR):] = a[:-int(.06 * SR)] * .35; a = a + e
        a = a / (np.abs(a).max() + 1e-6) * .9; d = len(a) / SR
        segs.append({"sp": sp, "scene": sc, "fx": fx, "text": text, "t0": t, "t1": t + d})
        gap = .9 if sc == "end" else .35
        parts += [a, np.zeros(int(gap * SR), np.float32)]; t += d + gap
    return np.concatenate(parts), segs

def bed(n, segs):
    t = np.arange(n) / SR; rng = np.random.default_rng(7)
    out = (np.sin(2 * np.pi * 55 * t) * .05 + np.sin(2 * np.pi * 82.4 * t) * .035) * (.7 + .3 * np.sin(2 * np.pi * .15 * t))
    noise = np.convolve(rng.standard_normal(n), np.ones(400) / 400, "same") * .25; out += noise
    for s in segs:
        a, b = int(s["t0"] * SR), min(n, int(s["t1"] * SR))
        if s["fx"] == "alarm":
            tt = t[a:b]; out[a:b] += np.sign(np.sin(2 * np.pi * (600 + 250 * np.sin(2 * np.pi * 1.2 * tt)) * tt)) * .05
        if s["fx"] == "glitch":
            out[a:min(n, a + int(.6 * SR))] += rng.standard_normal(min(n, a + int(.6 * SR)) - a) * .12
        if s["fx"] == "scan":
            tt = t[a:b] - t[a]; out[a:b] += np.sin(2 * np.pi * (200 + 300 * tt / max(tt[-1], 1e-3)) * tt) * .03
    return out.astype(np.float32)

# ------------------------------------------------------------ frames
def render(n, out):
    eps = json.load(open(os.path.join(HERE, "unit7", "episodes.json"))); ep = next(e for e in eps if e["ep"] == n)
    voice, segs = voices(ep["lines"]); total = len(voice) / SR + 1.0; N = int(total * SR)
    mix = np.zeros(N, np.float32); mix[:len(voice)] += voice; mix += bed(N, segs); mix = np.clip(mix, -1, 1)
    wav = out + ".wav"; import soundfile as sf; sf.write(wav, mix, SR)
    cache = {}; caps = []
    for s in segs:
        if s["scene"] != "end": cache.setdefault(s["scene"], scene(s["scene"]))
        for c in words_timed([s]): caps.append(c + (s["sp"],))
    bots = robot(210, dark=True); u7 = robot(230)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                           "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    rng = np.random.default_rng(1)
    for f in range(int(total * FPS)):
        t = f / FPS; s = max([x for x in segs if x["t0"] <= t], key=lambda x: x["t0"], default=segs[0])
        nxt = next((x for x in segs if x["t0"] > s["t0"]), None); span = ((nxt["t0"] if nxt else total) - s["t0"]) or 1
        p = min(1, (t - s["t0"]) / span)
        if s["scene"] == "end":
            fr = Image.new("RGBA", (W, H), DARK); d = ImageDraw.Draw(fr)
            text_c(d, (540, 820), "UNIT 7", F("anton.woff", 220), WHITE)
            lab = "SEASON 2?" if n == len(eps) else f"PART {n + 1} TOMORROW"
            if n == 4: lab = "GUESS THE CODE: 7 ? 2 9"
            text_c(d, (540, 1000), lab, fit(d, lab, "chakra-bold.woff", 64, 960), CYAN)
        else:
            sc = cache[s["scene"]].copy()
            if s["scene"] == "conveyor":  # robots ride the belt
                for k in range(6):
                    x = (k * 240 + t * 90) % (SW + 240) - 240
                    if k == 3: sc.alpha_composite(u7, (int(x), 1478 - 279)); continue
                    sc.alpha_composite(bots, (int(x), 1478 - 255))
            z = 1 + .09 * p; cw, ch = int(SW / z / 1.1), int(SH / z / 1.1)
            ox = (SW - cw) // 2 + int(math.sin(t * .3) * 20); oy = (SH - ch) // 2
            fr = sc.crop((ox, oy, ox + cw, oy + ch)).resize((W, H), Image.BILINEAR)
            d = ImageDraw.Draw(fr)
            if s["fx"] == "scan":
                y = int((t * 700) % (H + 200)) - 100; band = Image.new("RGBA", (W, 60), (255, 42, 77, 90)); fr.alpha_composite(band, (0, y))
                d.line([(0, y + 30), (W, y + 30)], fill=RED, width=4)
            if s["fx"] == "alarm":
                fr.alpha_composite(Image.new("RGBA", (W, H), (255, 20, 50, int(70 * (.5 + .5 * math.sin(t * 9))))))
            if s["fx"] == "glitch" and rng.random() < .45:
                for _ in range(6):
                    y = int(rng.uniform(0, H - 80)); h = int(rng.uniform(20, 90)); strip = fr.crop((0, y, W, y + h))
                    fr.paste(strip, (int(rng.uniform(-60, 60)), y))
                fr.alpha_composite(Image.new("RGBA", (W, H), (70, 229, 255, 40) if rng.random() < .5 else (255, 42, 77, 40)))
            if s["fx"] == "layers" and p > .4:
                d.text((540, 980), "x6", font=F("anton.woff", 160), fill=PINK, anchor="mm", stroke_width=6, stroke_fill=INK)
        d = ImageDraw.Draw(fr)
        # vignette-style bars for the story look
        d.rectangle((0, 0, W, 70), fill="#000"); d.rectangle((0, H - 70, W, H), fill="#000")
        if t < 3.2:
            a = int(255 * min(1, (3.2 - t) / .5))
            text_c(d, (540, 230), "UNIT 7", F("anton.woff", 150), (244, 238, 255, a))
            text_c(d, (540, 340), f"PART {n}: {ep['title'].upper()}", F("chakra-bold.woff", 48), (70, 229, 255, a))
        cap = next((c for c in caps if c[1] <= t < c[2] + .15), None)
        if cap and s["scene"] != "end":
            text_c(d, (540, 1480), cap[0].upper(), fit(d, cap[0].upper(), "anton.woff", 92, 960), CAPC[cap[3]], stroke=8)
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("wrote", out, f"{total:.1f}s")

if __name__ == "__main__":
    render(int(sys.argv[1]), sys.argv[2])
