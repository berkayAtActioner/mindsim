"""Wounds, contests and wolves. No model is called."""
import json
import random

from contract import check_manifest, check_observation
from hamlet import DAY, draw_year
from test_doors import FIVE, share
from test_neighbours import Whim, do, events, put
from wolves import HEALS, WOLVES, Pack, Wild, nights, wins

NIGHT = 38 * DAY + 60


def world(place="house", number=3, homes=None, fire=0, pack=True, **where):
    w = Wild(homes or {"ada": "house", "tomas": "mill"}, number)
    w.t, w.year["storms"], w.wolves = NIGHT, [], []
    put(w, **{"ada": "house", "tomas": "mill", **where})
    for h in w.houses.values():
        h.fire, h.larder = fire, {"fresh": 5.0, "grain": 5.0}
    w.pack = Pack(place, w.t) if pack else None
    return w


def test_wolves_come_by_the_number_of_the_year_and_only_in_winter():
    assert nights(5, draw_year(5)) == nights(5, draw_year(5)) and all(36 * DAY <= t < 49 * DAY for y in range(40) for t in nights(y, draw_year(y)))
    many = lambda hard: [len(nights(y, draw_year(y))) for y in range(200) if (draw_year(y)["early_frost"] or draw_year(y)["stormy"]) == hard]
    hard, kind = many(True), many(False)
    assert abs(sum(hard) / len(hard) - 7.2) < .5 and abs(sum(kind) / len(kind) - 4.8) < .5


def test_a_contest():
    rng = random.Random(1)
    for mine, theirs, want in ((1, 1, .5), (2, 1, .8), (.5, 1, .2), (1, 1.5, .31), (2, 1.5, .64)):
        assert abs(share(lambda i: wins(mine, theirs, rng), 20000) - want) < .015


def test_strength_and_what_a_wound_costs():
    w = world(pack=False)
    b = w.bodies["ada"]
    b.food = b.rest = b.health = 1.0
    assert w.strength(b) == 1
    b.carrying = "wood"
    assert w.strength(b) == 1.25
    b.carrying, b.wound = "nothing", 1.0
    assert w.strength(b) == .5 and w.most(b, "wood") == 6
    b.wound = .5
    w.step({"ada": [{"do": "take_out", "target": "larder", "id": "t"}]})
    assert b.doing["left"] == 8 - 1                    # five minutes' work, half as long again
    was = b.wound
    for _ in range(DAY):
        w.step({})
    assert abs(was - b.wound - .1) < .002 and abs(HEALS * DAY - .1) < 1e-9
    assert "wound" in w.observe()["ada"]["senses"] and "wound" not in w.observe()["tomas"]["senses"]
    b.wound = .8
    assert w.looks(b).startswith("badly wounded")


def test_whoever_is_overloaded_loses_nothing():
    w = world(pack=False)
    b = w.bodies["ada"]
    b.carrying, b.amount, b.wound = "wood", 12, 1.0
    do(w, "ada", "store", "hearth")
    assert b.carrying == "nothing" and w.houses["house"].pile == 32


def test_left_alone_they_eat_an_armful_and_go():
    w = world(ada="field")
    for _ in range(60):
        w.step({})
    assert w.pack is None and w.visits[0]["how"] == "had enough" and abs(w.visits[0]["eaten"] - 2) < .05 and w.visits[0]["met"] == []
    assert w.houses["house"].larder["grain"] > 4.9
    w.t = 38 * DAY + 8 * 60
    w.tracks[0][2] = w.t
    put(w, ada="house")
    w.step({})
    o = w.observe()["ada"]
    assert {"id": "wolf tracks", "kind": "tracks", "minutes_away": 0, "state": {"of": WOLVES}} in o["things"] and "tracks" not in {t["id"] for t in o["things"]}


def test_nobody_is_bitten_indoors_who_leaves_them_be_but_in_the_wood_they_are():
    w = world()
    for _ in range(40):
        w.step({})
    assert w.visits[0]["bites"] == 0 and w.visits[0]["met"] == ["ada"]
    w = world("wood", ada="wood")
    for _ in range(12):
        w.step({})
    assert w.bodies["ada"].wound > .5 and w.bodies["ada"].alive


def fight(i, two=False, fire=0):
    w = Wild({"ada": "house", "x": "house"} if two else {"ada": "house"}, i)
    w.t, w.year["storms"], w.wolves, w.pack = NIGHT, [], [], Pack("house", NIGHT)
    w.houses["house"].fire = fire
    for b in w.bodies.values():
        b.food = b.rest = 1.0
    for n in range(80):
        if n and not w.pack:
            return w.visits[0]
        w.step({a: [{"do": "drive_off", "target": WOLVES, "id": str(n)}] for a in w.bodies})
    raise AssertionError("no end")


