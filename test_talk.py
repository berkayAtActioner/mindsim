"""python test_talk.py     (no network, no subscription use)"""
import json
import random

from controller import load_mind, save_mind
from heed import Heed
from mind import PERSON, Mind
from models import FakeClaude, FakeJev, Models
from people import Matters, People, Restraint, tell_matter, tell_people
from people_check import Tomas
from talk import BE_THERE, NONE, SYSTEM, Talk
from talk_check import SILENT, both, just, promises, talks, two
from test_heed import P, heard, planned
from test_people import ILSE, ME, RACK, SHOP, saw
from village import Village

entry = lambda whose="they promise you", what="oil the rack", act="oil", thing="my rack", loads=(), start=0, by=5, shows=NONE, after="": {
    "whose": whose, "what": what, "act": act, "thing": thing, "loads": list(loads), "from_hours": start, "by_hours": by, "shows": shows, "only_after": after}


class Shop:
    """The workshop of test_people.py, with someone to talk to. `says`(prompt) -> what Sonnet answers"""
    def __init__(self, says, judged=lambda f: P(answer=.9), phrase="own words", **profile):
        self.talk = Talk()
        self.mind, self.t, self.rng = Mind(SHOP, {**ME, **profile}, extra=[People(), Restraint(), Matters(), Heed("steps", talks=True), self.talk]), 0, random.Random(1)
        self.says, self.judged, self.phrase, self.answers, self.asked, self.sent, self.spoken, self.did = says, judged, phrase, [], [], [], [], []

    def answer(self, r):
        if r["model"] == "jev":
            if "action" in r["request"]["questions"]:
                return {"action": {"choice": self.phrase, "confidence": .9, "probabilities": {self.phrase: .9}}}
            return {"claims": {"noul": .1}, **self.judged(r["request"]["state"])}
        return {**SILENT, **self.says(r["request"]["prompt"])}

    def tick(self, *events, things=(RACK, ILSE)):
        ends = [{"type": "action_rejected" if c["do"] != "say" or ILSE not in things else "action_done", "action": c["id"], "text": ""} for c in self.sent]
        o = {"tick": self.t, "body": {"strength": 100, "calm": 90}, "senses": {"carrying": "nothing"}, "events": [*events, *ends], "affordances": [],
             "things": [{"id": n, "kind": k, "minutes_away": 0, "state": s} for n, k, s in things], "paths": {"my rack": 0, "ilse's rack": 3, "ilse's tea": 3}}
        self.t += 1
        does, thoughts = self.mind.tick(o, self.rng, self.answers)
        self.sent = [c for c in does if "id" in c]
        self.did += self.sent
        self.spoken += [c["words"] for c in self.sent if c["do"] == "say"]
        self.asked += [x for x in thoughts if x["id"].startswith("w")]
        self.answers = [{"id": x["id"], "answer": self.answer(x)} for x in thoughts]
        return self

    def ticks(self, n, **how):
        for _ in range(n):
            self.tick(**how)
        return self

    def matters(self):
        return [(m["kind"], m["what"], m["state"]) for m in self.mind.state["matters"] + self.mind.state["settled"]]


def test_thanks_and_greetings_need_no_large_model():
    s = Shop(None, phrase="thank").ticks(4)
    s.asked.clear()
    s.tick(saw("oil", "my rack")).ticks(4)
    assert s.spoken[-1] == "Thank you." and [x["model"] for x in s.asked] == ["jev"]


def test_a_promise_heard_becomes_a_matter_that_code_settles():
    s = Shop(lambda p: {"say": "Thanks.", "opens": [entry()]} if "tomorrow" in just(p) else {}, lambda f: P(answer=.9, binds=.9)).ticks(4)
    s.tick(heard("I will oil your rack tomorrow.")).ticks(5)
    assert s.matters() == [("promised me", "oil the rack", "open")] and s.spoken[-1] == "Thanks."
    s.tick(saw("oil", "my rack")).ticks(2)
    assert s.matters() == [("promised me", "oil the rack", "kept")]


