"""python test_comfort.py     (no network, no subscription use)"""
from types import SimpleNamespace

from comfort import UNDER_WAY, Comfort
from mind import IDLE, WANDER
from villager import Life

# Another world: gas on the plain when the wind is east, clean air in the dome.
MOON = SimpleNamespace(tick_minutes=1, matter=["holding"], body=["air"], verbs={"breathe tank": {"serves": ["air"]}})


def feel(module, minutes, wind, spot, loss, start=0.0, way=5, **state):
    """So many minutes in one spot. Returns what it last published."""
    out = {}
    for i in range(minutes):
        out = module.step(state, {
            "nature": MOON, "senses": {"wind": wind, "holding": i % 3}, "deficit": {"air": start + loss * i}, "here": spot,
            "paths": {"dome": way, "cave": 5}, "seen": {spot: {"minutes": 0}} if spot != UNDER_WAY else {}}, None)
    return out


def learned():
    c = Comfort()
    feel(c, 30, "west", "dome", 0)
    feel(c, 30, "west", UNDER_WAY, 0)
    feel(c, 30, "east", UNDER_WAY, 0.005)
    feel(c, 30, "east", "rock", 0.005)
    return c


def test_it_learns_where_and_when_it_is_bad():
    c = learned()
    east, west = (("wind", "east"),), (("wind", "west"),)
    assert abs(c.cost(UNDER_WAY, east) - 0.3) < 0.02 and c.cost(UNDER_WAY, west) == 0
    assert c.cost("cave", east) is None
    known = {"dome": {"kind": "dome", "minutes": 5}}
    good = feel(c, 5, "west", "dome", 0, known=known)["comfort_bids"]
    bad = feel(c, 5, "east", "dome", 0, known=known)["comfort_bids"]
    assert good[WANDER] == 0 and bad[WANDER] < -0.25 and bad[IDLE] == 0


def test_conditions_not_met_before_are_judged_by_the_most_similar():
    c = Comfort()
    c.felt = {("x", (("dark", False), ("sky", "storm"), ("year", 1))): ({"air": 0.01}, 60),
              ("x", (("dark", False), ("sky", "clear"), ("year", 2))): ({"air": 0.0}, 60)}
    assert abs(c.cost("x", (("dark", False), ("sky", "storm"), ("year", 3))) - 0.6) < 1e-9


def test_idling_in_a_bad_spot_draws_to_a_better_one():
    c = learned()
    feel(c, 30, "east", "dome", 0)
    known = {"dome": {"kind": "dome", "minutes": 5}}
    out = feel(c, 5, "east", "rock", 0.005, known=known)
    assert out["comfort_acts"] == {"dome": "wait"} and out["comfort_bids"]["dome"] > 0.25
    assert not feel(c, 15, "west", "rock", 0, known=known)["comfort_acts"]


def test_a_spot_known_only_from_better_days_is_no_shelter():
    c = learned()
    feel(c, 30, "west", "cave", 0)
    known = {"cave": {"kind": "cave", "minutes": 5}}
    assert not feel(c, 5, "east", "rock", 0.005, known=known)["comfort_acts"]


def test_a_better_spot_must_be_worth_the_way():
    c = learned()
    feel(c, 30, "east", "dome", 0)
    known = {"dome": {"kind": "dome", "minutes": 5}}
    assert feel(c, 5, "east", "rock", 0.005, known=known, way=5)["comfort_acts"]
    assert not feel(c, 5, "east", "rock", 0.005, known=known, way=70)["comfort_acts"]


def test_what_an_act_gives_is_not_put_down_to_the_spot():
    c = Comfort()
    feel(c, 30, "east", "rock", -0.01, start=0.5, errand="breathe tank")
    assert c.cost("rock", (("wind", "east"),)) == 0 and c.felt["rock", (("wind", "east"),)][0]["air"] == 0


def test_only_idle_pulls_are_touched():
    out = feel(learned(), 5, "east", "rock", 0.005, known={}, curiosity_bids={"crater": 0.1, WANDER: -0.2, IDLE: 0.2, "rock": 0.1})
    assert out["comfort_bids"]["crater"] == -0.1 and set(out["comfort_bids"]) == {WANDER, IDLE, "crater"}


def test_a_life_with_it_can_be_saved_and_watching_changes_nothing():
    a = Life(3, seed=3, comfort=True).run(1)
    b = Life.restore(a.snapshot())
    assert a.run(1).log == b.run(1).log
    plain, watching = Life(3, seed=3), Life(3, seed=3, comfort=True)
    watching.minds["ada"].module("comfort").on = False
    assert plain.run(1).log == watching.run(1).log and watching.minds["ada"].module("comfort").felt


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
