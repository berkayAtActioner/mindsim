"""python test_unease.py     (no network, no subscription use)"""
import json
import sys

from models import FakeClaude, FakeJev, Models
from sim import Sim
from unease import QUESTIONS, Unease, compose
from unease_check import GOOD, _changed, by_rule, sheet_of
from villager import GOALS, Life
from fake_planner import as_answer

CALM = {"wrong": 0.1, "fruitless": 0.1, "unused": 0.1, "worse": 0.1}


def life(days=2, jev=CALM, trouble=True, ask="steps", seen=None, **more):
    """`seen` collects what Sonnet was asked."""
    def sonnet(r):
        if "trouble" in r["schema"]["properties"]:
            if seen is not None:
                seen.append(r)
            return {"why": "w", "trouble": trouble, "what": "you fish where there is no fish." if trouble else "", "instead": "go elsewhere." if trouble else ""}
        return {**as_answer(GOALS), "expect": []}
    x = Life(5, seed=5, plans=True, comfort=True, unease=ask, models=Models(cap=99, opus_cap=9, claude=FakeClaude(sonnet), jev=FakeJev(lambda r: jev)), **more)
    return x.run(days)


def module(x, name="unease"):
    return x.minds["ada"].module(name)


def test_calm_lets_the_day_pass():
    seen = []
    x = life(3, seen=seen)
    looks = module(x).history
    assert len(looks) >= 5 and not seen and not module(x).noticed
    assert all(b["minute"] - a["minute"] >= Unease.EVERY for a, b in zip(looks, looks[1:]))
    same = Life(5, seed=5, plans=True, comfort=True, models=Models(cap=99, opus_cap=9, claude=FakeClaude(lambda r: {**as_answer(GOALS), "expect": []}))).run(3)
    assert x.log == same.log                        # looking changes nothing


def test_what_is_noticed_reaches_the_plans_in_its_own_words_and_then_it_is_quiet():
    seen = []
    x = life(3, {**CALM, "wrong": 0.4}, seen=seen)
    noticed, plans = module(x).noticed, module(x, "planning").history
    assert noticed and any("you noticed: you fish where there is no fish. What might help: go elsewhere." in h["reason"] for h in plans)
    assert all(b["minute"] - a["minute"] >= Unease.REST for a, b in zip(noticed, noticed[1:]))
    y = life(8, {**CALM, "wrong": 0.4})
    assert len(module(y).noticed) <= 5              # it does not nag
    assert "0.4" not in json.dumps(json.loads(seen[0]["prompt"])["noticed_before"]) and "wrong" not in seen[0]["prompt"]
    assert "you fish where there is no fish" in seen[1]["prompt"]       # it knows what it noticed before


def test_any_strong_sign_wakes_the_closer_look_and_all_is_well_makes_it_wait_longer():
    assert Unease.wakes({**CALM, "worse": 0.6}) and Unease.wakes({**CALM, "wrong": 0.3}) and not Unease.wakes({**CALM, "unused": 0.5})
    x = life(5, {**CALM, "unused": 0.9}, trouble=False)
    gaps = [b["minute"] - a["minute"] for a, b in zip(module(x).history, module(x).history[1:])]
    assert not module(x).noticed and gaps[-1] >= 1440 > gaps[0]


def test_the_sheet_says_what_came_of_it():
    s = Sim(0, brake=True, beliefs=True)
    s.minds["ada"].modules.append(Unease("nobody"))
    s.run(3)
    s.world.place("orchard").food = 0.0
    s.run(0.6)
    sheet = sheet_of(s)
    lately = " | ".join(sheet["in_the_last_6_hours"])
    assert "eat, orchard" in lately and "food no better" in lately      # the world only said "you finished"
    assert "something hurt you, at thornbush" in lately
    assert by_rule(sheet) and set(sheet) > set(compose([], [], "", {}, {}, [], [], []))
    worked = {x.split(":")[0]: x for x in sheet["how_each_thing_has_worked_in_the_last_4_days"]}
    assert "nothing the last" in worked["eat, orchard"] and "food up 1" in worked["eat, orchard"]       # it used to, and when it stopped
    assert "health down 3" in worked["eat, thornbush"] and "nothing the last" not in worked["eat, thornbush"]
    json.dumps(sheet)


