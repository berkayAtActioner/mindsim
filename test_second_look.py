"""python test_second_look.py     (no network, no subscription use)"""
from models import FakeClaude, FakeJev, Models
from second_look import QUESTIONS, SecondLook
from second_look_check import ERRANDS, knows, put
from villager import Life

YES, NO = {"works": 0.9, "harm": 0.1, "wait": 0.5}, {"works": 0.05, "harm": 0.1, "wait": 0.9}


def life(answer, judge="jev", days=1):
    asked = []

    def reply(request):
        asked.append(request["state"])
        return answer(request["state"])
    x = Life(5, seed=5, comfort=True, second_look=judge, models=Models(cap=0, opus_cap=0, jev=FakeJev(reply)))
    return x.run(days), asked


def test_a_yes_changes_nothing():
    said_yes, asked = life(lambda f: YES)
    assert asked and said_yes.log == life(None, judge="nobody")[0].log


def test_a_no_turns_her_round_and_holds_for_a_while():
    x, asked = life(lambda f: NO if f["errand"].startswith("fish") else YES)
    assert any(f["errand"].startswith("fish") for f in asked)
    assert "fish" not in {r[5] for r in x.log["ada"]} and "fish" in {r[5] for r in life(lambda f: YES)[0].log["ada"]}
    held = [h for h in x.minds["ada"].module("second_look").history if not h["go"]]
    assert all(b["minute"] - a["minute"] >= SecondLook.HOLDS or a["now"] != b["now"] for a, b in zip(held, held[1:]))


def test_a_no_does_not_stop_her_from_eating_or_sleeping():
    x, asked = life(lambda f: NO, days=3)
    did = {r[5] for r in x.log["ada"]}
    assert x.living() and {"eat", "sleep"} <= did
    assert not any(f["errand"].startswith(("eat", "sleep", "light", "store")) for f in asked)


def test_harm_holds_back_only_what_can_wait():
    assert not SecondLook.weigh({"works": 0.9, "harm": 0.8, "wait": 0.8})
    assert SecondLook.weigh({"works": 0.9, "harm": 0.8, "wait": 0.1})


def test_both_leaves_the_lived_to_code_and_the_new_to_jev():
    look, facts = put(ERRANDS[1])
    look.ask = "both"
    assert not look.settled(*facts)                                     # new to her: Jev
    now = facts[3]
    look.tries[facts[0]] = [[0, now, True]] * 3
    assert look.settled(*facts) and look.judge(*facts)[0]               # lived often
    storm = {**now, "sky": "storm"}
    assert not look.settled(*facts[:3], storm)                          # one condition is new
    told = look.request(*facts)
    assert told["state"]["earlier_tries"]["in_conditions_like_these"] == "brought something 3 of 3 times"
    assert set(told["questions"]) == {"works", "harm", "needed"}
    look, facts = put(ERRANDS[4])
    look.ask = "both"
    assert look.settled(*facts) and not look.judge(*facts)[0]           # code sees the harm: no need to ask


def test_grave_harm_counts_unless_it_is_needed():
    assert not SecondLook.weigh({"works": 0.9, "harm": 0.7, "needed": 0.3})
    assert SecondLook.weigh({"works": 0.9, "harm": 0.7, "needed": 0.8})


def test_unsure_goes_up_to_sonnet_and_sure_does_not():
    asked = []

    def sonnet(request):
        asked.append(request["prompt"])
        return {"why": "no bite", "answer": "turn back"}

    def lived(works):
        x = Life(5, seed=5, comfort=True, second_look="steps", models=Models(cap=99, opus_cap=0, claude=FakeClaude(sonnet), jev=FakeJev(
            lambda r: {"works": works, "harm": 0.1, "needed": 0.5}))).run(1)
        return x, x.minds["ada"].module("second_look").history
    x, sure = lived(0.9)
    assert sure and all(h["go"] for h in sure) and not asked
    x, unsure = lived(0.5)
    assert asked and unsure and not any(h["go"] for h in unsure) and unsure[0]["why"]["why"] == "no bite"
    assert "0.5" not in asked[0] and "works" not in asked[0]            # it is not told what Jev thought
    assert not {"fish", "sow"} & {r[5] for r in x.log["ada"]}           # both are a walk away; wood where she stands is no errand


def test_letting_her_go_into_harm_wants_a_second_opinion():
    look = SecondLook("steps")
    assert look.unsure({"works": 0.9, "harm": 0.7, "needed": 0.9}) and not look.unsure({"works": 0.9, "harm": 0.3, "needed": 0.1})
    assert not look.unsure({"works": 0.1, "harm": 0.1, "needed": 0.9})  # a clear no is a no


def test_code_learns_from_like_conditions():
    look = SecondLook()
    storm, clear = {"sky": "storm", "season": "spring"}, {"sky": "clear", "season": "summer"}
    assert look.chance(("fish", "river"), storm) == 0.7
    look.tries["fish", "river"] = [[0, storm, False]] * 4
    assert look.chance(("fish", "river"), storm) < 0.3 < 0.4 < look.chance(("fish", "river"), clear)
    look.clock = 30 * 1440
    assert look.chance(("fish", "river"), storm) > 0.6          # forgotten: she will try again


def test_a_catch_is_told_from_no_catch():
    x, _ = life(None, judge="nobody", days=3)
    look = x.minds["ada"].module("second_look")
    assert look.empty == {"you caught nothing"}
    assert {good for _, _, good in look.tries["fish", "river"]} == {True, False}


def test_both_judges_are_told_the_same_and_it_is_plain_data():
    import json
    for e in ERRANDS:
        look, facts = put(e)
        told = json.dumps(look.facts(*facts))
        assert "should" not in told and e[4] in told        # what it is for, but not what is right
        look.judge(*facts)
    assert set(QUESTIONS) == set(knows({"state": {"errand": "fish", "now": ""}, "questions": QUESTIONS}))


def test_it_can_be_saved_while_a_question_is_out():
    x, _ = life(lambda f: YES, days=0)
    while not x.minds["ada"].module("second_look").asking:
        x.step(1)
    y = Life.restore(x.snapshot(), Models(cap=0, opus_cap=0, jev=FakeJev(lambda r: YES)))
    assert x.step(600).log == y.step(600).log


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
