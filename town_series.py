"""State and scripts for the 10-day "YOU build this town" series.

One town, built by both platforms together: votes from Instagram and YouTube are
pooled, and the same video is posted to both.

  python3 town_series.py tally <comments.json> [more.json ...]  -> winning option from comment dumps
  python3 town_series.py spec <key> <out.json>                    -> apply yesterday's winner, write today's video spec
  python3 town_series.py caption <platform>                       -> today's caption / description text
State lives in town_state.json beside this file.
"""
import json, re, sys, os, random
HERE = os.path.dirname(os.path.abspath(__file__)); STATE = os.path.join(HERE, "town_state.json")
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]

# question asked ON day n (its winner is revealed on day n+1): slot, what we ask for, options (key, label, value, colour)
MENU = {
 1: ("shop", "first shop", [("A", "Pizza place", "pizza", "#e63946"), ("B", "Burger diner", "burger", "#ff9b47"),
                            ("C", "Ice cream shop", "icecream", "#ff8fc8"), ("D", "Toy store", "toys", "#8f7bff")]),
 2: ("rescue", "rescue team", [("A", "Fire station", "fire", "#e63946"), ("B", "Police station", "police", "#3a5bd9"),
                               ("C", "Hospital", "hospital", "#f6f7fb"), ("D", "Superhero HQ", "hero", "#ffd23f")]),
 3: ("fun", "fun place", [("A", "Skate park", "skate", "#b8bcc8"), ("B", "Water park", "waterpark", "#2fb7ff"),
                          ("C", "Arcade", "arcade", "#ff4fa3"), ("D", "Haunted house", "haunted", "#8a4dff")]),
 4: ("travel", "way to travel", [("A", "Train station", "train", "#2f6f4f"), ("B", "Helipad", "helipad", "#f5c518"),
                                 ("C", "Boat dock", "dock", "#2fa8ff"), ("D", "Race track", "race", "#5fd35a")]),
 5: ("home", "mayor's house", [("A", "Mansion", "mansion", "#264d8c"), ("B", "Treehouse", "treehouse", "#2fb34a"),
                               ("C", "Castle", "castle", "#a7adbf"), ("D", "Skyscraper", "skyscraper", "#4aa3df")]),
 6: ("theme", "look", [("A", "Snow town", "snow", "#eef6ff"), ("B", "Beach town", "beach", "#ffe08a"),
                       ("C", "Neon city", "neon", "#ff4fa3"), ("D", "Candy land", "candy", "#ff9fd2")]),
 7: ("secret", "secret", [("A", "Volcano", "volcano", "#ff6a00"), ("B", "Crashed UFO", "ufo", "#7dff8a"),
                          ("C", "Gold mine", "goldmine", "#ffd23f"), ("D", "Giant robot", "robot", "#c7cde6")]),
 8: ("landmark", "landmark", [("A", "Ferris wheel", "ferris", "#ff4fa3"), ("B", "Golden statue", "statue", "#ffd23f"),
                              ("C", "Clock tower", "clock", "#b5553c"), ("D", "Lighthouse", "lighthouse", "#e63946")]),
 9: ("name", "name", [("A", "Blockville", "Blockville", "#5fd35a"), ("B", "Brickton", "Brickton", "#e63946"),
                      ("C", "Cubetown", "Cubetown", "#46e5ff"), ("D", "Pixel Bay", "Pixel Bay", "#ffd23f")]),
}
REVEAL = {  # what the voice says before the reveal
 "shop": "You voted, and the first thing in town is...", "rescue": "You voted, and the town is protected by...",
 "fun": "You voted, and for fun, the town gets...", "travel": "You voted, and to get around, the town gets...",
 "home": "You voted, and the mayor moves into...", "theme": "You voted, and the whole town turns into...",
 "secret": "You voted, and hiding in the corner of town is...", "landmark": "You voted, and the town's landmark is...",
 "name": "You voted, and this town is called...",
}
BRIDGE = {
 "shop": "People are moving in. But who keeps them safe?",
 "rescue": "Safe, yes. But this town is boring. It needs somewhere fun.",
 "fun": "Everyone wants to visit now. But how do they get here?",
 "travel": "Visitors are pouring in. And the mayor still lives on the street.",
 "home": "The mayor is happy. Now let's change how the whole town looks.",
 "theme": "Looking good. But every town has a secret.",
 "secret": "Nobody saw that coming. Now the town needs something everyone can see from miles away.",
 "landmark": "The town is almost done. Only one thing left: a name.",
}

def load(): return json.load(open(STATE))
def save(s): json.dump(s, open(STATE, "w"), indent=1)

