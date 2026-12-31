"""A need passes its urgency on to the store that would meet it."""
from hamlet import Hamlet
from mind import WANDER, Nature, by_way_of, felt
from villager import ADA


def nature(on=True, manifest=None, profile=None):
    n = Nature(manifest or Hamlet().manifest(), profile or ADA)
    n.by_way = on
    return n


THING = lambda kind: {"kind": kind, "minutes": 5, "pos": None}
EMPTY = {"larder": THING("empty larder"), "river": THING("river")}


def test_hunger_goes_by_way_of_the_larder():
    n = nature()
    assert n.feeds()["food"] == ["stored food"] and n.feeds()["health"] == []
    hungry = {"food": .9, "rest": 0, "warmth": 0, "health": 0, "stored food": .5, "firewood": 0, "sound roof": 0}
    urge = lambda known, on=True, **more: felt(nature(on), {"known": known, **more}, hungry)
    assert urge(EMPTY)["stored food"] == urge(EMPTY)["food"] > urge(EMPTY, on=False)["stored food"]
    assert urge({**EMPTY, "larder": THING("stocked larder")})["stored food"] == urge(EMPTY, on=False)["stored food"]


def test_what_one_spares_or_may_not_touch_does_not_count_as_food():
    n, seed = nature(), {**EMPTY, "seed sack": THING("seed grain")}
    assert not by_way_of(n, {"known": seed}) .get("food")
    assert by_way_of(n, {"known": seed, "goal_bids": {"seed sack": -.7}})["food"] == ["stored food"]
    theirs = {**EMPTY, "the mill's larder": THING("stocked larder")}
    assert "food" not in by_way_of(n, {"known": theirs}) and by_way_of(n, {"known": theirs, "restraint": {"the mill's larder": 1.0}})["food"]
    assert "food" not in by_way_of(n, {"known": theirs, "restraint": {"the mill's larder": 1.0}, "let": ["the mill's larder"]})


def test_it_names_nothing_of_the_hamlet():
    """Another world: ore is smelted at home before it is any use against the cold."""
    manifest = {"tick_seconds": 60, "body": {"warmth": {"range": [0, 1], "best": 1, "vital": True}}, "verbs": {
        "go_to": {}, "wander": {}, "dig": {"on": ["seam"], "takes": {"seam": "coal"}}, "fill": {"on": ["dead stove", "live stove"]}, "sit by": {"on": ["live stove"], "serves": ["warmth"]}}}
    profile = {"concerns": {"coal": {"thing": "stove", "state": "coal", "range": [0, 9], "best": 9, "weight": .3, "helps": [
        {"verb": "fill", "on": ["dead stove", "live stove"], "if": {"carrying": "coal"}}, {"verb": "dig", "unless": {"carrying": ["coal"]}}]}}}
    n = nature(True, manifest, profile)
    assert by_way_of(n, {"known": {"stove": THING("dead stove"), "seam": THING("seam")}}) == {"warmth": ["coal"]}


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
