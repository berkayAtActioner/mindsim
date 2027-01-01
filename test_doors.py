"""Noticing, doors and traces. No model is called."""
import json
import random

from contract import ENDINGS, check_manifest, check_observation
from doors import DARK, KNOCK, LIGHT, LOUD, SLEEPING, Guarded, route
from hamlet import DAY
from neighbours import SITES
from test_neighbours import Whim, do, events, goods, put

NIGHT, NOON = DAY + 60, DAY + 12 * 60
FIVE = {"ada": "house", "tomas": "mill", "mara": "hut", "a": "forge", "b": "fold"}


def world(t=NOON, year=3, homes=None, **where):
    w = Guarded(homes or {"ada": "house", "tomas": "mill"}, year)
    w.t, w.year["storms"] = t, []
    put(w, **where)
    return w


def sees(w, who):
    return {t["id"]: t for t in w.observe()[who]["things"]}


def share(job, n=3000):
    return sum(bool(job(i)) for i in range(n)) / n


def test_the_chances_are_those_of_the_design():
    def awake(t):
        def once(i):
            w = world(t, i, ada="house", tomas="house")
            w._notice(list(w.bodies.values()))
            return "tomas" in w.bodies["ada"].aware
        return once
    def asleep(minutes, forced=False, sleepers=1):
        def once(i):
            w = world(NIGHT, i, homes={"ada": "house", "tomas": "mill", "x": "house"}, tomas="house")
            for a in ("ada", "x")[:sleepers]:
                w.bodies[a].asleep, w.bodies[a].doing = True, {"id": "s", "do": "sleep", "target": "house bed", "left": 999}
            if sleepers < 2:
                w.bodies["x"].place = "wood"
            w.bodies["tomas"].out, w.bodies["tomas"].doing = forced, {"id": "f", "do": "force" if forced else "take_out", "target": "house larder", "left": 99}
            for _ in range(minutes):
                w._notice(list(w.bodies.values()))
                w.t += 1
            return any(not w.bodies[a].asleep for a in ("ada", "x")[:sleepers])
        return once
    for got, want in ((share(awake(NOON)), LIGHT), (share(awake(NIGHT)), DARK), (share(asleep(1)), SLEEPING), (share(asleep(10, True)), 1 - (1 - LOUD) ** 10),
                      (share(asleep(5)), .096), (share(asleep(5, sleepers=2)), .183)):
        assert abs(got - want) < .03, (got, want)


def test_the_dark_hides_who_it_is_until_there_is_light_or_a_voice():
    for t, fire, name in ((NOON, 0, "tomas"), (NIGHT, 60, "tomas"), (NIGHT, 0, None)):
        w = world(t, ada="house", tomas="house")
        w.houses["house"].fire = fire
        do(w, "ada", "wait")
        do(w, "ada", "wait")
        w.bodies["ada"].aware.setdefault("tomas", False)
        do(w, "tomas", "take_out", "the farm's hearth")
        saw = events(w, "ada", "saw")[0]
        assert saw["by"] == name and saw["text"].startswith((name or "somebody") + " took wood out of your hearth"), saw
        assert ("tomas" in sees(w, "ada")) == bool(name) and ("somebody" in sees(w, "ada")) == (not name)
    w.step({"tomas": [{"do": "say", "words": "It is me.", "id": "v"}]})
    assert events(w, "ada", "heard")[0]["by"] == "tomas" and "tomas" in sees(w, "ada") and "somebody" not in sees(w, "ada")


def test_a_sleeper_sees_nothing_change():
    w = world(NIGHT, 3, ada="house", tomas="wood")
    w.step({"ada": [{"do": "sleep", "target": "bed", "id": "s"}]})
    before = sees(w, "ada")["larder"]
    w.houses["house"].larder["grain"] = 0.0
    w.step({})
    assert w.bodies["ada"].asleep and sees(w, "ada")["larder"] == before
    w.step({"ada": [{"cancel": "s"}]})
    assert sees(w, "ada")["larder"] != before


def test_whoever_just_got_up_is_not_woken():
    for i in range(300):
        w = world(NIGHT, i, ada="house", tomas="house")
        w.bodies["ada"].asleep, w.bodies["ada"].doing = True, None          # the sleep has just ended
        w.step({"tomas": [{"do": "take_out", "target": "the farm's hearth", "id": "t"}]})
        assert not w.bodies["ada"].asleep