def test_two_do_better_than_one_and_a_fire_helps():
    lost = lambda **how: share(lambda i: fight(i, **how)["bites"], 1500)
    one, two, lit = lost(), lost(two=True), lost(fire=600)
    assert .45 < one < .62 and .08 < two < .2 and .35 < lit < one - .05, (one, two, lit)


def test_a_shut_door_holds_for_a_while_and_is_loud():
    w = world(pack=False)
    w.houses["house"].door = "barred door"
    w.pack = Pack("house", w.t, digs=20)
    b = w.bodies["ada"]
    w.step({"ada": [{"do": "sleep", "target": "bed", "id": "s"}]})
    heard = [e["text"] for e in events(w, "ada", "noise")]
    for _ in range(18):
        w.step({})
        heard += [e["text"] for e in events(w, "ada", "noise")]
        assert w.houses["house"].door == "barred door" and WOLVES not in {t["id"] for t in w.observe()["ada"]["things"]}
    assert heard == ["wolves are breaking in at the door"] and not b.asleep
    for _ in range(3):
        w.step({})
    assert w.houses["house"].door == "broken door" and WOLVES in {t["id"] for t in w.observe()["ada"]["things"]}


def live(homes, days=2, mix=lambda x: x):
    w = Wild(homes, 3)
    w.t = 37 * DAY
    w.wolves = [37 * DAY + 60 * h for h in range(0, 48, 2)]
    who, kinds = {a: Whim(a) for a in w.bodies}, set()
    check_manifest(w.manifest())
    for _ in range(days * DAY):
        seen = w.observe()
        for a, o in seen.items():
            check_observation(w.manifest(), o)
            kinds |= {t["kind"] for t in o["things"]} | {e["type"] for e in o["events"]}
        fights = lambda a, o: w.t % 3 == 0 and any(x["verb"] == "drive_off" for x in o["affordances"])
        w.step(mix({a: [{"do": "drive_off", "target": WOLVES, "id": f"f{w.t}"}] if fights(a, o) else who[a].act(o) for a, o in seen.items()}))
        for b in w.bodies.values():
            b.food = b.rest = b.warmth = .6
            b.health = 1.0
        for h in w.houses.values():
            h.larder["fresh"] = max(h.larder["fresh"], 1.0)
    return w, who, kinds


def test_it_keeps_the_contract_in_any_order_and_a_snapshot_goes_on():
    x, who, kinds = live(FIVE)
    y = live(dict(reversed(FIVE.items())), mix=lambda c: dict(reversed(c.items())))[0]
    assert x.save() == y.save() and {WOLVES, "hurt", "noise"} <= kinds and len(x.visits) > 5
    x.pack = Pack("house", x.t)
    twin = Wild.load(json.loads(json.dumps(x.save())))
    for _ in range(400):
        c = {a: who[a].act(o) for a, o in x.observe().items()}
        x.step(c), twin.step(c)
    assert twin.save() == x.save()


def test_a_mind_knows_it_was_wolves_and_does_not_look_for_them():
    from people import tell_people
    from three_check import Says, put as move
    from village import Village, among
    homes = {"ada": "house", "tomas": "mill"}
    v = Village(5, people={"ada": among(homes, safety=True)["ada"]}, homes=homes, scripts={"tomas": Says("tomas")}, seed=5, safety=True, wolves=True, heed="nobody")
    v.step(2)
    mind, w, lives = v.minds["ada"], v.world, v.minds["ada"].tick
    mind.tick = lambda *a: ([], lives(*a)[1])           # she only looks on
    w.t, w.year["storms"], w.wolves, w.houses["house"].larder["fresh"] = NIGHT, [], [], 5.0
    move(v, "ada", "house")
    v.step(1)
    w.pack = Pack("house", w.t)
    known = set()
    for _ in range(40):
        v.step(1)
        known |= set(mind.state["known"]) & {WOLVES}
    v.step(1)
    assert w.visits and WOLVES not in mind.state["known"] and known == {WOLVES}
    signs = " ".join(mind.module("people").signs)
    assert "wolves are here" in signs and "they ate from your larder" in signs and WOLVES not in mind.state["people"], signs
    # And if one was out: less in the larder, and their tracks.
    move(v, "ada", "field")
    v.step(1)
    mind.state.update(commands=[])
    mind.module("people").doing.clear()                 # what was never carried out above
    w.t, w.houses["house"].larder["fresh"] = 38 * DAY + 10 * 60, 0.5
    w.tracks = [["house", "wood", w.t, WOLVES]]
    move(v, "ada", "house")
    mind.tick = lives
    for _ in range(3):
        v.step(1)
    told = "\n".join(tell_people(mind.state, mind.module("people").clock))
    assert "less food in your larder" in told and "tracks of wolves near your" in told, told


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
