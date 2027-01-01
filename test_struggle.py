"""People who stop, hold and strike each other. No model is called."""
import json
import random

from contract import check_manifest, check_observation
from alarm import AWAY, BLOCK, CAN, GIVE, LET, SEIZE, STRIKE, Alarm
from safety_check import life, meet, moments
from struggle import FLOOR, TIRES, Rough
from test_neighbours import Whim, do, events, put

NOON = 38 * 1440 + 720


def world(i=0, homes=None, carrying="food", t=NOON, **where):
    w = Rough(homes or {"ada": "house", "tomas": "mill"}, 3)
    w.number, w.t, w.year["storms"], w.wolves = i, t, [], []
    put(w, **{a: "house" for a in w.bodies}, **where)
    for a, b in w.bodies.items():
        b.food = b.rest = b.health = b.warmth = 1.0
        b.aware = {o: True for o in w.bodies if o != a}
    w.bodies["tomas"].carrying, w.bodies["tomas"].amount = carrying, 1.5 * (carrying != "nothing")
    w.houses["house"].fire = 300
    return w


def act(who, verb, target=None, n="x"):
    return {who: [{"do": verb, **({"target": target} if target else {}), "id": n}]}


def grip(homes=None, **how):
    for i in range(99):
        w = world(i, homes, **how)
        w.step(act("ada", "hold", "tomas"))
        if "tomas" in w.bodies["ada"].holds:
            return w


def share(job, n=3000):
    return sum(bool(job(i)) for i in range(n)) / n


def test_equals_get_hold_half_the_time_and_two_keep_hold_better():
    def holds(i):
        w = world(i)
        w.step(act("ada", "hold", "tomas"))
        return w.bodies["ada"].holds
    assert abs(share(holds) - .5) < .03
    def free(i, two):
        w = world(i, {"ada": "house", "mara": "house", "tomas": "mill"})
        for a in ("ada", "mara")[:1 + two]:
            w.bodies[a].holds = {"tomas": w.t}
        w.step(act("tomas", "pull_free", "ada"))
        return not w.holders(w.bodies["tomas"])
    assert abs(share(lambda i: free(i, 0)) - .5) < .03 and abs(share(lambda i: free(i, 1)) - .2) < .03


def test_who_is_held_cannot_go_and_can_give():
    w = grip()
    t = w.bodies["tomas"]
    o = w.observe()["tomas"]
    assert o["senses"]["held_by"] == "ada" and {a["verb"] for a in o["affordances"]} == {"wait", "say", "give", "pull_free", "strike"}
    w.step(act("tomas", "go_to", "river"))
    assert t.to is None and any(e["type"] == "action_rejected" and "holds you" in e["text"] for e in t.events)
    w.step(act("tomas", "give", "ada"))
    assert t.carrying == "nothing" and w.bodies["ada"].carrying == "food"


def test_taking_it_back_puts_ones_own_load_away():
    w = grip()
    a = w.bodies["ada"]
    a.carrying, a.amount, pile = "wood", 6.0, w.houses["house"].pile
    w.step(act("ada", "take_from", "tomas", "y"))
    assert a.carrying == "food" and abs(a.amount - 1.5) < 1e-9 and w.bodies["tomas"].carrying == "nothing" and w.houses["house"].pile == pile + 6
    assert any(e["type"] == "saw" and e["did"] == "take_from" and e["target"] == "you" and e["what"] == "food" for e in w.bodies["tomas"].events)
    w.step(act("ada", "go_to", "bed", "z"))                 # turning to anything else lets go
    assert not w.bodies["ada"].holds


def test_arms_tire():
    w = grip()
    for n in range(TIRES + 1):
        w.step(act("ada", "wait", n=f"w{n}"))
    assert not w.bodies["ada"].holds


def test_a_blow_wounds_loosens_the_grip_and_never_kills():
    hit = 0
    for i in range(40):
        w = world(i)
        w.bodies["ada"].holds = {"tomas": w.t}
        w.step(act("tomas", "strike", "ada"))
        if w.blows:
            hit += 1
            assert w.bodies["ada"].wound > .19 and abs(w.bodies["ada"].health - .9) < .01 and not w.bodies["ada"].holds and any(e["type"] == "hurt" for e in w.bodies["ada"].events)
    assert 10 < hit < 30
    w = world(1)
    w.bodies["ada"].health = .31
    for n in range(60):
        w.step(act("tomas", "strike", "ada", f"s{n}"))
    assert w.bodies["ada"].alive and w.bodies["ada"].health >= FLOOR - .01 and len(w.blows) == 1
    assert not w.can(w.bodies["tomas"], "strike", "ada") and not w.can(w.bodies["ada"], "strike", "tomas")


