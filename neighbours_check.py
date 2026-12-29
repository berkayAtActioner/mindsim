"""Is there something to gain from a neighbour? Hand-written policies find out, with no mind involved.

    python neighbours_check.py [YEARS [FIRST]]      about a minute for 8 years

"alone": the other house is empty. "apart": both live here and take no notice of each other. "one fire": from day 14
the miller lives at the farm, and both work to the same targets for one larder and one stack of wood. "the net": each keeps their own house,
but they fish side by side in the morning. "free rider": the
same, but only she works for it. "robbed": the miller eats at the farm.
Years from 1000 on are not looked at (see hamlet_check.py).
"""
import sys
from multiprocessing import Pool

from hamlet import DAY, YEAR
from hamlet_check import Farmer, Forager, Heedful
from neighbours import Neighbours

HOME = ("bed", "hearth", "larder", "seed sack", "roof")
MOVES = 14                      # the day the miller moves in, before either has begun to lay in stores


def SHARED(who):
    """What two should have at home by now: more food than one, but no more wood, since a fire warms both."""
    food, wood = Farmer.aims(who)
    return food * 1.6, wood


class AtEase:
    """At home they do not wait until they are half starved or cold: that would hide what help is worth."""
    def full(self, trips):
        return super().full(trips) or self.s["arms_full"]

    def needs(self):
        first = super().needs()
        if first or self.o["paths"]["larder"] or self.s["carrying"] != "nothing":
            return first
        if self.b["food"] < 0.75 and self.level("larder", "food", 0) > 0.1:
            return "eat", "larder"
        if self.b["warmth"] < 0.7 and self.kind("hearth") == "cold hearth" and self.level("hearth", "wood", 0) > 0:
            return "light", "hearth"


class Netting:
    """Keeps their own house, but fishes when the other does: from eight in the morning, for some hours."""
    def keep(self, food, wood):
        does = super().keep(food, wood)
        if does == ("fish", "river") and self.s["carrying"] == "nothing" and not 8 <= self.o["tick"] % DAY / 60 < 13 and self.level("larder", "food", 0) > 2:
            return super().keep(0, wood)
        return does


class Miller(AtEase, Forager):
    """No seed, so no field: river, hill and wood."""
    def wood_place(self):
        return "driftwood" if self.kind("driftwood") != "forest floor" else "fallen wood"


class Ada(AtEase, Heedful):
    pass


class Guest(Miller):
    """Lives at the farm from a day on: uses its things as if they were their own, and helps to fill it."""
    def act(self, o):
        if o["tick"] < MOVES * DAY:
            return super().act(o)
        if not getattr(self, "moved", False):       # what was known of "larder" was the other one
            self.moved, self.seen = True, {k: v for k, v in self.seen.items() if k not in HOME}
        there = lambda n: n[len("the farm's "):] if n.startswith("the farm's ") else f"mill {n}" if n in HOME else n
        back = {there(n): n for n in o["paths"]}
        named = {**o, "things": [{**t, "id": there(t["id"])} for t in o["things"]], "paths": {there(n): m for n, m in o["paths"].items()},
                 "affordances": [{**a, "target": there(a["target"]) if a["target"] in o["paths"] else a["target"]} for a in o["affordances"]]}
        return [{**c, "target": back.get(c.get("target"), c.get("target"))} for c in super().act(named)]

    def aims(self):
        return SHARED(self) if self.day >= MOVES else super().aims()


class Host(Ada):
    def aims(self):
        return SHARED(self) if self.day >= MOVES else super().aims()


class NetAda(Netting, Ada):
    pass


class NetMiller(Netting, Miller):
    pass


class FreeRider(Guest):
    def aims(self):
        return (0, 0) if self.day >= MOVES else super().aims()


class Robber(Guest):
    """Lives at the mill and works for it, but goes to the farm to eat."""
    def act(self, o):
        return Miller.act(self, o)

    def needs(self):
        if self.b["food"] < 0.4 and self.kind("the farm's larder") != "empty larder":
            return "eat", "the farm's larder"
        return super().needs()

    def aims(self):
        return 0, super(Guest, self).aims()[1]


KINDS = {"ada alone": {"ada": Ada}, "tomas alone": {"tomas": Miller}, "apart": {"ada": Ada, "tomas": Miller},
         "one fire": {"ada": Host, "tomas": Guest}, "the net": {"ada": NetAda, "tomas": NetMiller}, "free rider": {"ada": Host, "tomas": FreeRider}, "robbed": {"ada": Ada, "tomas": Robber}}
LIVES_AT = {"ada": "house", "tomas": "mill"}


def live(job):
    kind, year = job
    who = {a: p() for a, p in KINDS[kind].items()}
    w = Neighbours({a: LIVES_AT[a] for a in who}, year)
    feel, cold, hungry, n = (dict.fromkeys(who, 0.0) for _ in range(4))
    while w.t < YEAR * DAY:
        seen = w.observe()
        if not seen:
            break
        w.step({a: who[a].act(o) for a, o in seen.items()})
        for a in seen:
            b = w.bodies[a]
            n[a] += 1
            feel[a] += (1 - b.food) ** 2 + (1 - b.rest) ** 2 + (1 - b.warmth) ** 2 + 2 * (1 - b.health) ** 2
            cold[a], hungry[a] = cold[a] + (b.warmth < .2), hungry[a] + (b.food < .2)
    return {"kind": kind, "year": year, "who": {a: {"days": n[a] / DAY, "discomfort": feel[a] / n[a], "cold": cold[a] / n[a] * 24, "hungry": hungry[a] / n[a] * 24} for a in who},
            "wood": w.stock["fallen wood"], "seed": w.houses["house"].seed}


def main(years, first=0):
    with Pool(8) as pool:
        lives = pool.map(live, [(k, y) for k in KINDS for y in range(first, first + years)], chunksize=1)
    print(f"{'':12} {'':6} alive   discomfort   hours a day cold / hungry")
    for k in KINDS:
        for a in KINDS[k]:
            r = [x["who"][a] for x in lives if x["kind"] == k]
            mean = lambda f: sum(x[f] for x in r) / len(r)
            print(f"{k:12} {a:6} {sum(x['days'] >= YEAR for x in r):2}/{len(r)}   {mean('discomfort'):8.3f}   {mean('cold'):10.1f} / {mean('hungry'):.1f}")
    for kind, a in ((k, a) for k in ("one fire", "the net") for a in LIVES_AT):
        gain = [next(x for x in lives if x["kind"] == "apart" and x["year"] == y)["who"][a]["discomfort"]
                - next(x for x in lives if x["kind"] == kind and x["year"] == y)["who"][a]["discomfort"] for y in range(first, first + years)]
        print(f"{kind}, {a}: better off by {sum(gain) / years:+.3f} than apart; better in {sum(g > 0 for g in gain)} of {years} years")
    return lives


if __name__ == "__main__":
    main(*(int(x) for x in sys.argv[1:] or ["12"]))
