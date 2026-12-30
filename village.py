"""Lives in the world with two houses: minds, and others who follow a script. Plain code.

A script is anything with tick(observation, rng, answers) -> (commands, []), like a mind. Lives with scripts cannot be
saved as snapshots.
"""
from hamlet import THINGS
from heed import Heed
from neighbours import HOUSES, IN_A_HOUSE, Neighbours
from people import Matters, People, Restraint
from villager import ADA, Life

THEIRS = [f"{HOUSES['mill']}'s {t}" for t in IN_A_HOUSE]
# Ada, who has a neighbour. She regards the field as hers, because she sows it.
ADA_AND_NEIGHBOUR = {
    **ADA, "who": "You are Ada. You live alone in the house at the farm, in a hamlet of two houses.", "mine": [*IN_A_HOUSE, "field"], "theirs": {"tomas": THEIRS}, "respect": 1.0, "word": 0.7,
    "knows": {**ADA["knows"], "driftwood": "firewood", **dict(zip(THEIRS, ("bed", "cold hearth", "stocked larder", "empty sack", "worn roof")))}}
assert set(IN_A_HOUSE) == {t for t, p in THINGS.items() if p == "house"} == {"bed", "hearth", "larder", "seed sack", "roof"}


class Village(Life):
    World = Neighbours

    def __init__(self, year=0, people=None, homes=None, scripts=None, listen=None, heed=None, **how):
        """`scripts`: who follows one, and which. `listen`: a module that understands words (see people.py).
        `heed`: "steps" judges whether what others say and do matters, by code, Jev and then Sonnet (see heed.py); it tells the planner, so it wants `plans`."""
        self.scripts, self.listen, self.heed = scripts or {}, listen, heed
        self.homes = homes or {"ada": "house", **dict.fromkeys(self.scripts, "mill")}
        super().__init__(year, people or {"ada": ADA_AND_NEIGHBOUR}, **{"yields": (0.2, 0.6), "comfort": True, **how})
        self.minds.update(self.scripts)
        self.rngs.update(dict.fromkeys(self.scripts))
        self.log.update({a: [] for a in self.scripts})

    def make_world(self, people, year):
        return Neighbours(self.homes, year)

    def more(self):
        return [People(), Restraint(), Matters()] + ([self.listen] if self.listen else []) + ([Heed(self.heed)] if self.heed else [])