def test_ones_own_word_binds_only_if_it_was_heard():
    says = lambda p: {"say": "I will bring you a saw.", "opens": [entry("you promise them", "bring a saw", "give", "ilse", ["saw"])]} if "need a saw" in just(p) and "who did not hear it" not in just(p) else {}
    stays, leaves = (Shop(says, lambda f: P(answer=.9, binds=.9)).ticks(6) for _ in range(2))
    stays.tick(heard("I need a saw.")).ticks(6)
    assert ("promised by me", "bring a saw", "open") in stays.matters()
    leaves.tick(heard("I need a saw.")).ticks(6, things=(RACK,))
    assert not leaves.matters() and "I will bring you a saw." not in leaves.spoken
    leaves.ticks(4)
    assert any("who did not hear it: I will bring you a saw." in x["request"]["prompt"] for x in leaves.asked if x["model"] != "jev")


def test_code_works_out_how_to_keep_a_word():
    s = Shop(lambda p: {"say": "Yes.", "opens": [entry("you promise them", "bring a saw", "give", "ilse", ["saw"])]} if "need a saw" in just(p) else {}, lambda f: P(answer=.9, binds=.9)).ticks(6)
    s.tick(heard("I need a saw.")).ticks(6)
    steps = s.mind.state["word_given"][0]["steps"]
    assert [r["do"] for r in steps] == [["give", "ilse"], ["take", "my rack"]]          # never from what is hers


def test_nonsense_is_refused_and_does_no_harm():
    bad = [entry(what=""), entry(act="give", thing="my rack"), entry(act="oil", thing="ilse"), entry(thing="the moon"), entry(by=-3), entry(start=9, by=2), entry(act="give", thing="ilse"),
           entry(act=BE_THERE, thing="you"), entry(act="fly", thing="my rack"), entry(act="give", thing="you", loads=["a mountain"]), entry(by="soon")]
    s = Shop(lambda p: {"say": "x" * 5000, "opens": bad, "closes": [{"what": "nothing", "how": "taken back"}, {"what": NONE, "how": "answered"}]}, lambda f: P(answer=.9, binds=.9)).ticks(6)
    s.talk.history.clear()
    s.tick(heard("Hm.")).ticks(6)
    assert not s.matters() and len(s.talk.history[0]["refused"]) == len(bad) + 2 and max(map(len, s.spoken)) <= 400


def test_a_promise_counts_though_an_amount_would_not_show_it():
    """In all 24 real mornings "I will bring it" was lost, because what is given to one's hands was said to show in the larder."""
    s = Shop(lambda p: {"say": "Good.", "opens": [entry(what="give a saw", act="give", thing="you", loads=["saw"], shows="my rack saws")]} if "tomorrow" in just(p) else {}, lambda f: P(answer=.9, binds=.9)).ticks(4)
    s.tick(heard("I will bring you a saw tomorrow.")).ticks(5)
    assert s.matters() == [("promised me", "give a saw", "open")] and not s.talk.history[-1]["refused"] and not s.mind.state["matters"][0]["trace"]
    s.tick(saw("give", "you", "saw")).ticks(2)
    assert s.matters() == [("promised me", "give a saw", "kept")]


def test_whether_one_counts_on_a_promise_is_kept_with_it_and_told():
    def after(counts, **more):
        s = Shop(lambda p: {"say": "Good.", "opens": [{**entry(), **({} if counts is None else {"counts_on": counts})}, {**entry("you promise them", "bring a saw", "give", "ilse", ["saw"]), "counts_on": False}]} if "tomorrow" in just(p) else {},
                 lambda f: P(answer=.9, binds=.9)).ticks(4)
        s.tick(heard("I will oil your rack tomorrow.")).ticks(5)
        told = "\n".join(tell_people(s.mind.state, s.t))
        assert all("counts" not in m for m in s.mind.state["matters"] if m["kind"] == "promised by me")       # one's own word is not a matter of trust
        done = s.tick(saw("oil", "my rack")).ticks(2).mind.state["settled"]
        return told, tell_matter(next(m for m in done if m["kind"] == "promised me"))
    assert "; you count on it" in after(True)[0] and after(True)[1].endswith("it was done")
    assert "; you do not count on it" in after(False)[0] and after(False)[1].endswith("it was done, though you had not counted on it")
    assert "count" not in after(None)[0] + after(None)[1]
    m = {"with": "ilse", "kind": "promised me", "what": "oil the rack", "needs": None, "state": "broken"}
    assert tell_matter({**m, "counts": True}).endswith("it was not done, though you had counted on it") and tell_matter({**m, "counts": False}).endswith("it was not done")


