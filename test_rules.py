"""python test_rules.py     (no network, no subscription use)"""
from experiments import empty_orchard
from mind import Nature
from models import FakeClaude, Models
from router import Router
from rules import Rules
from sim import Sim
from toy import TEMPERAMENT, ToyWorld

NATURE = Nature(ToyWorld().manifest(), TEMPERAMENT)
FINE = dict.fromkeys(("food", "rest", "warmth", "health"), 0.1)
WAIT = {"when": [{"need": "food", "is": "above", "level": 40}], "place": "thornbush",
        "lean": -.8, "why": "it hurts"}
PLAN = {"thought": "", "leanings": [], "hours": 1, "rules": [], "take_back": []}


def test_a_rule_leans_only_when_it_fits():
    r = Rules()
    r.add(WAIT, FINE)
    bids = lambda food: r.step({}, {"nature": NATURE, "deficit": {**FINE, "food": 1 - food}},
                               None)["rule_bids"]
    assert abs(bids(.5)["thornbush"] + .8) < 1e-9 and bids(.3) == {}
    assert Rules.fits({"when": []}, FINE)


def test_the_same_rule_is_kept_and_a_changed_one_replaces_it():
    r = Rules()
    r.add(WAIT, FINE)
    r.rules["R1"]["chances"] = 5
    r.add(dict(WAIT, why="other words"), FINE)
    assert r.rules["R1"]["chances"] == 5
    r.add({**WAIT, "when": [{"need": "food", "is": "above", "level": 20}]}, FINE)
    assert list(r.rules) == ["R2"] and r.log[-2]["what"] == "replaced"
    for i in range(12):
        r.add({**WAIT, "place": f"p{i}"}, FINE)
    assert len(r.rules) == r.most


def test_a_rule_stops_covering_once_health_has_fallen():
    r = Rules()
    r.add(WAIT, FINE)
    covered = lambda health: r.step({}, {"nature": NATURE, "deficit": {**FINE, "health": health}},
                                    None)["covered"]
    assert covered(.15) and not covered(.3)


def test_the_record_counts_how_often_it_was_followed():
    r = Rules()
    r.add(WAIT, FINE)
    see = {"nature": NATURE, "deficit": FINE}
    r.step({}, see, None)
    for n, went in enumerate(("bed", "thornbush", "bed"), 1):
        r.step({"decision": n, "intention": went}, see, None)
    assert (r.rules["R1"]["followed"], r.rules["R1"]["chances"]) == (2, 3)


def test_thinking_is_rarer_while_a_rule_covers_the_moment():
    for covered, thinks in ((False, True), (True, False)):
        r = Router()
        r.last, r.clock = 0, 100
        state = {"deficit": {**FINE, "food": .8}, "covered": covered}
        assert bool(r.reason_to_think(state, NATURE)) == thinks
        r.clock = 200
        r.alarmed.clear()
        assert r.reason_to_think(state, NATURE)


def test_a_rule_outlives_its_plan_and_the_model_is_told():
    asked = []
    def answer(r):
        asked.append(r)
        return {**PLAN, "rules": [WAIT] if len(asked) == 1 else []}
    s = Sim(2, models=Models(cap=99, opus_cap=99, claude=FakeClaude(answer)), rules=True)
    s.run(1)
    empty_orchard(s)
    s.run_until(lambda c: len(asked) >= 2 and "asked twice", limit=1440)
    mind = s.minds["ada"]
    assert mind.state["plan"] is None or mind.module("deliberation").until > s.tick
    assert "R1" in mind.state["rules"]
    assert "Your rules of thumb:\n- none yet" in asked[0]["prompt"]
    assert "R1: when food is above 40, thornbush -0.8. Why: it hurts" in asked[1]["prompt"]
    twin = s.fork()
    assert twin.step(200).log == s.step(200).log


def test_a_model_can_take_a_rule_back():
    r = Rules()
    r.add(WAIT, FINE)
    r.step({"dropped_rules": ["R1", "R9"]}, {"nature": NATURE, "deficit": FINE}, None)
    assert not r.rules and r.log[-1]["what"] == "taken back"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
