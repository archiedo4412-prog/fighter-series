"""State and scripts for the 10-day "YOU build this fighter" series.

  python3 series.py tally <comments.json>            -> winning option from a comment dump
  python3 series.py spec <platform> <key> <out.json> ["viewer idea"]  -> apply yesterday's winner, write today's video spec;
      the optional idea (from yesterday's comments) is shown at the end with "Should we add this as well?"
  python3 series.py fight <out.json>                   -> Day 10 fight spec (Instagram vs YouTube)
  python3 series.py caption <platform>                 -> today's caption / description text
State lives in state.json beside this file.
"""
import json, re, sys, os, random
HERE = os.path.dirname(os.path.abspath(__file__)); STATE = os.path.join(HERE, "state.json")
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]

# question asked ON day n (its winner is revealed on day n+1)
MENU = {
 1: ("base", "fighter", [("A", "Robot", {"base": "robot"}, "plasma"), ("B", "Beast", {"base": "beast"}, "poison"),
                         ("C", "Ninja", {"base": "ninja"}, "shadow"), ("D", "Wizard", {"base": "wizard"}, "lightning")]),
 2: ("weapon", "weapon", [("A", "Fire sword", {"kind": "sword", "element": "fire"}, "fire"), ("B", "Lightning claws", {"kind": "claws", "element": "lightning"}, "lightning"),
                          ("C", "Ice hammer", {"kind": "hammer", "element": "ice"}, "ice"), ("D", "Shadow bow", {"kind": "bow", "element": "shadow"}, "shadow")]),
 3: ("armor", "armour", [("A", "Gold armour", {"element": "gold"}, "gold"), ("B", "Crystal armour", {"element": "ice"}, "ice"),
                         ("C", "Shadow armour", {"element": "shadow"}, "shadow"), ("D", "Lava armour", {"element": "fire"}, "fire")]),
 4: ("power", "superpower", [("A", "Fire aura", {"element": "fire"}, "fire"), ("B", "Lightning aura", {"element": "lightning"}, "lightning"),
                             ("C", "Poison aura", {"element": "poison"}, "poison"), ("D", "Plasma aura", {"element": "plasma"}, "plasma")]),
 5: ("sidekick", "sidekick", [("A", "Robot drone", {"kind": "drone"}, "steel"), ("B", "Fire pup", {"kind": "pup"}, "fire"),
                              ("C", "Little ghost", {"kind": "ghost"}, "ice"), ("D", "Plasma orb", {"kind": "orb", "element": "plasma"}, "plasma")]),
 6: ("color", "colour", [("A", "Crimson", "#ff3b5c", "fire"), ("B", "Toxic green", "#7dff4a", "poison"),
                         ("C", "Royal gold", "#ffd23f", "gold"), ("D", "Ice blue", "#8fe3ff", "ice")]),
 7: ("move", "finishing move", [("A", "Meteor Smash", "Meteor Smash", "fire"), ("B", "Thunder Spin", "Thunder Spin", "lightning"),
                                ("C", "Shadow Clone", "Shadow Clone", "shadow"), ("D", "Dragon Breath", "Dragon Breath", "poison")]),
 8: ("cry", "battle cry", [("A", "You can't stop me!", "You can't stop me!", "fire"), ("B", "Feel the power!", "Feel the power!", "lightning"),
                           ("C", "Game over!", "Game over!", "shadow"), ("D", "Bow down!", "Bow down!", "gold")]),
 9: ("name", "name", [("A", "Blaze", "Blaze", "fire"), ("B", "Vortex", "Vortex", "lightning"), ("C", "Phantom", "Phantom", "shadow"), ("D", "Titan", "Titan", "gold")]),
}
BRIDGE = {
 "base": "But a {noun} with no weapon won't beat {rival}'s fighter.",
 "weapon": "Strong attack, but zero defence. One good hit and it's over.",
 "armor": "Tough to hurt now, but it still needs a real power.",
 "power": "That aura is scary. But every fighter needs backup.",
 "sidekick": "Two against one. Now let's make it look the part.",
 "color": "Looking dangerous. But how does it finish a fight?",
 "move": "That finisher is brutal. Now it needs something to shout.",
 "cry": "{rival}'s fighter just heard that. Only one thing left: a name.",
}

def load(): return json.load(open(STATE))
def save(s): json.dump(s, open(STATE, "w"), indent=1)

def tally(rows, day):
    """Most-liked valid vote wins; then most votes; no votes -> the robots pick (seeded)."""
    opts = MENU[day][2]; votes = {k: 0 for k, *_ in opts}; best = None
    for r in rows:
        t = str(r.get("comment_text") or r.get("text") or ""); k = None
        # a letter at the start ("C", "D please"), else the option's name ("shadow armor..."),
        # else a lone letter anywhere, but only in short comments (long ones say "a" as a word)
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
    return {"key": random.Random(day * 7).choice(list(votes)), "votes": votes, "how": "no votes, the robots picked"}

def opt(day, key): return next(o for o in MENU[day][2] if o[0] == key)

def apply(fighter, day, key):
    slot, _, _ = MENU[day]; _, label, val, _ = opt(day, key); fighter = dict(fighter)
    if slot == "base": fighter.update(val)
    else: fighter[slot] = val
    return fighter, slot, label