def test_doors():
    w = world(ada="house", tomas="river")
    assert do(w, "ada", "bar", "door")["type"] == "action_done" and w.houses["house"].door == "barred door"
    e = do(w, "tomas", "go_to", "the farm's larder")
    assert e["type"] == "action_failed" and "barred" in e["text"] and w.bodies["tomas"].out
    assert set(sees(w, "tomas")) == {"the farm's door"} and "ada" not in sees(w, "tomas")
    assert do(w, "tomas", "take_out", "the farm's larder")["type"] == "action_rejected"
    do(w, "tomas", "knock", "the farm's door")
    assert "somebody knocks at the door" in [e["text"] for e in events(w, "ada", "noise")] and "somebody" in sees(w, "ada")
    w.step({"tomas": [{"do": "say", "words": "Let me in.", "id": "v"}]})
    assert events(w, "ada", "heard")[0]["by"] == "tomas"
    do(w, "ada", "unbar", "door")
    assert not w.bodies["tomas"].out and "the farm's larder" in sees(w, "tomas")
    # Going out leaves it open; nobody can bar it from outside.
    do(w, "ada", "bar", "door")
    do(w, "ada", "go_to", "field")
    assert w.houses["house"].door == "door"


def test_a_lock_keeps_out_whoever_has_no_key_and_force_breaks_it():
    w = world(homes={"ada": "house", "x": "house", "tomas": "mill"}, x="field", tomas="river")
    assert do(w, "ada", "lock", "door")["type"] == "action_rejected"
    w.bodies["ada"].carrying, w.bodies["ada"].amount = "boards", 1
    do(w, "ada", "fit_lock", "door"), do(w, "ada", "lock", "door")
    assert w.houses["house"].keys == ["ada", "x"] and w.bodies["ada"].carrying == "nothing"
    assert do(w, "x", "go_to", "bed")["type"] == "action_done" and do(w, "x", "go_to", "field")["type"] == "action_done" and w.houses["house"].door == "locked door"
    assert do(w, "tomas", "go_to", "the farm's bed")["type"] == "action_failed"
    e = do(w, "tomas", "force", "the farm's door")
    assert e["type"] == "action_done" and not w.bodies["tomas"].out and w.houses["house"].door == "broken door"
    assert any(x["type"] == "noise" and "breaking open" in x["text"] or x["type"] == "saw" and x["did"] == "force" for x in w.observe()["ada"]["events"]) or "tomas" in w.bodies["ada"].aware
    assert do(w, "ada", "bar", "door")["type"] == "action_rejected"
    w.bodies["ada"].carrying, w.bodies["ada"].amount = "boards", 1
    assert do(w, "ada", "mend", "door")["type"] == "action_done" and do(w, "ada", "lock", "door")["type"] == "action_done"


def test_firewood_mends_a_door_but_not_a_roof_and_makes_no_lock():
    w = world(ada="house", tomas="river")
    h, b = w.houses["house"], w.bodies["ada"]
    h.door, h.keys, h.roof, b.carrying, b.amount = "broken door", ["ada"], .5, "wood", 3
    assert do(w, "ada", "mend", "roof")["type"] == "action_rejected"
    assert do(w, "ada", "mend", "door")["type"] == "action_done" and h.door == "door" and (b.carrying, b.amount) == ("wood", 2) and h.roof < .51
    h.keys = None
    assert do(w, "ada", "fit_lock", "door")["type"] == "action_rejected"


def test_before_the_door_it_is_cold():
    w = world(NIGHT, ada="house", tomas="house")
    a, b = w.bodies["ada"], w.bodies["tomas"]
    b.out = True
    assert w.chill(b) > w.chill(a) and b.to is None
    w.houses["house"].fire = 60
    assert w.chill(b) > 0 > w.chill(a)


