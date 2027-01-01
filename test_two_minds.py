"""python test_two_minds.py     What two people hold of the same words, answers that are remembered, and waiting at the door. No model is called."""
import random
from types import SimpleNamespace as N

from controller import load_mind, save_mind
from goals import Goals
from ledger import Ledger, held, same_act
from mind import PERSON, Mind
from people import Matters, People, Restraint, tell_people
from test_people import ILSE, ME, RACK, SHOP
from village import Village

OWN = {"a": {"my rack": "a rack"}, "b": {"my rack": "b rack", "a's rack": "a rack"}}


class Pair:
    """Two people in name only, and what they took down."""
    def __init__(self):
        mind = lambda: N(modules=1, module=lambda n: {"matters": N(open=self.at["matters"], over=[]), "talk": N(history=self.at["talk"])}[n])
        self.store = {w: {"matters": [], "talk": []} for w in "ab"}
        self.minds, self.tick, self.count = {}, 0, 0
        for w in "ab":
            s = self.store[w]
            self.minds[w] = N(modules=1, module=(lambda s: lambda n: N(open=[m for m in s["matters"] if m["state"] == "open"], over=[m for m in s["matters"] if m["state"] != "open"]) if n == "matters" else N(history=s["talk"]))(s))
        self.world = N(bodies={w: N(name=w, events=[]) for w in "ab"}, real=lambda b, x: OWN[b.name].get(x, x))
        self.book = Ledger()

    def at(self, t, **heard):
        """`heard`: by=words"""
        self.tick = t
        for w in "ab":
            self.world.bodies[w].events = [{"type": "heard", "by": by, "to": ["you"], "words": x} for by, x in heard.items() if by != w]
        self.book.watch(self)
        return self

    def note(self, who, kind, what, needs, by=None, after=None, state="open", ended=None):
        self.count += 1
        self.store[who]["matters"].append({"id": f"m{self.count}", "with": "ab".replace(who, ""), "kind": kind, "what": what, "needs": needs, "by": by, "after": after, "state": state, "ended": ended})
        self.book.watch(self)
        return self

    def deals(self):
        return self.book.watch(self) or self.book.deals(self)


give = lambda who, to, *what: {"who": who, "did": "give", "target": to, "what": list(what)}


def test_the_same_promise_in_two_heads_is_one():
    p = Pair().at(5, a="I will oil your rack.").note("a", "promised by me", "oil it", {"who": "me", "did": "oil", "target": "my rack"}, 900).note("b", "promised me", "oil a's rack", {"who": "a", "did": "oil", "target": "a's rack"}, 1100)
    d, = p.deals()
    assert d["differ"] == [] and (d["by"], d["to"], d["words"]) == ("a", "b", "I will oil your rack.")


def test_it_says_in_what_they_differ():
    def one(**b):
        p = Pair().at(5).note("a", "promised by me", "bring a saw", give("me", "b", "saw"), 900)
        return p.note("b", "promised me", "a saw", **{"needs": give("a", "me", "saw"), "by": 900, **b}).deals()[0]["differ"]
    assert one() == [] and one(by=900 + 361) == ["term"] == one(by=None) and one(by=900 + 360) == []
    assert one(needs=give("a", "me", "oil")) == ["act"] and one(after="it rains") == ["condition"]
    only, = Pair().at(5).note("b", "promised me", "a saw", give("a", "me", "saw")).deals()
    assert only["differ"] == ["only in the head of b"]


def test_goods_may_be_named_more_or_less_exactly():
    act = lambda *what: ("a", "give", "b", frozenset(what))
    assert same_act(act("food"), act("food", "grain")) and not same_act(act("food"), act("wood")) and not same_act(act(), act("wood")) and not same_act(None, None)


def test_two_offers_that_cross_are_not_mixed_up():
    """Both a plain promise of a saw and one on a condition, within minutes. Each belongs to the note that fits it, whichever came first."""
    p = Pair().at(5).note("a", "asked by me", "get oil", give("b", "me", "oil"), 900).note("a", "promised by me", "a saw for it", give("me", "b", "saw"), 900, "get oil")
    p.at(8).note("b", "promised me", "a saw", give("a", "me", "saw"), 900).note("b", "promised by me", "oil", give("me", "a", "oil"), 900).note("b", "promised me", "a saw in return", give("a", "me", "saw"), 900, "oil")
    p.at(9).note("a", "promised by me", "a saw", give("me", "b", "saw"), 900).note("a", "promised me", "oil from b", give("b", "me", "oil"), 900)
    p.at(10)
    assert [d["differ"] for d in p.book.deals(p) if d["kind"] == "promise"] == [[], [], []]


