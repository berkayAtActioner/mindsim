"""python test_beliefs.py     (no network, no subscription use)"""
from describe import describe
from experiments import empty_orchard
from mind import WANDER, Beliefs, Executive, Nature
from sim import Sim
from toy import PROVIDER, TEMPERAMENT, ToyWorld
from world import World, places_with_larder

DAY = 1440


def after(*visits):
    b = Beliefs()
    for helped in visits:
        b.learn("x", "food", helped)
    return b


def test_one_failure_raises_doubt_and_a_run_of_them_overturns():
    assert Beliefs().expect("x", "food") == 1               # trusted until shown otherwise
    good = [True] * 30
    assert .7 < after(*good, False).expect("x", "food") < .8
    assert after(*good, False, True, True).expect("x", "food") > .85
    assert after(*good, *[False] * 3).expect("x", "food") < .5
    assert after(*good, *[False] * 8).expect("x", "food") < .2


def test_old_disappointments_fade():
    b = after(*[False] * 5)
    low = b.expect("x", "food")
    b.clock += 2 * DAY
    assert low < .2 and b.expect("x", "food") > 1.8 * low
    b.clock += 8 * DAY
    assert b.expect("x", "food") > .95


def test_lack_of_trust_weakens_the_gut_but_not_a_plan():
    s = {"known": {"x": {}}, "can_wander": True, "reflex_bids": {"x": .6}, "habit_bids": {"x": .4}}
    pull = lambda **more: Executive().totals({**s, **more})["x"]
    assert abs(pull() - .8) < 1e-9 and abs(pull(trust={"x": .25}) - .2) < 1e-9
    assert abs(pull(trust={"x": .25}, plan_bids={"x": .5}) - .7) < 1e-9
    assert pull(trust={"x": 0}, reflex_bids={"x": -.9}) == pull(reflex_bids={"x": -.9})


def test_a_life_learns_what_can_be_relied_on():
    s = Sim(2, beliefs=True).run(3)
    b = s.minds["ada"].module("beliefs")
    assert b.expect("orchard", "food") > .95 and b.expect("bed", "rest") > .95
    assert s.minds["ada"].state["belief_bids"][WANDER] < .05
    empty_orchard(s)
    s.run_until(lambda c: b.expect("orchard", "food") < .5 and "the orchard is not trusted",
                limit=DAY)
    assert b.expect("orchard", "food") < .5 and b.expect("bed", "rest") > .95
    s.step(1)
    seen = s.world.observe()["ada"]
    text = describe(s.minds["ada"].state, s.minds["ada"].sense(seen, []))
    assert "believe it no longer helps food" in text


def test_a_step_that_leads_on_counts_as_help():
    for yields, trusted in ((.012, True), (0.0, False)):
        s = Sim(2, world=World(places=places_with_larder()), temperament=PROVIDER)
        s.world.place("orchard").food = yields
        n, b = Nature(s.world.manifest(), PROVIDER), Beliefs()
        was = {**dict.fromkeys(("food", "rest", "warmth", "health"), .0), "stored food": 1.0}
        b.use = ("gather", "orchard", "food", was, {"carrying": False})
        b.before = (was, {"carrying": yields > 0})
        b.judge(n)
        assert (b.expect("orchard", "stored food") == 1) == trusted


def test_a_need_already_met_proves_nothing():
    b, n = Beliefs(), Nature(ToyWorld().manifest(), TEMPERAMENT)
    full = dict.fromkeys(n.body, .02)
    b.use, b.before = ("eat", "orchard", "food", full, {}), (full, {})
    b.judge(n)
    assert not b.evidence


def test_a_life_with_beliefs_survives_a_snapshot():
    s = Sim(3, world=World(places=places_with_larder()), temperament=PROVIDER,
            brake=True, beliefs=True).run(1)
    twin = s.fork()
    assert twin.run(1).log == s.run(1).log


def test_a_fire_gets_time_to_warm():
    from villager import Life
    for burns in (True, False):
        life = Life(0, seed=1, goals=False).step(2)
        w, b = life.world, life.world.bodies["ada"]
        w.t = 36 * 1440 + 20 * 60                               # a winter night
        b.warmth = 0.1
        beliefs = life.minds["ada"].module("beliefs")
        for _ in range(90):
            b.food = b.rest = b.health = 1.0
            if not burns:
                w.fire, b.warmth = 0, 0.1                       # it goes out at once
            life.step(1)
        sure = beliefs.expect("hearth", "warmth")
        assert sure > 0.95 if burns else sure < 0.6, sure


def test_waiting_does_not_hide_that_a_place_is_empty():
    s = Sim(3, brake=True, beliefs=True).run(8)
    s.world.place("orchard").food = 0.0
    s.run(1)
    assert s.minds["ada"].module("beliefs").expect("orchard", "food") < 0.5


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