def test_the_doorway():
    def out(i):
        w = world(i)
        w.step(act("ada", "block", "door", "b"))
        w.step(act("tomas", "go_to", "river", "g"))
        return w.bodies["tomas"].to
    assert abs(share(out, 1500) - .5) < .05
    w = world(0)
    w.step(act("tomas", "go_to", "river", "g"))
    assert w.bodies["tomas"].to


def test_from_so_close_one_can_tell_who_it_is():
    w = world(0, t=38 * 1440 + 60)
    w.houses["house"].fire = 0
    for a, o in (("ada", "tomas"), ("tomas", "ada")):
        w.bodies[a].aware = {o: False}
    seen = w.observe()["ada"]
    assert {"verb": "hold", "target": "somebody", "minutes": 1} in seen["affordances"]
    w.step({"ada": [{"do": "hold", "target": "somebody", "id": "h"}]})
    assert w.bodies["ada"].aware["tomas"] and any(e["by"] == "ada" for e in w.bodies["tomas"].events if e["type"] == "saw")
    assert any(t["id"] == "tomas" for t in w.observe()["ada"]["things"])


def test_a_struggle_wakes():
    def wakes(i):
        w = world(i, {"ada": "house", "mara": "house", "tomas": "mill"})
        w.step(act("mara", "sleep", "bed", "s"))
        w.step(act("ada", "hold", "tomas", "h"))
        return not w.bodies["mara"].asleep
    assert abs(share(wakes, 800) - .5) < .07


def live(homes, days=1, seed=0, mix=lambda x: x):
    w, rngs = Rough(homes, 3), {a: random.Random(f"{seed} {a}") for a in homes}
    w.t = 38 * 1440
    check_manifest(w.manifest())
    log = []
    for n in range(days * 1440):
        for b in w.bodies.values():
            b.food = b.rest = b.warmth = .9
        seen, commands = w.observe(), {}
        for a, o in seen.items():
            check_observation(w.manifest(), o)
            acts = [x for x in o["affordances"] if x["verb"] not in ("go_to", "say", "sleep")]
            r = rngs[a]
            if acts and r.random() < .3:
                x = r.choice(acts)
                commands[a] = [{"do": x["verb"], **({"target": x["target"]} if x["target"] else {}), "id": f"{a}{n}"}]
            elif r.random() < .05:
                commands[a] = [{"do": "go_to", "target": r.choice(["bed", "larder", "river"]), "id": f"{a}{n}"}]
        w.step(dict(mix(list(commands.items()))))
        if n == 700:
            w = Rough.load(json.loads(json.dumps(w.save())))
        log.append(json.dumps({a: vars(b) for a, b in sorted(w.bodies.items())}))
    return log, w


def test_it_keeps_the_contract_in_any_order_and_a_snapshot_goes_on():
    homes = {"ada": "house", "tomas": "house", "mara": "house"}
    one, w = live(homes)
    two, _ = live(dict(reversed(homes.items())), mix=lambda x: x[::-1])
    assert one == two and w.blows and all(b.alive for b in w.bodies.values())


def test_a_mind_thinks_again_once_it_sees_what_a_blow_has_done():
    x = meet(1, "ada", STRIKE, LET, late=True)
    m = [m for m in moments(x["owner"], "taking")]
    assert m and m[0]["asked"] >= 2 and any("you struck tomas" in e for h in m for e in h["events"])
    assert any("wounded" in " ".join(h["facts"]["who_else_is_here"]) for h in m)


def test_who_is_held_is_told_what_they_took_and_what_is_between_them():
    x = meet(1, "ada", BLOCK, GIVE, late=True)
    f = moments(x["taker"], "held")[0]
    asked = [r for r, _ in x["v"].models.got if "call" in r.get("questions", {}) and "stands in the doorway" in r["state"]["just_now"]]
    assert "food from the farm's larder" in asked[0]["state"]["what_you_took_from_them_without_leave"][0] and asked[0]["state"]["what_is_between_you"]
    assert GIVE in asked[0]["questions"]["action"]["criteria"] and GIVE in f["acts"]


def test_the_night_settles_it_only_where_people_can_lay_hands_on_each_other():
    x = Alarm()
    assert SEIZE not in x.possible("taking") and "held" not in CAN
    x.hands = True
    assert {BLOCK, SEIZE, STRIKE} < set(x.possible("taking")) and SEIZE not in x.possible("noise") and x.possible("held") == (LET, GIVE, AWAY, STRIKE)


def test_a_life_with_struggles_can_be_saved():
    v = life(3, wolves=True, rough=True)
    v.step(60)
    w = type(v).load_world(json.loads(json.dumps(v.world.save())))
    assert type(w) is Rough and w.observe() == v.world.observe()


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
