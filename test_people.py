"""python test_people.py     (no network, no subscription use)"""
import copy
import json
import random

from controller import load_mind, save_mind
from mind import PERSON, Mind
from people import Matters, People, Restraint, tell_matter, tell_people
from people_check import PhraseBook, Tomas
from village import ADA_AND_NEIGHBOUR, Village

# A second, very different world: a workshop where tools are borrowed. Nothing here is about food or houses.
SHOP = {"contract": 1, "tick_seconds": 60, "body": {
    "strength": {"range": [0, 100], "best": 100, "vital": True}, "calm": {"range": [0, 100], "best": 100}},
    "verbs": {"go_to": {}, "wait": {}, "drink": {"on": ["tea"], "serves": ["calm"]}, "take": {"on": ["rack"], "takes": {"rack": "saw"}},
              "oil": {"on": ["rack"]}, "give": {"on": [PERSON]}}}
ME = {"mine": ["my rack"], "theirs": {"ilse": ["ilse's rack", "ilse's tea"]}, "knows": {"my rack": "rack", "ilse's rack": "rack"}}


class Shop:
    def __init__(self, **profile):
        self.mind, self.t, self.rng = Mind(SHOP, {**ME, **profile}, extra=[People(), Restraint(), Matters()]), 0, random.Random(1)
        self.calm, self.strength, self.asked = 90, 100, []

    def tick(self, *things, events=(), understood=None):
        if understood:
            self.mind.state["understood"] = understood
        o = {"tick": self.t, "body": {"strength": self.strength, "calm": self.calm}, "senses": {"carrying": "nothing"},
             "things": [{"id": n, "kind": k, "minutes_away": 0, "state": s} for n, k, s in things],
             "paths": {"my rack": 0, "ilse's rack": 3, "ilse's tea": 3}, "affordances": [], "events": [*events, *({"type": "action_rejected", "action": c["id"], "text": "not now"} for c in self.asked)]}
        self.t += 1
        self.asked = [c for c in self.mind.tick(o, self.rng)[0] if "id" in c]
        return self.mind.state


RACK, ILSE = ("my rack", "rack", {"saws": 10}), ("ilse", PERSON, {"doing": "nothing", "carrying": "nothing", "looks": "well"})
saw = lambda did, target, what=None, by="ilse": {"type": "saw", "by": by, "did": did, "target": target, "what": what, "text": f"{by} {did} {target}"}
promise = lambda **more: {"n": 1, "matters": [{"with": "ilse", "kind": "promised me", "what": "oil the rack", "from": 1, "by": 20,
                                              "needs": {"who": "ilse", "did": "oil", "target": "my rack"}, **more}]}


def test_acts_are_sorted_by_whose_things_they_touch():
    s = Shop()
    state = s.tick(RACK, ILSE, events=[saw("take", "my rack", "saw"), saw("oil", "my rack"), saw("give", "you", "saw"), saw("take", "ilse's rack", "saw")])
    assert [d["how"] for d in state["people"]["ilse"]["dealings"]] == ["used me", "helped me", "helped me", "seen"]
    assert state["people"]["ilse"]["seen"]["at"] == ["my rack"]


def test_the_order_in_which_promises_ended_is_told():
    ends = lambda *how: tell_people({"people": {"ilse": {"seen": None, "dealings": []}}, "settled": [{"with": "ilse", "kind": "promised me", "state": h, "ended": i} for i, h in reversed(list(enumerate(how)))]}, 99)[1].strip()
    assert ends("broken", "broken", "kept") == "promises to you: 2 broken, 1 kept (in this order, the latest last: broken, broken, kept)"
    assert ends("kept", "broken", "broken") != ends("broken", "broken", "kept").replace("2 broken, 1 kept", "1 kept, 2 broken")
    assert ends("kept", "kept", "kept") == "promises to you: 3 kept" and ends("kept", "broken") == "promises to you: 1 kept, 1 broken"      # nothing to add


def test_a_person_is_never_remembered_like_a_place():
    s = Shop()
    s.tick(RACK, ILSE)
    assert "ilse" in s.tick(RACK, ILSE)["known"]
    assert "ilse" not in s.tick(RACK)["known"]


def test_looked_for_where_last_seen_then_at_home_then_nowhere():
    s = Shop()
    s.tick(RACK, ILSE)
    s.tick()
    assert s.tick()["whereabouts"] == {"ilse": "my rack"}
    assert s.tick(RACK)["whereabouts"] == {"ilse": "ilse's rack"}
    assert s.tick(RACK, ("ilse's rack", "rack", {}))["whereabouts"] == {"ilse": None}


