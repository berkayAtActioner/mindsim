"""python test_mindsim.py"""
import hashlib

from mind import Mind, Module
from sim import Sim
from toy import ToyWorld


def test_same_seed_same_life():
    assert Sim(3).run(3).log == Sim(3).run(3).log
    assert Sim(3).run(3).log != Sim(4).run(3).log


def test_lives_match_those_before_the_contract():
    """Fingerprints taken from the code as it was on 2026-12-26, before the move."""
    mark = lambda s: hashlib.sha256(repr(s.log).encode()).hexdigest()[:16]
    assert mark(Sim(2).run(3)) == "432ee03fdf57b28a"
    assert mark(Sim(3, ("habit",)).run(2)) == "c84e6bb0858da035"
    assert mark(Sim(5, agents=("ada", "bob")).run(2)) == "16cd5dbca2f345ce"


def test_fork_is_exact_and_independent():
    a = Sim(1).run(2)
    b = a.fork()
    a.run(2)
    assert len(b.log["ada"]) < len(a.log["ada"])
    assert b.run(2).log == a.log


def test_agent_order_does_not_matter():
    a = Sim(5, agents=("ada", "bob")).run(2).log
    b = Sim(5, agents=("bob", "ada")).run(2).log
    assert a["ada"] == b["ada"] and a["bob"] == b["bob"]


def test_one_owner_per_field():
    class Rogue(Module):
        name = "rogue"
        def step(self, state, percept, rng):
            return {"deficit": {}}
    s = Sim(0)
    s.minds["ada"].modules.append(Rogue())
    try:
        s.step()
    except RuntimeError:
        return
    raise AssertionError("conflict not caught")


def test_off_switch():
    manifest = ToyWorld().manifest()
    assert Mind(manifest, off=("habit",)).module("habit") is None
    for bad in ("executive", "typo"):
        try:
            Mind(manifest, off=(bad,))
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
