"""python test_upkeep.py     (no network, no subscription use)"""
from types import SimpleNamespace

from upkeep import Upkeep
from villager import Life

# A world without a hearth: a torch in a cave that keeps fear away, and burns oil.
CAVE = SimpleNamespace(tick_minutes=1, verbs={
    "kindle": {"serves": ["calm"], "on": ["dead torch", "lit torch"]}, "polish": {"on": ["dead torch", "lit torch"]}})


def cave(module, minutes, act_at=(), lasts=100, oil=50, lack=0.3, follow=False, near=True):
    """Kindle at these minutes, or, with `follow`, whenever the module asks. Returns when it asked."""
    ends, asked, commands, events = 0, [], [], []
    for t in range(minutes):
        lit = t < ends
        percept = {"nature": CAVE, "events": events, "deficit": {"calm": 0.0 if lit else lack},
                   "seen": {"torch": {"minutes": 0 if near else 9, "kind": "lit torch" if lit else "dead torch", "state": {"oil": oil}}},
                   "affordances": [{"verb": "kindle", "target": "torch"}]}
        out = module.step({"commands": commands}, percept, None)
        commands, events = [], []
        if out["upkeep_bids"]:
            assert out["upkeep_acts"] == {"torch": "kindle"}
            asked.append(t)
        if t in act_at or follow and out["upkeep_bids"]:
            commands = [{"do": "kindle", "id": f"a{t}", "target": "torch"}]
            events = [{"type": "action_done", "action": f"a{t}"}]
            ends, oil = max(ends, t + 1) + lasts, oil - 1
    return asked


def test_it_learns_how_long_and_asks_before_the_end():
    u = Upkeep()
    asked = cave(u, 400, act_at=(10, 200))
    assert u.spans["torch", "lit torch"][0] in range(98, 103)
    assert not [t for t in asked if t < 111]            # knows nothing yet: no guess
    before = [t for t in asked if 201 < t < 301]
    assert before and 300 - before[0] in range(40, 50)


def test_it_keeps_going_once_it_knows_and_does_not_repeat_itself():
    u = Upkeep()
    asked = cave(u, 1000, act_at=(10,), follow=True)
    assert 6 <= len(asked) <= 12


def test_what_never_mattered_is_let_go_out():
    assert not cave(Upkeep(), 600, act_at=(10, 200, 400), lack=0.02)


def test_it_does_not_burn_the_last_of_the_store():
    u = Upkeep()
    assert not cave(u, 400, act_at=(10, 200), oil=8) and u.uses["torch"] == ("oil", 1)


def test_nothing_is_kept_going_from_afar():
    assert not cave(Upkeep(), 400, act_at=(10, 200), near=False)


def life(food, larder=4.0, yields=(0.35, 0.75)):
    x = Life(3, seed=3, yields=yields)
    x.step(3)
    b = x.world.bodies["ada"]
    b.food, x.world.larder = food, {"fresh": larder, "grain": 0.0}
    x.world.t = 12 * 60
    x.step(3)
    return x.minds["ada"].state["goal_bids"], x


def test_goals_give_way_to_a_need_that_can_be_met():
    full, hungry, starved = (life(f)[0] for f in (0.9, 0.45, 0.2))
    assert set(full) & set(hungry) and all(hungry[k] < full[k] for k in set(full) & set(hungry) if full[k] > 0)
    assert all(v < 0.45 for v in starved.values())      # only what makes up for the walk is left
    a, b = life(0.45, yields=None)[0], life(0.9, yields=None)[0]
    assert all(abs(a[k] - b[k]) < 0.01 for k in set(a) & set(b) if b[k] > 0)      # as before


def test_with_an_empty_larder_she_goes_and_fetches_food():
    with_food, without = life(0.2)[1], life(0.2, larder=0.0)[1]
    river = lambda x: x.minds["ada"].state["goal_bids"].get("river", 0)
    assert river(without) > 0.45 > river(with_food)


def test_a_life_with_both_can_be_saved_and_goes_on_the_same():
    a = Life(3, seed=3, yields=(0.35, 0.75), upkeep=True).run(1)
    b = Life.restore(a.snapshot())
    assert a.run(1).log == b.run(1).log


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
