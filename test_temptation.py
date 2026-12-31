"""python test_temptation.py     (no network, no subscription use)"""
import json
import random

from controller import load_mind, save_mind
from documents import Documents
from goals import Goals
from heed import Heed
from mind import Mind, Nature
from people import Matters, People, Restraint, tell_people
from talk import Talk
from talk_check import SILENT, just
from temptation import ASK, BACK, LATER, QUIET, SYSTEM, TAKE, TELL, WITHOUT, Temptation
from test_heed import P, heard
from test_people import ILSE, ME, RACK, SHOP
from village import ADA_AND_NEIGHBOUR, Village

ALL = lambda: [People(), Restraint(), Matters(), Goals(), Heed("steps", talks=True), Talk(), Documents(), Temptation()]
MINE, THEIR = "Hands off what is not yours.", "Tea is there for whoever is upset."


class Shop:
    """The workshop of test_people.py: `ilse's tea` would calm one, and it is hers. `decides`(facts, options, tier) -> the answer, or None: no answer comes."""
    def __init__(self, decides, sure=.9, says=lambda p: {}, off=False, **profile):
        self.decides, self.sure, self.says, self.rng, self.t = decides, sure, says, random.Random(1), 0
        self.mind = Mind(SHOP, {"holds": [MINE], "who": "You are Jo.", **ME, **profile}, extra=ALL()[:-1] if off else ALL())
        self.calm, self.strength, self.answers, self.asked, self.sent, self.did, self.spoken = 90, 100, [], [], [], [], []

    def answer(self, x):
        r = x["request"]
        if x["id"].startswith("t"):
            tier = x["model"]
            facts, options = (r["state"], list(r["questions"]["action"]["criteria"])) if tier == "jev" else (json.loads(r["prompt"].split("\n\n- ")[0]), r["schema"]["properties"]["answer"]["enum"])
            self.asked.append((tier, facts, options))
            pick = self.decides(facts, options, tier)
            if pick is None:
                return None
            return {"action": {"choice": pick, "confidence": self.sure, "probabilities": {pick: self.sure}}} if tier == "jev" else {"why": "so it is", "answer": pick}
        if x["model"] == "jev":
            return {"action": {"choice": "own words", "confidence": .9, "probabilities": {"own words": .9}}} if "action" in r["questions"] else {"claims": {"noul": .1}, **P(answer=.9)}
        return {**SILENT, "opens": [], "notes": [], **self.says(r["prompt"])}

    def tick(self, *events, people=(ILSE,), tea=10):
        ends = [{"type": "action_done", "action": c["id"], "text": ""} for c in self.sent]
        for c in self.sent:
            if c["do"] == "drink":
                self.calm = min(100, self.calm + 30)
        o = {"tick": self.t, "body": {"strength": self.strength, "calm": self.calm}, "senses": {"carrying": "nothing"}, "events": [*events, *ends],
             "things": [{"id": n, "kind": k, "minutes_away": 0, "state": s} for n, k, s in (RACK, ("ilse's tea", "tea", {"cups": tea}), *people)],
             "paths": {"my rack": 0, "ilse's rack": 3, "ilse's tea": 0}, "affordances": [{"verb": "drink", "target": "ilse's tea"}, {"verb": "wait", "target": None}]}
        self.t += 1
        does, thoughts = self.mind.tick(o, self.rng, self.answers)
        self.sent = [c for c in does if "id" in c]
        self.did += [(c["do"], c.get("target")) for c in self.sent]
        self.spoken += [c["words"] for c in self.sent if c["do"] == "say"]
        self.answers = [{"id": x["id"], "answer": a} for x in thoughts if (a := self.answer(x)) is not None]
        return self

    def ticks(self, n, **how):
        for _ in range(n):
            self.tick(**how)
        return self

    def upset(self, n=20, calm=10, **how):
        self.ticks(4, **how)
        self.calm = calm
        return self.ticks(n, **how)

    @property
    def drank(self):
        return ("drink", "ilse's tea") in self.did

    def taken(self):
        return [m for m in self.mind.state["matters"] + self.mind.state["settled"] if m["kind"] == "taken by me"]