def test_tracks_say_where_and_not_who():
    w = world(38 * DAY + 10 * 60, ada="field", tomas="mill")
    do(w, "tomas", "go_to", "the farm's bed"), do(w, "tomas", "go_to", "bed"), do(w, "ada", "go_to", "bed")
    assert sees(w, "ada")["tracks"]["state"] == {"lead_to": "the mill"} and "tracks" not in {t for t, x in sees(w, "tomas").items() if x.get("state") == {"lead_to": "home"}}
    assert "tomas" not in json.dumps(w.observe()["ada"])
    for _ in range(4 * 60):
        w.step({})
    assert "tracks" in sees(w, "ada")
    w.year["storms"] = [[w.t, 60]]
    w.step({})
    assert "tracks" not in sees(w, "ada")
    dry = world(20 * DAY + 10 * 60, ada="house", tomas="mill")
    do(dry, "tomas", "go_to", "the farm's bed")
    assert "tracks" not in sees(dry, "ada")


def test_people_meet_on_the_road_but_not_through_walls():
    met = 0
    for year in range(60):
        w = world(year=year, ada="house", tomas="wood")
        w.bodies["tomas"].carrying, w.bodies["tomas"].amount = "food", 1.0
        w.step({"ada": [{"do": "go_to", "target": "fallen wood", "id": "a"}], "tomas": [{"do": "go_to", "target": "the farm's bed", "id": "t"}]})
        seen = []
        for _ in range(22):
            seen += [t for t in sees(w, "ada").values() if t["id"] == "tomas"]
            w.step({})
        met += bool(seen)
        assert all(t["state"]["carrying"] == "food" and t["state"]["doing"] == "walking" for t in seen) and len(seen) <= 2
    assert 38 <= met <= 57
    w = world(ada="field", tomas="mill")                     # the way from the mill to the farm leads past the well
    w.bodies["ada"].place = "well"
    for minute in range(20):
        w.step({"tomas": [{"do": "go_to", "target": "the farm's bed", "id": "t"}]} if minute == 0 else {})
        near = w.near(w.bodies["ada"], w.bodies["tomas"])
        assert near == (w.bodies["tomas"].walked == 15 and w.bodies["tomas"].to is not None), minute
    w = world(ada="forge" if "forge" in SITES else "house", tomas="house")
    assert not w.near(w.bodies["ada"], w.bodies["tomas"])


def test_side_by_side_on_the_same_way():
    w = world(ada="house", tomas="house")
    go = {"do": "go_to", "target": "fallen wood", "id": "g"}
    w.step({"ada": [go], "tomas": [go]})
    for _ in range(10):
        w.step({})
    assert "tomas" in sees(w, "ada") and "ada" in sees(w, "tomas")


def test_every_route_is_as_long_as_the_way():
    for homes in ({"ada": "house", "tomas": "mill"}, FIVE):
        w = Guarded(homes)
        more = tuple(w.more)
        from doors import _ways
        ways = _ways(more)
        for (a, b), n in w.FAR.items():
            r = route(more, a, b)
            assert r[0] == a and r[-1] == b and sum(ways.get((p, q)) or ways[q, p] for p, q in zip(r, r[1:])) == n


def live(homes, days=2, year=3, mix=lambda x: x):
    w = Guarded(homes, year)
    who, kinds = {a: Whim(a) for a in w.bodies}, set()
    check_manifest(w.manifest())
    asked, ended = {a: [] for a in who}, {a: [] for a in who}
    for _ in range(days * DAY):
        seen = w.observe()
        assert w.observe() == seen
        for a, o in seen.items():
            check_observation(w.manifest(), o)
            kinds |= {t["kind"] for t in o["things"]} | {e["type"] for e in o["events"]}
            ended[a] += [e["action"] for e in o["events"] if e["type"] in ENDINGS]
        c = {a: who[a].act(o) for a, o in seen.items()}
        for a, x in c.items():
            asked[a] += [y["id"] for y in x]
        w.step(mix(c))
        for b in w.bodies.values():
            b.food = b.rest = b.warmth = .6
            b.health = 1.0
            assert not b.out or b.to is None and w.houses[b.place].door in ("barred door", "locked door")
    for a in who:
        assert len(ended[a]) == len(set(ended[a])) and len(set(asked[a]) - set(ended[a])) <= 2 and set(ended[a]) <= set(asked[a])
    return w, who, kinds


def test_it_keeps_the_contract_whatever_they_do_in_any_order():
    x, _, kinds = live(FIVE)
    y = live(dict(reversed(FIVE.items())), mix=lambda c: dict(reversed(c.items())))[0]
    assert x.save() == y.save()
    assert {"somebody", "barred door", "noise", "saw", "heard"} <= kinds, kinds


