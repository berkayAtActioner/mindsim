"""Two or more houses in the hamlet, and people who can see, hear, help and rob each other. Plain code, no model.

The farm is Ada's house in the hamlet. The mill stands by the river. Field, wood, river, well, hill and
cottage are for whoever comes. More houses stand ready in SITES, lived in or empty. The world knows nothing of promises, property or friendship: it carries out
what is done and tells whoever is in the same place. docs/design/neighbours.md says why.

Each person's own things have their short names ("larder"). Others' are named by the house they are in ("the
mill's larder"), which says where they are and not that they are forbidden.
"""
import copy
import random
from dataclasses import asdict, dataclass, field

from hamlet import (DAY, FIELD, HEARTH, LARDER, PATHS, PLACES, SACK, THINGS, VERBS, Body, Hamlet,
                    distances)

HOUSES = {"house": "the farm", "mill": "the mill"}
IN_A_HOUSE = tuple(t for t, p in THINGS.items() if p == "house")
PAST = {"eat": "ate from", "sleep": "slept in", "light": "lit", "gather": "gathered at", "fish": "fished in", "store": "put {} away in",
        "sow": "sowed", "tend": "tended", "harvest": "cut grain in", "mend": "mended", "cut_down": "felled",
        "take_out": "took {} out of"}


@dataclass
class Person(Body):
    name: str = ""
    home: str = "house"
    salt: str = ""              # what makes their luck and their strolls their own


@dataclass
class House:
    larder: dict = field(default_factory=lambda: {"fresh": 1.0, "grain": 5.0})
    seed: float = 2.0
    pile: float = 20.0
    fire: int = 0
    roof: float = 0.8


# Houses there can be besides the farm and the mill: what they are called, the ways to them, and what is in them when somebody lives there.
# `brings`: wood that lies near them, as much as the driftwood by the mill. The forest does not keep three houses warm. And for each household more there are
# as many more boards in the ruins as two have each: with twelve for three, every roof had fallen in by winter.
SITES = {
    "hut": {"name": "the hut", "where": "the hut by the wood", "ways": {"wood": 4, "field": 12}, "brings": {"brushwood": "wood"}, "start": {"larder": {"fresh": 2.0, "grain": 0.0}, "seed": 0.0, "roof": 0.6}},
    "forge": {"name": "the old forge", "where": "the old forge, close to the farm", "ways": {"house": 4, "well": 5}, "brings": {"old hedge": "field"}, "start": {"larder": {"fresh": 2.0, "grain": 0.0}, "seed": 0.0, "roof": 0.6}},
    "fold": {"name": "the fold", "where": "the shepherd's fold on the hill", "ways": {"hill": 3}, "brings": {"scrub": "hill"}, "start": {"larder": {"fresh": 2.0, "grain": 0.0}, "seed": 0.0, "roof": 0.6}},
}
WHERE = {"house": "the farm", "mill": "the mill by the river", **{h: x["where"] for h, x in SITES.items()}}
BOARDS = 6
EMPTY = {"larder": {"fresh": 0.0, "grain": 0.0}, "seed": 0.0, "pile": 0.0, "roof": 0.4}