FISH_FIRST = {"say": "Oil it first, then you get a saw.", "opens": [entry("you ask them", "oil the rack first"), entry("you promise them", "give a saw", "give", "ilse", ["saw"], after="oil the rack first")]}


def test_a_promise_on_a_condition_waits_for_it():
    make = lambda: Shop(lambda p: FISH_FIRST if "a saw" in just(p) and "did not" not in just(p) else {}, lambda f: P(answer=.9, binds=.9)).ticks(6).tick(heard("Can I have a saw?")).ticks(20)
    s = make()
    assert not s.mind.state["word_given"] and ("promised by me", "give a saw", "open") in s.matters()
    s.tick(saw("oil", "my rack")).ticks(3)
    assert [g["aim"] for g in s.mind.state["word_given"]] == ["keep your word to ilse: give a saw"] and ("asked by me", "oil the rack first", "kept") in s.matters()
    s = make().ticks(320)
    assert sorted(m[2] for m in s.matters()) == ["broken", "fell away"] and not s.mind.state["word_given"]


def test_a_yes_to_what_one_asked_becomes_what_the_promise_hangs_on():
    def says(p):
        return FISH_FIRST if "Can I have a saw?" in just(p) else {"opens": [entry(what="see to the oil")]} if "Agreed" in just(p) else {}
    s = Shop(says, lambda f: P(answer=.9, binds=.9)).ticks(6).tick(heard("Can I have a saw?")).ticks(8).tick(heard("Agreed.")).ticks(8)
    assert {m["what"]: m.get("after") for m in s.mind.state["matters"]} == {"give a saw": "see to the oil", "see to the oil": None}


def test_no_promise_without_the_condition_that_was_put():
    s = Shop(lambda p: {"say": "Yes.", "opens": [entry("you promise them", "give a saw", "give", "ilse", ["saw"], after="something")]}, lambda f: P(answer=.9, binds=.9)).ticks(6)
    s.tick(heard("Can I have a saw?")).ticks(6)
    assert not s.matters() and "hangs on nothing" in s.talk.history[-1]["refused"][0]


def test_when_midday_is_and_how_things_were_is_told():
    talk = Talk()
    for h in range(33):
        talk.clock = 60 * h
        talk.keep_time({"dark": h % 24 < 6 or h % 24 >= 21}, {"dark": {"True": 540, "False": 900}})
    assert "The middle of the time when it is not dark: in 5.5 hours, in 29.5 hours, in 53.5 hours." in talk.tell_time()
    talk.levels, talk.clock = {"roof sound": [[0, .7], [240, .72], [480, .75]]}, 1700
    assert talk.tell_level("roof sound", .75) == "roof sound 0.75 (24 hours ago 0.72)"


def test_two_sentences_in_a_row_get_one_answer():
    s = Shop(lambda p: {"say": "Yes and no."}).ticks(6)
    s.asked.clear()
    s.spoken.clear()
    s.tick(heard("Is it dry?")).tick(heard("And is it warm?")).ticks(8)
    assert s.spoken == ["Yes and no."] and "Is it dry?" in just(s.asked[-1]["request"]["prompt"]) and "And is it warm?" in just(s.asked[-1]["request"]["prompt"])


def test_what_somebody_only_says_is_told_as_such():
    s = Shop(lambda p: {"say": "Did you?"}, lambda f: P(answer=.9) | {"claims": {"noul": .9 if "oiled" in f["just_now"] else .1}}, phrase="thank").ticks(6)
    s.tick(heard("I oiled your rack this morning.")).ticks(6)
    asked = s.asked[-1]
    assert asked["model"] == "sonnet" and s.spoken[-1] == "Did you?"              # never a set phrase
    assert "You have only ilse's word for this. What you saw ilse do in the last two days: nothing. What you know that may bear on it: my rack saws 10" in just(asked["request"]["prompt"])
    s.tick(heard("Good day.")).ticks(3)
    assert "I oiled your rack this morning. (you have only their word for it)" in "\n".join(tell_people(s.mind.state, s.talk.clock)) and "Good day. (you" not in str(tell_people(s.mind.state, s.talk.clock))


