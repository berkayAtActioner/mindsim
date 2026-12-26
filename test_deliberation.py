"""python test_deliberation.py     (no network, no subscription use)"""
import os
import random
import tempfile

from controller import decides, thinks
from deliberation import Deliberator
from memory import EpisodicMemory, Mood
from mind import Nature
from models import FakeClaude, Models
from sim import Sim
from toy import ALIAS, TEMPERAMENT, ToyWorld
from world import default_places

FULL = {"food": 1.0, "rest": 1.0, "warmth": 1.0, "health": 1.0}
NATURE = Nature(ToyWorld().manifest(), TEMPERAMENT)
AVOID = {"thought": "", "hours": 48, "leanings": [{"when_low": "always", "place": "orrin", "lean": -1}]}


def fake(plan=None):
    return Models(cap=999, claude=FakeClaude(
        lambda r: plan or {"thought": "", "leanings": [], "hours": 6}))


def episode(place, food, food_change, ended, tone, setting=(False,)):
    return {"place": place, "kind": "food", "began": ended - 10, "ended": ended, "setting": setting,
            "before": {**FULL, "food": food}, "tone": tone,
            "change": {k: food_change if k == "food" else 0.0 for k in FULL}}


def test_memory_alone_does_not_change_a_life():
    plain = Sim(2).run(3).log
    assert Sim(2, ("router", "deliberation"), models=fake()).run(3).log == plain


def test_recall_is_graded_and_limited_per_place():
    m = EpisodicMemory()
    m.clock = 1000
    m.episodes = [episode("orchard", f, .1, 900, .5) for f in (.9, .5, .3, .2)] + \
                 [episode("thornbush", .25, .1, 100, .5)]
    found, near = m.recall({**FULL, "food": .28}, (False,), 0.0, NATURE.weight)
    assert [e["before"]["food"] for e in found if e["place"] == "orchard"] == [.3, .2]
    assert len(found) == 3 and near > .9
    assert m.recall({**FULL, "food": .28, "rest": .1}, (False,), 0.0, NATURE.weight)[1] < .1


def test_recall_prefers_recent_and_mood_matching():
    m = EpisodicMemory(per_place=1)
    m.clock = 10000
    m.episodes = [episode("a", .5, 0, 100, 0), episode("a", .5, 0, 9900, 0)]
    assert m.recall({**FULL, "food": .5}, (False,), 0, NATURE.weight)[0][0]["ended"] == 9900
    m.episodes = [episode("a", .5, .1, 100, 1), episode("a", .5, -.1, 100, -1)]
    for mood in (-.8, .8):
        assert m.recall({**FULL, "food": .5}, (False,), mood, NATURE.weight)[0][0]["tone"] * mood > 0


def test_forgetting_keeps_what_mattered():
    s = Sim(1, models=fake())
    memory = s.minds["ada"].module("memory")
    memory.keep = 40
    s.run(3)
    assert len(memory.episodes) == 40 and sum(memory.tried.values()) > 100
    assert memory.episodes == sorted(memory.episodes, key=lambda e: e["ended"])


def test_mood_follows_outcomes():
    m = Mood()
    for reward, sign in ((.1, 1), (-.1, -1)):
        for _ in range(30):
            level = m.step({"episode": (0, "a", [reward], 0)}, {}, None)["mood"]
        assert level * sign > .5


def test_leanings_scale_with_need_and_are_clamped():
    d = Deliberator()
    d.plan = {"leanings": [{"when_low": "food", "place": "x", "lean": 5},
                           {"when_low": "always", "place": "wander", "lean": -1}]}
    for deficit in (.1, .8):
        assert d.bids({"deficit": {"food": deficit}}) == {"x": deficit, "explore": -.5}


def test_plan_steers_the_gut_until_it_expires():
    visits = {}
    for name, plan in (("none", None), ("avoid", AVOID)):
        s = Sim(2, models=fake(plan)).run(1)
        mind = s.minds["ada"].module("deliberation")
        s.minds["ada"].module("router").reason_to_think = lambda *_: None   # one plan only
        mind.plan, mind.until = plan, mind.clock + 1440
        start = len(s.log["ada"])
        s.run(1)
        visits[name] = sum(r[6] == "eat" and r[7] == "orchard" for r in s.log["ada"][start:])
        s.run(.1)
        assert mind.plan is None
    assert visits["avoid"] < visits["none"] / 2, visits


def test_thinking_takes_time_while_the_body_goes_on():
    s = Sim(2, models=fake(AVOID))
    slow = s.minds["ada"].module("deliberation")
    s.run_until(thinks())
    asked = s.tick - 1                  # the tick on which the thought was filed
    s.step(14)
    assert slow.waiting and not slow.history and slow.plan is None
    assert len({r[6:8] for r in s.log["ada"][asked:]}) > 1      # it did not freeze
    assert s.tick == asked + 15
    s.step(1)                           # this tick's observation brings the answer
    assert not slow.waiting and slow.plan == AVOID


def test_stale_plan_is_dropped():
    s = Sim(2, models=fake(AVOID))
    slow = s.minds["ada"].module("deliberation")
    s.run_until(thinks())
    slow.waiting["deficit"]["food"] += .5
    s.run_until(decides())
    assert slow.plan is None and slow.history[0]["plan"] is None
    assert slow.waiting["again"]                # asks once more, about how things are now
    slow.waiting["deficit"]["food"] += .5
    s.run_until(decides())
    assert slow.plan is None and not slow.waiting       # but not for ever


def test_model_never_sees_real_names():
    assert {p.name for p in default_places()} == set(ALIAS)
    assert [ALIAS[k] for k in sorted(ALIAS)] == sorted(set(ALIAS.values()))
    seen = []
    m = Models(cap=999, claude=FakeClaude(lambda r: seen.append(str(r)) or AVOID))
    Sim(2, models=m).run(4)
    assert seen and not [n for p in default_places() for n in [p.name]
                         if n != "bed" and any(n in text for text in seen)]


def test_thinking_life_replays_and_forks():
    rng = random.Random(0)          # a model that is not reproducible
    answer = lambda r: {"thought": "", "hours": 9, "leanings": [
        {"when_low": "food", "place": "wander", "lean": rng.uniform(-1, 1)}]}
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "life.jsonl")
        s = Sim(2, models=Models(path, cap=999, claude=FakeClaude(answer))).run(2)
        twin = s.fork().run(2)
        assert s.run(2).log == twin.log
        assert Sim(2, models=Models(path, live=False)).run(4).log == s.log


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