def test_what_is_missing_is_noticed_and_nobody_is_blamed():
    s = Shop()
    s.tick(RACK, ILSE)
    for _ in range(90):
        s.tick()
    state = s.tick(("my rack", "rack", {"saws": 6}))
    assert [(x["was"], x["is"], x["about"]) for x in state["missing"]] == [(10, 6, ["ilse"])] and not state["people"]["ilse"]["dealings"]
    told = "\n".join(tell_people(state, 100))
    assert "less saws in your my rack" in told and "you did not see why" in told
    s = Shop()                                      # seen while leaving: that explains it too
    s.tick(RACK, ILSE)
    s.tick(events=[saw("take", "my rack", "saw")])
    assert not s.tick(("my rack", "rack", {"saws": 6}))["missing"]
    s = Shop()                                      # seen, so not missing
    s.tick(RACK, ILSE)
    assert not s.tick(("my rack", "rack", {"saws": 6}), ILSE, events=[saw("take", "my rack", "saw")])["missing"]


def test_what_is_not_ones_own_does_not_draw_until_life_is_at_stake():
    def pull(strength, **profile):
        s = Shop(**{"knows": {**ME["knows"], "ilse's tea": "tea"}, **profile})
        s.calm, s.strength = 0, strength
        for _ in range(3):
            s.tick()
        return s.mind.module("executive").totals(s.mind.state)["ilse's tea"]
    assert pull(100) < 0.1 < 0.8 < pull(100, respect=0.0) and pull(10) > 0.8


def test_kept_broken_late_taken_back_and_not_known():
    def end(seen_at=None, there=True, **more):
        s = Shop()
        s.tick(RACK, understood=promise(**more))
        for t in range(1, 60):
            s.tick(*([RACK] if there else []), events=[saw("oil", "my rack")] if t == seen_at else ())
        return [m["state"] for m in s.mind.state["settled"]]
    assert end(seen_at=10) == ["kept"] and end() == ["broken"] and end(seen_at=40) == ["kept late"]
    assert end(there=False) == ["not known"]                # she was away: nobody is called a liar for that
    assert end(by=None) == []                               # no time was set, so it stays open


def test_a_trace_settles_it_when_she_next_looks():
    def end(now):
        s = Shop()
        s.tick(("my rack", "rack", {"shine": 1}), understood=promise(trace=[{"thing": "my rack", "state": "shine", "more": 2}]))
        for _ in range(40):
            s.tick()
        assert [m["state"] for m in s.mind.state["matters"]] == ["due"] and "have not seen" in tell_matter(s.mind.state["matters"][0], 40)
        return s.tick(("my rack", "rack", {"shine": now}))["settled"][0]["state"]
    assert end(4) == "kept" and end(1) == "broken"


def test_a_storm_does_not_undo_a_kept_word():
    s = Shop()
    rack = lambda shine: ("my rack", "rack", {"shine": shine})
    s.tick(rack(5), understood=promise(trace=[{"thing": "my rack", "state": "shine", "more": 2}]))
    s.tick(rack(1))
    s.tick()
    s.tick(rack(4))         # better than at the last look, though no better than when it was promised
    for _ in range(20):
        s.tick(rack(3))
    assert s.mind.state["settled"][0]["state"] == "kept"


def test_taken_back_and_words_are_not_understood_by_code():
    s = Shop()
    s.tick(RACK, understood=promise())
    s.tick(RACK, ILSE, events=[{"type": "heard", "by": "ilse", "to": ["you"], "words": "I promise you the moon.", "text": "..."}])
    assert len(s.mind.state["matters"]) == 1                # only what somebody understood becomes a matter
    s.tick(RACK, understood={"n": 2, "changes": [{"with": "ilse", "what": "oil the rack", "to": "taken back"}]})
    assert [m["state"] for m in s.mind.state["settled"]] == ["taken back"] and not s.mind.state["matters"]


def test_someone_may_leave_in_the_minute_of_the_gift():
    life = Village(1, {"ada": ADA_AND_NEIGHBOUR}, homes={"ada": "house", "tomas": "house"}, scripts={"tomas": Tomas()}, seed=1)
    a, t, mind = life.world.bodies["ada"], life.world.bodies["tomas"], life.minds["ada"]
    life.step(2)
    mind.state["commands"] = [{"do": "give", "target": "tomas", "id": "a99"}]
    t.place = "mill"
    life.step(5)
    assert "tomas" not in mind.state["known"] and a.alive


