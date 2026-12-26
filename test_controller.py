"""python test_controller.py     (no network, no subscription use)"""
import json
import os
import random
import tempfile
import threading
import time

from controller import decides, dies, hurt, pack, reaches, thinks, unpack
from experiments import empty_orchard
from models import CapReached, FakeClaude, ModelError, Models
from sim import Sim
from watch import Session

TRIO = ("ada", "bob", "cy")


def moody(delay=0.0):
    """A stand-in as fickle as a hosted model: slow, and never the same twice."""
    rng = random.Random()
    def answer(request):
        time.sleep(delay * rng.random())
        return {"thought": "", "hours": 9, "leanings": [
            {"when_low": "food", "place": "wander", "lean": rng.uniform(-1, 1)}]}
    return FakeClaude(answer)


def test_pack_round_trip():
    s = Sim(1).run(1)
    for m in s.minds["ada"].modules:
        assert unpack(json.loads(json.dumps(pack(vars(m))))) == vars(m)
    assert unpack(pack({(1, None): {2, 3}, "a": [(True, .1)]})) == {(1, None): {2, 3}, "a": [(True, .1)]}


def test_restoring_from_disk_equals_never_stopping():
    with tempfile.TemporaryDirectory() as d:
        log, snap = os.path.join(d, "log"), os.path.join(d, "snap")
        s = Sim(2, agents=TRIO, models=Models(log, cap=999, claude=moody()))
        s.run_until(thinks())
        s.step(7)                       # in the middle of a thought and an errand
        assert s.thoughts
        s.save(snap)
        assert not [f for f in os.listdir(d) if f.endswith(".part")]
        s.run(2).snapshot()             # waits until the last answer is in the log
        back = Sim.open(snap, Models(log, live=False))
        assert back.thoughts and back.thoughts[0]["answer"]
        assert back.run(2).log == s.log and back.snapshot() == s.snapshot()


def test_snapshot_at_any_tick():
    whole = Sim(3).step(400).log
    for t in range(0, 400, 37):
        assert Sim.restore(Sim(3).step(t).snapshot()).step(400 - t).log == whole


def test_branch_leaves_the_original_alone():
    s = Sim(2, models=Models(cap=999, claude=moody())).run(1)
    before = s.snapshot()
    b = s.branch(empty_orchard)
    b.run(1)
    assert s.snapshot() == before
    assert s.branch().run(1).log == s.run(1).log != b.log


def test_branch_afresh_gets_new_answers():
    s = Sim(2, models=Models(cap=999, claude=moody()))
    s.run_until(thinks())
    same, new = s.branch(), s.branch(afresh=True)
    for x in (s, same, new):
        x.run_until(decides())
    plan = lambda x: x.minds["ada"].module("deliberation").plan
    assert plan(s) == plan(same) != plan(new)
    assert s.models.spent is new.models.spent


def test_model_speed_and_actor_order_do_not_matter():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "log")
        slow = Sim(2, agents=TRIO, models=Models(path, cap=999, claude=moody(.02))).run(2)
        fast = Sim(2, agents=TRIO[::-1], models=Models(path, live=False)).run(2)
        assert all(slow.log[a] == fast.log[a] for a in TRIO)
        alone = Sim(2, agents=("bob",), models=Models(path, live=False)).run(2)
        assert alone.log["bob"] == slow.log["bob"]


def test_world_moves_on_until_the_answer_is_due():
    gate = threading.Event()
    def answer(request):
        gate.wait(10)
        return {"thought": "", "leanings": [], "hours": 1}
    s = Sim(2, models=Models(claude=FakeClaude(answer)))
    s.run_until(thinks())
    due = s.thoughts[0]["due"]
    s.run_until(reaches(due))           # does not need the answer yet
    threading.Timer(.3, s.pause).start()
    before = json.dumps(s.world.save())
    assert s.run_until(limit=5) == "paused"         # pausing works even while held
    assert s.tick == due and json.dumps(s.world.save()) == before
    gate.set()
    assert s.run_until(limit=5) == "5 ticks passed" and s.tick == due + 5


def test_failed_call_holds_the_world_and_can_be_retried():
    def broken(request):
        raise ModelError("down")
    m = Models(cap=2, claude=FakeClaude(broken))
    s = Sim(2, models=m)
    for expected in (ModelError, ModelError, CapReached):
        try:
            s.run(1)
        except expected:
            continue
        raise AssertionError(expected)
    held = s.tick
    m.caps["sonnet"], m.clients["sonnet"] = 99, moody()
    s.run(.1)
    assert s.tick > held and len(s.minds["ada"].module("deliberation").history) == 1
    assert {k[2] for k in m.log.replies} == {0}     # retries did not use up a number


def test_pause_from_another_thread_changes_nothing():
    s = Sim(1)
    threading.Timer(.05, s.pause).start()
    assert s.run_until(limit=10 ** 6) == "paused"
    assert Sim(1).step(s.tick).log == s.log


def test_conditions():
    s = Sim(2, agents=("ada", "bob"), models=Models(cap=999, claude=moody())).run(1)
    assert s.run_until(hurt("bob")) == "bob was hurt"
    assert s.run_until(thinks()).endswith("started to think") and s.thoughts
    empty_orchard(s)
    s.world.place("thornbush").food = 0.0
    assert s.run_until(dies("ada")) == "ada died" and s.living() in ([], ["bob"])
    while s.living():
        s.run_until(dies())
    assert s.run_until() == "nobody is alive"
    assert not s.look("ada")["alive"]
    s.snapshot()


def test_looking_changes_nothing_and_adds_up():
    a, b = (Sim(2, models=Models(cap=999, claude=FakeClaude(
        lambda r: {"thought": "", "leanings": [], "hours": 6}))) for _ in range(2))
    for _ in range(600):
        a.step()
        b.step()
        seen = a.look("ada")
        for u in seen["urges"].values():
            assert abs(u["total"] - sum(v for k, v in u.items() if k != "total")) < 1e-9
        seen["needs"].clear()
    assert json.dumps(seen) and a.log == b.log


def test_console():
    with tempfile.TemporaryDirectory() as d:
        c = Session(Sim(2, agents=("ada", "bob"), models=Models(cap=999, claude=moody())))
        for words in ("step 5", "look", "look ada", "until decides", "look ada", "why ada", "routes ada",
                      "branch b", "use b", "food orchard 0", "run 0.5", f"save {d}/x", "use main",
                      "help", "nonsense"):
            assert c.do(words.split())
        assert c.do(["quit"]) is False
        assert c.lives["b"].tick > c.sim.tick and c.sim.world.place("orchard").food > 0
        assert Sim.open(f"{d}/x", Models(claude=moody())).tick == c.lives["b"].tick


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
