"""python test_hamlet.py     (no network, no subscription use)"""
import json

from contract import ENDINGS, check_manifest, check_observation
from hamlet import ARMFUL, DAY, FAR, PLACES, SEASON, THINGS, VERBS, YEAR, Hamlet, draw_year
from hamlet_check import Chance, Heedful
from mind import minutes_to
from villager import ADA, Life


def do(w, verb, thing=None, id="x"):
    """Carry out one act to its end. Returns the last event about it."""
    w.step({"ada": [{"do": verb, "target": thing, "id": id}]})
    for _ in range(400):
        for e in w.bodies["ada"].events:
            if e.get("action") == id and e["type"] in ENDINGS:
                return e
        w.step({})
    raise RuntimeError(f"{verb} never ended")


def test_keeps_the_contract():
    w, p = Hamlet(year=3), Chance()
    check_manifest(w.manifest())
    asked, ended = [], []
    for _ in range(4 * DAY):
        seen = w.observe()
        if not seen:
            break
        assert w.observe() == seen                              # observing changes nothing
        check_observation(w.manifest(), seen["ada"])
        ended += [e["action"] for e in seen["ada"]["events"] if e["type"] in ENDINGS]
        commands = p.act(seen["ada"])
        asked += [c["id"] for c in commands]
        w.step({"ada": commands})
    assert len(asked) > 50 and ended == asked[:len(ended)] and len(asked) - len(ended) <= 1


def test_every_verb_fits_something():
    kinds = {k for d in VERBS.values() for k in d.get("on", ())}
    w = Hamlet()
    assert {w.kind(t) for t in THINGS} <= kinds
    assert max(FAR[a, b] for a in PLACES for b in PLACES) < 60


def test_a_warm_night_takes_several_steps():
    w = Hamlet()
    w.pile = 0
    assert do(w, "light", "hearth")["type"] == "action_rejected"
    do(w, "go_to", "fallen wood")
    do(w, "gather", "fallen wood")
    do(w, "go_to", "hearth")
    assert w.observe()["ada"]["senses"]["carrying"] == "wood"
    do(w, "store", "hearth")
    do(w, "light", "hearth")
    assert w.fire > 0 and w.kind("hearth") == "burning hearth"


def test_some_things_cannot_be_undone():
    w = Hamlet()
    while w.seed > 0.05:
        do(w, "eat", "seed sack")
    do(w, "go_to", "field")
    assert do(w, "sow", "field")["type"] == "action_rejected"
    do(w, "go_to", "old fruit tree")
    do(w, "cut_down", "old fruit tree")
    w.t = 25 * DAY - 5
    for _ in range(10):
        w.step({})
    assert w.kind("old fruit tree") == "stump"


def test_there_is_warning_of_storms_and_frost():
    w = Hamlet(year=1)
    start = w.year["storms"][0][0]
    w.t = start - 5 * 60
    b = w.bodies["ada"]
    assert w.observe()["ada"]["senses"]["sky"] == "clear"
    b.place = "hill"
    assert w.observe()["ada"]["senses"]["sky"] == "clouds gathering"
    w.t = (w.year["frost"] - 2) * DAY
    w.step({})
    assert any(e["type"] == "leaves" for e in b.events)


def test_turning_back_on_a_path():
    w = Hamlet()
    b = w.bodies["ada"]
    w.step({"ada": [{"do": "go_to", "target": "fallen wood", "id": "a"}]})
    for _ in range(6):
        w.step({})
    assert w.observe()["ada"]["paths"]["bed"] == 7 and w.observe()["ada"]["things"] == []
    w.step({"ada": [{"do": "go_to", "target": "bed", "id": "b"}]})
    for _ in range(6):
        w.step({})
    assert b.place == "house" and b.to is None


def test_years_differ_and_repeat():
    assert draw_year(5) == draw_year(5) and len({json.dumps(draw_year(n)) for n in range(9)}) == 9


def test_the_mind_knows_the_way_from_wherever_it_is():
    life = Life(0).step(3)
    percept = life.minds["ada"].sense(life.world.observe()["ada"], [])
    known = life.minds["ada"].state["known"]
    assert set(known) == set(ADA["knows"]) == set(THINGS)
    b = life.world.bodies["ada"]
    b.place, b.to, b.walked = "hill", None, 0
    percept = life.minds["ada"].sense(life.world.observe()["ada"], [])
    assert minutes_to(known["bed"], percept, "bed") == FAR["hill", "house"]


def test_a_profile_starts_with_beliefs_that_can_be_wrong():
    life = Life(0).step(2)
    b = life.minds["ada"].module("beliefs")
    assert b.expect("berry bushes", "food") < .3 and b.expect("river", "stored food") == 1


def test_a_life_repeats_and_survives_a_snapshot():
    a = Life(2, seed=4).run(2)
    assert a.log == Life(2, seed=4).run(2).log
    twin = a.branch()
    assert twin.run(1).log == a.run(1).log and twin.world.save() == a.world.save()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
