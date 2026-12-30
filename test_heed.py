"""python test_heed.py     (no network, no subscription use)"""
import json
import random

from controller import load_mind, save_mind
from heed import LEVELS, Heed, level, unsure
from heed_check import again, compare, moments
from learning_check import NOTHING, stand_in
from mind import PERSON, Mind
from models import FakeClaude, FakeJev, Models
from people import Matters, People, Restraint
from people_check import PhraseBook
from test_people import ILSE, ME, RACK, SHOP, promise, saw
from village import Village

PASS, RESPOND, THINK = LEVELS
heard = lambda words, to=("you",), by="ilse": {"type": "heard", "by": by, "to": list(to), "words": words, "text": f"{by} said to {' and '.join(to)}: {words}"}
P = lambda weigh=0.1, answer=0.1, soon=0.1, binds=0.1: {k: {"noul": v} for k, v in dict(weigh=weigh, answer=answer, soon=soon, binds=binds).items()}


class Shop:
    """The workshop of test_people.py, with someone to ask. `jev`(facts) -> answers"""
    def __init__(self, jev, ask="steps", sonnet=None):
        self.heed = Heed(ask)
        self.mind, self.t, self.rng = Mind(SHOP, ME, extra=[People(), Restraint(), Matters(), self.heed]), 0, random.Random(1)
        self.jev, self.sonnet, self.answers, self.asked, self.done, self.sent = jev, sonnet, [], [], [], []

    def tick(self, *events, things=(RACK, ILSE), understood=None, answer=True):
        if understood:
            self.mind.state["understood"] = understood
        o = {"tick": self.t, "body": {"strength": 100, "calm": 90}, "senses": {"carrying": "nothing"}, "events": [*events, *({"type": "action_rejected", "action": c["id"], "text": "not now"} for c in self.sent)], "affordances": [],
             "things": [{"id": n, "kind": k, "minutes_away": 0, "state": s} for n, k, s in things], "paths": {"my rack": 0, "ilse's rack": 3, "ilse's tea": 3}}
        self.t += 1
        does, thoughts = self.mind.tick(o, self.rng, self.answers)
        self.sent = [c for c in does if "id" in c]
        self.asked += [x for x in thoughts if x["model"] in ("jev", "sonnet")]
        self.answers = [{"id": x["id"], "answer": self.jev(x["request"]["state"]) if x["model"] == "jev" else self.sonnet(json.loads(x["request"]["prompt"]))} for x in thoughts] if answer else []
        self.done += self.mind.state["heeded"]
        return self

    def met(self):
        """Past the first sight of her, with nothing on record."""
        self.tick().tick().tick().tick()
        self.asked, self.done = [], []
        return self


def test_each_sentence_is_judged_by_itself():
    s = Shop(lambda f: P(weigh=0.9) if "fire" in f["just_now"] else P(answer=0.9)).met()
    s.tick(heard("Morning!"), heard("There is a fire in the yard!")).tick()
    assert [(x["text"].split(": ")[1], x["level"]) for x in s.done] == [("Morning!", RESPOND), ("There is a fire in the yard!", THINK)]


def test_the_same_thing_three_times_is_left_to_code_but_not_while_it_may_mean_more():
    s = Shop(lambda f: P()).met()
    for _ in range(5):
        s.tick(saw("oil", "ilse's rack")).tick()
    assert len(s.asked) == 3 and [x["who_judged"] for x in s.done] == ["jev"] * 3 + ["code"] * 2
    s.tick(heard("Morning.")).tick(heard("Morning.")).tick(heard("Morning.")).tick(heard("Morning.")).tick()
    n = len(s.asked)
    assert s.done[-1]["who_judged"] == "code"
    s.tick(understood=promise(needs={"who": "ilse", "did": "oil", "target": "ilse's rack"}, by=9999))
    s.tick(saw("oil", "ilse's rack"), heard("Morning."))
    assert len(s.asked) == n + 2


def test_what_was_worth_thinking_over_never_becomes_a_habit():
    s = Shop(lambda f: P(weigh=0.9)).met()
    for _ in range(5):
        s.tick(saw("take", "my rack", "saw")).tick()
    assert len(s.asked) == 5 and {x["level"] for x in s.done if "take" in x["text"]} == {THINK}


def test_words_that_leave_something_open_never_become_a_habit():
    s = Shop(lambda f: P(answer=0.9, binds=0.4)).met()
    for _ in range(5):
        s.tick(heard("Can you help me tomorrow?")).tick()
    assert len(s.asked) == 5 and all(x["binds"] for x in s.done)


