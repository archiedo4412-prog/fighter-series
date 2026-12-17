"""Daily logic for "YOU build this dragon" (ds): menu, vote tally, video spec, caption.

Usage:
  python3 series.py tally comments.json [more.json ...]   count yesterday's votes (all platforms together)
  python3 series.py spec <winner key or -> <out.json>       write today's video spec (day = state.day + 1)
  python3 series.py caption                                 today's caption
  python3 series.py title                                   today's YouTube title
"""
import json, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); STATE = os.path.join(HERE, "state.json")

NAMES = {"fire": ["Blaze", "Inferno", "Ember", "Scorch"], "ice": ["Frost", "Blizzard", "Glacier", "Shiver"],
         "lightning": ["Volt", "Thunder", "Zap", "Storm"], "shadow": ["Shade", "Eclipse", "Phantom", "Nyx"]}

# day: (slot it asks about, how the voice says it, options as (key, label, value))
MENU = {
    1: ("element", "element", [("A", "Fire", "fire"), ("B", "Ice", "ice"), ("C", "Lightning", "lightning"), ("D", "Shadow", "shadow")]),
    2: ("horns", "horns", [("A", "Spike horns", "spikes"), ("B", "Ram horns", "ram"), ("C", "Crystal crown", "crystal"), ("D", "Unicorn horn", "unicorn")]),
    3: ("wings", "wings", [("A", "Bat wings", "bat"), ("B", "Feather wings", "feather"), ("C", "Crystal wings", "crystal"), ("D", "Energy wings", "energy")]),
    4: ("tail", "tail", [("A", "Spike club", "club"), ("B", "Blade tail", "blade"), ("C", "Double tail", "double"), ("D", "Glow orb", "orb")]),
    5: ("armor", "armour", [("A", "Gold armour", "gold"), ("B", "Diamond spikes", "diamond"), ("C", "Magic runes", "runes"), ("D", "Knight armour", "knight")]),
    6: ("breath", "breath attack", [("A", "Mega flames", "flames"), ("B", "Laser beam", "laser"), ("C", "Bubble blast", "bubbles"), ("D", "Black hole", "blackhole")]),
    7: ("eyes", "eyes", [("A", "Laser red", "red"), ("B", "Rainbow eyes", "rainbow"), ("C", "Three eyes", "three"), ("D", "Starry eyes", "starry")]),
    8: ("buddy", "rider", [("A", "Tiny knight", "knight"), ("B", "Baby dragon", "baby"), ("C", "Robot pal", "robot"), ("D", "Cat rider", "cat")]),
    9: ("name", "name", None),  # filled from NAMES by element
}
FLAVOR = {"element": "It hatched into a baby {label} dragon!", "horns": "Look at those horns!", "wings": "Now it can fly!",
          "tail": "That tail is dangerous.", "armor": "Now it's armoured up!", "breath": "Watch this!", "eyes": "Those eyes!",
          "buddy": "And now it has a buddy!", "name": "Ten days of your votes. Fully grown."}

def load(): return json.load(open(STATE))
def save(s): json.dump(s, open(STATE, "w"), indent=1)

def options(day, dragon):
    slot, thing, opts = MENU[day]
    if slot == "name": opts = [(k, n, n) for k, n in zip("ABCD", NAMES[dragon.get("element", "fire")])]
    return slot, thing, opts

def growth(day): return 0.0 if day <= 2 else min(1.0, (day - 2) / 7)

def tally(rows, day, dragon):
    slot, _, opts = options(day, dragon); votes = {k: 0 for k, *_ in opts}; best = None
    for r in rows:
        t = str(r.get("comment_text") or r.get("text") or ""); k = None
        m = re.match(r"\s*([abcd])(?![a-z])", t, re.I)
        if m: k = m.group(1).upper()
        else:
            for kk, label, *_ in opts:
                if label.split()[0].lower() in t.lower(): k = kk; break
            if not k and len(t) <= 25:
                m = re.search(r"(?:^|[^a-z])([abcd])(?![a-z])", t, re.I)
                if m: k = m.group(1).upper()
        if not k: continue
        votes[k] += 1; likes = int(r.get("comment_like_count") or r.get("like_count") or 0)
        if best is None or likes > best["likes"]: best = {"key": k, "likes": likes, "comment_id": r.get("comment_id"), "text": t}
    if best: return dict(best, votes=votes, how="most-liked comment")
    if any(votes.values()): k = max(votes, key=votes.get); return {"key": k, "votes": votes, "how": "most votes"}
    return {"key": random.Random(day * 13).choice(list(votes)), "votes": votes, "how": "no votes, the builders picked"}