def make_spec(platform, key, idea=None):
    s = load(); P = s["platforms"][platform]; rival = "YouTube" if platform == "instagram" else "Instagram"
    day = s["day"] + 1; prev = day - 1
    fighter, slot, label = apply(P["fighter"], prev, key); P["fighter"] = fighter; P.setdefault("picks", {})[str(prev)] = key
    base = fighter.get("base", "fighter"); noun = fighter.get("name") or base
    built = P["fighter"].get("name") or P["fighter"].get("base")
    segs = [{"text": f"Day {WORDS[day]}. This {built} was built by you.", "hook": True}] if day >= 3 and built else [{"text": f"Day {WORDS[day]} of ten."}]
    if slot == "base":
        segs += [{"text": "You voted, and your fighter is...", "pause": .7}, {"text": f"the {label}!", "reveal": True, "pause": .4}]
    elif slot == "name":
        segs += [{"text": "You voted, and your fighter's name is...", "pause": .7}, {"text": f"{label}!", "reveal": True, "pause": .4}]
    else:
        segs += [{"text": f"You voted, and your {noun} gets...", "pause": .6}, {"text": label if label.endswith("!") else f"{label}!", "reveal": True, "pause": .4}]
    if day <= 9:
        segs.append({"text": BRIDGE[slot].format(noun=noun, rival=rival)})
        nslot, thing, nopts = MENU[day]
        segs += [{"text": f"So you choose its {thing}.", "options": True},
                 {"text": " ".join(f"{k}, {l}." for k, l, *_ in nopts), "optlist": True},
                 {"text": "Comment A, B, C or D, and add your own idea for it. The most liked comment wins."},
                 *([{"text": f"And one of you asked for this. {idea.rstrip('.!')}. Should we add this as well? Comment yes or no!", "idea": idea, "pause": .3}] if idea else []),
                 {"text": ("Follow, so you don't miss the big fight tomorrow!" if day == 9 else f"Follow, so you don't miss day {WORDS[day + 1]}!"), "follow": True}]
        options = [{"key": k, "label": l, "element": e} for k, l, _, e in nopts]
    else:
        segs.append({"text": f"Tomorrow, {label} fights {rival}'s fighter. Don't miss it."}); options = []
    spec = {"day": day, "platform": platform.capitalize() if platform == "instagram" else "YouTube", "voice": s["voice"], "speed": 1.05,
            "fighter": fighter, "reveal": {"slot": slot, "label": label}, "options": options, "segments": segs}
    save(s); return spec

def fight_spec():
    sys.path.insert(0, HERE); from render import fight_plan
    s = load(); a = s["platforms"]["instagram"]["fighter"]; b = s["platforms"]["youtube"]["fighter"]
    na = "Instagram's " + a.get("name", a.get("base", "fighter")); nb = "YouTube's " + b.get("name", b.get("base", "fighter"))
    hits, win = fight_plan(a, b, 10); wn = (na, nb)[win]
    return {"fight": True, "day": 10, "voice": s["voice"], "speed": 1.05, "seed": 10,
            "fighters": [{"label": na, "fighter": a}, {"label": nb, "fighter": b}],
            "segments": [{"text": "Day ten. The final fight."}, {"text": f"{na}, versus {nb}.", "pause": .4},
                         {"text": "Ten days of your votes, all for this. Fight!", "fight": True, "pause": len(hits) * .9 + .6},
                         {"text": f"And the winner is... {wn}!", "winner": True},
                         {"text": "Thank you for building it with us. Comment what we should build next!"}]}

def caption(platform):
    s = load(); day = s["day"] + 1; rival = "YouTube" if platform == "instagram" else "Instagram"
    if day >= 10: return f"Day 10/10 🥊 The final fight: Instagram vs YouTube. Who won? Comment what we build next 👇\n\n#youdecide #chooseyourfighter #commentdecides #youtubevsinstagram"
    nslot, thing, nopts = MENU[day]
    lines = "\n".join(f"{k} {l}" for k, l, *_ in nopts)
    return (f"Day {day}/10 🥊 YOU build this fighter. Every day the TOP COMMENT decides the next upgrade, and on Day 10 it fights {rival}'s fighter.\n\n"
            f"Today: pick its {thing}!\n{lines}\n\nComment A, B, C or D 👇 and add your own idea: the best ones get built in! Most-liked comment wins.\n\nFollow so you don't miss Day {day + 1} 🔔\n\n"
            "#youdecide #chooseyourfighter #commentdecides #interactive #youtubevsinstagram #animation #fighter")

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "tally":
        s = load(); print(json.dumps(tally(json.load(open(sys.argv[2])), s["day"]), indent=1))
    elif cmd == "spec":
        json.dump(make_spec(sys.argv[2], sys.argv[3], sys.argv[5] if len(sys.argv) > 5 else None), open(sys.argv[4], "w"), indent=1); print("wrote", sys.argv[4])
    elif cmd == "fight":
        json.dump(fight_spec(), open(sys.argv[2], "w"), indent=1); print("wrote", sys.argv[2])
    elif cmd == "caption":
        print(caption(sys.argv[2]))