def test_only_words_said_to_one_can_leave_something_open():
    s = Shop(lambda f: P(weigh=0.9, binds=0.9)).met()
    s.tick(saw("oil", "my rack"), heard("Lend me your saw.", to=("karl",)), heard("Lend me your saw.")).tick()
    assert ["binds" in x["request"]["questions"] for x in s.asked] == [True, False, False]        # what was said to one comes first
    assert [(x["text"].endswith("to you: Lend me your saw."), x["binds"]) for x in s.done] == [(True, True), (False, False), (False, False)]


def test_what_may_not_wait_counts_from_a_lower_bar():
    s = Shop(lambda f: P(weigh=0.9, soon=0.47 if "tonight" in f["just_now"] else 0.4)).met()
    s.tick(heard("The bridge goes up tonight."), heard("The bridge needs paint.")).tick()
    assert [x["soon"] for x in s.done] == [True, False]


def test_doubt_goes_up_and_sonnet_is_not_told_what_jev_thought():
    s = Shop(lambda f: P(weigh=0.5), sonnet=lambda f: {"why": "she jokes", "answer": PASS, "soon": False, "binds": False}).met()
    s.tick(heard("Must be nice, having all those saws.")).tick().tick()
    assert [x["model"] for x in s.asked] == ["jev", "sonnet"] and "0.5" not in s.asked[1]["request"]["prompt"]
    assert [(x["level"], x["who_judged"], x["why"]) for x in s.done] == [(PASS, "sonnet", "she jokes")]
    assert not unsure({"weigh": 0.9, "answer": 0.5}) and unsure({"weigh": 0.1, "answer": 0.5}) and level({"weigh": 0.1, "answer": 0.6}) == RESPOND


def test_a_promise_that_came_to_nothing_and_a_gap_are_judged_too_and_once():
    s = Shop(lambda f: P(weigh=0.9)).met()
    s.tick(understood=promise(by=8))
    for _ in range(12):
        s.tick()
    assert [x["text"] for x in s.done] == ["ilse promised you: oil the rack: it was not done"]
    for _ in range(90):
        s.tick(things=())
    s.done.clear()
    for _ in range(5):
        s.tick(things=(("my rack", "rack", {"saws": 6}),))
    assert len(s.done) == 1 and "less saws in your my rack" in s.done[0]["text"] and "Seen near in the hours before: ilse" in s.done[0]["text"]
    assert any("ilse" in x for x in s.asked[-1]["request"]["state"]["what_they_know_of_the_other"])


def test_what_one_sees_done_is_not_asked_a_second_time_as_a_promise_kept():
    s = Shop(lambda f: P(answer=0.9)).met()
    s.tick(understood=promise(by=50)).tick(saw("oil", "my rack"))
    for _ in range(5):
        s.tick()
    assert len(s.done) == 1


def test_the_facts_hold_what_went_before_and_nothing_of_other_minds():
    s = Shop(lambda f: P()).met()
    s.tick(heard("Can I ask you something?"), understood=promise(by=500)).tick(heard("It is about the saw."))
    f = s.asked[-1]["request"]["state"]
    assert f["in_the_minutes_before"][1:] == ["ilse said to you: Can I ask you something?"]
    assert f["now"] == "carrying: nothing" and f["how_they_know"] == "said to them" and "who_you_are" not in f and "oil the rack" in f["unfinished_between_them"][0]


def test_in_a_crowd_what_is_said_to_one_comes_first():
    s = Shop(lambda f: P()).met()
    s.tick(*[saw("oil", f"thing {i}") for i in range(20)], heard("Look out!"), answer=False)
    assert len(s.asked) == Heed.AT_ONCE and "Look out!" in s.asked[0]["request"]["state"]["just_now"]
    for _ in range(Heed.STALE + 2):
        s.tick(answer=False)
    assert s.heed.missed == 17 and not s.heed.queue


def test_a_mind_can_be_saved_while_a_question_is_out():
    s = Shop(lambda f: P(weigh=0.9)).met()
    s.tick(heard("The bridge is gone."))
    twin = load_mind(json.loads(json.dumps(save_mind(s.mind))), SHOP)
    assert twin.module("heed").asking == s.heed.asking != {}


