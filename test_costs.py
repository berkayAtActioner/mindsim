"""python test_costs.py     (no network, no subscription use)"""
from types import SimpleNamespace

from costs import Costs, since, tell_change, tell_hours, tell_low
from fake_planner import as_answer, life
from hamlet import DAY
from models import FakeClaude, Models
from villager import GOALS, Life


def tick(costs, goals=(), intention=None, errand=None, decision=0, commands=(), seen=None, events=()):
    """One minute as the module gets it."""
    return costs.step(
        {"goals": goals, "intention": intention, "errand": errand, "decision": decision, "commands": commands},
        {"nature": SimpleNamespace(tick_minutes=1), "body": {"food": 0.6}, "events": events,
         "seen": {k: {"state": v} for k, v in (seen or {}).items()}}, None)


def goal(aim, pull, *step):
    return {"aim": aim, "pull": pull, "step": list(step) or None}


def test_every_minute_has_one_purpose():
    x = life("sensible", 3).run(3)
    cost = x.minds["ada"].state["costs"]
    assert 3 * DAY - 5 <= sum(cost["minutes"].values()) <= 3 * DAY
    assert all(m <= 3 * DAY for m in cost["wanted"].values())


def test_time_goes_to_the_goal_that_wanted_the_act():
    c = Costs()
    both = [goal("fish for now", 0.4, "fish", "river"), goal("roof", 0.7, "gather", "ruins")]
    tick(c, both)
    tick(c, both, "river", "fish", 1)
    # Another goal would also put the fish away, and pulls harder. It is still the first one's work.
    home = [goal("fish for now", 0.4, "store", "larder"), goal("roof", 0.7, "store", "larder")]
    tick(c, home, "river", "fish", 1)
    out = tick(c, home, "larder", "store", 2)
    assert out["purpose"] == "fish for now" and out["costs"]["minutes"] == {
        "gut: nothing": 1, "fish for now": 3}
    out = tick(c, home, "larder", "eat", 3)
    assert out["purpose"] == "gut: eat, larder"
    assert out["costs"]["wanted"]["roof"] == 5              # it had something to do and got nothing


def test_what_is_used_and_what_is_lost_are_told_apart():
    c = Costs()
    tick(c, seen={"larder": {"food": 10.0}})
    tick(c, commands=[{"id": "a1", "do": "eat", "target": "larder"}], seen={"larder": {"food": 9.0}})
    tick(c, seen={}, events=[{"type": "action_done", "action": "a1"}])
    out = tick(c, seen={"larder": {"food": 5.0}})["costs"]  # back after a while: some spoiled
    assert out["fell"] == {"larder food": 5.0} and out["used"] == {"larder food": 1.0}
    assert tell_change("larder food", out) == "; rose 0 and fell 5 in all, 1 of it by your own use"
    assert tell_change("hearth wood", out) == ""


def test_it_notices_a_need_that_was_low_for_nothing():
    c = Costs()
    knows = {"larder": {"kind": "larder", "state": {"food": 3.0}}}
    percept = {"nature": SimpleNamespace(tick_minutes=1, serves=lambda kind: ["food"]),
               "body": {"food": 0.3, "rest": 0.9}, "events": [], "seen": {}}
    c.step({"known": knows}, percept, None)
    knows["larder"]["state"]["food"] = 0
    out = c.step({"known": knows}, percept, None)["costs"]
    assert out["low"] == {"food": 2} and out["needless"] == {"food": 1}
    assert tell_low(out, 4) == ["Below 50 since then: food for 50% of the time "
                                "(25% with something known that would have helped)"]


def test_a_stretch_of_life_in_words():
    now = {"minutes": {"a": 2160, "gut: eat, larder": 720}, "wanted": {"a": 2880, "b": 1440},
           "acts": {"a": {"fish river": 9}}}
    cost = since(now, {"minutes": {"a": 720, "gut: eat, larder": 720}, "wanted": {"a": 1440},
                       "acts": {"a": {"fish river": 4}}})
    assert tell_hours(cost, ["b", "a", "c"]) == [
        "- 24.0 h: a; had something to do in 24.0 h; fish river 5 times",
        "- 0.0 h: b; had something to do in 24.0 h",
        "- never had anything to do: c"]


def test_the_model_is_told():
    asked = []
    x = Life(3, seed=3, plans=True, models=Models(claude=FakeClaude(
        lambda r: asked.append(r["prompt"]) or as_answer(GOALS))))
    x.run(12.1)
    for call in list(x.calls.values()):
        call.result()
    assert "Where the 24 hours" not in asked[0]             # nothing to look back on yet
    assert "Where the 24 hours" in asked[-1] and "Average since then: food" in asked[-1]
    assert "in all" in asked[-1].split("- larder food:")[1].split("\n")[0]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
