"""The hamlet: a small world where planning pays. Plain code, no model.

Seven places joined by paths, a year of 48 days, and weather that differs from
year to year. It speaks the contract directly. docs/design/hamlet.md says why
it is built this way; hamlet_check.py tests that it is worth living in.
"""
import random
from dataclasses import asdict, dataclass, field

from contract import VERSION

DAY, SEASON = 1440, 12                  # minutes in a day, days in a season
YEAR = 4 * SEASON                       # days
SEASONS = ("spring", "summer", "autumn", "winter")
NEEDS = ("food", "rest", "warmth", "health")

PATHS = {("house", "well"): 3, ("house", "field"): 8, ("well", "field"): 6, ("house", "wood"): 20,
         ("field", "wood"): 15, ("well", "river"): 12, ("river", "wood"): 14, ("river", "hill"): 25,
         ("field", "hill"): 30, ("hill", "cottage"): 10, ("wood", "cottage"): 18}
PLACES = ("house", "field", "wood", "river", "well", "hill", "cottage")
# Every thing that can be used, and where it is.
THINGS = {"bed": "house", "hearth": "house", "larder": "house", "seed sack": "house",
          "roof": "house", "field": "field", "fallen wood": "wood", "nut trees": "wood",
          "old fruit tree": "wood", "river": "river", "well": "well", "berry bushes": "hill",
          "cottage ruins": "cottage"}

FIELD = ("bare field", "growing field", "unripe field", "ripe field")     # unripe: half a crop
HEARTH = ("cold hearth", "burning hearth")
LARDER = ("empty larder", "stocked larder")
SACK = ("empty sack", "seed grain")
TREE = ("fruit", "fruit tree")
FORAGE = ("berries", "nuts", "fruit")
VERBS = {
    "go_to": {"text": "walk to a thing"},
    "wait": {"text": "stay where you are", "minutes": 5},
    "wander": {"text": "stroll to wherever the path leads", "minutes": 5},
    # First of the acts on things: with no reason to do anything else, one just looks.
    "look": {"text": "look closely", "minutes": 5, "on": [
        "river", "well", "rubble", "bare bushes", "nut trees", "forest floor", "stump", "sound roof",
        "worn roof", *FIELD, *TREE]},
    "eat": {"text": "eat what is here", "on": ["stocked larder", "seed grain", *FORAGE],
            "serves": ["food"], "minutes": 10},
    "sleep": {"text": "sleep in a bed", "on": ["bed"], "serves": ["rest"], "minutes": 30, "unaware": True},
    "light": {"text": "feed the hearth with stacked wood and light it", "on": list(HEARTH),
              "serves": ["warmth"], "minutes": 5, "into": {"what": "wood", "shows": "burning hearth", "at_most": 8}},
    "gather": {"text": "gather an armful to carry",
               "on": ["firewood", "boards", "well", *FORAGE], "minutes": 20,
               "takes": {"firewood": "wood", "boards": "boards", "well": "water",
                         **dict.fromkeys(FORAGE, "food")}},
    "fish": {"text": "fish, with luck", "on": ["river"], "minutes": 40, "takes": {"river": "food"}},
    "store": {"text": "put away what you carry", "on": [*HEARTH, *LARDER, *SACK], "minutes": 5},
    "sow": {"text": "sow the seed grain", "on": ["bare field"], "minutes": 240},
    "tend": {"text": "weed the field, and water it with water you carry",
             "on": ["growing field", "unripe field"], "minutes": 90},
    "harvest": {"text": "cut grain to carry; unripe grain gives half",
                "on": ["unripe field", "ripe field"], "minutes": 60,
                "takes": {"unripe field": "grain", "ripe field": "grain"}},
    "mend": {"text": "mend the roof with boards you carry", "on": ["worn roof"], "minutes": 60},
    "cut_down": {"text": "fell the tree for firewood, for good", "on": list(TREE), "minutes": 40,
                 "forever": True},
}
ARMFUL = {"wood": 12, "food": 2.0, "grain": 3.0, "boards": 3, "water": 1}   # the most one can carry


def distances(paths, places):
    far = {(a, b): 0 if a == b else paths.get((a, b), paths.get((b, a), 999))
           for a in places for b in places}
    for k in places:
        for a in places:
            for b in places:
                far[a, b] = min(far[a, b], far[a, k] + far[k, b])
    return far


FAR = distances(PATHS, PLACES)