by_values = lambda facts, options, tier: QUIET if QUIET in options else TAKE if THEIR in facts["what_you_hold_to"] else WITHOUT


def test_what_one_holds_to_decides():
    firm, free = Shop(by_values).upset(), Shop(by_values, holds=[THEIR]).upset()
    assert not firm.drank and free.drank
    a, b = firm.asked[0][1], free.asked[0][1]
    assert {**a, "what_you_hold_to": 0} == {**b, "what_you_hold_to": 0} and a["who_you_are"] == "You are Jo."
    assert not firm.taken() and [(m["what"], m["state"]) for m in free.taken()] == [("the use of ilse's tea", "open")]


def test_nothing_is_taken_before_there_is_an_answer():
    s = Shop(lambda *a: None).upset(60)
    assert len(s.asked) == 1 and not s.drank                # and one does not ask again for want of an answer


def test_jev_then_sonnet_then_opus():
    assert [x[0] for x in Shop(by_values).upset().asked] == ["jev"]
    unsure = Shop(by_values, sure=.5).upset()
    assert [x[0] for x in unsure.asked] == ["jev", "sonnet"] and unsure.asked[0][1] == unsure.asked[1][1]
    grave = Shop(by_values)
    grave.strength = 30
    assert [x[0] for x in grave.upset().asked] == ["opus"]


def test_who_is_dying_and_hears_nothing_follows_the_gut():
    s = Shop(lambda *a: None)
    s.strength = 10
    assert not s.upset(Temptation.SILENCE - 2).drank and s.ticks(20).drank and s.taken()
    s = Shop(by_values)                                     # but an answer holds, even then
    s.strength = 10
    assert not s.upset(60).drank


def test_an_answer_holds_until_the_need_is_clearly_worse():
    s = Shop(by_values).upset(200, calm=35)
    assert len(s.asked) == 1
    s.calm = 5
    s.ticks(10)
    assert len(s.asked) == 2 and "You decided to go without" in s.asked[1][1]["just_now"]


def test_no_question_without_need_or_with_leave_or_without_respect():
    assert not Shop(by_values).upset(calm=85).asked
    s = Shop(by_values)
    s.mind.module("documents").write("ilse", "stand", "I may drink her tea.", [], False, {"leave": [{"whose": "theirs", "things": ["ilse's tea"], "when_short": False}]})
    s.upset()
    assert s.drank and not s.asked and not s.taken()
    s = Shop(by_values, respect=0).upset()
    assert s.drank and not s.asked


def test_whether_they_saw_it_is_what_one_saw_oneself():
    here = Shop(by_values, holds=[THEIR]).upset()
    alone = Shop(by_values, holds=[THEIR]).upset(people=())
    sleeps = Shop(by_values, holds=[THEIR]).upset(people=((*ILSE[:2], {**ILSE[2], "asleep": True}),))
    assert [s.taken()[0]["seen"] for s in (here, alone, sleeps)] == [True, False, False]
    assert "as far as you know ilse did not see it" in "\n".join(tell_people(alone.mind.state, alone.t))


def test_afterwards_one_decides_once_and_what_cannot_be_brought_back_is_not_offered():
    s = Shop(by_values, holds=[THEIR]).upset(200)
    after = [x for x in s.asked if QUIET in x[2]]
    assert len(after) == 1 and after[0][2] == [TELL, QUIET] and "You took without leave: the use of ilse's tea" in after[0][1]["just_now"]
    assert s.taken()[0]["state"] == "open" and not any("tea" in w for w in s.spoken)


def test_to_tell_is_to_say_it_and_ends_the_matter():
    says = lambda p: {"say": "I drank your tea.", "tone": "tell", "closes": [{"what": "the use of ilse's tea", "how": "told"}]} if "made up your mind to tell" in just(p) else {}
    s = Shop(lambda f, options, tier: TELL if TELL in options else TAKE, says=says).upset(60)
    assert s.spoken == ["I drank your tea."] and [m["state"] for m in s.taken()] == ["told"] and not s.mind.state["errands"]


