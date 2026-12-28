"""python test_learning.py     (no network, no subscription use)"""
import copy
import sys

from hamlet import DAY
from learning import tell_record
from learning_check import NOTHING, life, written
from villager import SKILLS, Life

NIGHT = {**written("keep the night"), "needed": True}


def module(x, name="learning"):
    return x.minds["ada"].module(name)


def after(days, year=80, **more):
    asked = []
    x = life(year, "keep the night", learn=True, asked=asked, **more)
    x.run(days)
    return x, asked


def test_a_wish_becomes_a_skill_that_a_goal_uses():
    x, asked = after(6)
    m, plans = module(x), module(x, "planning")
    assert len(asked) == 1 and "you said: \"I do not know how to keep the night.\"" in asked[0]
    assert "- keep the night" not in asked[0] and "* keep the night" not in asked[0]
    assert list(m.learned) == ["keep warm and rested"] and m.learned["keep warm and rested"]["since"] >= 2 * DAY
    assert any("you have worked out a new skill" in h["reason"] for h in plans.history)
    assert any(g["skill"] == "keep warm and rested" for g in module(x, "goals").goals)
    assert m.learned["keep warm and rested"]["minutes"] > 60
    assert "keep warm and rested" in x.minds["ada"].state["skills"] and set(SKILLS) - {"keep the night"} < set(
        x.minds["ada"].state["skills"])


def test_code_notices_a_need_that_nothing_sees_to():
    x, asked = after(21, wishes=False)
    assert "none of the skills sees to rest" in asked[0] and module(x).learned


def test_filling_the_store_does_not_warm_her():
    """Low for hours with wood in the house: carrying in more wood is not what is missing."""
    x = life(80, "keep the night", learn=True, wishes=False)
    x.run(4)
    mind, m = x.minds["ada"], module(x)
    day = {**mind.state["diary"][-1], "lowest": {"food": .9, "rest": .9, "warmth": .4, "health": 1}}
    percept = mind.sense(x.world.observe()["ada"], [])

    def found(wood, minutes):
        m.night, m.raised, m.hours = 0, {}, {k: [0] + [minutes] * 4 for k in mind.nature.body}
        days = [{**day, "least": {**day["least"], "hearth wood": wood}, "most": {**day["most"], "hearth wood": 20}}] * 4
        return m.trouble({**mind.state, "wish": None, "diary": days}, percept)
    assert "though there was hearth wood all along" in found(15, 180)[1][0]
    assert found(15, 60) is None            # an hour now and then is no trouble
    assert found(0, 180)[0] != "warmth"     # then wood is what is missing


def test_a_skill_that_is_not_needed_is_not_learned():
    x, asked = after(7, write=lambda r: NOTHING)
    assert len(asked) == 1 and not module(x).learned and module(x).history[0]["skill"] is None


def test_a_refused_skill_goes_back_once_with_the_reason():
    broken = copy.deepcopy(NIGHT)
    broken["steps"][0].update(act="gather", thing="bed")
    for second, kept in ((NIGHT, 1), (broken, 0), (NOTHING, 0)):
        answers = [broken, second]
        x, asked = after(6, write=lambda r: answers.pop(0))
        assert len(asked) == 2 and "refused: step 1" in asked[1] and asked[1].startswith(asked[0])
        assert len(module(x).learned) == kept and "sent back" in module(x).history[0]


def test_a_doubtful_first_try_is_kept_if_the_second_cannot_work():
    odd = copy.deepcopy(NIGHT)              # she would be waiting for grain in the sack, which no step brings
    odd["promise"] = {"then": {"about": "amount", "what": "hearth wood", "values": ["rises 5"]}, "within_days": 1}
    odd["steps"] = [{"act": "sleep", "thing": "bed", "when": [{"about": "sense", "what": "dark", "values": ["yes"]}]}]
    broken = copy.deepcopy(NIGHT)
    broken["steps"][0].update(act="gather", thing="bed")
    answers = [odd, broken]
    x, asked = after(4, write=lambda r: answers.pop(0))
    assert len(asked) == 2 and "ever seen to bring about" in asked[1]
    assert list(module(x).learned) == [odd["name"]] and "ever seen to bring about" in str(module(x).learned[odd["name"]]["notes"])


def test_a_skill_that_never_keeps_its_promise_is_given_up():
    odd = copy.deepcopy(NIGHT)
    odd["promise"] = {"then": {"about": "amount", "what": "hearth wood", "values": ["rises 90"]}, "within_days": 1}
    x, asked = after(14, write=lambda r: odd)
    m = module(x)
    assert not m.learned and m.gone[odd["name"]]["failed"] == 8
    assert "came true 0 of 8 times" in tell_record(m.gone[odd["name"]])
    assert odd["name"] not in x.minds["ada"].state["skills"]
    assert any("and you gave it up" in h["reason"] for h in module(x, "planning").history)
    x.run(7)
    assert any("gave it up" in a for a in asked[1:]) and not m.learned     # the same one is refused the second time


def test_bad_luck_does_not_cost_her_a_good_skill():
    """In this year the fish did not bite for days. Given up after three failures, she starved."""
    x = life(83, "gather food", learn=True)
    x.run(20)
    r = module(x).learned["fill the larder"]
    assert x.living() and r["held"] > r["failed"]


def test_questions_that_lead_nowhere_grow_rare():
    x, asked = after(30, write=lambda r: NOTHING)
    days = [h["minute"] / DAY for h in module(x).history]
    assert 2 <= len(days) <= 3 and all(b - a >= 12 for a, b in zip(days, days[1:]))


def test_what_it_uses_up_is_counted():
    x, _ = after(46)
    r = module(x).learned["keep warm and rested"]
    assert r["used"]["hearth wood"] > 20 and "hearth wood" in tell_record(r) and "hours on it" in tell_record(r)


def test_a_snapshot_goes_on_the_same_way():
    x = life(80, "keep the night", learn=True)
    x.run(4)
    y = Life.restore(x.snapshot(), life(80, "keep the night", learn=True).models)
    assert x.run(4).log == y.run(4).log and module(y).learned == module(x).learned


def test_without_learning_nothing_changes():
    a, b = life(80), life(80, learn=True)
    assert a.run(12).log == b.run(12).log
    try:
        Life(80, plans=True, learn=True)
        assert False
    except ValueError:
        pass


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (len(sys.argv) < 2 or sys.argv[1] in name):
            fn()
            print("ok ", name)
