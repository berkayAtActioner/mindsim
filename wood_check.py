"""Does somebody short of wood take it where there is some, and look again where there was none? No model is called. Marks in docs/design/two-minds.md, "Wood from elsewhere, and looking again".

    python wood_check.py [try]          the scenes in winter: marks P, Q and R (years 94 and 89; `try`: 1 and 11)
    python wood_check.py years [try]    whole years with two houses, goals by hand, nobody talks: mark S (years 176 to 187; `try`: 0 to 7)
    python wood_check.py lived-on          the third real winter lived on by code from day 42.5: a hint
"""
import random
import sys
import threading
from collections import Counter
from multiprocessing import Pool

from hamlet import DAY
from village import ADA_AND_NEIGHBOUR, TOMAS, Village
from villager import CARE, discomfort

HOME = {"ada": "house", "tomas": "mill"}
YEAR = 48 * DAY
WINTER = 38 * DAY + 8 * 60


def people():
    return {"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}


def village(year, on, seed=0):
    return Village(year, people=people(), homes=dict(HOME), seed=seed, **{**CARE, "resourceful": on})


def watch(life, until, each=lambda: None):
    """Lives on and counts for Ada: what she gathered where, and how often she came to the forest for nothing."""
    ada, n, before, place, trips, held, start = life.world.bodies["ada"], Counter(), None, None, [], 0.0, life.tick
    while life.tick < until and life.living():
        each()
        life.step(1)
        if before and before[0] == "gather" and any(e["type"] == "action_done" for e in ada.events):
            n[before[1]] += 1
        if before and before[0] == "store" and before[1] == "house hearth" and any(e["type"] == "action_done" for e in ada.events):
            n["loads home"] += 1
            n["wood home"] += held - (ada.amount if ada.carrying == "wood" else 0.0)
            n.setdefault("first", (life.tick - start) / 60)
        held = ada.amount if ada.carrying == "wood" else 0.0
        before = ada.doing and (ada.doing["do"], ada.doing.get("target"))
        here = None if ada.to else ada.place
        if here == "wood" and place != "wood":
            trips.append(life.tick)
        place = here
    return n, trips


def autumn(year):
    """Up to the morning of the scene, once for all of them, without the switch."""
    life = village(year, False)
    life.step(WINTER - life.tick)
    return {k: v for k, v in life.__dict__.items() if k not in ("_pause", "calls", "log")}


def scene(job):
    (year, seed, which, on), d = job
    life = object.__new__(Village)
    life.__dict__.update(d, _pause=threading.Event(), calls={}, log={w: [] for w in HOME})
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    for m in life.minds.values():
        m.nature.resourceful = on
    w, ada = life.world, life.minds["ada"]
    ada_known, goals = ada.module("place_map").known, ada.module("goals")
    forest, drift = {"P": (20.0, 0.0), "Q": (0.0, 20.0), "R": (0.0, 0.0)}[which]

    def each():
        if which != "P":
            w.stock["fallen wood"] = forest
        if which != "Q":
            w.stock["driftwood"] = drift
    w.stock["fallen wood"], w.stock["driftwood"] = forest, drift
    w.houses["house"].pile = 3.0 if which != "R" else 40.0
    bare = {"kind": "forest floor", "minutes": 0, "pos": None}
    ada_known["fallen wood"] = dict(bare)
    if which != "Q":
        ada_known["driftwood"] = dict(bare)
    if on:
        for t in ("fallen wood", "driftwood"):
            if ada_known[t]["kind"] == "forest floor":
                goals.looked[t] = (goals.clock - 2 * DAY * (which == "P"), "forest floor", DAY)
                goals.seen_as.setdefault(t, set()).update(("forest floor", "firewood"))
    days = 9.5 if which == "R" else 1.5
    start, until = life.tick, WINTER + int(days * DAY)
    n, trips = watch(life, until, each)
    half = WINTER + int(days * DAY / 2)
    return {"which": which, "on": on, "forest": n["fallen wood"], "drift": n["driftwood"], "home": n["loads home"], "wood": n["wood home"], "first": n.get("first", (until - start) / 60), "trips": len(trips), "late": sum(t > half for t in trips)}


def scenes(years):
    with Pool(8) as pool:
        ready = dict(zip(years, pool.map(autumn, years)))
        out = pool.map(scene, [((y, s, k, on), ready[y]) for k in "PQR" for y in years for s in range(5) for on in (True, False)], chunksize=1)
    of = lambda k, on: [x for x in out if (x["which"], x["on"]) == (k, on)]
    for k in "PQR":
        for on in (True, False):
            xs = of(k, on)
            print(f"{k} {'with   ' if on else 'without'}: gathered in the forest {[x['forest'] for x in xs]}, driftwood {[x['drift'] for x in xs]}, loads home {[x['home'] for x in xs]}, wood home {[round(x['wood']) for x in xs]}, hours until the first {[round(x['first'], 1) for x in xs]}, walks to the forest {[x['trips'] for x in xs]}, in the second half {[x['late'] for x in xs]}")
    mean = lambda k, on, what: sum(x[what] for x in of(k, on)) / len(of(k, on))
    marks = {"P": sum(x["first"] <= 4 for x in of("P", True)) >= .9 * len(of("P", True)) and mean("P", False, "first") - mean("P", True, "first") >= 12,
             "Q": mean("Q", True, "wood") >= .9 * mean("Q", False, "wood") and mean("Q", True, "home") <= .8 * mean("Q", False, "home"), "R": mean("R", True, "trips") - mean("R", False, "trips") <= 1}
    print("marks " + ", ".join(f"{k} {'holds' if v else 'DOES NOT HOLD'}" for k, v in marks.items()))


def year(job):
    number, on = job
    life = village(number, on)
    n, trips = watch(life, YEAR)
    last = {w: next((t for t, *r in reversed(life.log[w])), 0) for w in HOME}
    return {"year": number, "on": on, **{w: discomfort(life.log[w]) for w in HOME}, **{f"{w} winter": discomfort([x for x in life.log[w] if x[0] >= 36 * DAY] or life.log[w]) for w in HOME}, "alive": {w: last[w] >= YEAR - 1 for w in HOME},
            "forest": n["fallen wood"], "drift": n["driftwood"], "trips": len(trips), "pile": sum(h.pile for h in life.world.houses.values())}


def whole(years):
    with Pool(8) as pool:
        out = pool.map(year, [(y, on) for y in years for on in (True, False)], chunksize=1)
    rows = [(a, b) for a, b in zip(out[::2], out[1::2])]
    for a, b in rows:
        print(f"year {a['year']}: " + "; ".join(f"{w} {a[w]:.3f} against {b[w]:.3f} (winter {a[w + ' winter']:.2f}, {b[w + ' winter']:.2f}){'' if a['alive'][w] and b['alive'][w] else ' DIED ' + ('both' if not a['alive'][w] and not b['alive'][w] else 'with' if not a['alive'][w] else 'without')}" for w in HOME)
              + f"; Ada's gathering: forest {a['forest']}, {b['forest']}, driftwood {a['drift']}, {b['drift']}, walks to the forest {a['trips']}, {b['trips']}; wood left {a['pile']:.0f}, {b['pile']:.0f}")
    mean = lambda k: sum(a[k] - b[k] for a, b in rows) / len(rows)
    print(f"on average Ada {mean('ada'):+.4f}, Tomas {mean('tomas'):+.4f}; in winter {mean('ada winter'):+.4f}, {mean('tomas winter'):+.4f}")
    died = [(a["year"], w) for a, b in rows for w in HOME if b["alive"][w] and not a["alive"][w]]
    worse = [(a["year"], w, round(a[w] - b[w], 3)) for a, b in rows for w in HOME if a[w] - b[w] > .05]
    wood = [sum(x["pile"] for x in xs) for xs in zip(*rows)]
    print(f"wood left in all {wood[0]:.0f} against {wood[1]:.0f}")
    print(f"S {'holds' if wood[0] >= 1.25 * wood[1] and (mean('ada') + mean('tomas')) / 2 <= .005 and not died and not worse else 'DOES NOT HOLD'}: died {died}, worse by more than .05 {worse}; saved {[(a['year'], w) for a, b in rows for w in HOME if a['alive'][w] and not b['alive'][w]]}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["years"]:
        whole(range(8) if "try" in args else range(176, 188))
    elif args == ["lived-on"]:
        import two_minds_check
        two_minds_check.live_on_wood()
    elif args in ([], ["try"]):
        scenes((1, 11) if args else (94, 89))
    else:
        print(__doc__)