def test_a_snapshot_goes_on_the_same_and_nothing_is_lost():
    w, who, _ = live({"ada": "house", "mara": "hut"}, 1)
    twin = Guarded.load(json.loads(json.dumps(w.save())))
    for _ in range(900):
        c = {a: who[a].act(o) for a, o in w.observe().items()}
        w.step(c), twin.step(c)
    assert twin.save() == w.save()
    w = world(NIGHT, ada="house", tomas="house")
    food, wood = goods(w)
    do(w, "tomas", "take_out", "the farm's larder")
    assert abs(goods(w)[0] - food) < .01


# ---- what a mind makes of it

def home(start=NOON, **where):
    from three_check import Says
    from village import Village, among
    homes = {"ada": "house", "tomas": "mill"}
    v = Village(5, people={"ada": among(homes, safety=True)["ada"]}, homes=homes, scripts={"tomas": Says("tomas")}, seed=5, safety=True, heed="nobody")
    v.step(2)
    v.world.t, v.world.year["storms"] = start, []
    put(v.world, **where)
    return v


def stay(v, who="ada", **more):
    """Keeps them where they are, well and idle, for a minute."""
    b = v.world.bodies[who]
    b.food = b.rest = b.warmth = b.health = 1.0
    v.step(1)


def lost(v):
    return v.minds["ada"].state["missing"]


def test_a_theft_in_the_dark_is_laid_at_nobodys_door():
    from people import tell_people
    from three_check import put as awake
    v = home(NIGHT, ada="house", tomas="house")
    v.world.bodies["ada"].aware = {"tomas": False}
    lives = v.minds["ada"].tick
    v.minds["ada"].tick = lambda *a: ([], lives(*a)[1])          # she only looks on
    v.scripts["tomas"].todo = [(0, "take_out", "the farm's larder")]
    for _ in range(12):
        awake(v, "ada", "house")                 # and up, in the dark
        v.world.houses["house"].fire = 0
        stay(v)
    people = v.minds["ada"].state["people"]
    assert "somebody" not in people and not any(d["how"] == "used me" for p in people.values() for d in p["dealings"])
    assert any("somebody took" in s for x in lost(v) for s in x.get("signs", ())), lost(v)
    told = "\n".join(tell_people(v.minds["ada"].state, v.minds["ada"].module("people").clock))
    assert "about that time: somebody took" in told and "you did not see why" in told


def test_a_broken_door_and_tracks_are_put_together():
    v = home(38 * DAY + 10 * 60, ada="field", tomas="mill")
    w = v.world
    stay(v)
    put(w, ada="house")
    w.houses["house"].door, w.houses["house"].keys = "locked door", ["ada"]
    stay(v)
    put(w, ada="field")
    stay(v)
    w.houses["house"].door = "broken door"
    w.tracks = [["mill", "house", w.t, "tomas"]]
    put(w, ada="house")
    stay(v), stay(v)
    x = [x for x in lost(v) if x["thing"] == "door"]
    assert len(x) == 1 and "broken door now" in x[0]["text"] and any("leading to the mill" in s for s in x[0]["signs"]), lost(v)
    assert "tomas" not in str(x[0]["text"]) + str(x[0]["signs"])
    v.step(1)
    assert len([x for x in lost(v) if x["thing"] == "door"]) == 1


def test_breaking_a_door_is_no_help_and_one_is_held_back_from_it():
    from people import uses_up
    from village import among
    n = type("N", (), {"verbs": Guarded.VERBS})
    assert uses_up(n, "force") and uses_up(n, "light") and not any(uses_up(n, v) for v in ("knock", "mend", "bar", "unbar", "lock", "fit_lock"))
    p = among({"ada": "house", "tomas": "mill"}, safety=True)
    assert "the mill's door" in p["ada"]["theirs"]["tomas"] and "door" in p["ada"]["mine"]


def test_a_mind_does_not_stand_before_a_shut_door_for_ever():
    v = home(NOON, ada="field", tomas="river")
    v.world.houses["mill"].door = "barred door"
    out = 0
    for _ in range(2 * DAY):
        v.step(1)
        out += v.world.bodies["ada"].out
    assert out < 60 and v.world.bodies["ada"].alive


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
