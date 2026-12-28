"""python test_concerns.py     (no network, no subscription use)"""
from contract import check_manifest, check_observation
from controller import dies
from describe import describe
from mind import Caution, Nature
from models import FakeClaude, Models
from sim import Sim
from toy import PROVIDER, TEMPERAMENT, ToyWorld
from world import LARDER, World, places_with_larder


def home():
    return World(places=places_with_larder())


def test_bodily_needs_are_concerns():
    n = Nature(ToyWorld().manifest(), TEMPERAMENT)
    assert list(n.concerns) == ["food", "rest", "warmth", "health"] and not n.beyond
    assert n.urges({"food": .4, "health": .3}) == {"food": .4, "health": .3}
    try:
        Nature(ToyWorld().manifest(), {"concerns": {"food": PROVIDER["concerns"]["stored food"]}})
    except ValueError:
        return
    raise RuntimeError("two concerns with one name")


def test_state_is_what_was_last_seen():
    w = ToyWorld(physics=home())
    n = Nature(w.manifest(), PROVIDER)
    half = {"larder": {"state": {"stock": .5}}}
    empty = {"larder": {"state": {"stock": 0}}}
    assert n.other_deficits({}, {}) == {"stored food": 1}           # what it believed at first
    assert n.other_deficits({}, half) == {"stored food": .5}        # remembered
    assert n.other_deficits(empty, half) == {"stored food": 1}      # seeing beats remembering


def test_help_depends_on_the_moment():
    n = Nature(ToyWorld(physics=home()).manifest(), PROVIDER)
    assert n.serves("food", {"carrying": False}) == ["food", "stored food"]
    assert n.serves("food", {"carrying": True}) == ["food"]
    assert n.serves("larder", {"carrying": True}) == ["stored food"]
    assert n.serves("larder", {"carrying": False}) == []
    assert n.urges({"stored food": 1}) == {"stored food": .5}       # never as strong as hunger


def test_a_provider_fills_the_larder_and_others_do_not():
    peak = {}
    for name, who in (("provider", PROVIDER), ("other", TEMPERAMENT)):
        s = Sim(2, world=home(), temperament=who)
        check_manifest(s.world.manifest())
        peak[name] = 0
        for _ in range(4 * 1440):
            s.step()
            for o in s.world.observe().values():
                check_observation(s.world.manifest(), o)
            peak[name] = max(peak[name], s.world.place("larder").stock / LARDER)
    assert peak["other"] == 0 and peak["provider"] > .15, peak


def test_the_same_life_after_a_snapshot():
    s = Sim(3, world=home(), temperament=PROVIDER).run(1)
    twin = s.fork()
    assert twin.run(1).log == s.run(1).log and twin.world.save() == s.world.save()


def test_models_are_told_what_else_matters():
    asked = []
    plan = {"thought": "", "hours": 5, "leanings": [
        {"when_low": "stored food", "place": "wander", "lean": 1}]}
    s = Sim(2, world=home(), temperament=PROVIDER, models=Models(
        cap=99, opus_cap=99, claude=FakeClaude(lambda r: asked.append(r["prompt"]) or plan)))
    s.world.place("orchard").food = 0.0
    s.run_until(dies(), limit=3 * 1440)
    assert asked and all("- stored food (food put by at home): " in p for p in asked)
    assert not any("danger: stored food" in p for p in asked)       # it matters, but is no crisis


def test_the_brake_learns_what_hurts():
    s = Sim(2, world=home(), temperament=PROVIDER, brake=True).run(6)
    harm = s.minds["ada"].module("caution").harm
    assert harm["thornbush"] > .4 and max(harm["orchard"], harm["bed"], harm["larder"]) < .1, harm


def test_the_brake_grows_as_health_falls():
    n, c = Nature(ToyWorld().manifest(), TEMPERAMENT), Caution()
    c.harm = {"thornbush": 1.0}
    push = lambda health: c.step({}, {"nature": n, "here": None, "deficit": {"health": 1 - health}},
                                 None)["caution_bids"]["thornbush"]
    assert push(1.0) == 0 and push(.75) == -.25 and push(.25) == -.75


def test_loss_that_was_there_before_is_not_blamed_on_the_place():
    n = Nature(ToyWorld().manifest(), TEMPERAMENT)
    for extra, blamed in ((0, False), (.004, True)):
        c, health = Caution(), 1.0
        for t in range(20):                 # losing health throughout; in bed from tick 10
            at = "bed" if t >= 10 else None
            c.step({"intention": "bed", "episode": (0, "bed", [], 0) if t == 19 else None},
                   {"nature": n, "here": at, "deficit": {"health": 1 - health}}, None)
            health -= .0016 + (extra if at else 0)
        assert (c.harm["bed"] > 0) == blamed


def test_a_braked_life_survives_a_snapshot():
    s = Sim(3, world=home(), temperament=PROVIDER, brake=True).run(1)
    twin = s.fork()
    assert twin.run(1).log == s.run(1).log


def test_more_than_enough_is_not_a_lack():
    from mind import Concern
    wood = Concern("firewood", [0, 60], 60, 0.35)
    assert wood.deficit(139) == wood.deficit(60) == 0 and wood.deficit(15) == 0.75
    middle = Concern("heat", [0, 40], 20, 1)                    # here too much is as bad as too little
    assert middle.deficit(40) == middle.deficit(0) == 1


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
