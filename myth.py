"""Render one episode of "Myth or Fact?" as a 1080x1920 Short.

Usage: python3 myth.py <episode number> <out.mp4>   (episodes in myth-or-fact/episodes.json)
"""
import json, math, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from render import (F, bg, fighter_img, make_voice, make_mix, text_c, W, H, FPS, SR, INK, PINK, CYAN, GOLD, WHITE)

HERE = os.path.dirname(os.path.abspath(__file__))
WORD = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
COL = {"myth": PINK, "fact": CYAN}

def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def block(d, text, font, cx, cy, maxw, fill, lh):
    ls = wrap(d, text, font, maxw); y = cy - (len(ls) - 1) * lh / 2
    for l in ls: text_c(d, (cx, y), l, font, fill); y += lh

def stamp(word):
    im = Image.new("RGBA", (760, 320), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = COL[word]
    d.rounded_rectangle((20, 40, 740, 280), 36, outline=c, width=18)
    d.text((380, 160), word.upper(), font=F("anton.woff", 190), fill=c, anchor="mm", stroke_width=6, stroke_fill=INK)
    return im.rotate(8, expand=True, resample=Image.BICUBIC)

def tone(freq, dur, vol, kind="sine"):
    t = np.arange(int(dur * SR)) / SR; env = np.exp(-t * 6)
    w = np.sin(2 * np.pi * freq * t) if kind == "sine" else np.sign(np.sin(2 * np.pi * freq * t)) * .6
    return (w * env * vol).astype(np.float32)

def episode(ep, total_eps):
    n = ep["ep"]; segs = [{"text": "Three claims. One robot. Can you get all three right?", "k": "hook", "pause": .3}]
    for i, c in enumerate(ep["claims"]):
        segs += [{"text": f"Number {WORD[i + 1]}. {c['claim']}", "k": "claim", "i": i},
                 {"text": "Myth, or fact?", "k": "ask", "i": i, "pause": 3.4},
                 {"text": c["answer"].capitalize() + "!", "k": "reveal", "i": i, "pause": .25},
                 {"text": c["why"], "k": "why", "i": i, "pause": .6}]
    end = f"Episode {WORD[n + 1]} drops tomorrow." if n < total_eps else "That's the end of season one."
    segs.append({"text": f"So, how many did you get? Comment your score out of three. {end}", "k": "outro"})
    return {"voice": "am_michael", "speed": 1.05, "segments": segs}

def render(n, out):
    eps = json.load(open(os.path.join(HERE, "myth-or-fact", "episodes.json"))); ep = next(e for e in eps if e["ep"] == n)
    voice, segs = make_voice(episode(ep, len(eps)))
    total = len(voice) / SR + 1.2
    mix = make_mix(voice, total, None)
    def add(s, t):
        i = int(t * SR); e = min(len(mix), i + len(s)); mix[i:e] = np.clip(mix[i:e] + s[:e - i], -1, 1)
    for s in segs:
        if s["k"] == "ask":
            for b in range(3): add(tone(880 if b < 2 else 1320, .14, .35), s["t1"] + .15 + b)
        if s["k"] == "reveal":
            if ep["claims"][s["i"]]["answer"] == "fact": add(tone(660, .25, .4), s["t0"]); add(tone(990, .35, .4), s["t0"] + .12)
            else: add(tone(110, .45, .45, "square"), s["t0"])
    wav = out + ".wav"; import soundfile as sf; sf.write(wav, mix, SR)
    BG = bg(); bot = fighter_img({"base": "robot"}).resize((440, 534), Image.LANCZOS)
    stamps = {k: stamp(k) for k in COL}
    fT, fS, fC, fW = F("anton.woff", 130), F("chakra-bold.woff", 44), F("chakra-bold.woff", 72), F("chakra-bold.woff", 46)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                           "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    rev = {s["i"]: s for s in segs if s["k"] == "reveal"}; why = {s["i"]: s for s in segs if s["k"] == "why"}
    asks = {s["i"]: s for s in segs if s["k"] == "ask"}; claims = {s["i"]: s for s in segs if s["k"] == "claim"}
    t_out = next(s["t0"] for s in segs if s["k"] == "outro")
    for f in range(int(total * FPS)):
        t = f / FPS; fr = BG.copy(); d = ImageDraw.Draw(fr)
        dt = min(1, t / .35)
        text_c(d, (546, 181), "MYTH OR FACT?", F("anton.woff", int(130 + 50 * (1 - dt))), PINK)
        text_c(d, (540, 175), "MYTH OR FACT?", F("anton.woff", int(130 + 50 * (1 - dt))), WHITE)
        text_c(d, (540, 285), f"EPISODE {n}", fS, CYAN)
        cur = max([i for i, s in claims.items() if s["t0"] <= t], default=None)
        for i in range(3):  # progress dots
            x = 480 + i * 60; done = i in rev and t >= rev[i]["t0"]
            c = COL[ep["claims"][i]["answer"]] if done else ("#ffffff" if cur == i else "#3a2470")
            d.ellipse((x - 14, 330, x + 14, 358), fill=c)
        # card
        y0 = 400; pop = 0
        if cur is not None and t - claims[cur]["t0"] < .25: pop = int(60 * (1 - (t - claims[cur]["t0"]) / .25))
        d.rounded_rectangle((80, y0 + pop, 1000, 900 + pop), 40, fill="#1d0c3a", outline=PINK, width=6)
        if t >= t_out:
            block(d, "HOW MANY DID YOU GET?", F("anton.woff", 110), 540, 600, 820, WHITE, 120)
            text_c(d, (540, 790), "Comment your score out of 3", fW, GOLD)
        elif cur is None:
            block(d, "CAN YOU GET 3 OUT OF 3?", F("anton.woff", 120), 540, 650, 820, WHITE, 130)
        else:
            c = ep["claims"][cur]
            text_c(d, (540, y0 + 60 + pop), f"Number {cur + 1}", fS, CYAN)
            a = asks[cur]; r = rev[cur]; up = int(60 * min(1, max(0, (t - r["t0"]) / .2)))
            block(d, c["claim"], fC, 540, 660 + pop - up, 820, WHITE, 86)
            if a["t1"] <= t < r["t0"]:  # countdown
                k = t - a["t1"] - .15; num = 3 - int(max(0, k))
                d.ellipse((470, 940, 610, 1080), fill="#1d0c3a", outline="#3a2470", width=10)
                if num > 0:
                    d.arc((470, 940, 610, 1080), -90, -90 + 360 * (1 - (k % 1 if k > 0 else 0)), fill=GOLD, width=10)
                    text_c(d, (540, 1008), str(num), F("anton.woff", 90), WHITE)
            if t >= r["t0"]:
                st = stamps[c["answer"]]; k = min(1, (t - r["t0"]) / .2); sc = 1 + .6 * (1 - k)
                im = st if sc == 1 else st.resize((int(st.width * sc), int(st.height * sc)), Image.BILINEAR)
                fr.alpha_composite(im, (540 - im.width // 2, 900 - im.height // 2))
                if t >= why[cur]["t0"]:
                    block(d, c["why"], fW, 540, 1200, 900, WHITE, 58)
        # host robot
        jump = 0
        for i, r in rev.items():
            if 0 <= t - r["t0"] < .5: jump = math.sin((t - r["t0"]) / .5 * math.pi) * 50
        bob = math.sin(t * 2 * math.pi * .7) * 8
        fr.alpha_composite(bot, (540 - 220, int(1330 + bob - jump)))
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("wrote", out, f"{total:.1f}s")

if __name__ == "__main__":
    render(int(sys.argv[1]), sys.argv[2])