def test_in_a_famine_it_leads_to_thought_and_thought_knows_what_worked():
    asked = []

    def claude(r):
        if "trouble" in r["schema"]["properties"]:
            return {"why": "", "trouble": True, "what": "the orchard no longer feeds you.", "instead": "rest more."}
        asked.append(r)
        return {"thought": "", "leanings": [], "hours": 24, "rules": GOOD, "take_back": []}
    s = Sim(0, brake=True, beliefs=True, rules=True, unease="steps", models=Models(cap=9, opus_cap=9, claude=FakeClaude(claude), jev=FakeJev(_changed)))
    s.run(3)
    assert not asked                                                    # nothing was wrong
    s.world.place("orchard").food = 0.0
    s.run(1.5)
    assert "you noticed: the orchard no longer feeds you. What might help: rest more." in asked[0]["prompt"]
    assert "- eat, orchard: brought something" in asked[0]["prompt"] and "nothing the last" in asked[0]["prompt"]
    assert len(s.minds["ada"].module("rules").rules) == 4
    assert {h["tier"] for h in s.minds["ada"].module("deliberation").history[:1]} == {"sonnet"}


def hungry(jev=CALM, days=1.5):
    """The toy famine with advice that walks her away from the only food left."""
    prompts, sheets = [], []

    def claude(r):
        if "trouble" in r["schema"]["properties"]:
            sheets.append(r)
            return {"why": "", "trouble": True, "what": "the orchard no longer feeds you.", "instead": "look elsewhere."}
        prompts.append(r["prompt"])
        return {"thought": "", "leanings": [{"when_low": "always", "place": "wander", "lean": 1}, {"when_low": "always", "place": "thornbush", "lean": -1}], "hours": 24, "rules": [], "take_back": []}
    s = Sim(0, brake=True, beliefs=True, rules=True, unease="steps", models=Models(cap=99, opus_cap=99, claude=FakeClaude(claude), jev=FakeJev(jev if callable(jev) else lambda r: jev)))
    s.run(3)
    s.world.place("orchard").food = 0.0
    s.run(days)
    return s, prompts, sheets


def test_the_quiet_ends_when_a_need_falls_far():
    s, _, sheets = hungry(_changed)
    looks = module(s).history
    gaps = [b["minute"] - a["minute"] for a, b in zip(looks, looks[1:]) if a["trouble"]]
    assert gaps and min(gaps) < Unease.REST
    early = [r for r in sheets if "why_look_now" in r["prompt"]]
    assert early and "food fell from" in early[0]["prompt"] and "out of turn" in early[0]["system"]
    assert all("out of turn" not in r["system"] for r in sheets if r not in early)


def test_danger_leads_to_thought_even_if_the_check_sees_nothing():
    s, prompts, sheets = hungry(CALM, 4)
    assert not sheets and any("Why you stopped to think: danger: food very low" in p for p in prompts)


def test_it_knows_what_walking_costs_and_what_looking_about_showed():
    s, prompts, _ = hungry(_changed, 0.8)            # by then she has starved for some hours
    sheet = sheet_of(s)
    hour = {x.split(":")[0]: x for x in sheet["what_an_hour_of_each_means_for_the_body"]}
    assert "food down 9" in hour["walking"] and "food down 3" in hour["sleep"] and "rest up" in hour["sleep"]      # world.py: 9.25 and 3.1
    assert "health down 10" in hour["any hour with food at 0"]                                                        # world.py: 9.6
    assert "the last new thing came in sight" in sheet["looking_about"][0]
    assert any("walking: " in p and "looking about for something new" in p for p in prompts)                         # whoever thinks is told too
    late = Unease("nobody")
    late.clock, late.met, late.strolls = 9000, {"pond": [1000, True]}, [[8900, 200]]
    assert "nothing came in sight that was not known before; the last new thing came in sight 5.6 days ago" in late.looking_about()[0]


def test_what_failed_long_ago_is_not_untried():
    u = Unease("nobody")
    u.oldest, u.clock = {"eat, orchard": [1440, 5, False, {"food": 0.0}]}, 9 * 1440
    assert any("eat, orchard" in x and "8.0 days ago" in x and "nothing" in x for x in u.record())


def test_it_survives_being_stored():
    x = life(2, {**CALM, "wrong": 0.9})
    y = Life.restore(json.loads(json.dumps(x.snapshot())), x.models)
    assert module(y).noticed == module(x).noticed and sheet_of(y) == sheet_of(x)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
    sys.exit(0)
