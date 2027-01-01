"""The hamlet with doors, and with a danger that nobody is to blame for: wolves in winter, wounds that last, and contests of strength.
Plain code, no model. "Step 3" in docs/design/safety.md says why. No mind is told the chances.

Wolves are a thing of kind "wolves" to whoever has noticed them. One can drive them off, together with whoever helps in the same minute.
"""
import random
from dataclasses import asdict, dataclass, field

from doors import SHUT, Dweller, Guarded
from hamlet import DAY, SEASON, YEAR

WOLVES = "wolves"
BITE, HEALS, HARM = .3, .1 / DAY, .1        # a wound by one bite, what heals in a minute, what a bite costs of health
PACK, BY_FIRE = 1.5, .8                     # their strength, and how much of it a fire leaves
BITES, BACK = .5, .25                       # that a minute which is not won ends in a bite: alone, and with somebody at one's back
WAKES, STRUGGLE = .2, .5                    # that a sleeper wakes in one minute, beside wolves and beside a struggle
SNIFF, BREAK, STAY = 5, 20, 60              # minutes before they eat, to get through a shut door, and until they go anyway
EATS, FILL = .1, 2.0
PULL = {"open": 1.0, "shut": .3, "wood": 1.0}       # how likely they go there
FIRE_KEEPS = .4
REST = ("eat", "sleep", "wait", "look", "go_to", "drive_off", "give", "knock")     # not slowed by a wound


def nights(number, year):
    """[minute at which wolves come]. By the year's number, like the storms, and drawn apart from them."""
    rng, often = random.Random(f"wolves {number}"), .6 if year["early_frost"] or year["stormy"] else .4
    out = []
    for day in range(3 * SEASON, YEAR):
        comes, hour = rng.random(), rng.random() * 9
        if comes < often:
            out.append(int(day * DAY + (20 + hour) * 60))         # between eight and five
    return out


def wins(mine, theirs, rng):
    """One minute of a contest. Squares, so that helpers count for a lot."""
    return rng.random() < mine ** 2 / (mine ** 2 + theirs ** 2 or 1)


@dataclass
class Mortal(Dweller):
    wound: float = 0.0
    hears_wolves: bool = False
    fights: int = -1            # the last minute in which they went for the wolves


@dataclass
class Pack:
    place: str
    came: int
    digs: int = 0               # minutes still needed for a shut door
    inside: int = 0             # minutes since they got to their prey
    eaten: float = 0.0
    bites: int = 0
    met: list = field(default_factory=list)      # who was there while they were


