"""Three people or more, and houses that stand empty. No model is called."""
import json

import agreed
from contract import check_manifest, check_observation
from hamlet import DAY
from neighbours import SITES, Neighbours
from people import Matters, told_of
from test_neighbours import Whim, goods
from village import ADA_AND_NEIGHBOUR, TOMAS, among
from talk import Talk

SIX = {"ada": "house", "tomas": "mill", "mara": "hut", "a": "forge", "b": "fold", "c": "hut"}


def live(homes, empty=(), days=2, year=3):
    w = Neighbours(homes, year, empty)
    who = {a: Whim(a) for a in w.bodies}
    check_manifest(w.manifest())
    for _ in range(days * DAY):
        seen = w.observe()
        for o in seen.values():
            check_observation(w.manifest(), o)
        w.step({a: who[a].act(o) for a, o in seen.items()})
        for b in w.bodies.values():
            b.food = b.rest = b.warmth = .6
            b.health = 1.0
    return w, who


def test_six_people_in_five_houses_keep_the_contract_in_any_order():
    x, y = live(SIX)[0].save(), live(dict(reversed(SIX.items())))[0].save()
    assert x == y and len(x["houses"]) == 5 and list(x["bodies"]) != list(y["bodies"])


def test_the_map_grows_and_no_old_way_gets_shorter():
    old, new = Neighbours(), Neighbours({"ada": "house"}, empty=tuple(SITES))
    assert all(new.FAR[k] == v for k, v in old.FAR.items()) and set(SITES) <= set(new.PLACES)
    assert set(old.THINGS) < set(new.THINGS) and "brushwood" in new.THINGS and "brushwood" not in old.THINGS
    assert new.houses["hut"].pile == 0 and Neighbours({"mara": "hut"}).houses["hut"].pile == 20
    boards = lambda homes: Neighbours(homes).stock["cottage ruins"]
    assert boards({"ada": "house"}) == 12 and boards({"ada": "house", "mara": "hut", "b": "fold"}) == 24 and new.stock["cottage ruins"] == 12      # nobody lives there
    assert "FAR" not in vars(old)               # two houses: everything as it was


def test_a_snapshot_with_more_houses_goes_on_the_same():
    w, who = live({"ada": "house", "mara": "hut"}, ("fold",))
    twin = Neighbours.load(json.loads(json.dumps(w.save())))
    for _ in range(600):
        c = {a: who[a].act(o) for a, o in w.observe().items()}
        w.step(c)
        twin.step(c)
    assert twin.save() == w.save()


def test_taking_and_putting_away_lose_nothing_in_the_third_house():
    w = Neighbours({"ada": "house", "mara": "hut"})
    w.t, w.bodies["ada"].place = 600, "hut"
    all_ = lambda: goods(w)[1] + w.stock["brushwood"]
    before = all_()
    for verb in ("take_out", "store"):
        w.step({"ada": [{"do": verb, "target": "the hut's hearth", "id": verb}]})
        for _ in range(12):
            w.step({})
        assert (w.bodies["ada"].carrying == "wood") == (verb == "take_out") and all_() == before
    w.bodies["ada"].place = "wood"
    w.step({"ada": [{"do": "gather", "target": "brushwood", "id": "g"}]})
    while w.bodies["ada"].doing:
        w.step({})
    assert w.bodies["ada"].amount == 4 and all_() == before


def test_profiles_say_whose_is_whose():
    two = among({"ada": "house", "tomas": "mill"})
    for a, p in (("ada", ADA_AND_NEIGHBOUR), ("tomas", TOMAS)):
        assert {k: v for k, v in two[a].items() if k != "who"} == {k: v for k, v in p.items() if k != "who"}, a
    p = among({"ada": "house", "tomas": "mill", "mara": "hut", "c": "hut"}, ("fold",), {**__import__("village").WHO, "c": (TOMAS, "C, 9")})
    assert "the hut's larder" in p["ada"]["theirs"]["mara"] and "field" in p["mara"]["theirs"]["ada"] and "larder" in p["mara"]["mine"]
    assert p["mara"]["theirs"]["c"] == [] and "lives with you" in p["mara"]["who"]                      # one house, one larder
    assert not any("the fold" in t for ts in p["ada"]["theirs"].values() for t in ts) and "the fold's bed" in p["ada"]["knows"]        # nobody's


def test_a_gift_to_one_does_not_keep_a_promise_to_another():
    m = Matters()
    promise = {"kind": "promised by me", "with": "mara", "what": "give her food", "from": 0, "by": 99, "needs": {"who": "me", "did": "give", "target": "mara", "what": "food"}}
    class P(dict):
        pass
    nature = type("N", (), {"tick_minutes": 1, "exact": False, "sees_through": False, "temperament": {}, "verbs": {}})
    percept = {"nature": nature, "seen": {}, "events": [], "senses": {}, "paths": {}}
    gift = lambda to: [{"by": "me", "did": "give", "target": to, "what": "food", "id": "d1"}]
    m.step({"understood": {"n": 1, "matters": [promise]}}, percept, None)
    for to, left in (("tomas", 1), ("mara", 0)):
        m.step({"understood": {"n": 1}, "dealt": gift(to)}, percept, None)
        assert len(m.open) == left, to
    assert m.over[0]["state"] == "kept"


def test_who_is_spoken_of_and_who_can_give_leave():
    said = lambda by, text, when: {"how": "said", "by": by, "text": text, "when": when, "id": f"d{when}"}
    state = {"people": {"tomas": {"dealings": [said("tomas", "Mara is a thief.", 2), said("me", "Mara is not.", 3), said("tomas", "What marathons!", 4)]}, "mara": {"dealings": [said("mara", "I am Mara.", 1)]}}}
    assert Talk.spoken_of("tomas", [{"text": "tomas said to you: Did MARA come?"}], [], state) == ["mara"]
    assert Talk.spoken_of("tomas", [{"text": "tomas said to you: What marathons!"}], [], state) == [] == Talk.spoken_of("mara", [{"text": "mara: I am Mara"}], [], state)
    assert [(o, d["id"]) for o, d in told_of(state, "mara")] == [("tomas", "d2")] and told_of(state, "tomas") == []
    nature = type("N", (), {"verbs": {}, "temperament": among({"ada": "house", "tomas": "mill", "mara": "hut"})["ada"]})
    can = lambda **k: agreed.fields(nature, (), False, **k)["may_use"]["items"]["properties"]["thing"]["enum"]
    assert "the hut's larder" in can() and "the hut's larder" not in can(who="tomas") and "the mill's larder" in can(who="tomas")


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