def test_an_offer_turned_down_is_no_promise():
    p = Pair().at(5, a="I will bring you a saw.").note("a", "promised by me", "a saw", give("me", "b", "saw"))
    p.store["b"]["talk"].append({"minute": 8, "with": "a", "about": ["a said to you: I will bring you a saw."], "spoken": True, "tone": "refuse"})
    m = p.at(8).book.marks(p)
    assert (m["promises"], m["turned down"]) == (0, 1)


def test_an_answer_counts_and_asking_back_does_not():
    def one(tone, **end):
        p = Pair().at(5, a="May I have a saw?").note("a", "asked by me", "a saw", give("b", "me", "saw"), **end)
        p.store["b"]["talk"].append({"minute": 9, "with": "a", "about": ["a said to you: May I have a saw?"], "spoken": True, "tone": tone})
        return p.at(3000).book.marks(p)["answered"]
    assert [one("refuse"), one("put off"), one("ask"), one("ask", state="answered", ended=300), one("ask", state="answered", ended=2000)] == [1, 1, 0, 1, 0]


def test_asking_again_counts_while_the_answer_stands():
    def one(t, **promise):
        p = Pair().note("a", "asked by me", "a saw", give("b", "me", "saw"), state="answered", ended=9)
        if promise:
            p.note("a", "promised me", "saw", give("b", "me", "saw"), **promise)
        return p.at(t).note("a", "asked by me", "the saw", give("b", "me", "saw")).book.marks(p)["again"]
    assert one(1000) == 1 and one(9 + 2 * 1440 + 1) == 0
    assert one(1000, state="broken", ended=800) == 0 and one(1000, state="open") == 1


