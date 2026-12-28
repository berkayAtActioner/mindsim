"""Who lives in the hamlet: a grown person with a profile, and a life to run.

    python villager.py [YEARS]      today's gut in the hamlet; no model is called
"""
import random
import sys
from multiprocessing import Pool

from controller import Controller
from deliberation import slow_modules
from hamlet import DAY, FORAGE, HEARTH, LARDER, THINGS, YEAR, Hamlet
from mind import Beliefs, Caution, Mind

_FOOD = {"carrying": ["food", "grain"]}
# Ada, 34, has lived here alone since her aunt died two winters ago. Every field
# below changes what she does; a trait that changed nothing would not belong here.
ADA = {
    "coarse": {"warmth": [0.4]},
    "knows": {"bed": "bed", "hearth": "cold hearth", "larder": "stocked larder",
              "seed sack": "seed grain", "roof": "sound roof", "field": "bare field",
              "fallen wood": "firewood", "nut trees": "nut trees", "old fruit tree": "fruit tree",
              "river": "river", "well": "well", "berry bushes": "bare bushes",
              "cottage ruins": "boards"},
    # Not all true: the bushes let her down in one bad summer, and she took it to heart.
    "believes": [["berry bushes", "food", 0, 2], ["berry bushes", "stored food", 0, 2]],
    "concerns": {
        "stored food": {
            "text": "food put by at home, enough for two weeks", "thing": "larder", "state": "food",
            "range": [0, 20], "best": 20, "believed": 6, "weight": 0.5, "lines": [0.5],
            "helps": [{"verb": "store", "on": list(LARDER), "if": {"carrying": "food"}},
                      {"verb": "store", "on": list(LARDER), "if": {"carrying": "grain"}},
                      {"verb": "gather", "on": list(FORAGE), "unless": _FOOD},
                      {"verb": "fish", "unless": _FOOD},
                      {"verb": "harvest", "on": ["ripe field"], "unless": _FOOD}]},
        "firewood": {
            "text": "wood stacked by the hearth", "thing": "hearth", "state": "wood",
            "range": [0, 60], "best": 60, "believed": 20, "weight": 0.35, "lines": [0.6],
            "helps": [{"verb": "store", "on": list(HEARTH), "if": {"carrying": "wood"}},
                      {"verb": "gather", "on": ["firewood"], "unless": {"carrying": ["wood"]}}]},
        "sound roof": {
            "text": "a roof that keeps the weather out", "thing": "roof", "state": "sound",
            "range": [0, 1], "best": 1, "believed": 0.8, "weight": 0.5, "lines": [0.4],
            "helps": [{"verb": "mend", "if": {"carrying": "boards"}},
                      {"verb": "gather", "on": ["boards"],
                       "unless": {"carrying": ["boards"]}}]}},
}


class Life(Controller):
    """People living in the hamlet, with a short record of how they fare."""
    World = Hamlet

    def __init__(self, year=0, people=None, seed=0, models=None, router="code", rules=False):
        people = people or {"ada": ADA}
        world = Hamlet(tuple(people), year)
        super().__init__(world, {
            a: Mind(world.manifest(), profile, extra=(
                slow_modules(router, rules) if models else []) + [Caution(), Beliefs()])
            for a, profile in people.items()},
            {a: random.Random(f"{seed}-{a}") for a in people}, models)
        self.log = {a: [] for a in people}

    def after_tick(self, t, who_lived):
        for a in who_lived:
            b = self.world.bodies[a]
            self.log[a].append((t, b.food, b.rest, b.warmth, b.health,
                                (b.doing or {}).get("do")))

    def run(self, days):
        return self.step(int(days * DAY))

    def snapshot(self):
        return {**super().snapshot(), "log": {a: [list(r) for r in rows]
                                              for a, rows in self.log.items()}}

    @classmethod
    def restore(cls, bundle, models=None):
        new = super().restore(bundle, models)
        new.log = {a: [tuple(r) for r in rows] for a, rows in bundle["log"].items()}
        return new


def discomfort(log):
    """The same measure as hamlet_check.py uses for its policies."""
    return sum((1 - f) ** 2 + (1 - r) ** 2 + (1 - w) ** 2 + 2 * (1 - h) ** 2
               for _, f, r, w, h, _ in log) / len(log)


def _year(number):
    life = Life(number, seed=number)
    life.run(YEAR)
    w, log = life.world, life.log["ada"]
    did = {}
    for r in log:
        did[r[5]] = did.get(r[5], 0) + 1
    return (number, len(log) / DAY, discomfort(log), round(sum(w.larder.values()), 1),
            round(w.pile), round(w.roof, 1), w.felled,
            {k: round(v / len(log) * 24, 1) for k, v in sorted(did.items(), key=lambda x: -x[1])
             if v / len(log) > .005})


if __name__ == "__main__":
    with Pool(8) as pool:
        lives = pool.map(_year, range(int(sys.argv[1]) if len(sys.argv) > 1 else 16), chunksize=1)
    print(f"alive after a year: {sum(x[1] >= YEAR for x in lives)} of {len(lives)}")
    print("year  days  discomfort  larder  wood  roof  tree felled  hours a day spent on")
    for n, days, feel, larder, wood, roof, felled, did in lives:
        print(f"{n:4} {days:5.1f} {feel:11.3f} {larder:7} {wood:5} {roof:5}  {str(felled):11}  "
              + ", ".join(f"{k or 'nothing'} {v}" for k, v in did.items()))
