"""python test_comfort.py     (no network, no subscription use)"""
from types import SimpleNamespace

from comfort import UNDER_WAY, Comfort
from mind import IDLE, WANDER
from villager import Life

# Another world: gas on the plain when the wind is east, clean air in the dome.
MOON = SimpleNamespace(by_state=False, manifest={}, tick_minutes=1, matter=["holding"], body=["air"], verbs={"breathe tank": {"serves": ["air"]}})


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


def lamp(**more):
    """A world in which being near a lit lamp is good for the eyes."""
    return SimpleNamespace(**{**vars(MOON), "by_state": True, "manifest": {"beside": {"lit lamp": ["air"]}}, "can_idle": True, "temperament": {"mine": ["my cot"], "theirs": {"ilse": ["her cot"]}},
                              "uses": lambda kind: ["nap"] if kind == "cot" else [], "verbs": {"nap": {"serves": ["rest"], "minutes": 30, "on": ["cot"]}}, **more})


def in_room(c, nature, room, looks, loss, minutes=20, **state):
    """Some minutes in a room with a lamp and a cot."""
    out = {}
    for i in range(minutes):
        seen = {f"{room} lamp": {"kind": looks, "minutes": 0}, f"{room} cot": {"kind": "cot", "minutes": 0}} if room else {}
        out = c.step(state, {"nature": nature, "senses": {"wind": "east"}, "deficit": {"air": loss * i}, "here": room, "paths": {"my cot": 10, "my lamp": 10}, "seen": seen}, None)
    return out


def test_a_place_is_remembered_with_the_state_it_was_in():
    for on in (True, False):
        nature, c = lamp(by_state=on), Comfort()
        in_room(c, nature, "my", "lit lamp", 0)
        in_room(c, nature, "her", "dead lamp", 0.005)
        in_room(c, nature, "", None, 0.008)
        known = {"my cot": {"kind": "cot", "minutes": 10}, "my lamp": {"kind": "dead lamp", "minutes": 10}}
        assert ("my cot" in in_room(c, nature, "her", "lit lamp", 0, minutes=1, known=known)["comfort_acts"]) != on      # hers is lit now, and mine is not


def test_people_who_stand_about_are_no_part_of_a_place():
    c, nature = Comfort(), lamp()
    in_room(c, nature, "my", "lit lamp", 0)
    c.step({}, {"nature": nature, "senses": {"wind": "east"}, "deficit": {"air": 0}, "here": "my", "seen": {"my lamp": {"kind": "lit lamp", "minutes": 0}, "my cot": {"kind": "cot", "minutes": 0}, "ilse": {"kind": "person", "minutes": 0}}}, None)
    assert len(c.felt_by_state) == 1 and len({s for s, _ in [c.before[0], c.before_by_state[0]]}) == 2


def test_what_is_one_s_own_can_be_a_hard_way_off():
    c, nature = Comfort(), lamp(body=["air", "rest"])
    c.step = (lambda step: lambda s, p, r: step(s, {**p, "deficit": {"rest": 0, **p["deficit"]}}, r))(c.step)
    in_room(c, nature, "my", "dead lamp", 0.008)
    in_room(c, nature, "her", "lit lamp", 0)
    in_room(c, nature, "", None, 0.008)
    known = {"my cot": {"kind": "cot", "minutes": 10}, "my lamp": {"kind": "dead lamp", "minutes": 10}, "her cot": {"kind": "cot", "minutes": 0}}
    out = in_room(c, nature, "her", "lit lamp", 0, known=known)
    assert out["harsh"]["my cot"]["needs"] == ["rest"] and out["harsh"]["my cot"]["price"] > .4 and out["comfort_bids"].get("my cot", 0) == 0
    out = in_room(c, nature, "her", "lit lamp", 0, known=known, agreed={"may": {"her cot": {}}}, restraint={})
    assert out["comfort_bids"]["my cot"] < -.4          # here is one that will do
    assert "my cot" not in in_room(c, nature, "her", "lit lamp", 0, known={**known, "my lamp": {"kind": "lit lamp", "minutes": 10}})["harsh"]


def test_the_switch_is_saved():
    from controller import load_mind, save_mind
    life = Life(3, by_state=True, comfort=True)
    assert all(load_mind(save_mind(m), life.world.manifest()).nature.by_state for m in life.minds.values()) and not Life(3).minds["ada"].nature.by_state


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