def test_a_life_with_a_neighbour_saves_and_goes_on():
    life = Village(1, {"ada": ADA_AND_NEIGHBOUR}, scripts={"tomas": Tomas()}, listen=PhraseBook(), seed=1)
    life.step(3 * 1440)
    mind, w = life.minds["ada"], life.world
    assert mind.state["people"]["tomas"]["dealings"] and mind.state["settled"][0]["state"] == "kept"
    twin = load_mind(json.loads(json.dumps(save_mind(mind))), w.manifest())
    a, b = random.Random(5), random.Random(5)
    for _ in range(600):
        o = w.observe()
        c, _ = mind.tick(o["ada"], a)
        assert twin.tick(o["ada"], b)[0] == c
        w.step({"ada": c, "tomas": life.scripts["tomas"].tick(o["tomas"], None)[0]})
    assert save_mind(twin) == save_mind(mind)


def test_a_job_is_left_to_whoever_promised_it_until_the_term():
    """By a goal that says so, or by counting on it; not for ever, and not when life is at stake."""
    from goals import Goals
    from mind import felt
    life = Village(0, seed=1).step(2)
    mind = life.minds["ada"]
    p, state = mind.sense(life.world.observe()["ada"], []), mind.state
    p["seen"]["roof"] = {**state["known"]["roof"], "minutes": 0, "kind": "worn roof", "state": {"sound": 0.3}}
    goal = {"aim": "a sound roof", "skill": "patch", "while": [{"thing": "roof", "state": "sound", "below": 0.6}], "pull": 0.4}
    waits = {**goal, "while": [*goal["while"], {"left_to": "tomas", "what": "mend your roof"}]}

    def go(g, counts=None, by=2000, set_at=0, health=0.0, matters=1, **m):
        x, now = Goals(), copy.copy(p)
        x.goals, x.set_at, x.clock = [g], set_at, 1000
        now["deficit"] = {**p["deficit"], "health": health}
        promise = {"with": "tomas", "kind": "promised me", "what": "mend your roof", "state": "open", "said": 500, "by": by, "counts": counts,
                   "needs": {"who": "tomas", "did": "mend", "target": "roof"}, **m}
        out = x.step({**state, "matters": [promise] * matters, "skills": {"patch": [{"if": [], "do": ["mend", "roof"]}]}}, now, None)
        return out["goals"][0]["step"] is None, felt(p["nature"], out, now["deficit"])["sound roof"] == 0

    assert go(waits) == (True, True)                                # it says so, whatever one thinks of them
    assert go(goal, counts=True) == (True, True)                    # a goal from before the promise rests as well
    assert go(goal, counts=True, set_at=700) == (False, False)      # one set since was chosen knowing of it, and the gut goes along
    assert go({**goal, "while": [{"thing": "roof", "state": "sound", "below": 0.2}]}, counts=True, set_at=700) == (True, True)        # only for when it gets worse
    assert go(goal, counts=False) == go(goal) == (False, False)
    assert go(waits, by=900) == go(waits, by=None) == go(waits, matters=0) == (False, False)      # past, without a term, or over
    assert go(waits, kind="promised by me") == (False, False)
    assert go(waits, needs=None) == (True, False)                   # nobody knows what act it is: only the goal waits
    assert go(goal, counts=True, health=0.9) == (False, False)      # and one sees to it oneself when life is at stake


def test_a_skill_that_only_puts_a_gift_away_does_not_see_to_that_job():
    from goals import sees_to
    from village import WITH_GIFTS
    mind = Village(0, seed=1).step(2).minds["ada"]
    for_it = lambda act: {n for n, rules in WITH_GIFTS.items() if sees_to(rules, act, mind.state["known"], mind.nature)}
    assert for_it(["store", "hearth"]) == {"fetch wood", "fetch wood at any hour"}
    assert for_it(["mend", "roof"]) == {"mend the roof"}
    assert for_it(["store", "larder"]) == {"gather food", "farm"}


def test_whoever_brings_one_something_takes_on_what_lacks_only_that():
    from goals import takes_on
    nature = Village(0, seed=1).minds["ada"].nature
    gift = lambda *what: takes_on({"who": "tomas", "did": "give", "target": "me", "what": list(what)}, nature)
    assert gift("wood") == [["store", "hearth"]] and gift("boards") == [["mend", "roof"]] and gift("food") == [["store", "larder"]] and gift("water") == []
    assert takes_on({"did": "mend", "target": "roof"}, nature) == [["mend", "roof"]] and takes_on({}, nature) == []


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