class Talker:
    """Sits in her house and says things, each once she is there and awake after its minute."""
    def __init__(self, says):
        self.says, self.n = list(says), 0

    def tick(self, o, rng, answers=()):
        self.n += 1
        if self.n == 1:
            return [{"do": "go_to", "target": "the farm's bed", "id": "w"}], []
        if self.says and o["tick"] >= self.says[0][0] and any(x["id"] == "ada" and not x["state"]["doing"].startswith("sleep") for x in o["things"]):
            return [{"do": "say", "to": ["ada"], "words": self.says.pop(0)[1], "id": f"t{self.n}"}], []
        return [], []


def planned(says, jev, heed="steps", minutes=30 * 60):
    prompts, plan = [], stand_in(None, lambda r: NOTHING)
    def sonnet(r):
        prompts.append(r["prompt"])
        return plan(r)
    life = Village(40, scripts={"tomas": Talker(says)}, heed=heed, plans=True, models=Models(cap=99, opus_cap=99, claude=FakeClaude(sonnet), jev=FakeJev(jev)))
    life.step(minutes)
    return [p.split("\n")[0] for p in prompts], prompts, life


def test_two_sentences_in_one_day_both_reach_the_planner():
    """The deafness: she used to hear the first and nothing more for four days."""
    says = [(400, "The mill is flooded."), (700, "Nice day."), (900, "Wolves were seen by the river.")]
    calm = {"answer": .1, "soon": .1, "binds": .1}
    why, prompts, life = planned(says, lambda r: {"weigh": 0.1 if "Nice day" in r["state"]["just_now"] else 0.9, **calm})
    told = [w for w in why if "said to you" in w]
    assert life.minds["ada"].module("heed").history[0]["facts"]["who_you_are"].startswith("You are Ada.")
    assert len(told) == 1 and "flooded" in told[0] and "Wolves" in told[0] and "Nice day" not in " ".join(why)
    assert "The people you know, and what is between you:" in prompts[-1]


def test_what_cannot_wait_is_thought_over_at_once():
    why, _, life = planned([(200, "Your roof is on fire!")], lambda r: {"weigh": 0.9, "soon": 0.9, "answer": .1, "binds": .1}, minutes=420)
    assert "on fire" in why[-1]


def test_without_it_the_planner_is_no_longer_deaf_either():
    why, *_ = planned([(400, "The mill is flooded."), (900, "Wolves were seen.")], None, heed=None)
    assert "flooded" in why[-1] and "Wolves" in why[-1]


def test_the_moments_asked_of_opus_go_through_every_judge():
    one = {"world": "a lighthouse", "just_now": "Mara said to you: The oil came.", "how_they_know": "said to them", "it_touches": [], "before": [], "about_the_other": ["brings oil each month"],
           "unfinished": [], "doing": "cleaning the lamp", "body": {"food": 70, "rest": 60, "warmth": 80, "health": 100}, "out_to_do": [], "right": {"why": "thanks are due", "answer": RESPOND}}
    those = moments(None, claude=FakeClaude(lambda r: {"moments": [one]}))
    found = compare(None, those, True, 9, jev=FakeJev(lambda r: {"weigh": .5, "answer": .9, "soon": .1, "binds": .1}),
                    claude=FakeClaude(lambda r: {"why": "", "answer": RESPOND, "soon": False, "binds": False}))
    assert [rows[0][1] for rows in found.values()] == [RESPOND, THINK, RESPOND, RESPOND]


def test_the_second_check_counts_each_kind_of_mistake():
    one = lambda text, how, answer, soon, opens: {"world": "a lighthouse", "just_now": text, "now": "Monday, noon", "how_they_know": how, "it_touches": [], "before": [], "about_the_other": [], "unfinished": [], "doing": "", "out_to_do": [],
                                                  "body": {"food": 70, "rest": 60, "warmth": 80, "health": 100}, "right": {"why": "", "answer": answer, "cannot_wait": soon, "leaves_something_open": opens}}
    those = moments(None, second=True, claude=FakeClaude(lambda r: {"moments": [one("fog tonight", "found out", THINK, True, False), one("I will come on Friday", "said to them", RESPOND, False, True)]}))
    right = lambda r: {"weigh": .9 if "fog" in str(r) else .1, "answer": .9, "soon": .47 if "fog" in str(r) else .1, "binds": .1 if "fog" in str(r) else .4}
    assert set(again(None, those, True, 9, jev=FakeJev(right)).values()) == {True}
    assert again(None, those, True, 9, jev=FakeJev(lambda r: {**right(r), "soon": .2, "binds": .2})) == {"cannot wait": False, "left open": False, "answers": True, "asked of Sonnet": True}


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