def make_spec(key):
    s = load(); day = s["day"] + 1; before = dict(s["dragon"]); after = dict(before); reveal = None
    if day > 1:
        slot, _, opts = options(day - 1, before); _, label, val = next(o for o in opts if o[0] == key)
        after[slot] = val; reveal = {"slot": slot, "key": key, "label": label}
    segs = []
    num = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"][day]
    if day == 1:
        segs += [{"text": "This egg hatches into whatever YOU decide.", "hook": True},
                 {"text": "Every day, the top comment picks its next upgrade."}]
    elif day == 2:
        segs += [{"text": "Day two. You voted, and the egg is hatching...", "hook": True, "pause": .5},
                 {"text": f"{reveal['label']}!", "reveal": True, "pause": .35},
                 {"text": FLAVOR["element"].format(label=reveal["label"].lower())}]
    elif day == 10:
        segs += [{"text": "Day ten. You voted, and its name is...", "hook": True, "pause": .5},
                 {"text": f"{reveal['label']}!", "reveal": True, "pause": .35},
                 {"text": FLAVOR["name"], "breathe": True},
                 {"text": "Thank you for building it with us. What should we build next? Comment below!", "final": True}]
    else:
        segs += [{"text": f"Day {num}. You voted, and your dragon gets...", "hook": True, "pause": .45},
                 {"text": f"{reveal['label']}!", "reveal": True, "pause": .35},
                 {"text": FLAVOR[reveal["slot"]], "breathe": reveal["slot"] == "breath", "pause": .6 if reveal["slot"] == "breath" else .22}]
    ask = None
    if day < 10:
        slot, thing, opts = options(day, after)
        ask = {"slot": slot, "thing": thing, "options": [{"key": k, "label": l, "value": v} for k, l, v in opts]}
        lab = [o[1] for o in opts]
        first = "First, pick its element." if day == 1 else ("Last vote! Pick its name." if slot == "name" else f"Now pick its {thing}.")
        segs += [{"text": first, "options": True},
                 {"text": f"{lab[0]}, {lab[1]}, {lab[2]}, or {lab[3]}?", "optlist": True},
                 {"text": "Comment A, B, C or D. The most liked comment wins!", "cta": True},
                 {"text": "Follow, and watch it hatch tomorrow!" if day == 1 else "Follow to see it grow!", "follow": True}]
    return {"day": day, "voice": s.get("voice", "am_michael"), "speed": 1.1, "before": before, "after": after,
            "g0": growth(day - 1), "g1": growth(day), "reveal": reveal, "ask": ask, "segments": segs}

def title():
    day = load()["day"] + 1
    return "Day 1/10: This egg hatches into whatever YOU vote 🥚 #Shorts" if day == 1 else f"Day {day}/10: YOU build this dragon 🐉 #Shorts"

def caption():
    s = load(); day = s["day"] + 1
    if day >= 10: return "Day 10/10 🐉 Fully grown, built by YOUR votes. What should we build next? Comment 👇\n\n#youdecide #buildthisdragon #dragon #commentdecides #shorts"
    slot, thing, opts = options(day, s["dragon"])
    lines = "\n".join(f"{k} {l}" for k, l, _ in opts)
    return (f"Day {day}/10 🐉 YOU build this dragon! Every day the TOP COMMENT decides its next upgrade.\n\n"
            f"Today: pick its {thing}!\n{lines}\n\nComment A, B, C or D 👇 Most-liked comment wins. Follow to watch it grow 🔔\n\n"
            "#youdecide #buildthisdragon #dragon #commentdecides #interactive #animation #shorts")

if __name__ == "__main__":
    cmd = sys.argv[1]; s = load()
    if cmd == "tally":
        rows = []
        for p in sys.argv[2:]: rows += json.load(open(p))
        print(json.dumps(tally(rows, s["day"], s["dragon"]), indent=1))
    elif cmd == "spec":
        json.dump(make_spec(None if sys.argv[2] == "-" else sys.argv[2]), open(sys.argv[3], "w"), indent=1); print("wrote", sys.argv[3])
    elif cmd == "advance":  # after posting: python3 series.py advance spec.json youtube=<id> instagram=<id> next=<YYYY-MM-DD>
        spec = json.load(open(sys.argv[2])); kv = dict(a.split("=", 1) for a in sys.argv[3:])
        s["day"] = spec["day"]; s["dragon"] = spec["after"]; s["next_post_date"] = kv.pop("next", s.get("next_post_date"))
        s["posts"][str(spec["day"])] = {k: v for k, v in kv.items()}
        save(s); print("day", s["day"], s["dragon"])
    elif cmd == "caption": print(caption())
    elif cmd == "title": print(title())