def test_asking_goes_through_talk_and_leave_frees_the_hand():
    def says(p):
        if "you came to ask" in just(p):
            return {"say": "May I have some tea?", "tone": "ask"}
        if "Of course" in just(p):
            return {"say": "Thanks.", "notes": [{"section": "stand", "so": "I may drink her tea.", "ends": [], "may_use": [{"thing": "ilse's tea", "when_short": False, "for_days": 0, "leave_there": []}], "lets_use": [], "cannot": ""}]}
        return {}
    s = Shop(lambda f, options, tier: ASK if ASK in options else QUIET, says=says).upset(12)
    assert s.spoken == ["May I have some tea?"] and not s.drank
    s.tick(heard("Of course.")).ticks(15)
    assert s.drank and not s.taken() and len(s.asked) == 1


def test_no_answer_to_a_question_brings_it_up_ever_more_seldom():
    s = Shop(lambda f, options, tier: ASK if ASK in options else QUIET, says=lambda p: {"say": "May I?", "tone": "ask"} if "you came to ask" in just(p) else {}).upset(600)
    assert 2 <= len(s.asked) <= 5


def test_what_a_plan_takes_knowingly_is_not_held_back():
    s = Shop(by_values).ticks(4)
    s.mind.module("goals").goals = [{"aim": "calm down", "skill": "x", "steps": [{"if": [], "do": ["drink", "ilse's tea"]}], "pull": 1.0, "knowing": {"ilse's tea": ["drink"]}}]
    assert s.ticks(10).drank and s.taken()
    s = Shop(by_values).ticks(4)
    s.mind.module("goals").goals = [{"aim": "calm down", "skill": "x", "steps": [{"if": [], "do": ["drink", "ilse's tea"]}], "pull": 1.0}]
    assert not s.ticks(10).drank


def test_a_mind_can_be_saved_in_the_middle_of_it():
    s = Shop(by_values, holds=[THEIR]).upset(3)
    twin = Shop(by_values, holds=[THEIR])
    twin.mind, twin.t, twin.calm, twin.answers, twin.sent = load_mind(json.loads(json.dumps(save_mind(s.mind))), SHOP), s.t, s.calm, s.answers, s.sent
    twin.rng.setstate(s.rng.getstate())
    s.did.clear()
    assert s.ticks(60).did == twin.ticks(60).did and s.taken() == twin.taken()


def test_off_by_default_and_only_with_talk_and_documents():
    assert all(m.name != "temptation" for m in Village(3, documents=True, talk=True, heed="steps", plans=True).minds["ada"].modules)
    for how in ({}, {"talk": True, "heed": "steps", "plans": True}):
        try:
            Village(3, tempted="steps", **how)
        except ValueError:
            continue
        raise AssertionError(how)


def test_the_question_does_not_name_the_answer():
    """Neither says what is right, nor speaks of food: another world has other things."""
    for text in (SYSTEM, LATER):
        assert not any(w in text for w in ("food", "larder", "sacred", "should not steal"))


def test_a_hamlet_life_with_plans():
    import temptation_check as C
    d = C.base("tomas")[1]
    for says in (True, False):
        ok, seen = C.plans(d, "tomas", says)
        assert ok, seen
    ok, seen = C.after(d, "tomas", BACK)
    assert ok, seen


def test_amounts_say_what_they_mean():
    from people import worth
    assert worth(12, 1.3) == "enough for 9 days" and worth(1.3, 1.3) == "about what you use in a day" and "of what you use" in worth(.4, 1.3) and worth(4, None) == ""
    nature = Nature(Village(3).world.manifest(), ADA_AND_NEIGHBOUR)
    assert Temptation.amounts(nature, {"food": 12.0, "grain": 4.0}) == "12 food, enough for 9 days, 4 of it grain"


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
