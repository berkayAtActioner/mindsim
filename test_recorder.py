"""python test_recorder.py     (no network, no subscription use)"""
import json
import os
import random
import tempfile

from experiments import empty_orchard
from models import FakeClaude, Models
from recorder import Recorder, Recording, apply, changes, plain
from sim import Sim


def varied():
    """Answers differ from question to question, but not from run to run."""
    return Models(cap=999, opus_cap=999, claude=FakeClaude(lambda r: {
        "thought": "", "hours": 5, "leanings": [
            {"when_low": "food", "place": "wander", "lean": random.Random(r["prompt"]).uniform(-1, 1)}]}))


def whole(sim, who):
    """The mind as it is, straight from memory."""
    m = sim.minds[who]
    modules = {x.name: plain(vars(x)) for x in m.modules if vars(x)}
    seen = {k: v for k, v in sim.news["seen"][who].items() if k != "tick"}
    return json.dumps({"seen": seen, "state": plain(m.state), "modules": modules}, sort_keys=True)


def test_steps_rebuild_anything():
    rng = random.Random(1)
    def thing(depth=0):
        kind = rng.randrange(6 if depth < 3 else 4)
        if kind == 4:
            return [thing(depth + 1) for _ in range(rng.randrange(5))]
        if kind == 5:
            return {k: thing(depth + 1) for k in rng.sample("abcd", rng.randrange(5))}
        return [None, rng.randrange(2), bool(rng.randrange(2)), rng.random()][kind]
    for _ in range(3000):
        a, b, steps = {"x": thing()}, {"x": thing()}, []
        changes(a, b, [], steps)
        a = json.loads(json.dumps(a))
        apply(a, json.loads(json.dumps(steps)))
        assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_every_tick_is_exactly_the_mind_and_nothing_changes():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "x.ticks.jsonl")
        s = Sim(2, agents=("ada", "bob"), models=varied())
        s.minds["ada"].module("memory").keep = 30          # so that it also forgets
        plainly = Sim(2, agents=("ada", "bob"), models=varied())
        plainly.minds["ada"].module("memory").keep = 30
        s.recorder, truth = Recorder(path, s, full_every=500), {"ada": [], "bob": []}
        for _ in range(1440):
            s.step()
            for w in truth:
                truth[w].append(whole(s, w))
        assert s.log == plainly.run(1).log
        r = Recording(path)
        for w in truth:
            assert [json.dumps(x, sort_keys=True) for _, x in r.frames(w)] == truth[w]
        assert json.dumps(r.at(700, "bob"), sort_keys=True) == truth["bob"][700]
        food = r.series("state", "deficit", "food")
        assert len(food) == 1440 and food[-1][1] == s.minds["ada"].state["deficit"]["food"]


def test_death_branches_and_existing_files():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "x.ticks.jsonl")
        s = Sim(2)
        empty_orchard(s)
        s.recorder = Recorder(path, s)
        assert s.branch().recorder is None
        s.run(5)
        r = Recording(path)
        assert r.died == {"ada": s.bodies["ada"].died_at} and len(r.lines["ada"]) == len(s.log["ada"])
        try:
            Recorder(path, s)
        except FileExistsError:
            return
        raise AssertionError("wrote over a recording")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