def tally(rows, day):
    """Most-liked valid vote wins (across both platforms); then most votes; no votes -> the builders pick (seeded)."""
    opts = MENU[day][2]; votes = {k: 0 for k, *_ in opts}; best = None
    for r in rows:
        t = str(r.get("comment_text") or r.get("text") or ""); k = None
        m = re.search(r"(?:^|[^a-z])([abcd])(?![a-z])", t, re.I)
        if m: k = m.group(1).upper()
        else:
            for kk, label, *_ in opts:
                if label.split()[0].lower() in t.lower(): k = kk; break
        if not k: continue
        votes[k] += 1; likes = int(r.get("comment_like_count") or r.get("like_count") or 0)
        if best is None or likes > best["likes"]:
            best = {"key": k, "likes": likes, "comment_id": r.get("comment_id"), "platform": r.get("_platform"), "text": t}
    if best: return dict(best, votes=votes, how="most-liked comment")
    if any(votes.values()): k = max(votes, key=votes.get); return {"key": k, "votes": votes, "how": "most votes"}
    return {"key": random.Random(day * 11).choice(list(votes)), "votes": votes, "how": "no votes, the builders picked"}

def options(day): return [{"key": k, "label": l, "color": c} for k, l, _, c in MENU[day][2]]

def ask(day):
    slot, thing, opts = MENU[day]
    nxt = "and on day ten, the town gets its name!" if day == 9 else f"and day {WORDS[day + 1]} drops tomorrow."
    return [{"text": f"So you choose its {thing}." if slot != "shop" else "First, the town needs a shop.", "options": True},
            {"text": " ".join(f"{k}, {l}." for k, l, *_ in opts), "optlist": True},
            {"text": "Comment A, B, C or D. The most liked comment wins, " + nxt}]

def day1_spec():
    s = load()
    return {"day": 1, "voice": s["voice"], "speed": 1.05, "town": {}, "reveal": {"slot": None, "label": ""},
            "next_slot": "shop", "options": options(1),
            "segments": [{"text": "Day one of ten. You build this town."},
                         {"text": "Right now, it's empty. Just a mayor and some trees."},
                         {"text": "Every day, the top comment decides what we build next.", "pause": .4}] + ask(1)}

def make_spec(key):
    s = load(); day = s["day"] + 1; prev = day - 1
    slot, _, opts = MENU[prev]; _, label, val, _ = next(o for o in opts if o[0] == key)
    town = dict(s["town"]); town[slot] = val; s["town"] = town; s.setdefault("picks", {})[str(prev)] = key
    segs = [{"text": f"Day {WORDS[day]} of ten."}, {"text": REVEAL[slot], "pause": .7}, {"text": f"{label}!", "reveal": True, "pause": .5}]
    if day <= 9:
        segs.append({"text": BRIDGE[slot]}); segs += ask(day); o = options(day); nxt = MENU[day][0]
    else:
        segs += [{"text": f"Welcome to {label}. Ten days, ten votes, and you built all of it."},
                 {"text": "Comment what we should build next!"}]; o = []; nxt = None
    spec = {"day": day, "voice": s["voice"], "speed": 1.05, "town": town, "reveal": {"slot": slot, "label": label},
            "next_slot": nxt, "options": o, "segments": segs}
    save(s); return spec

TAGS = "#youdecide #buildthistown #commentdecides #interactive #blocky #citybuilder #shorts"

def caption(platform):
    s = load(); day = s["day"] + 1
    if day >= 10:
        return f"Day 10/10 🏙️ The town is finished, and YOU built every part of it. What should we build next? 👇\n\n{TAGS}"
    slot, thing, opts = MENU[day]
    lines = "\n".join(f"{k} {l}" for k, l, *_ in opts)
    return (f"Day {day}/10 🏙️ YOU build this town. Every day the TOP COMMENT decides what we build next (Instagram and YouTube votes both count).\n\n"
            f"Today: pick its {thing}!\n{lines}\n\nComment A, B, C or D 👇 Most-liked comment wins. " + ("Day 10: the finished town!" if day == 9 else f"Day {day + 1} drops tomorrow!") + f"\n\n{TAGS}")

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "tally":
        rows = []
        for p in sys.argv[2:]:
            plat = "youtube" if "youtube" in p else "instagram"
            rows += [dict(r, _platform=plat) for r in json.load(open(p))]
        print(json.dumps(tally(rows, load()["day"]), indent=1))
    elif cmd == "day1":
        json.dump(day1_spec(), open(sys.argv[2], "w"), indent=1); print("wrote", sys.argv[2])
    elif cmd == "spec":
        json.dump(make_spec(sys.argv[2]), open(sys.argv[3], "w"), indent=1); print("wrote", sys.argv[3])
    elif cmd == "caption":
        print(caption(sys.argv[2]))