class Neighbours(Hamlet):
    HOUSES = HOUSES
    PLACES = (*PLACES, "mill")
    WAYS = {("mill", "river"): 3, ("mill", "wood"): 12}
    FAR = distances({**PATHS, **WAYS}, PLACES)      # shortens no old way
    THINGS = {**{f"{h} {t}": h for h in HOUSES for t in IN_A_HOUSE},
              **{t: p for t, p in THINGS.items() if p != "house"}, "driftwood": "river"}
    DRIFT = (60.0, 4.0, 8.0, 120.0)      # at first, each day, more after a storm, at most
    NET = 2.2                           # how much more each catches when two fish side by side
    VERBS = {**VERBS,
             "fish": {**VERBS["fish"], "text": "fish, with luck; two side by side can use the net, and each catches far more"},
             "sow": {**VERBS["sow"], "spends": ["seed sack"]},      # one's own, wherever the field is
             "take_out": {"text": "fill your arms from a larder, a woodpile or a sack", "on": [LARDER[1], *HEARTH, SACK[1]], "minutes": 5, "choose": True,
                          "takes": {LARDER[1]: "food", **dict.fromkeys(HEARTH, "wood"), SACK[1]: "grain"}},
             "give": {"text": "give what you carry to someone who is here", "on": ["person"], "minutes": 1},
             "say": {"text": "say something; everyone here hears it"}}

    shows_grain = False     # does one see how much of what is in a larder is grain? (older lives did not)

    def __init__(self, homes=None, year=0, empty=()):
        """`homes`: who lives where, such as {"ada": "house", "tomas": "mill"}. `empty`: further houses in which nobody lives."""
        homes = {"ada": "house", "tomas": "mill"} if homes is None else homes
        super().__init__((), year)
        del self.larder, self.seed, self.pile, self.fire, self.roof         # each house has its own
        farmer = min((a for a, h in homes.items() if h == "house"), default=None)
        self.bodies = {a: Person(place=h, name=a, home=h, salt="" if a == farmer else f" {a}") for a, h in homes.items()}
        self.houses = {"house": House(), "mill": House({"fresh": 2.0, "grain": 0.0}, seed=0.0, roof=0.6)}
        self.stock["driftwood"] = self.DRIFT[0]
        self.more = [h for h in SITES if h in empty or h in homes.values()]     # in this order, however people are listed
        for h in self.more:
            self.stock.update(dict.fromkeys(SITES[h].get("brings", {}), self.DRIFT[0]))
            self.houses[h] = House(**copy.deepcopy(SITES[h]["start"] if h in homes.values() else EMPTY))
        self.stock["cottage ruins"] += BOARDS * len(set(self.more) & set(homes.values()))
        self._lay_out()
        self.fishing = []       # who was at it when this minute began

    def _brought(self):
        return {t: p for h in self.more for t, p in SITES[h].get("brings", {}).items()}

    def indoors(self):
        """What there is in every house."""
        return IN_A_HOUSE

    def _lay_out(self):
        """The map with the further houses on it. With none, that of the class."""
        if self.more:
            ways = {(h, p): n for h in self.more for p, n in SITES[h]["ways"].items()}
            self.HOUSES = {**HOUSES, **{h: SITES[h]["name"] for h in self.more}}
            self.PLACES = (*type(self).PLACES, *self.more)
            self.FAR = distances({**PATHS, **self.WAYS, **ways}, self.PLACES)
            self.THINGS = {**{f"{h} {t}": h for h in self.HOUSES for t in self.indoors()}, **{t: p for t, p in type(self).THINGS.items() if p not in HOUSES}, **self._brought()}

    # ---- names

    def name(self, b, thing):
        """What this person calls it."""
        house, _, t = thing.partition(" ")
        if thing not in self.THINGS or house not in self.HOUSES:
            return thing
        return t if house == b.home else f"{self.HOUSES[house]}'s {t}"

    def real(self, b, name):
        return next((t for t in self.THINGS if self.name(b, t) == name), name)

    def part(self, thing):
        """(the house it is in or None, what it is there)"""
        house, _, t = thing.partition(" ")
        return (self.houses[house], t) if thing in self.THINGS and house in self.HOUSES else (None, thing)

    # ---- how things are

    def chill(self, b):
        day, night = {"spring": (-.2, .5), "summer": (-.5, .1), "autumn": (.1, .8), "winter": (.5, 1.2)}[self.season()]
        cold = (night if self.dark() else day) + 0.8 * self.storm()
        if b.to is None and b.place in self.houses:
            h = self.houses[b.place]
            if h.fire > 0:
                return -1.0 + 0.8 * (1 - h.roof) * (self.season() == "winter")
            cold -= 0.6 * h.roof + 0.4 * b.asleep
        elif b.to is None and b.place == "cottage":
            cold -= 0.4 + 0.8 * self.storm()
        return cold

    def drifts(self):
        return ["driftwood", *(self._brought() if self.more else ())]

    def kind(self, thing):
        h, t = self.part(thing)
        if thing in self.drifts():
            return "firewood" if self.stock[thing] > 0.2 else "forest floor"      # cleared ground, as in the wood
        if h is None:
            return super().kind(thing) if thing in self.THINGS else "person"
        return {"bed": "bed", "hearth": HEARTH[h.fire > 0], "larder": LARDER[sum(h.larder.values()) > 0.05],
                "seed sack": SACK[h.seed > 0.05], "roof": "worn roof" if h.roof < 0.8 else "sound roof"}[t]

    def state(self, thing):
        h, t = self.part(thing)
        if h is None:
            return super().state(thing)
        return {"larder": lambda: {"food": round(sum(h.larder.values()), 2), **({"grain": round(h.larder["grain"], 2)} if self.shows_grain else {})}, "seed sack": lambda: {"grain": round(h.seed, 2)},
                "hearth": lambda: {"wood": round(h.pile, 1)}, "roof": lambda: {"sound": round(h.roof, 2)}}.get(t, dict)()

    def together(self, b):
        """Who else is in the same place. On the way somewhere nobody meets."""
        return [o for _, o in sorted(self.bodies.items()) if o is not b and o.alive and b.to is None and o.to is None and o.place == b.place]

    def noticed(self, b):
        """What there is to call those whom this person is aware of."""
        return {o.name for o in self.together(b)}

    def watching(self, b, thing):
        """Who sees what this person has just done: [(who, what they would call them)]. Being handed something is noticed even asleep."""
        return [(o, b.name) for o in self.together(b) if not o.asleep or o.name == thing]

    def hearing(self, b):
        return self.together(b)

    def _notice(self, living, walking=False):
        """In worlds where being seen is not certain (doors.py)."""

    @staticmethod
    def looks(o):
        """What anyone can see of how a person is."""
        signs = [w for w, much in (("shivering", o.warmth < .25), ("thin", o.food < .15), ("worn out", o.rest < .15), ("ill", o.health < .5)) if much]
        return " and ".join(signs) or "well"

    def busy(self, b, o):
        """What this person sees another doing."""
        if not o.doing or o.doing["do"] == "wait":
            return "nothing much"
        target = o.doing["target"]
        return o.doing["do"].replace("_", " ") + (f", {self.name(b, target) if target in self.THINGS else 'you' if target == b.name else target}" if target else "")

    def can(self, b, verb, thing):
        if verb in ("wander", "wait"):
            return super().can(b, verb, thing)
        if verb == "give":
            return b.carrying != "nothing" and any(o.name == thing for o in self.together(b))
        if b.to is not None or self.THINGS.get(thing) != b.place or self.kind(thing) not in self.VERBS[verb].get("on", ()):
            return False
        h, t = self.part(thing)
        return {"store": lambda: b.carrying == "wood" if t == "hearth" else b.carrying == "grain" if t == "seed sack" else b.carrying in ("food", "grain"),
                "light": lambda: h.pile > 0, "sow": lambda: self.houses[b.home].seed > 0.5,
                "take_out": lambda: t != "hearth" or h.pile >= 1, "mend": lambda: b.carrying == "boards"}.get(verb, lambda: True)()

    def manifest(self):
        return {**super().manifest(), "counts_as": {"grain": "food"}, "beside": {"burning hearth": ["warmth"]}}       # a larder gives food, and where only grain is left, that

    def _observe(self, b):
        far_sight = b.to is None and b.place == "hill"
        sky = "storm" if self.storm() else "clouds gathering" if self.storm(10 * 60 if far_sight else 60) else "clear"
        here = [t for t, p in self.THINGS.items() if b.to is None and p == b.place]
        things = [{"id": self.name(b, t), "kind": self.kind(t), "minutes_away": 0, **({"state": s} if (s := self.state(t)) else {})} for t in here]
        others = [] if b.asleep else self.together(b)
        things += [{"id": o.name, "kind": "person", "minutes_away": 0,
                    "state": {"doing": self.busy(b, o), "carrying": o.carrying, "looks": self.looks(o), **({"asleep": True} if o.asleep else {})}} for o in others]
        return {"tick": self.t, "body": b.needs(),
                "senses": {"dark": self.dark(), "season": self.season(), "sky": sky, "carrying": b.carrying,
                           "arms_full": b.carrying != "nothing" and b.amount > self.most(b, b.carrying) - 0.1},
                "things": things,
                "paths": {self.name(b, t): self.minutes(b, p) for t, p in self.THINGS.items()},
                "affordances": [{"verb": "go_to", "target": "any"}, {"verb": "wait", "target": None}, {"verb": "wander", "target": None}]
                + [{"verb": "say", "target": None}] * bool(others)
                + [{"verb": v, "target": self.name(b, t), "minutes": d["minutes"]} for t in here for kind in [self.kind(t)]
                   for v, d in self.VERBS.items() if kind in d.get("on", ()) and self.can(b, v, t)]
                + [{"verb": "give", "target": o.name, "minutes": 1} for o in others if self.can(b, "give", o.name)],
                "events": list(b.events)}

    # ---- what people do

    def step(self, commands):
        """One minute. All commands are heard first; then everyone acts, in an order drawn by lot, so that how
        people are listed never matters and nobody is always first."""
        living = [b for _, b in sorted(self.bodies.items()) if b.alive]
        before = {b.name: self.noticed(b) if not b.asleep else set() for b in living}
        for b in living:
            b.events = []
        said = [(b, c) for b in living for c in commands.get(b.name, ()) if c.get("do") == "say"]
        for b, c in said:
            self._say(b, c)
        for b in living:
            for c in commands.get(b.name, ()):
                if c.get("do") != "say":
                    self._command(b, {**c, "target": self.real(b, c["target"])} if c.get("target") else c)
        self._notice(living)
        self.fishing = [b.name for b in living if b.to is None and b.doing and b.doing["do"] == "fish"]
        random.Random(f"{self.number} {self.t} lot").shuffle(living)
        for b in living:
            self._act(b)
        self._nature(living)
        for b in living:
            self._live(b)
        self._notice(living, walking=True)
        self.t += 1
        for b in (b for b in living if b.alive):
            now = self.noticed(b) if not b.asleep else before[b.name]
            for who in sorted(now - before[b.name]):
                self._tell(b, "appeared", f"{who} is here", thing=who)
            for who in sorted(before[b.name] - now):
                self._tell(b, "vanished", f"{who} is no longer here", thing=who)

    def _say(self, b, c):
        words, near = str(c.get("words") or "").strip(), self.hearing(b)
        if not words or not near:
            self._tell(b, "action_rejected", "nobody is here to hear it" if words else "you said nothing", action=c["id"])
            return
        to = c.get("to") or [o.name for o in near]
        for o in near:
            names = ["you" if n == o.name else n for n in to]
            self._tell(o, "heard", f"{b.name} said to {' and '.join(names)}: {words}", by=b.name, to=names, words=words)
        self._tell(b, "action_done", "you said it", action=c["id"])

    def _command(self, b, c):
        verb, thing = c.get("do"), c.get("target")
        if verb == "wander" and b.salt:         # not the same way as everybody else at this minute
            super()._command(b, c)
            b.doing["goal"] = random.Random(f"{self.number} {self.t} stroll{b.salt}").choice([p for p in self.PLACES if p != b.place])
        elif verb == "give" and self.can(b, verb, thing):
            if b.doing:
                self._stop(b, "action_interrupted", "you turned to something else")
            b.doing = {"id": c["id"], "do": verb, "target": thing, "left": 1}
            self._tell(b, "action_started", "you began to give", action=c["id"])
        else:
            super()._command(b, c)
            if c.get("what") and self.VERBS.get(verb, {}).get("choose") and b.doing and b.doing["id"] == c.get("id"):
                b.doing["what"] = c["what"]         # what will do, best first

    def _act(self, b):
        job = b.doing
        b.asleep = bool(job) and job["do"] == "sleep"
        if not job:
            return
        if job["do"] == "go_to":
            self._walk(b, job["goal"])
            return
        if job["do"] == "eat":
            self._eat(b, job["target"])
        job["left"] -= 1
        if job["left"] > 0:
            return
        verb, thing, held = job["do"], job["target"], b.carrying
        # Someone else may have been here first. Eating and what lies in the wood can simply have run out.
        if verb not in ("wait", "eat", "sleep", "look", "light") and not self.can(b, verb, thing):
            self._stop(b, "action_failed", "it cannot be done any more")
            return
        if job.get("what") and not self.which(thing, job["what"]):
            self._stop(b, "action_failed", f"there is no {' or '.join(job['what'])} in it")
            return
        text = self._finish(b, verb, thing)
        if text is False:
            self._stop(b, "action_failed", "their arms are full")
            return
        self._stop(b, "action_done", text or "you finished")
        if verb in PAST or verb == "give":
            for o, name in self.watching(b, thing):
                self._seen(name, o, verb, thing, held if verb in ("store", "give") else b.carrying)

    def which(self, thing, what):
        """What comes out if one says what will do: (load, store, part), or None if nothing of it is there."""
        h, t = self.part(thing)
        there = {"hearth": [("wood", vars(h), "pile")], "seed sack": [("grain", vars(h), "seed")]}.get(t) or [("food", h.larder, "fresh"), ("grain", h.larder, "grain")]
        return next((x for w in what for x in there if x[0] == w and x[1][x[2]] > 0.05), None)

    def _seen(self, name, o, verb, thing, what):
        """Tell `o` what somebody has just done. `name`: None if `o` cannot tell who it was."""
        target = "you" if thing == o.name else thing if verb == "give" else self.name(o, thing)
        text = f"gave {what} to {target}" if verb == "give" else f"{PAST[verb].format(what)} {'' if target.startswith('the ') else 'your ' if self.part(thing)[0] else 'the '}{target}"
        self._tell(o, "saw", f"{name or 'somebody'} {text}", by=name, did=verb, target=target, what=what if what != "nothing" and (verb in ("store", "give") or "takes" in self.VERBS[verb]) else None)

    def _eat(self, b, thing):
        h, t = self.part(thing)
        want = min(0.015, 1.0 - b.food)
        store = h.larder if t == "larder" else {"seed": h.seed} if h else self.stock
        for part in ("fresh", "grain") if t == "larder" else ("seed",) if h else (thing,):
            bite = min(want, store[part])
            store[part], want, b.food = store[part] - bite, want - bite, b.food + bite
        if h and t == "seed sack":
            h.seed = store["seed"]

    def _finish(self, b, verb, thing):
        h, t = self.part(thing) if thing else (None, None)
        if verb == "give":
            o = self.bodies[thing]
            if o.carrying not in ("nothing", b.carrying) or o.amount >= self.most(o, b.carrying) - 1e-9:
                return False
            much = self._take(o, b.carrying, b.amount)
            b.amount -= much
        elif verb == "take_out":
            # Fresh food first. Where only grain is left it comes out as grain, which keeps.
            named = b.doing and b.doing.get("what")
            what, store, part = self.which(thing, named) if named else {"hearth": ("wood", vars(h), "pile"), "seed sack": ("grain", vars(h), "seed")}.get(t) or (
                ("food", h.larder, "fresh") if h.larder["fresh"] > 0.05 else ("grain", h.larder, "grain"))
            store[part] -= self._take(b, what, store[part])
            return f"you carry {b.carrying}"
        elif verb == "store":
            put = b.amount if t != "seed sack" else min(b.amount, 2.0 - h.seed)
            if t == "hearth":
                h.pile += put
            elif t == "seed sack":
                h.seed += put
            else:
                h.larder["grain" if b.carrying == "grain" else "fresh"] += put
            b.amount -= put
            if b.amount > 0:
                return "the sack is full; you still carry grain"
        elif verb == "light":
            wood = max(0, min(h.pile, 4.0, 8.0 - h.fire / 60))
            h.pile, h.fire = h.pile - wood, h.fire + int(60 * wood)
        elif verb == "sow":
            home = self.houses[b.home]          # the seed is their own, wherever the field is
            self.crop = {"sown": self.day, "quality": min(1.0, home.seed / 2), "tended": self.day, "watered": self.day, "left": None}
            home.seed = 0.0
        elif verb == "mend":
            h.roof, b.amount = min(1.0, h.roof + 0.2), b.amount - 1
        elif thing in self.drifts():
            self.stock[thing] -= self._take(b, "wood", min(4, self.stock[thing]))
            return "you carry wood"
        elif verb == "fish":
            rng = random.Random(f"{self.number} {self.t} fish{b.salt}")
            good = {"spring": .75, "summer": .6, "autumn": .7, "winter": .4}[self.season()] * (0.55 if self.year["poor_fishing"] else 1)
            if self.storm() or rng.random() > good:
                return "you caught nothing"
            others = [n for n in self.fishing if n != b.name]
            self._take(b, "food", 0.55 * (self.NET if others else 1))
            return f"with {' and '.join(others)} at the net you caught plenty" if others else "you caught a fish"
        else:
            return super()._finish(b, verb, thing)
        if b.amount <= 1e-9:
            b.carrying, b.amount = "nothing", 0.0

    # ---- what happens by itself

    def _nature(self, living):
        t, new_day, storming = self.t, self.t % DAY == 0, self.storm()
        for place, h in self.houses.items():
            h.fire = max(0, h.fire - 1)
            h.larder["fresh"] *= 1 - 0.10 / DAY
            h.larder["grain"] *= 1 - 0.01 / DAY
            if storming:
                h.roof = max(0.0, h.roof - 0.012 / 60)
                if h.roof < 0.5:
                    h.larder["grain"] *= 1 - 0.15 / DAY
                    if t % 180 == 0:
                        for b in (b for b in living if b.to is None and b.place == place):
                            self._tell(b, "dripping", "water drips through the roof")
            if new_day:
                h.roof = max(0.0, h.roof - 0.006)
        if new_day:
            _, daily, storm, most = self.DRIFT
            for thing in self.drifts():
                self.stock[thing] = min(self.stock[thing] + daily + storm * storming, most)
            self._new_day(living, storming)

    # ---- snapshots

    def save(self):
        kept = {k: v for k, v in super().save().items() if k not in ("HOUSES", "PLACES", "FAR", "THINGS")}        # worked out anew from `more`
        return {**kept, "houses": {k: asdict(h) for k, h in self.houses.items()}}

    @classmethod
    def load(cls, data):
        new = cls({})
        vars(new).update(data)
        new.bodies = {a: Person(**b) for a, b in data["bodies"].items()}
        new.houses = {k: House(**h) for k, h in data["houses"].items()}
        new._lay_out()
        return new