class Wild(Guarded):
    VERBS = {**Guarded.VERBS, "drive_off": {"text": "try to drive the wolves off, with whoever does the same; it can end with a bite", "on": [WOLVES], "minutes": 1}}

    def __init__(self, homes=None, year=0, empty=()):
        super().__init__(homes, year, empty)
        self.bodies = {a: Mortal(**vars(b)) for a, b in self.bodies.items()}
        self.wolves = nights(year, self.year)
        self.pack = None
        self.visits = []        # how each ended: for whoever watches the world, nobody in it is told

    # ---- wounds

    def most(self, b, what):
        return super().most(b, what) * (1 - .5 * b.wound)

    def strength(self, b):
        fit = b.health * (.5 + .25 * min(1, b.food / .5) + .25 * min(1, b.rest / .5)) * (1 - .5 * b.wound)
        return fit * (1.25 if b.carrying == "wood" else 1)

    def _command(self, b, c):
        super()._command(b, c)
        if b.wound and b.doing and b.doing["id"] == c.get("id") and b.doing.get("left") and b.doing["do"] not in REST:
            b.doing["left"] = round(b.doing["left"] * (1 + b.wound))

    def looks(self, o):
        hurt = "badly wounded" if o.wound > .5 else "wounded" if o.wound > .05 else ""
        well = super().looks(o)
        return hurt and (hurt if well == "well" else f"{hurt} and {well}") or well

    def _live(self, b):
        super()._live(b)
        b.wound = max(0.0, b.wound - HEALS)

    def bitten(self, b):
        b.wound, b.health = min(1.0, b.wound + BITE), max(min(b.health, .05), b.health - HARM)
        self.pack.bites += 1
        self._tell(b, "hurt", "a wolf bit you")

    # ---- the pack

    def _rng(self, what):
        return random.Random(f"{self.number} {self.t} wolves {what}")

    def _comes(self, living):
        """Where they go tonight, if anywhere."""
        prey = {}
        for h, x in sorted(self.houses.items()):
            if x.larder["fresh"] > .3:
                prey[h] = PULL["shut" if x.door in SHUT else "open"] * (FIRE_KEEPS if x.fire > 0 else 1)
        if any(b.to is None and b.place == "wood" for b in living):
            prey["wood"] = PULL["wood"]
        rng, total = self._rng("come"), sum(prey.values())
        if not prey or rng.random() >= min(1.0, total):
            for b in living:
                if not b.asleep:
                    self._tell(b, "noise", "wolves howl, not far away", thing=WOLVES)
            return
        place = rng.choices(list(prey), list(prey.values()))[0]
        self.pack = Pack(place, self.t, BREAK if place in self.houses and self.houses[place].door in SHUT else 0)

    def by_wolves(self, b):
        """Is this person where the wolves are?"""
        return self.pack is not None and b.to is None and b.place == self.pack.place and not b.out and not self.pack.digs

    def _notice(self, living, walking=False):
        super()._notice(living, walking)
        if walking:
            return
        if self.t in self.wolves and not self.pack:
            self._comes(living)
        p = self.pack
        fight = p and [b for b in living if b.doing and b.doing["do"] == "drive_off"]
        for b in living:
            behind = p and p.digs and b.to is None and not b.out and b.place == p.place
            if not self.by_wolves(b) and not behind:
                b.hears_wolves = False
                continue
            if not p.digs and b.name not in p.met:
                p.met.append(b.name)
            chance = (STRUGGLE if fight else WAKES) if b.asleep else 1
            if (b.asleep or not b.hears_wolves) and self._rng(b.name).random() < chance:
                if b.asleep:
                    self._stop(b, "action_interrupted", "something woke you")
                    b.asleep, b.asleep_to = False, None
                b.hears_wolves = True
                self._tell(b, "noise", "wolves are breaking in at the door" if p.digs else "wolves are here", thing=self.name(b, f"{b.place} door") if p.digs else WOLVES)
            elif p.digs == 1:
                b.hears_wolves = False          # now they are in: that is news

    def _nature(self, living):
        super()._nature(living)
        p = self.pack
        if not p:
            return
        if p.digs:
            p.digs -= 1
            if not p.digs:
                self.shut(p.place, "broken door")
            return
        p.inside += 1
        here = [b for b in living if self.by_wolves(b)]
        fight = [b for b in here if b.fights == self.t] if here else []
        rng, h = self._rng("fight"), self.houses.get(p.place)
        if fight:
            if wins(sum(self.strength(b) for b in fight), PACK * (BY_FIRE if h and h.fire > 0 else 1), rng):
                return self._leave("driven off", here)
            if rng.random() < (BACK if len(fight) > 1 else BITES):
                self.bitten(rng.choice(fight))
        elif h and p.inside > SNIFF:
            bite = min(EATS, h.larder["fresh"], FILL - p.eaten)
            h.larder["fresh"], p.eaten = h.larder["fresh"] - bite, p.eaten + bite
            if h.larder["fresh"] <= .05 or p.eaten >= FILL - 1e-9:
                return self._leave("had enough", here)
        elif not h:
            if not here:
                return self._leave("lost them", here)
            if rng.random() < BITES:
                self.bitten(rng.choice(here))
        if p.inside >= STAY:
            self._leave("went", here)

    def _leave(self, how, here):
        p = self.pack
        for b in here:
            if b.hears_wolves:
                self._tell(b, "noise", ("the wolves run away" if how == "driven off" else "the wolves are gone") + (f"; they ate from {'your larder' if p.place == b.home else self.name(b, f'{p.place} larder')}" if p.eaten > .05 else ""), thing=WOLVES)
            b.hears_wolves = False
        self.visits.append({"place": p.place, "came": p.came, "how": how, "eaten": round(p.eaten, 2), "bites": p.bites, "met": sorted(p.met)})
        self.pack = None
        if p.place != "wood" and self.soft():
            self.tracks.append([p.place, "wood", self.t, WOLVES])

    # ---- what one can do and sense

    def can(self, b, verb, thing):
        if verb == "drive_off" or thing == WOLVES:
            return verb == "drive_off" and thing == WOLVES and self.by_wolves(b) and b.hears_wolves and b.health > .3
        return super().can(b, verb, thing)

    def _finish(self, b, verb, thing):
        if verb == "drive_off":
            b.fights = self.t
            return "you went for them"
        return super()._finish(b, verb, thing)

    def leads(self, b):
        kept, self.tracks = self.tracks, [x for x in self.tracks if x[3] != WOLVES]
        try:
            return super().leads(b)
        finally:
            self.tracks = kept

    def _observe(self, b):
        o = super()._observe(b)
        if b.wound > .05:
            o["senses"]["wound"] = "bad" if b.wound > .5 else "light"
        if b.asleep:
            return o
        if b.to is None and not self.dark() and any(x[3] == WOLVES and b.place in x[:2] for x in self.tracks):
            o["things"].append({"id": "wolf tracks", "kind": "tracks", "minutes_away": 0, "state": {"of": WOLVES}})
        if self.by_wolves(b) and b.hears_wolves:
            o["things"].append({"id": WOLVES, "kind": WOLVES, "minutes_away": 0})
            if self.can(b, "drive_off", WOLVES):
                o["affordances"].append({"verb": "drive_off", "target": WOLVES, "minutes": 1})
        return o

    @classmethod
    def load(cls, data):
        new = super().load({**data, "bodies": {a: {k: v for k, v in b.items() if k in Dweller.__dataclass_fields__} for a, b in data["bodies"].items()}})
        new.bodies = {a: Mortal(**b) for a, b in data["bodies"].items()}
        new.pack = data["pack"] and Pack(**data["pack"])
        return new

    def save(self):
        return {**super().save(), "pack": self.pack and asdict(self.pack)}
