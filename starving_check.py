"""Hungry, with nothing at home and a river nearby: does one go and get food, or walk about? No model is called. "Hungry with an empty larder" in docs/design/hamlet.md.

    python starving_check.py [YEARS [FROM]]     the day itself, in all four seasons
    python starving_check.py years [YEARS [FROM]]   whole years, that nothing else got worse
    python starving_check.py days               the two days that the strong agent lived (yardstick.py)
"""
import copy
import sys
import threading
from multiprocessing import Pool

import care_check
from hamlet import DAY
from villager import CARE, Life

BEFORE = {**CARE, "by_way": False}
WAYS = {"before": BEFORE, "by way of a store": {**CARE, "by_way": True}, "nothing but goals, before": {}, "nothing but goals, by way": {"by_way": True}}
STATES = {"hungry": (.3, .9), "starving": (.02, .19)}
DAYS, PLACES = (4, 16, 28, 40), ("river", "house")


def twin(life):
    """The same moment once more."""
    new = object.__new__(type(life))
    new.__dict__.update(copy.deepcopy({k: v for k, v in life.__dict__.items() if k not in ("_pause", "calls", "log")}))
    new._pause, new.calls, new.log = threading.Event(), {}, {a: [] for a in life.log}
    return new


def start(life, state, place):
    w, mind = life.world, life.minds["ada"]
    b = w.bodies["ada"]
    w.larder.update(fresh=0.0, grain=0.0)
    b.food, b.health, b.rest, b.warmth = *STATES[state], .8, .9
    b.place, b.to, b.doing, b.carrying, b.amount = place, None, None, "nothing", 0.0
    ex = mind.module("executive")
    ex.current, ex.using = None, False
    # The body changes in a minute here, and nobody may learn from that that this place did it.
    mind.module("comfort") and vars(mind.module("comfort")).update(before=None)
    vars(mind.module("caution")).update(before=None)
    vars(mind.module("beliefs")).update(use=None, open={}, before=None)
    mind.state.pop("discomfort", None)
    known = mind.module("place_map").known
    known["larder"] = {**known["larder"], "kind": "empty larder", "state": {"food": 0.0}}
    return life


def plain_rule(life):
    """The yardstick: fish until there is something, carry it home, eat, again. Knows nothing else."""
    b, w = life.world.bodies["ada"], life.world
    if b.doing or b.to:
        return []
    n = f"p{w.t}"
    if b.carrying == "food" and b.place != "house":
        return [{"do": "go_to", "target": "larder", "id": n}]
    if b.carrying == "food":
        return [{"do": "store", "target": "larder", "id": n}]
    if sum(w.larder.values()) > .05 and b.food < .9:
        return [{"do": "eat", "target": "larder", "id": n}] if b.place == "house" else [{"do": "go_to", "target": "larder", "id": n}]
    return [{"do": "fish", "target": "river", "id": n}] if b.place == "river" else [{"do": "go_to", "target": "river", "id": n}]


def year(job):
    """One year with the mind as it was, and from four of its mornings the same day in every way."""
    number, care = job
    life, out = Life(number, **(BEFORE if care else {})), []
    for d in DAYS:
        life.step(d * DAY + 8 * 60 - life.tick)
        if not life.world.bodies["ada"].alive:
            break
        for name in [n for n in WAYS if ("by_way" in WAYS[n] and "yields" in WAYS[n] or n == "before") == care] + ["plain rule"] * care:
            for state in STATES:
                for place in PLACES:
                    new = start(twin(life), state, place)
                    new.minds["ada"].nature.by_way = WAYS.get(name, {}).get("by_way", False)
                    out.append({"way": name, "year": number, "day": d, "state": state, "place": place, **lived(new, name)})
    return out


def lived(life, name):
    w, b = life.world, life.world.bodies["ada"]
    ate, was = None, b.food
    for m in range(DAY):
        if name == "plain rule":
            w.step({"ada": plain_rule(life)})
        else:
            life.step(1)
        if ate is None and b.food > was + .01:
            ate = m / 60
        was = b.food
        if not b.alive:
            break
    return {"alive": b.alive, "ate": ate, "food": b.food, "health": b.health}


def main(years=12, first=0):
    names = ["plain rule", *WAYS]
    with Pool(8) as pool:
        out = [x for r in pool.map(year, [(y, c) for y in range(first, first + years) for c in (True, False)], chunksize=1) for x in r]
    print(f"{'':28}{'state':10}{'alive':>9}{'has eaten':>11}{'within 6 h':>12}{'hours to it':>13}")
    for n in names:
        for s in STATES:
            r = [x for x in out if x["way"] == n and x["state"] == s]
            t = sorted(x["ate"] for x in r if x["ate"] is not None)
            print(f"{n:28}{s:10}{sum(x['alive'] for x in r):4}/{len(r):<4}{len(t):7}/{len(r):<4}{sum(x <= 6 for x in t):8}/{len(r):<4}{t[len(t) // 2] if t else -1:10.1f}")
    # what the plain rule managed and she did not
    could = {(x["year"], x["day"], x["state"], x["place"]) for x in out if x["way"] == "plain rule" and x["ate"] is not None and x["ate"] <= 6}
    for n in WAYS:
        late = [x for x in out if x["way"] == n and (x["year"], x["day"], x["state"], x["place"]) in could and not (x["ate"] is not None and x["ate"] <= 6)]
        print(f"{n}: {sum(not x['alive'] for x in out if x['way'] == n)} dead; {len(late)} not fed within 6 h where the plain rule was: "
              + ", ".join(f"{x['year']}/{x['day']} {x['state']} {x['place']}" for x in late[:14]))
    return out


if __name__ == "__main__":
    what, *more = sys.argv[1:] or [""]
    if what == "years":
        n, first = [int(x) for x in more] + [12, 0][len(more):]
        with Pool(8) as pool:
            for whose in ("goals by hand", "a model's goals"):
                care_check.table({k: WAYS[k] for k in ("before", "by way of a store")}, whose, range(first, first + n), pool)
    elif what == "days":
        with Pool(8) as pool:
            care_check.days(pool, {k: WAYS[k] for k in ("before", "by way of a store")})
    else:
        main(*[int(x) for x in sys.argv[1:]])
