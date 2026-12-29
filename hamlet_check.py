"""Is the hamlet worth living in? Hand-written policies find out, with no mind involved.

python hamlet_check.py [YEARS]      about half a minute for 20 years

Years 0 to 99 are for developing. Years from 1000 on are kept for judging a finished mind:
do not look at them before.
"""
import random
import sys
from multiprocessing import Pool

from hamlet import DAY, SEASON, THINGS, YEAR, Hamlet


class Policy:
    """Sees only what the contract sends, and remembers what it saw."""
    def __init__(self):
        self.seen = {}
        self.busy = None
        self.n = 0

    def act(self, o):
        for t in o["things"]:
            self.seen[t["id"]] = t
        if any(e.get("action") == self.busy and e["type"] != "action_started" for e in o["events"]):
            self.busy = None
        self.notice(o)
        if self.busy:
            return []
        self.o, self.b, self.s = o, o["body"], o["senses"]
        self.day = o["tick"] // DAY
        verb, thing = self.decide()
        if thing and o["paths"][thing] > 0:
            verb = "go_to"
        elif {"verb": verb, "target": thing} not in [
                {k: a[k] for k in ("verb", "target")} for a in o["affordances"]]:
            verb, thing = "wait", None          # it misremembered; look again
        self.n += 1
        self.busy = str(self.n)
        return [{"do": verb, "target": thing, "id": self.busy}]

    def notice(self, o):
        """For policies that watch for signs."""

    def kind(self, thing):
        return self.seen.get(thing, {}).get("kind")

    def level(self, thing, what, default):
        return self.seen.get(thing, {}).get("state", {}).get(what, default)


class Chance(Policy):
    def __init__(self):
        super().__init__()
        self.rng = random.Random(1)

    def decide(self):
        here = [a for a in self.o["affordances"] if a["target"] in THINGS]
        if here and self.rng.random() < 0.6:
            a = self.rng.choice(here)
            return a["verb"], a["target"]
        return "look", self.rng.choice(sorted(THINGS))


class Simple(Policy):
    """Answers the most pressing need, and keeps a little food and wood."""
    FOOD, WOOD = 5, 16

    def decide(self):
        return self.needs() or self.keep(self.FOOD, self.WOOD) or self.idle()

    def idle(self):
        return ("sleep", "bed") if self.b["rest"] < 0.9 else ("wait", None)

    def food_place(self):
        season = self.s["season"]
        if season == "summer" and self.kind("berry bushes") != "bare bushes":
            return "gather", "berry bushes"
        if season == "autumn" and self.kind("nut trees") != "nut trees":
            return "gather", "nut trees"
        return "fish", "river"

    def wood_place(self):
        return "fallen wood"

    def needs(self):
        b, s = self.b, self.s
        larder, wood = self.level("larder", "food", 1), self.level("hearth", "wood", 1)
        if b["warmth"] < 0.4:
            if s["carrying"] == "wood":
                return "store", "hearth"
            if self.kind("hearth") != "burning hearth":
                return ("light", "hearth") if wood > 0 else ("gather", self.wood_place())
        if b["food"] < 0.4:
            if larder > 0.1:
                return "eat", "larder"
            if s["carrying"] in ("food", "grain"):
                return "store", "larder"
            verb, thing = self.food_place()
            return ("fish", thing) if verb == "fish" else ("eat", thing)
        if b["rest"] < 0.25 or s["dark"] and b["rest"] < 0.9:
            if s["season"] == "winter" and wood > 0 and self.kind("hearth") != "burning hearth":
                return "light", "hearth"
            return "sleep", "bed"
        if b["warmth"] < 0.75 and self.o["paths"]["bed"] == 0 and s["season"] == "winter":
            return "wait", None

    def full(self, trips):
        """Whether it has brought home as much as it can carry; `trips` acts make a load."""
        self.acts = getattr(self, "acts", 0) + 1
        if self.acts >= trips:
            self.acts = 0
            return True

    def keep(self, food, wood):
        c, here = self.s["carrying"], self.o["paths"]
        if c == "wood":
            return ("gather", self.wood_place()) if here[self.wood_place()] == 0 and not self.full(3) \
                else ("store", "hearth")
        if c in ("food", "grain"):
            verb, thing = self.food_place()
            return (verb, thing) if c == "food" and here[thing] == 0 and not self.full(5) \
                and self.b["food"] > 0.45 else ("store", "larder")
        if self.s["sky"] == "storm" or self.s["dark"]:
            return None
        if self.level("larder", "food", 0) < food:
            return self.food_place()
        if self.level("hearth", "wood", 0) < wood and self.kind(self.wood_place()) != "forest floor":
            return "gather", self.wood_place()


