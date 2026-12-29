"""Lives in the toy world: the controller plus seeding and a minute-by-minute log."""
import random

from controller import Controller
from deliberation import slow_modules
from mind import Beliefs, Caution, Mind
from toy import TEMPERAMENT, ToyWorld
from unease import Unease
from world import DAY


class Sim(Controller):
    World = ToyWorld

    def __init__(self, seed=0, off=(), world=None, agents=("ada",), models=None,
                 router="code", temperament=TEMPERAMENT, brake=False,
                 beliefs=False, rules=False, unease=None):
        """With `models`, actors also have mood, memory, a router and deliberation.

        `brake`: whether falling health holds actors back from what hurts them.
        `beliefs`: whether they learn which places can be relied on.
        `rules`: whether thinking can leave lasting rules of thumb (needs models).
        `unease`: "steps" looks every few hours whether something is going wrong (see unease.py); then only that leads to thought.
        `router`: who judges what deserves thought, "jev" or rules in "code".
        """
        toy = ToyWorld(agents, world)
        manifest = toy.manifest()
        super().__init__(
            toy, {a: Mind(manifest, temperament, off, (slow_modules("unease" if unease else router, rules) if models else [])
                          + ([Caution()] if brake else [])
                          + ([Beliefs()] if beliefs else [])
                          + ([Unease(unease)] if unease else []))
                  for a in agents},
            {a: random.Random(f"{seed}-{a}") for a in agents}, models)
        self.log = {a: [] for a in agents}

    @property
    def bodies(self):
        return self.world.bodies

    def after_tick(self, t, who_lived):
        for a in who_lived:
            b, mind = self.bodies[a], self.minds[a]
            here = self.world.physics.place_at(b.pos)
            self.log[a].append((t, b.food, b.rest, b.warmth, b.health,
                                mind.nature.discomfort(mind.nature.deficits(b.needs())),
                                self.world.did[a], here.name if here else None,
                                mind.state.get("prediction_error", 0.0)))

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

    def fork(self):
        """An exact copy, including learning and random state."""
        return self.branch()