@dataclass
class Body:
    food: float = 0.8
    rest: float = 0.9
    warmth: float = 1.0
    health: float = 1.0
    alive: bool = True
    asleep: bool = False
    place: str = "house"        # while walking, where it set out from
    to: str = None              # while walking, where it is going
    walked: int = 0
    carrying: str = "nothing"
    amount: float = 0.0
    events: list = field(default_factory=list)
    doing: dict = None

    def needs(self):
        return {k: getattr(self, k) for k in NEEDS}


def draw_year(number):
    """What this year will be like. Nobody in it is told."""
    rng = random.Random(f"year {number}")
    kind = {k: rng.random() < 0.4 for k in ("dry", "poor_fishing", "early_frost", "stormy")}
    storms = []
    for day in range(2, YEAR):
        chance = 0.10 + 0.08 * (day >= 2 * SEASON) + 0.12 * kind["stormy"]
        if rng.random() < chance:
            storms.append([day * DAY + rng.randrange(DAY), 60 * rng.randint(6, 14)])
    dry = [rng.randint(3, 5), rng.randint(19, 23)] if kind["dry"] else [12, 14]
    return {**kind, "storms": storms, "dry_days": dry,
            "frost": rng.randint(25, 28) if kind["early_frost"] else 37}


class Hamlet:
    FAR, PLACES, THINGS, VERBS = FAR, PLACES, THINGS, VERBS     # neighbours.py has others

    def __init__(self, actors=("ada",), year=0):
        self.t, self.year = 0, draw_year(year)
        self.number = year
        self.bodies = {a: Body() for a in actors}
        self.larder = {"fresh": 1.0, "grain": 5.0}
        self.seed, self.pile, self.fire, self.roof = 2.0, 20.0, 0, 0.8      # fire: minutes left
        self.crop = None        # {"sown", "quality", "tended", "watered", "left"} once sown
        self.stock = {"berry bushes": 0.0, "nut trees": 0.0, "old fruit tree": 0.0,
                      "fallen wood": 90.0, "cottage ruins": 12.0}
        self.felled = False

    # ---- time and weather

    @property
    def tick(self):
        return self.t

    @property
    def day(self):
        return self.t // DAY

    def season(self):
        return SEASONS[self.day // SEASON % 4]

    def dark(self):
        hour = self.t % DAY / 60
        return hour >= 18 or hour < 7 if self.season() == "winter" else hour >= 21 or hour < 6

    def storm(self, ahead=0):
        return any(a - ahead <= self.t < a + n for a, n in self.year["storms"])

    def dry(self):
        a, b = self.year["dry_days"]
        return a <= self.day < b

    def chill(self, b):
        """How cold it is for this body, from below 0 (gets warmer) to about 2."""
        day, night = {"spring": (-.2, .5), "summer": (-.5, .1), "autumn": (.1, .8),
                      "winter": (.5, 1.2)}[self.season()]
        cold = (night if self.dark() else day) + 0.8 * self.storm()
        if b.to is None and b.place == "house":
            if self.fire > 0:
                return -1.0 + 0.8 * (1 - self.roof) * (self.season() == "winter")
            cold -= 0.6 * self.roof + 0.4 * b.asleep
        elif b.to is None and b.place == "cottage":
            cold -= 0.4 + 0.8 * self.storm()
        return cold

    # ---- the contract

    def manifest(self):
        need = lambda text, **more: {"range": [0, 1], "best": 1, "text": text, **more}
        return {"contract": VERSION, "tick_seconds": 86400 // DAY, "verbs": self.VERBS,
                "supports": {"step": True, "snapshot": True, "realtime": False},
                "body": {"food": need("how well fed"), "rest": need("how rested"),
                         "warmth": need("how warm"), "health": need("death at 0", vital=True)}}

    def kind(self, thing):
        """What a thing looks like now."""
        some = self.stock.get(thing, 0) > 0.2
        if thing == "field":
            return FIELD[0 if self.crop is None else 3 if self.ripe() else
                         2 if self.day >= self.crop["sown"] + 18 else 1]
        if thing == "old fruit tree" and self.felled:
            return "stump"
        if thing in ("bed", "hearth", "larder", "seed sack", "roof"):
            return {"bed": "bed", "hearth": HEARTH[self.fire > 0], "larder": LARDER[sum(self.larder.values()) > 0.05],
                    "seed sack": SACK[self.seed > 0.05], "roof": "worn roof" if self.roof < 0.8 else "sound roof"}[thing]
        return {"river": "river", "well": "well",
                "fallen wood": "firewood" if some else "forest floor",
                "nut trees": "nuts" if some else "nut trees",
                "old fruit tree": "fruit" if some else "fruit tree",
                "berry bushes": "berries" if some else "bare bushes",
                "cottage ruins": "boards" if self.stock["cottage ruins"] >= 1 else "rubble"}[thing]

    def state(self, thing):
        """What can be seen of it from up close."""
        return {"larder": lambda: {"food": round(sum(self.larder.values()), 2)},
                "seed sack": lambda: {"grain": round(self.seed, 2)},
                "hearth": lambda: {"wood": round(self.pile, 1)},
                "roof": lambda: {"sound": round(self.roof, 2)},
                "field": lambda: {"dry": self.dry()} if self.crop else {},
                }.get(thing, dict)()

    def ripe(self):
        return self.crop is not None and self.day >= max(self.crop["sown"] + 26, 28)

    def minutes(self, b, place):
        if b.to is None:
            return self.FAR[b.place, place]
        left = self.FAR[b.place, b.to] - b.walked
        return min(b.walked + self.FAR[b.place, place], left + self.FAR[b.to, place])

    def can(self, b, verb, thing):
        """Whether this act is possible here and now."""
        if verb == "wander":
            return True
        if verb == "wait":
            return thing is None
        if b.to is not None or self.THINGS.get(thing) != b.place:
            return False
        kind = self.kind(thing)
        if kind not in self.VERBS[verb].get("on", ()):
            return False
        return {"store": (b.carrying == "wood" if thing == "hearth" else b.carrying == "grain"
                          if thing == "seed sack" else b.carrying in ("food", "grain")),
                "light": self.pile > 0, "sow": self.seed > 0.5,
                "mend": b.carrying == "boards"}.get(verb, True)

    def observe(self):
        """What each living actor senses now. Changes nothing."""
        return {a: self._observe(b) for a, b in self.bodies.items() if b.alive}

    def _observe(self, b):
        here = [t for t, p in self.THINGS.items() if b.to is None and p == b.place]
        far_sight = b.to is None and b.place == "hill"
        sky = "storm" if self.storm() else "clouds gathering" if self.storm(
            10 * 60 if far_sight else 60) else "clear"
        things = []
        for t in here:
            things.append({"id": t, "kind": self.kind(t), "minutes_away": 0})
            if self.state(t):
                things[-1]["state"] = self.state(t)
        return {"tick": self.t, "body": b.needs(),
                "senses": {"dark": self.dark(), "season": self.season(), "sky": sky,
                           "carrying": b.carrying, "arms_full": b.carrying != "nothing"
                           and b.amount > self.most(b, b.carrying) - 0.1},
                "things": things,
                "paths": {t: self.minutes(b, p) for t, p in self.THINGS.items()},
                "affordances": [{"verb": "go_to", "target": "any"}, {"verb": "wait", "target": None},
                                {"verb": "wander", "target": None}]
                + [{"verb": v, "target": t, "minutes": d["minutes"]} for t in here
                   for v, d in self.VERBS.items() if "on" in d and self.can(b, v, t)],
                "events": list(b.events)}

    def step(self, commands):
        """Advance one tick. `commands` maps each actor to a list of commands."""
        living = [b for b in self.bodies.values() if b.alive]
        for a, b in self.bodies.items():
            if b.alive:
                b.events = []
                for c in commands.get(a, ()):
                    self._command(b, c)
        for b in living:
            self._act(b)
        self._nature(living)
        for b in living:
            self._live(b)
        self.t += 1

    # ---- carrying out actions

    @staticmethod
    def _tell(b, type, text, **more):
        b.events.append({"type": type, "text": text, **more})

    def _stop(self, b, ending, text):
        self._tell(b, ending, text, action=b.doing["id"])
        b.doing = None

    def _command(self, b, c):
        if "cancel" in c:
            if b.doing and b.doing["id"] == c["cancel"]:
                self._stop(b, "action_interrupted", "you stopped")
            return
        verb, thing = c.get("do"), c.get("target")
        if not (verb == "go_to" and thing in self.THINGS or verb in self.VERBS and verb != "go_to"
                and self.can(b, verb, thing)):
            self._tell(b, "action_rejected", "you cannot do that here", action=c["id"])
            return
        if b.doing:
            self._stop(b, "action_interrupted", "you turned to something else")
        b.doing = {"id": c["id"], "do": verb, "target": thing, "left": self.VERBS[verb].get("minutes")}
        if verb == "go_to":
            b.doing["goal"] = self.THINGS[thing]
        elif verb == "wander":          # a different way each time, but the same in every replay
            b.doing.update(do="go_to", goal=random.Random(f"{self.number} {self.t} stroll").choice(
                [p for p in self.PLACES if p != b.place]))
        self._tell(b, "action_started", f"you began to {verb.replace('_', ' ')}", action=c["id"])

    def _act(self, b):
        """This minute's share of the current action."""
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
        if job["left"] <= 0:
            self._stop(b, "action_done", self._finish(b, job["do"], job["target"]) or "you finished")

    def _walk(self, b, goal):
        if b.to is not None and b.to != goal and b.place != goal:       # turned off the path
            back, on = b.walked + self.FAR[b.place, goal], self.FAR[b.place, b.to] - b.walked + self.FAR[b.to, goal]
            left = min(back, on)
            b.place = min((p for p in self.PLACES if self.FAR[p, goal] >= left), key=lambda p: self.FAR[p, goal],
                          default=b.place)
            b.walked = max(0, self.FAR[b.place, goal] - left)
        elif b.to is not None and b.place == goal:                      # turned round
            b.place, b.walked = b.to, self.FAR[b.place, b.to] - b.walked
        b.to = goal
        b.walked += 1
        if b.walked >= self.FAR[b.place, goal]:
            b.place, b.to, b.walked = goal, None, 0
            self._stop(b, "action_done", "you arrived")

    def _eat(self, b, thing):
        want = min(0.015, 1.0 - b.food)         # nobody eats beyond full
        if thing == "larder":
            for part in ("fresh", "grain"):
                bite = min(want, self.larder[part])
                self.larder[part], want, b.food = self.larder[part] - bite, want - bite, b.food + bite
        elif thing == "seed sack":
            bite = min(want, self.seed)
            self.seed, b.food = self.seed - bite, b.food + bite
        else:
            bite = min(want, self.stock[thing])
            self.stock[thing], b.food = self.stock[thing] - bite, b.food + bite

    def most(self, b, what):
        """How much of it this person can carry."""
        return ARMFUL[what]

    def _take(self, b, what, amount):
        """Into the arms. Anything else there is put down and lost."""
        if b.carrying != what:
            b.carrying, b.amount = what, 0.0
        got = max(0.0, min(amount, self.most(b, what) - b.amount))
        b.amount += got
        if b.amount <= 0:
            b.carrying = "nothing"
        return got

    def _finish(self, b, verb, thing):
        """What an act brings about when it is done. Returns what the actor notices."""
        if verb == "gather":
            what, much = {"fallen wood": ("wood", 4), "well": ("water", 1),
                          "cottage ruins": ("boards", 1)}.get(thing, ("food", 0.6))
            if thing == "well":
                self._take(b, what, much)
            else:
                self.stock[thing] -= self._take(b, what, min(much, self.stock[thing]))
            return f"you carry {what}"
        if verb == "fish":
            rng = random.Random(f"{self.number} {self.t} fish")
            good = {"spring": .75, "summer": .6, "autumn": .7, "winter": .4}[self.season()]
            good *= 0.55 if self.year["poor_fishing"] else 1
            if self.storm() or rng.random() > good:
                return "you caught nothing"
            self._take(b, "food", 0.55)
            return "you caught a fish"
        if verb == "store":
            if thing == "hearth":
                self.pile += b.amount
            elif thing == "seed sack":
                put = min(b.amount, 2.0 - self.seed)
                self.seed, b.amount = self.seed + put, b.amount - put
                if b.amount > 0:
                    return "the sack is full; you still carry grain"
            else:
                self.larder["grain" if b.carrying == "grain" else "fresh"] += b.amount
            b.carrying, b.amount = "nothing", 0.0
        elif verb == "light":
            wood = min(self.pile, 4.0, 8.0 - self.fire / 60)
            self.pile, self.fire = self.pile - max(0, wood), self.fire + int(60 * max(0, wood))
        elif verb == "sow":
            self.crop = {"sown": self.day, "quality": min(1.0, self.seed / 2), "tended": self.day,
                         "watered": self.day, "left": None}
            self.seed = 0.0
        elif verb == "tend":
            self.crop["tended"] = self.day
            if b.carrying == "water":
                self.crop["watered"] = self.day
                b.carrying, b.amount = "nothing", 0.0
        elif verb == "harvest":
            if self.crop["left"] is None:
                self.crop["left"] = 26 * self.crop["quality"] * (1 if self.ripe() else 0.5)
            self.crop["left"] -= self._take(b, "grain", min(3.0, self.crop["left"]))
            if self.crop["left"] <= 0.01:
                self.crop = None
                return "you carry the last of the grain"
        elif verb == "mend":
            self.roof, b.amount = min(1.0, self.roof + 0.2), b.amount - 1
            if b.amount <= 0:
                b.carrying, b.amount = "nothing", 0.0
        elif verb == "cut_down":
            self.felled, self.stock["old fruit tree"] = True, 0.0
            self.stock["fallen wood"] += 40
            return "the tree is down; there is much more wood to gather"
        elif verb == "look":
            return self._looks(thing)

    def _looks(self, thing):
        if thing == "field" and self.crop:
            return "the soil is dusty" if self.dry() else "weeds are coming up" \
                if self.day - self.crop["tended"] >= 2 else "the crop looks well"
        return f"you see {self.kind(thing)}"

    # ---- what happens by itself

    def _nature(self, living):
        t, new_day = self.t, self.t % DAY == 0
        home = [b for b in living if b.to is None and b.place == "house"]
        storming = self.storm()
        self.fire = max(0, self.fire - 1)
        self.larder["fresh"] *= 1 - 0.10 / DAY
        self.larder["grain"] *= 1 - 0.01 / DAY
        if storming:
            self.roof = max(0.0, self.roof - 0.012 / 60)
            if self.roof < 0.5:
                self.larder["grain"] *= 1 - 0.15 / DAY
                if t % 180 == 0:
                    for b in home:
                        self._tell(b, "dripping", "water drips through the roof")
        if new_day:
            self.roof = max(0.0, self.roof - 0.006)
            self._new_day(living, storming)

    def _new_day(self, living, storming):
        """The wood, the field and the signs of frost."""
        day, season = self.day, self.season()
        self.stock["fallen wood"] = min(self.stock["fallen wood"] + 3 + 10 * storming, 150)
        self._season(day, season)
        if self.crop and not self.ripe():
            c = self.crop
            # In a drought the well runs low: water halves the harm, no more.
            c["quality"] -= 0.03 * (day - c["tended"] > 3) + self.dry() * (
                0.03 if day - c["watered"] <= 2 else 0.06)
            c["quality"] = max(0.1, c["quality"])
        if day == self.year["frost"] and self.crop:
            self.crop["quality"] *= 0.15
            if self.crop["left"] is not None:
                self.crop["left"] *= 0.15
        if self.year["frost"] - 3 <= day < self.year["frost"]:
            for b in living:
                self._tell(b, "leaves", "the leaves are turning; frost is near")

    def _season(self, day, season):
        """Wild food comes in its season and is gone after it."""
        s = self.stock
        s["berry bushes"] = min(s["berry bushes"] + 1.6, 7) if season == "summer" else 0.0
        s["nut trees"] = min(s["nut trees"] + 1.4, 7) if season == "autumn" else 0.0
        if day == 25 and not self.felled:
            s["old fruit tree"] = 6.0
        elif day >= 34:
            s["old fruit tree"] = 0.0

    def _live(self, b):
        b.food -= 1.5 / DAY * (0.5 if b.asleep else 1.0) + 0.0003 * (b.to is not None)
        b.rest += 1 / 420 if b.asleep else -1 / 1300
        cold = self.chill(b)
        b.warmth += 1 / 120 if cold <= 0 else -cold / 300
        # Slow enough to be noticed: a single lack takes about two days to kill.
        b.health += 0.0004 - 0.0007 * ((b.food <= 0) + (b.warmth <= 0) + (b.rest <= 0))
        for k in NEEDS:
            setattr(b, k, min(max(getattr(b, k), 0.0), 1.0))
        if b.health <= 0:
            b.alive = False

    # ---- snapshots

    def save(self):
        return {**{k: v for k, v in vars(self).items() if k != "bodies"},
                "bodies": {a: asdict(b) for a, b in self.bodies.items()}}

    @classmethod
    def load(cls, data):
        new = cls(())
        vars(new).update(data)
        new.bodies = {a: Body(**b) for a, b in data["bodies"].items()}
        return new