def test_talks_end_after_a_silence():
    p = Pair()
    for t in (1, 3, 5, 7, 9, 11, 40, 42):
        p.at(t, **{"ab"[t % 4 // 2]: "x"})
    assert p.book.talks() == [6, 2] and p.book.marks(p)["cut"] == 1


def test_a_mark_about_nothing_does_not_hold():
    assert held({"deals": 0, "same": 0, "promises": 0, "answered": 0, "asked": 0, "kept": 0, "due": 0, "cut": 0, "talks": 0, "again": 0}) == (False,) * 5


# ---- answers are remembered

class Shop:
    def __init__(self, answers=True, lingers=None):
        self.mind, self.t, self.rng, self.n = Mind(SHOP, ME, extra=[People(lingers), Restraint(), Matters(answers), Goals()]), 0, random.Random(3), 0
        self.hands = "nothing"

    def tick(self, *things, events=(), **understood):
        if understood:
            self.n += 1
            self.mind.state["understood"] = {"n": self.n, **understood}
        o = {"tick": self.t, "body": {"strength": 100, "calm": 90}, "senses": {"carrying": self.hands}, "affordances": [], "events": list(events),
             "things": [{"id": n, "kind": k, "minutes_away": 0, "state": s} for n, k, s in things], "paths": {"my rack": 0, "ilse's rack": 3, "ilse's tea": 3}}
        self.t += 1
        self.mind.tick(o, self.rng)
        return self.mind.state


says = lambda words: {"type": "heard", "by": "ilse", "to": ["you"], "words": words, "text": f"ilse said to you: {words}"}
ASK = {"with": "ilse", "kind": "asked by me", "what": "lend the saw", "from": 1, "by": None, "needs": {"who": "ilse", "did": "give", "target": "me", "what": ["saw"]}}


def asked(answers):
    s = Shop(answers)
    s.tick(RACK, ILSE, matters=[ASK])
    s.tick(RACK, ILSE, events=[says("No, I need it myself.")])
    s.tick(RACK, ILSE, changes=[{"with": "ilse", "what": "lend the saw", "to": "answered"}])
    for i in range(3000):
        s.tick(RACK, ILSE, events=[says(f"It is day {i}.")] * (i % 100 == 0))
    return s, "\n".join(tell_people(s.mind.state, s.t, last=6))


def test_what_was_answered_is_told_long_after_the_words_are_gone():
    s, told = asked(True)
    assert 'you asked ilse, 2.1 days ago: lend the saw. ilse answered: "No, I need it myself."' in told
    again = load_mind(save_mind(s.mind), SHOP)
    assert again.module("matters").answers and "asked_before" in again.state
    assert "No, I need it myself" not in asked(False)[1] and "asked_before" not in asked(False)[0].mind.state


def test_a_yes_counts_as_an_answer_and_only_the_last_is_told():
    s = Shop()
    for day, words in enumerate(("Not now.", "Yes, tomorrow.")):
        s.tick(RACK, ILSE, matters=[ASK])
        s.tick(RACK, ILSE, events=[says(words)])
        s.tick(RACK, ILSE, **({"changes": [{"with": "ilse", "what": "lend the saw", "to": "answered"}]} if not day else {"matters": [{**ASK, "kind": "promised me", "what": "the saw"}]}))
        s.tick(RACK, ILSE)
    told = "\n".join(tell_people(s.mind.state, s.t))
    assert told.count("you asked ilse") == 1 and 'ilse answered: "Yes, tomorrow."' in told


def test_the_words_kept_are_those_that_answered():
    s = Shop()
    s.tick(RACK, ILSE, matters=[ASK])
    s.tick(RACK, ILSE, events=[says("No, it is broken.")])
    s.tick(RACK, ILSE, events=[says("Thank you.")])
    s.tick(RACK, ILSE, changes=[{"with": "ilse", "what": "lend the saw", "to": "answered", "words": "No, it is broken."}])
    assert 'ilse answered: "No, it is broken."' in "\n".join(tell_people(s.tick(RACK, ILSE), s.t))


def test_an_offer_of_something_else_is_no_answer():
    def left(answers, *what):
        s = Shop(answers)
        s.tick(RACK, ILSE, matters=[ASK])
        s.tick(RACK, ILSE, matters=[{**ASK, "kind": "promised me", "what": "a gift", "needs": {**ASK["needs"], "what": list(what)}}])
        return [m["kind"] for m in s.tick(RACK, ILSE)["matters"]]
    assert left(True, "oil") == ["asked by me", "promised me"] and left(True, "oil", "saw") == left(True) == ["promised me"]
    assert left(False, "oil") == ["promised me"]        # as it was in older lives


# ---- two who bring each other something

HERS = ("ilse's rack", "rack", {})


def bring(lingers):
    """Holds a saw for her, and she is not in. How many minutes is her house still the place to look for her?"""
    s = Shop(lingers=lingers)
    s.tick(RACK, ILSE, matters=[{"with": "ilse", "kind": "promised by me", "what": "a saw", "from": 1, "by": 9999, "needs": {"who": "me", "did": "give", "target": "ilse", "what": ["saw"]},
                                 "steps": [{"if": [{"sense": "carrying", "is": ["saw"]}], "do": ["give", "ilse"]}, {"if": [], "do": ["take", "my rack"]}]}])
    s.hands = "saw"
    for _ in range(4):
        s.tick(RACK)
    n = 0
    while s.tick(HERS)["whereabouts"]["ilse"] == "ilse's rack":
        n += 1
    s.hands = "nothing"
    return n, s


def test_whoever_brings_something_waits_at_the_house_for_a_while():
    assert bring(None)[0] <= 1 and 15 <= bring((15, 75))[0] <= 76


def test_nothing_is_fetched_for_somebody_who_cannot_be_found():
    for not_in_vain in (False, True):
        _, s = bring(None)
        s.mind.module("goals").not_in_vain = not_in_vain
        s.tick(RACK)
        step, = [g["step"] for g in s.tick(RACK)["goals"]]
        assert step == (None if not_in_vain else ["take", "my rack"])


def test_the_switches_are_on_and_saved():
    life = Village(1, people=None, documents=True, heed="steps", talk=True, recalls=True, waits=True)
    for v in (life, Village.restore(life.snapshot())):
        m = v.minds["ada"]
        assert m.module("matters").answers and m.module("people").LINGERS and m.module("goals").not_in_vain
    old = Village(1, documents=True, heed="steps", talk=True).minds["ada"]
    assert not (old.module("matters").answers or old.module("people").LINGERS or old.module("goals").not_in_vain)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