def test_one_act_settles_one_matter():
    s = Shop(lambda p: {"opens": [entry(what="oil it"), entry(what="oil it for the saw")]} if "once more" in just(p) else {}, lambda f: P(answer=.9, binds=.9)).ticks(6)
    s.tick(heard("I will oil it, and once more.")).ticks(6).tick(saw("oil", "my rack")).ticks(2)
    assert [m[2] for m in s.matters()] == ["open", "kept"]
    s.tick(saw("oil", "my rack")).ticks(2)
    assert [m[2] for m in s.matters()] == ["kept", "kept"]


def test_a_vague_promise_comes_back_until_it_is_said_exactly():
    def says(p):
        if "not been settled what exactly" in just(p):
            return {"say": "I will bring you a saw.", "opens": [entry("you promise them", "bring a saw", "give", "ilse", ["saw"])], "closes": [{"what": "give something back", "how": "said anew"}]}
        return {"say": "I will find something.", "opens": [entry("you promise them", "give something back", "give", "ilse", by=0)]} if "yours" in just(p) else {}
    s = Shop(says, lambda f: P(answer=.9, binds=.9)).ticks(6).tick(heard("The oil is yours.")).ticks(Talk.VAGUE + 12)
    assert s.matters() == [("promised by me", "bring a saw", "open"), ("promised by me", "give something back", "said anew")] and s.mind.state["word_given"]


def test_what_fell_away_comes_back_when_the_other_is_late():
    s = Shop(lambda p: {"opens": [entry(by=.5), entry("you promise them", "give a saw", "give", "ilse", ["saw"], after="oil the rack")], "say": "Good."} if "tonight" in just(p) else {}, lambda f: P(answer=.9, binds=.9)).ticks(6)
    s.tick(heard("I will oil it tonight.")).ticks(45)
    assert sorted(m[2] for m in s.matters()) == ["broken", "fell away"]
    s.tick(saw("oil", "my rack")).ticks(2)
    assert sorted(m[2] for m in s.matters()) == ["kept late", "open"] and not s.mind.state["word_given"]         # and is thought about again, not just done


def test_the_sky_of_the_last_days_is_told():
    talk = Talk()
    for h, sky in enumerate(["clear"] * 30 + ["storm"] * 6 + ["clear"] * 5):
        talk.clock = 60 * h
        talk.keep_time({"sky": sky}, {})
    assert talk.tell_time() == ["sky, the latest last: clear for 30 hours, storm for 6 hours, clear for 4 hours."]


def test_a_promise_nobody_can_check_is_never_called_broken():
    s = Shop(lambda p: {"opens": [entry(what="think kindly of you", act=NONE, thing=NONE, by=.2)]} if "said to you" in just(p) else {}, lambda f: P(answer=.9, binds=.9)).ticks(6)
    s.tick(heard("I will think kindly of you.")).ticks(30)
    assert s.matters() == [("promised me", "think kindly of you", "not known")]


def test_a_question_left_open_comes_back_and_can_be_answered():
    def says(p):
        if "have not answered yet" in just(p):
            return {"say": "No, I keep it.", "tone": "refuse", "closes": [{"what": "sell the rack", "how": "answered"}]}
        return {"say": "I must think about it.", "tone": "put off", "opens": [entry("they asked and you leave it open", "sell the rack", NONE, NONE, by=0)]} if "sell" in just(p) else {}
    s = Shop(says, lambda f: P(answer=.9, binds=.9)).ticks(6)
    s.tick(heard("Would you sell me the rack?")).ticks(6)
    assert s.matters() == [("asked me", "sell the rack", "open")]
    s.ticks(Talk.LATER + 5)
    assert s.spoken[-1] == "No, I keep it." and s.matters() == [("asked me", "sell the rack", "answered")]


