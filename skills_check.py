"""How well skills.py tells a skill that works from one that does not. No model is called.

    python skills_check.py [N] [FIRST]      N random skills (default 420), about 20 seconds

The skills are the sound ones for the small world with tools in test_skills.py, broken at
random. In that world a skill can simply be carried out, so whether it works is known.
"""
import copy
import random
import sys
from collections import Counter
from multiprocessing import Pool

from hamlet import DAY
from mind import Mind
from skills import Then
from test_skills import SOUND, WORLDS, Mine, verdict

LOOKS = {"oak": "oak tree", "table": "crafting table", "rock": "stone", "cows": "cow"}


def works(skill, starts=12):
    """How often it brings about what it is for, from different beginnings; None if it seldom has anything to do."""
    rng, tried, good, then = random.Random(5), 0, 0, skill["for"]["then"]
    nature = WORLDS["mine"][1]
    for _ in range(200):
        if tried == starts:
            break
        w = Mine()
        w.t, w.food, w.place = rng.randrange(DAY), rng.uniform(3, 20), rng.choice(sorted(set(w.AT.values())))
        if rng.random() < 0.6:
            w.pack = {k: rng.choice([0, 0, 1, 3, 6]) for k in w.pack}
        end = carry_out(skill["rules"], then, w, nature, rng)
        tried, good = tried + (end is not None), good + bool(end)
    return good / tried if tried >= 4 else None


def carry_out(rules, then, w, nature, rng, limit=400):
    """True if it worked within so many minutes, None if there was nothing to do from the start."""
    mind, first = Mind(w.manifest()), None
    known = {t: {"kind": LOOKS.get(t, t), "state": {"stone": 0} if t == "chest" else {}} for t in w.AT}
    for i in range(limit):
        o = w.observe()
        percept = mind.sense(o, [])
        known.update(percept["seen"])
        now = Then({"clock": i, "last": {}, "heard": {}, "things": known, "near": [], "senses": percept["senses"],
                    "deficit": {k: percept["deficit"][k] for k in percept["body"]}}, nature)
        if "rises" in then:
            level = known[then["thing"]]["state"][then["state"]]
            first = level if first is None else first
            there = level - first >= then["rises"]
        else:
            there = now.true(then)
        n = now.rule(rules)
        if there or n is None and not i:
            return True if there and i else None
        if n is not None:
            verb, thing = rules[n]["do"]
            if w.AT.get(thing, w.place) != w.place:
                w.place = w.AT[thing]
            elif {"verb": verb, "target": thing} in o["affordances"]:
                w.do(verb, rng)
        w.food, w.t = max(0, w.food - 0.02), w.t + 1
    return False


def broken(skill, rng):
    """The same skill with one or two things changed."""
    skill = copy.deepcopy(skill)
    rules = skill["rules"]
    for _ in range(rng.choice([1, 1, 2])):
        r, how = rng.choice(rules), rng.randrange(7)
        levels = [t for t in r["if"] if "below" in t or "above" in t]
        amounts = [t for t in r["if"] if t.get("thing") == "pack"]
        if how == 0 and r["if"]:
            r["if"].remove(rng.choice(r["if"]))
        elif how == 1 and len(rules) > 1:
            rules.remove(r)
        elif how == 2:
            rng.shuffle(rules)
        elif how == 3:
            r["do"][0] = rng.choice([v for v, d in Mine.VERBS.items() if "on" in d and not d.get("forever")])
        elif how == 4:
            r["do"][1] = rng.choice([*Mine.AT, "pack"])
        elif how == 5 and levels:
            t = rng.choice(levels)
            side, other = ("below", "above") if "below" in t else ("above", "below")
            t[other] = t.pop(side)
        elif how == 6 and amounts:
            rng.choice(amounts)["state"] = rng.choice(list(Mine().pack))
    return skill


def one(seed):
    rng = random.Random(seed)
    skill = broken(rng.choice(list(SOUND["mine"].values())), rng)
    share, (no, more) = works(skill), verdict("mine", skill)
    return ("seldom due" if share is None else "works" if share >= 0.75 else "fails" if share <= 0.25 else "between",
            "refused" if no else "doubted" if more["doubts"] else "passed")


if __name__ == "__main__":
    n, first = (int(x) for x in [*sys.argv[1:], *["420", "0"][len(sys.argv) - 1:]])
    with Pool(7) as pool:
        count = Counter(pool.map(one, range(first, first + n)))
    print(f"{'':12}" + "".join(f"{v:>9}" for v in ("passed", "doubted", "refused")))
    for k in ("works", "between", "fails", "seldom due"):
        print(f"{k:12}" + "".join(f"{count[k, v]:9}" for v in ("passed", "doubted", "refused")))
