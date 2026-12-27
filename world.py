"""The world: the only source of truth. One tick is one simulated minute."""
from dataclasses import dataclass, field

DAY = 1440
LARDER, LOAD = 3.0, 0.6      # what a larder and two arms can hold; a day takes about 1.5
NEEDS = ("food", "rest", "warmth", "health")


@dataclass
class Place:
    name: str
    kind: str            # "food", "bed", "object" or "larder"
    pos: tuple
    food: float = 0.0    # food gained per tick of eating
    harm: float = 0.0    # health lost per tick of eating
    stock: float = 0.0   # food kept in a larder, from 0 to LARDER


def default_places():
    # Both patches look like food. To the gut, only experience reveals which is better.
    return [
        Place("thornbush", "food", (6, 4), food=0.009, harm=0.004),
        Place("orchard", "food", (16, 13), food=0.012),
        Place("bed", "bed", (2, 2)),
    ] + [
        # Most of any real world is irrelevant to any given need.
        Place(n, "object", pos) for n, pos in (
            ("boulder", (12, 3)), ("stump", (3, 11)), ("pond", (17, 5)),
            ("cairn", (8, 17)), ("ruin", (18, 18)), ("statue", (11, 9)))
    ]


def places_with_larder():
    """The usual places, and an empty larder next to the bed."""
    return default_places() + [Place("larder", "larder", (3, 2))]


@dataclass
class Body:
    pos: tuple = (9, 8)
    food: float = 0.8
    rest: float = 0.8
    warmth: float = 1.0
    health: float = 1.0
    alive: bool = True
    asleep: bool = False
    died_at: int = -1
    load: float = 0.0        # food carried

    def needs(self):
        return {k: getattr(self, k) for k in NEEDS}


@dataclass
class World:
    size: int = 20
    sight: int = 5
    cold_nights: bool = True
    places: list = field(default_factory=default_places)
    t: int = 0

    def is_night(self):
        hour = (self.t % DAY) / 60
        return hour >= 21 or hour < 6

    def place(self, name):
        return next(p for p in self.places if p.name == name)

    def place_at(self, pos):
        return next((p for p in self.places if p.pos == pos), None)

    def percept(self, body):
        """Only what this body can sense: itself, and things within sight."""
        x, y = body.pos
        seen = {p.name: (p.kind, p.pos) for p in self.places
                if max(abs(p.pos[0] - x), abs(p.pos[1] - y)) <= self.sight}
        here = self.place_at(body.pos)
        return {"pos": body.pos, "seen": seen, "size": self.size,
                "here": here.name if here else None,
                "dark": self.is_night(), "body": body.needs()}

    def step(self, bodies, actions):
        """Resolve all actions, which were chosen from the same snapshot."""
        for p in self.places:
            p.stock *= 1 - 0.1 / DAY            # a tenth spoils each day
        for name, body in bodies.items():
            if body.alive:
                self._live(body, actions.get(name, ("wait",)))
        self.t += 1

    def _live(self, b, action):
        kind = action[0]
        here = self.place_at(b.pos)
        in_bed = here is not None and here.kind == "bed"
        b.asleep = kind == "sleep"

        if kind == "move":
            dx, dy = action[1]
            b.pos = (min(max(b.pos[0] + dx, 0), self.size - 1),
                     min(max(b.pos[1] + dy, 0), self.size - 1))
        elif kind == "eat" and here is not None and here.kind == "food":
            b.food += here.food
            b.health -= here.harm
        elif kind == "eat" and here is not None and here.kind == "larder":
            bite = min(0.012, here.stock)
            b.food, here.stock = b.food + bite, here.stock - bite
        elif kind == "gather" and here is not None and here.kind == "food":
            b.load = min(b.load + 2.5 * here.food, LOAD)       # quicker than eating,
            b.health -= 2.5 * here.harm                        # at the same harm per bite
        elif kind == "store" and here is not None and here.kind == "larder":
            moved = min(b.load, 0.12, LARDER - here.stock)
            b.load, here.stock = b.load - moved, here.stock + moved

        b.food -= 1.5 / DAY * (0.5 if b.asleep else 1.0)
        if kind == "move":
            b.food -= 0.0005
        b.rest += (1 / 420 if in_bed else 1 / 700) if b.asleep else -1 / 1300
        if in_bed or not (self.cold_nights and self.is_night()):
            b.warmth += 1 / 120
        else:
            b.warmth -= 1 / 240

        starving = b.food <= 0
        freezing = b.warmth <= 0
        spent = b.rest <= 0
        b.health += 0.0004 - 0.002 * (starving + freezing + spent)
        for k in NEEDS:
            setattr(b, k, min(max(getattr(b, k), 0.0), 1.0))
        if b.health <= 0:
            b.alive, b.died_at = False, self.t