class Farmer(Simple):
    """The same, but it farms, mends, and gets ready for winter."""
    SOWS = True

    def __init__(self):
        super().__init__()
        self.tended = 0

    def decide(self):
        return self.needs() or self.farm() or self.roof() or self.keep(*self.aims()) or self.idle()

    def aims(self):
        """How much food and wood should be home by now."""
        if self.day < 14:
            return 5, 16
        if self.day < 36:
            return 5 + 0.7 * (self.day - 14), 16 + 5 * (self.day - 14)
        return 5, 30

    def farm(self):
        c, field = self.s["carrying"], self.kind("field")
        if self.s["dark"] or self.s["sky"] == "storm" or not self.SOWS:
            return None
        if c == "grain":
            return "store", "seed sack" if self.level("seed sack", "grain", 0) < 1.9 else "larder"
        if self.day < 10 and field in (None, "bare field") and self.level("seed sack", "grain", 1) > .5:
            return "sow", "field"
        if c not in ("nothing", "water"):
            return None
        if field in ("growing field", "unripe field") and self.day < 28:
            dry = self.level("field", "dry", False)
            if self.day - self.tended >= (1 if dry else 2):
                if dry and c != "water":
                    return "gather", "well"
                if self.o["paths"]["field"] == 0:
                    self.tended = self.day
                return "tend", "field"
        if field == "ripe field" or field == "unripe field" and self.day >= 28:
            return "harvest", "field"

    def roof(self):
        c = self.s["carrying"]
        if c == "boards":
            return ("gather", "cottage ruins") if self.o["paths"]["cottage ruins"] == 0 \
                and not self.full(3) else ("mend", "roof") if self.kind("roof") != "sound roof" \
                else None
        if c == "nothing" and self.level("roof", "sound", 1) < 0.6 and self.s["sky"] == "clear" \
                and not self.s["dark"] and self.kind("cottage ruins") != "rubble":
            return "gather", "cottage ruins"


class Forager(Farmer):
    """Prepares as well, but trusts river, hill and wood instead of the field."""
    SOWS = False


class Heedful(Farmer):
    """The farmer, but it acts on signs: turning leaves, dusty soil, clouds."""
    def __init__(self):
        super().__init__()
        self.frost_near = self.dusty = False

    def notice(self, o):
        self.frost_near |= any(e["type"] == "leaves" for e in o["events"])
        self.dusty |= self.level("field", "dry", False)

    def aims(self):
        food, wood = super().aims()
        if self.dusty and 6 <= self.day < 36:       # the crop will be poor: fill the larder otherwise
            food = max(food, 6 + 0.8 * (self.day - 6))
        return food, wood

    def farm(self):
        if self.frost_near and self.kind("field") in ("growing field", "unripe field") and \
                self.s["carrying"] in ("nothing", "water") and not self.s["dark"]:
            return "harvest", "field"               # half a crop beats none
        return super().farm()


def live(job):
    kind, number = job
    w, p = Hamlet(year=number), kind()
    feel, thin, cold, work, low = 0.0, 0, 0, 0, 1.0
    while w.t < YEAR * DAY:
        seen = w.observe()
        if not seen:
            break
        w.step({"ada": p.act(seen["ada"])})
        b = w.bodies["ada"]
        feel += (1 - b.food) ** 2 + (1 - b.rest) ** 2 + (1 - b.warmth) ** 2 + 2 * (1 - b.health) ** 2
        work += (b.doing or {}).get("do") not in (None, "wait", "sleep", "eat")
        thin, cold, low = thin + (b.food < .2), cold + (b.warmth < .2), min(low, b.health)
    return {"kind": kind.__name__, "worked": work / w.t * 24, "year": number, "days": w.t / DAY, "discomfort": feel / w.t,
            "hungry": thin / w.t * 24, "cold": cold / w.t * 24, "low": low, "seed": w.seed,
            "larder": sum(w.larder.values()), "roof": w.roof, "weather": {
                k: w.year[k] for k in ("dry", "poor_fishing", "early_frost", "stormy")}}


def main(years):
    kinds = (Chance, Simple, Farmer, Forager, Heedful)
    with Pool(8) as pool:
        lives = pool.map(live, [(k, y) for k in kinds for y in range(years)], chunksize=1)
    print("policy    alive   days (worst, median)   discomfort   hours a day hungry / cold"
          "   lowest health   hours worked")
    for k in kinds:
        r = [x for x in lives if x["kind"] == k.__name__]
        mean = lambda f: sum(x[f] for x in r) / len(r)
        days = sorted(x["days"] for x in r)
        print(f"{k.__name__:9} {sum(d >= YEAR for d in days):2}/{len(r)}   {days[0]:5.1f} "
              f"{days[len(r) // 2]:5.1f}   {mean('discomfort'):14.3f}   {mean('hungry'):10.1f} / "
              f"{mean('cold'):.1f}   {mean('low'):20.2f}   {mean('worked'):8.1f}")
    print("\ndiscomfort by kind of year (years with it / without it)")
    for w in ("dry", "poor_fishing", "early_frost", "stormy"):
        for k in kinds[1:]:
            split = [[x["discomfort"] for x in lives if x["kind"] == k.__name__
                      and x["weather"][w] == has] for has in (True, False)]
            print(f"{w:13} {k.__name__:9}" + " / ".join(
                f"{sum(s) / max(1, len(s)):.3f}" for s in split), f"  ({len(split[0])} years)")
    best = {}
    for y in range(years):
        r = [x for x in lives if x["year"] == y and x["kind"] != "Chance"]
        win = min(r, key=lambda x: (x["days"] < YEAR, x["discomfort"]))["kind"]
        best[win] = best.get(win, 0) + 1
    print("\nbest plan, by number of years:", best)
    return lives


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