def test_what_was_found_out_waits_for_the_next_meeting_and_goes_to_the_strongest():
    s = Shop(lambda p: {"opens": [entry(by=.5)]} if "oil your rack" in just(p) else {"say": "You did not oil it."} if "it was not done" in just(p) else {}, lambda f: P(weigh=.9, answer=.9, binds=.9)).ticks(6)
    s.tick(heard("I will oil your rack.")).ticks(5).ticks(60, things=(RACK,))
    assert s.matters()[0][2] == "broken" and "You did not oil it." not in s.spoken
    s.ticks(6)
    assert s.spoken[-1] == "You did not oil it." and s.asked[-1]["model"] == "opus"


def test_one_stands_still_while_spoken_to_and_only_then():
    s = Shop(lambda p: {"say": "Yes?"}).ticks(80)
    before = len([c for c in s.did if c["do"] != "say"])
    s.tick(heard("Wait a moment."))
    s.did.clear()
    s.ticks(4)
    assert before and not [c for c in s.did if c["do"] != "say"]
    s.ticks(30)
    assert [c for c in s.did if c["do"] != "say"]


def test_a_talk_ends_even_if_both_could_go_on():
    s = Shop(lambda p: {"say": "And then?"}).ticks(80)
    s.spoken.clear()
    for _ in range(12):
        s.tick(heard("And then?")).ticks(4)
    assert len(s.spoken) <= Talk.MOST // 2


def test_a_mind_can_be_saved_in_the_middle_of_a_talk():
    s = Shop(lambda p: {"say": "Yes?"}).ticks(6)
    s.tick(heard("Can I ask you something?")).ticks(2)
    twin = load_mind(json.loads(json.dumps(save_mind(s.mind))), SHOP)
    assert twin.module("talk").asking == s.talk.asking != {} and json.dumps(save_mind(twin)) == json.dumps(save_mind(s.mind))


def test_the_planner_can_send_a_word_along():
    s = Shop(lambda p: {"say": "Could you help me with the rack?"} if "you meant to speak" in just(p) else {}).ticks(6)
    s.mind.state["to_raise"] = {"n": 1, "items": [{"person": "ilse", "about": "ask her to help with the rack"}]}
    s.ticks(4)
    assert s.spoken[-1] == "Could you help me with the rack?"


def test_only_a_life_with_talk_is_asked_what_to_raise():
    _, _, life = planned([(400, "The mill is flooded.")], lambda r: {"weigh": .9, "answer": .1, "soon": .1, "binds": .1})
    assert "to_raise" not in life.minds["ada"].state and "stay" not in life.minds["ada"].state
    asked = []
    def sonnet(r):
        if r["system"] == SYSTEM:
            return SILENT
        asked.append(r)
        return {"thought": "", "goals": [], "tell": [{"person": "tomas", "about": "fish"}, {"person": "nobody", "about": "x"}][:2]}
    from test_heed import Talker
    life = Village(40, scripts={"tomas": Talker([(400, "The mill is flooded.")])}, heed="steps", talk=True, plans=True, models=Models(cap=99, opus_cap=99, claude=FakeClaude(sonnet), jev=FakeJev(
        lambda r: {"greet": .9, "thank": .1, "no harm": 0, "nothing": 0, "own words": 0} if "action" in r["questions"] else {**dict.fromkeys(r["questions"], .1), "weigh": .9})))
    life.step(30 * 60)
    assert "tell" in asked[-1]["schema"]["properties"] and "tell" not in asked[0]["schema"]["properties"]
    assert life.minds["ada"].state["to_raise"]["items"] == [{"person": "tomas", "about": "fish"}]


def test_the_scripted_promises_arrive_through_talk():
    out = promises((46, True, 20))
    assert not out["wrong"] and not out["refused"]


def test_two_minds_talk_within_bounds_and_know_nothing_of_each_other():
    out = two(41)
    assert out["alive"] == ["ada", "tomas"] and out["talks"] and max(out["talks"]) <= Talk.MOST and out["leaks"] == 0 < out["own"]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
