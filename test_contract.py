"""python test_contract.py     (no network, no subscription use)"""
import random

from contract import ENDINGS, VERSION, check_manifest, check_observation
from controller import Controller
from deliberation import slow_modules
from mind import Mind
from models import FakeClaude, Models
from sim import Sim
from toy import ToyWorld


class Station:
    """Nothing like the toy world: no positions, no area, other needs, other
    units, a need that is best at zero, and verbs the mind has never heard of."""
    PLACES = {"p1": "dock", "p2": "tap", "p3": "tap"}       # p3 is dry
    VERBS = {"go_to": {"text": "walk"}, "wander": {"text": "stroll", "minutes": 5},
             "charge": {"text": "plug in", "on": ["dock"], "serves": ["power"], "minutes": 8},
             "drink": {"text": "drink", "on": ["tap"], "serves": ["thirst"], "minutes": 4}}

    def __init__(self):
        self.tick, self.at, self.met = 0, None, []
        self.power, self.thirst, self.job, self.events = 80.0, 5.0, None, []

    def manifest(self):
        return {"contract": VERSION, "tick_seconds": 60, "verbs": self.VERBS,
                "supports": {"step": True, "snapshot": True, "realtime": False},
                "body": {"power": {"range": [0, 100], "best": 100, "vital": True, "text": "charge"},
                         "thirst": {"range": [0, 20], "best": 0, "text": "dryness"}}}

    def observe(self):
        if self.power <= 0 or self.thirst >= 20:
            return {}
        can = [{"verb": "go_to", "target": "any"}, {"verb": "wander", "target": None}]
        if self.at:
            can += [{"verb": v, "target": self.at} for v, d in self.VERBS.items()
                    if self.PLACES[self.at] in d.get("on", ())]
        return {"eve": {
            "tick": self.tick, "body": {"power": self.power, "thirst": self.thirst},
            "senses": {"room": "hall"}, "affordances": can, "events": list(self.events),
            "things": [{"id": p, "kind": self.PLACES[p], "minutes_away": 0 if p == self.at else 6}
                       for p in self.met]}}

    def step(self, commands):
        self.events = []
        for c in commands.get("eve", ()):
            if self.job:
                self.events.append({"type": "action_interrupted", "action": self.job[0], "text": "x"})
            minutes = 6 if c["do"] == "go_to" else self.VERBS[c["do"]]["minutes"]
            self.job = [c["id"], c["do"], c.get("target"), minutes]
            self.events.append({"type": "action_started", "action": c["id"], "text": "x"})
        self.power, self.thirst = self.power - .05, self.thirst + .02
        if self.job:
            self.job[3] -= 1
            if self.job[1] == "charge":
                self.power = min(100.0, self.power + 3)
            if self.job[1] == "drink" and self.at == "p2":
                self.thirst = max(0.0, self.thirst - 1)
            if self.job[3] == 0:
                if self.job[1] == "go_to":
                    self.at = self.job[2]
                if self.job[1] == "wander":
                    self.at = None
                    self.met = sorted(self.PLACES)[:len(self.met) + 1]
                self.events.append({"type": "action_done", "action": self.job[0], "text": "x"})
                self.job = None
        self.tick += 1

    def save(self):
        return dict(vars(self))

    @classmethod
    def load(cls, data):
        new = cls()
        vars(new).update(data)
        return new


class StationRun(Controller):
    World = Station


def test_toy_world_keeps_the_contract():
    s = Sim(4, agents=("ada", "bob"))
    m = s.world.manifest()
    check_manifest(m)
    asked, ended = {"ada": [], "bob": []}, {"ada": [], "bob": []}
    step = s.world.step
    def spy(commands):
        for a, cs in commands.items():
            asked[a] += [c["id"] for c in cs]
        step(commands)
        for a, o in s.world.observe().items():
            check_observation(m, o)
            ended[a] += [e["action"] for e in o["events"] if e["type"] in ENDINGS]
    s.world.step = spy
    s.run(3)
    for a in asked:
        assert len(asked[a]) > 300
        running = s.world.doing[a]
        assert ended[a] == asked[a][:len(asked[a]) - (running is not None)]   # one ending each


def test_rejected_cancelled_and_replaced_actions():
    w = ToyWorld()
    def after(*commands):
        w.step({"ada": list(commands)})
        return [(e["type"], e["action"]) for e in w.observe()["ada"]["events"] if "action" in e]
    for i, bad in enumerate(({"do": "fly"}, {"do": "eat", "target": "orchard"}, {"do": "go_to"},
                             {"do": "go_to", "position": [99, 0]},
                             {"do": "go_to", "target": "nowhere"})):
        assert after({"id": str(i), **bad}) == [("action_rejected", str(i))]
    assert after({"id": "a", "do": "go_to", "target": "bed"}) == [("action_started", "a")]
    assert after({"id": "b", "do": "go_to", "target": "thornbush"}) == \
        [("action_interrupted", "a"), ("action_started", "b")]
    assert after({"cancel": "a"}) == []
    assert after({"cancel": "b"}) == [("action_interrupted", "b")]
    where = w.bodies["ada"].pos
    assert after() == [] and w.bodies["ada"].pos == where


def test_observing_changes_nothing():
    w = ToyWorld()
    w.step({})
    assert w.observe() == w.observe()


def test_same_mind_lives_in_a_very_different_world():
    check_manifest(Station().manifest())
    seen = []
    plan = {"thought": "", "hours": 5, "leanings": [{"when_low": "thirst", "place": "p2", "lean": 1}]}
    models = Models(cap=999, claude=FakeClaude(lambda r: seen.append(r["prompt"]) or plan))
    w = Station()
    c = StationRun(w, {"eve": Mind(w.manifest(), extra=slow_modules())},
                   {"eve": random.Random(1)}, models)
    for _ in range(4000):
        c.step()
        assert c.living(), f"died at {c.tick}"
        check_observation(w.manifest(), w.observe()["eve"])
    assert set(c.minds["eve"].module("place_map").known) == {"p1", "p2", "p3"}
    assert seen and "thirst" in seen[-1] and "food" not in seen[-1]
    twin = c.branch()
    assert twin.step(500).world.save() == c.step(500).world.save()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
