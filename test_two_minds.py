"""python test_two_minds.py     What two people hold of the same words, answers that are remembered, and waiting at the door. No model is called."""
import random
from types import SimpleNamespace as N

import agreed
from controller import load_mind, save_mind
from goals import Goals
from ledger import Ledger, held, same_act
from mind import PERSON, Mind
from people import Matters, People, Restraint, tell_been, tell_kept_from, tell_loss, tell_matter, tell_people, tell_promises
from talk import Talk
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
             "things": [{"id": n, "kind": k, "minutes_away": 0, "state": s} for n, k, s in things], "paths": {"my rack": 0, "ilse's rack": 3, "ilse's tea": 3, "shed": 3}}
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


# ---- promises to look and to tell, and what hangs on how something turns out (`finds_out`)

class Yard(Shop):
    """The same with a shed a few minutes away, where there may be planks."""
    def __init__(self, finds_out=True):
        super().__init__()
        self.mind = Mind(SHOP, ME, extra=[People(None, finds_out), Restraint(), Matters(True, finds_out), Goals()])

    def at(self, minutes, *things, **understood):
        for i in range(minutes):
            self.tick(*things, **(understood if not i else {}))
        return self.mind.state

    def how(self, what):
        return next((m["state"] for m in self.mind.module("matters").over if m["what"] == what), "open")


SHED = lambda kind: ("shed", kind, {})
LOOK = {"with": "ilse", "kind": "promised by me", "what": "search the shed", "from": 1, "by": 60, "needs": {"who": "me", "look_at": "shed"}, "steps": [{"if": [], "do": ["wait", "shed"]}]}
SAY = {**LOOK, "what": "tell her", "needs": {"who": "me", "tell": None, "with": "ilse"}, "after": "search the shed", "steps": [{"if": [], "do": ["wait", "ilse"]}]}
PLANK = {**LOOK, "what": "bring oil if there are no planks", "by": 2000, "needs": {"who": "me", "did": "give", "target": "ilse", "what": ["oil"]}, "steps": [{"if": [], "do": ["give", "ilse"]}], "if": {"thing": "shed", "looks": ["planks"], "not": True}}


def test_having_been_there_is_to_have_looked():
    s = Yard()
    s.at(5, RACK, ILSE, matters=[LOOK])
    assert s.how("search the shed") == "open"
    s.at(2, SHED("bare"))
    assert s.how("search the shed") == "kept" and s.mind.module("matters").over[0]["saw"] == "shed: bare"
    idle = Yard()
    idle.at(70, RACK, ILSE, matters=[LOOK])
    assert idle.how("search the shed") == "broken"


def test_to_meet_somebody_there_is_something_else():
    s = Yard()
    s.at(5, RACK, ILSE, matters=[{**LOOK, "needs": {"who": "me", "at": "shed", "with": "ilse"}}])
    s.at(8, SHED("bare"))
    s.at(60, RACK)
    assert s.how("search the shed") == "broken"


def test_what_was_found_is_told_and_only_words_end_it():
    s = Yard()
    s.at(5, RACK, ILSE, matters=[LOOK, SAY])
    given = lambda: [g["skill"] for g in s.mind.state["word_given"]]
    assert given() == ["m1"]
    s.at(8, SHED("bare"))
    assert given() == ["m2"] and s.mind.module("matters").open[0]["saw"] == "shed: bare"         # now one goes and finds her
    s.at(3, RACK, ILSE)
    assert given() == ["m2"]                # until there was time to say it
    s.at(20, RACK, ILSE)
    assert given() == [] and s.how("tell her") == "open"
    s.at(2, RACK, ILSE, changes=[{"with": "ilse", "what": "tell her", "to": "kept"}])
    assert s.how("tell her") == "kept"


def test_better_told_late_than_never():
    def one(after):
        s = Yard()
        s.at(after, RACK, ILSE, matters=[{**SAY, "after": None}])
        due = s.mind.module("matters").open and s.mind.module("matters").open[0]["state"]
        s.at(3, RACK, ILSE, changes=[{"with": "ilse", "what": "tell her", "to": "kept"}])
        return due, s.how("tell her")
    assert one(30) == ("open", "kept") and one(500) == ("due", "kept late") and one(60 + 3 * 1440 + 5)[1] == "broken"


def test_an_answer_to_think_about_is_not_carried_to_her_door_at_once():
    s = Yard()
    s.at(5, RACK, matters=[{**SAY, "after": None, "by": 1440}])
    assert s.mind.state["word_given"] == []
    s.at(1440 - 300, RACK)
    assert len(s.mind.state["word_given"]) == 1


def test_it_counts_or_falls_away_by_how_it_looks():
    def one(kind):
        s = Yard()
        s.at(5, RACK, ILSE, matters=[PLANK])
        assert s.mind.state["word_given"] == [] and "only if shed does not look like planks" in "\n".join(tell_people(s.mind.state, s.t))
        s.at(3, SHED(kind))
        return s.how(PLANK["what"]), len(s.mind.state["word_given"])
    assert one("bare") == ("open", 1) and one("planks") == ("turned out otherwise", 0)


def test_what_turned_out_otherwise_says_nothing_about_a_word():
    s = Yard()
    s.at(5, RACK, ILSE, matters=[PLANK])
    s.at(3, SHED("planks"))
    told = "\n".join(tell_promises(s.mind.state, "ilse", s.t))
    assert "0 of" not in told and "turned out otherwise" in told


def test_one_knows_where_one_has_been():
    s = Yard()
    s.at(3, RACK)
    assert "nowhere" in tell_been(s.mind.state, s.t)[0]
    s.at(4, SHED("bare"))
    s.at(5)
    s.at(1, SHED("bare"))           # out of sight for a moment: the same stay
    s.at(40)
    s.at(2, SHED("bare"))
    s.at(2, HERS, ILSE)
    title, home, shed = tell_been(s.mind.state, s.t)
    assert home.startswith("- ilse's home: once") and shed.startswith("- shed: 2 times") and "shed (bare)" in shed
    assert "been" not in Yard(False).at(2, RACK) and tell_been({}, 5) == []
    s.at(1, RACK)
    for _ in range(2 * 1440):
        s.tick(RACK)
    assert "nowhere" in tell_been(s.mind.state, s.t)[0]


def test_what_words_can_end():
    """Whoever promised to tell has done so by telling; whoever promised to bring has not by saying so."""
    m = lambda kind, needs: Talk.ends_as({"kind": kind, "needs": needs}, "done")
    tell, look, bring_ = {"who": "ilse", "tell": None}, {"who": "ilse", "look_at": "shed"}, give("ilse", "me", "oil")
    assert [m("promised me", x) for x in (tell, look, None, bring_)] == ["kept", "they say so", "they say so", None]
    assert [m("promised by me", x) for x in (tell, look, None, bring_)] == ["kept", None, "kept", None]
    assert Talk.ends_as({"kind": "asked by me", "needs": None}, "taken back") == "taken back"


def test_the_new_form_is_read_and_refused_if_it_says_nothing():
    talk, nature = Talk(True), Mind(SHOP, ME).nature
    state = {"known": {"shed": {"kind": "bare", "state": {}}}, "matters": []}
    x = {"whose": "you promise them", "what": "search the shed", "act": "go and look at", "thing": "shed", "loads": [], "from_hours": 0, "by_hours": 8, "shows": "none of these", "only_after": "", "counts_on": True,
         "if_thing": "none of these", "if_is": "it looks so", "if_looks": "none of these"}
    read = lambda *xs, closes=(): talk.meaning({"opens": list(xs), "closes": list(closes)}, {"with": "ilse"}, state, nature)
    _, mine, no = read(x, {**x, "what": "tell her", "act": "tell them", "thing": "none of these", "only_after": "search the shed"}, {**x, "what": "maybe", "act": "none of these", "if_thing": "shed", "if_looks": "bare"})
    assert [m["needs"] and sorted(m["needs"]) for m in mine["opens"]] == [["look_at", "who"], ["tell", "who", "with"], None] and not no
    assert mine["opens"][1]["after"] == "search the shed" and mine["opens"][2]["if"] == {"thing": "shed", "looks": ["bare"], "not": False}
    assert len(read({**x, "if_thing": "shed"})[2]) == 1 and len(read({**x, "act": "go and look at", "thing": "you"})[2]) == 1
    state["matters"] = [{**PLANK, "id": "m1"}]
    again = {"what": PLANK["what"], "how": "said anew"}
    assert read(closes=[again])[1]["closes"] == [] and len(read(x, closes=[again])[1]["closes"]) == 1       # better the old promise than none


def test_the_switch_reaches_everybody_and_is_saved():
    life = Village(1, people=None, documents=True, heed="steps", talk=True, finds_out=True)
    for v in (life, Village.restore(life.snapshot())):
        m = v.minds["ada"]
        assert m.module("matters").finds_out and m.module("people").finds_out and m.module("talk").finds_out and any("bare rubble" in x for x in m.nature.temperament["lore"])
    old = Village(1, documents=True, heed="steps", talk=True).minds["ada"]
    assert not (old.module("matters").finds_out or old.module("people").finds_out or old.module("talk").finds_out) and not any("bare rubble" in x for x in old.nature.temperament["lore"])


# ---- promises for later, one's own work, and how old a memory is (`exact`)

class Loft(Yard):
    """The same, and there is a light that one can see go on."""
    def __init__(self, exact=True):
        super().__init__()
        self.mind.nature.exact, self.lit, self.can, self.asked = exact, False, [], []

    def tick(self, *things, events=(), **understood):
        if understood:
            self.n += 1
            self.mind.state["understood"] = {"n": self.n, **understood}
        o = {"tick": self.t, "body": {"strength": 100, "calm": 90}, "senses": {"carrying": "nothing", "lit": self.lit},
             "things": [{"id": n, "kind": k, "minutes_away": 0, "state": s} for n, k, s in things], "paths": {"my rack": 0, "ilse's rack": 3, "ilse's tea": 3},
             "affordances": [{"verb": v, "target": t} for v, t in self.can], "events": [*events, *({"type": "action_done", "action": c["id"], "text": "done"} for c in self.asked)]}
        self.t += 1
        self.asked = [c for c in self.mind.tick(o, self.rng)[0] if "id" in c]
        return self.mind.state


OIL = {"with": "ilse", "kind": "promised by me", "what": "oil my rack", "from": 1, "by": None, "needs": {"who": "me", "did": "oil", "target": "my rack"}, "steps": [{"if": [], "do": ["oil", "my rack"]}]}
LIT = {"sense": "lit", "is": [True]}


def test_what_is_meant_for_later_is_nothing_to_do_before():
    s = Loft()
    s.can = [("oil", "my rack")]
    state = s.at(30, RACK, ILSE, matters=[{**OIL, "when": LIT}])
    assert state["word_given"] == [] and s.how("oil my rack") == "open" and "it begins when it is lit" in "\n".join(tell_people(state, s.t))
    s.lit = True
    s.at(20, RACK, ILSE)
    assert s.how("oil my rack") == "kept"


def test_ones_own_work_keeps_ones_word():
    def one(exact):
        s = Loft(exact)
        s.can = [("oil", "my rack")]
        s.at(20, RACK, ILSE, matters=[OIL])
        return s.how("oil my rack")
    assert one(True) == "kept" and one(False) == "open"


def test_what_cannot_be_done_rests_and_is_told():
    def one(exact):
        s = Loft(exact)
        s.at(20, RACK, ILSE, matters=[OIL])
        return next(g["step"] for g in s.mind.state["goals"] if "oil my rack" in g["aim"]), "could not be done" in "\n".join(tell_people(s.mind.state, s.t))
    assert one(True) == (None, True) and one(False) == (["oil", "my rack"], False)
    s = Loft()
    s.at(20, RACK, ILSE, matters=[OIL])
    s.can = [("oil", "my rack")]
    s.at(5, RACK, ILSE)
    assert s.how("oil my rack") == "kept"        # one sees that it can be done now


def test_what_brought_the_wrong_thing_is_not_fetched_again_at_once():
    g, steps = Goals(), [{"if": [{"sense": "carrying", "is": ["oil"]}], "do": ["put", "tin"]}, {"if": [], "do": ["pour", "can"]}]
    g.take_nothing_yet()
    p = lambda what: {"seen": {}, "affordances": [], "senses": {"carrying": what}}
    assert g.not_again(["pour", "can"], steps, p("nothing")) == ["pour", "can"]
    g.just = ["pour can"]
    assert g.not_again(["pour", "can"], steps, p("fuel")) is None
    g.just, g.clock = [], 361
    assert g.not_again(["pour", "can"], steps, p("nothing")) == ["pour", "can"]
    g.just = ["pour can"]
    assert g.not_again(["put", "tin"], steps, p("oil")) == ["put", "tin"] and g.not_again(["pour", "can"], steps, p("oil")) == ["pour", "can"]


def test_steps_that_can_be_carried_out():
    nature = Mind({**SHOP, "verbs": {**SHOP["verbs"], "put": {"on": ["tin"]}, "pour": {"on": ["tin", "can"], "takes": {"tin": "oil", "can": "fuel"}}}, "counts_as": {"oil": "fuel"}}, {**ME, "mine": ["my tin", "my can"]}).nature
    known = {"my tin": {"kind": "tin", "state": {"oil": 0}}, "my can": {"kind": "can", "state": {"fuel": 3, "oil": 2}}}
    steps = lambda *a: [r["do"] for r in Talk.steps(*a, known, nature)]
    assert ["pour", "my tin"] in steps("put", "my tin", ["oil"])        # from where it is to go
    nature.exact = True
    assert steps("put", "my tin", ["oil"]) == [["put", "my tin"], ["pour", "my can"]] and steps("pour", "my can", ["fuel"]) == [["pour", "my can"]]


def test_an_old_memory_is_told_with_its_age():
    talk = Talk(True)
    talk.clock, talk.levels, talk.looked = 10000, {"her rack saws": [[8500, 9], [9000, 9]], "my rack saws": [[8500, 9]]}, {"her rack": 200, "my rack": 9990}
    assert talk.tell_level("her rack saws", 9) == "her rack saws 9 (seen 6.8 days ago)" and talk.tell_level("my rack saws", 5) == "my rack saws 5 (25 hours ago 9)"


def test_an_empty_store_is_no_store():
    nature = Mind(SHOP, {"mine": ["my rack"], "theirs": {"ilse": ["ilse's rack"]}}).nature
    state, known = {"agreed": {"may": {"ilse's rack": {"when_short": True}}}}, lambda n: {t: {"kind": "rack", "state": {"saws": x}} for t, x in (("my rack", n), ("ilse's rack", 5))}
    assert not agreed.allowed("ilse's rack", state, nature, known(0))
    nature.exact = True
    assert agreed.allowed("ilse's rack", state, nature, known(0)) and not agreed.allowed("ilse's rack", state, nature, known(3))


def test_when_it_begins_is_asked_and_read():
    talk, nature = Talk(True), Mind(SHOP, ME).nature
    talk.clock, talk.since = 100, {"lit": [False, 0, {}]}
    state = {"known": {"my rack": {"kind": "rack", "state": {}}}, "matters": []}
    x = {"whose": "you promise them", "what": "oil it", "act": "oil", "thing": "my rack", "loads": [], "from_hours": 5, "by_hours": 0, "shows": "none of these", "only_after": "", "counts_on": True, "if_thing": "none of these", "if_is": "it looks so", "if_looks": "none of these"}
    read = lambda **more: talk.meaning({"opens": [{**x, **more}], "closes": []}, {"with": "ilse"}, state, nature)[1]["opens"][0]
    form = lambda: talk.schema("ilse", nature, ["my rack"], {}, [], state, "sonnet")["properties"]["opens"]["items"]["properties"]
    assert "begins" not in form() and "when" not in read()
    nature.exact = True
    assert set(form()["begins"]["enum"]) == {"at once", "after from_hours", "when it is lit", "when it is not lit"}
    assert (read(begins="at once")["from"], read(begins="after from_hours")["from"]) == (100, 400) and read(begins="when it is lit")["when"] == LIT and read(begins="when it is lit")["from"] == 100


def test_now_and_later_is_a_difference():
    one = lambda a, b: Ledger.starts({"t": 0, "start": a}, {"t": 0, "start": b})
    assert one((LIT, 0), (None, 0)) and not one((LIT, 0), (None, 16000)) and not one((None, 0), (None, 60)) and not one((LIT, 0), (LIT, 5))


def test_exact_reaches_everybody_and_is_saved():
    life = Village(1, people=None, documents=True, heed="steps", talk=True, finds_out=True, exact=True)
    assert all(load_mind(save_mind(m), life.world.manifest()).nature.exact for m in life.minds.values()) and not Village(1).minds["ada"].nature.exact


# ---- to sit by another's fire, and to go where one says (`invited`)

def test_what_must_stay_does_not_forbid_being_there():
    nature = Mind({**SHOP, "beside": {"rack": ["calm"]}}, {"mine": ["my rack"], "theirs": {"ilse": ["ilse's rack"]}}).nature
    nature.exact = True
    known = lambda mine: {t: {"kind": "rack", "state": {"saws": x}} for t, x in (("my rack", mine), ("ilse's rack", 3))}
    state = {"agreed": {"may": {"ilse's rack": {"when_short": True, "keep": {"saws": 12}}}}}
    assert not agreed.allowed("ilse's rack", state, nature, known(0)) and agreed.beside("ilse's rack", state, nature, known(0))
    assert not agreed.beside("ilse's rack", state, nature, known(3)) and not agreed.beside("ilse's rack", {}, nature, known(0))     # has some of one's own; no leave
    nature.manifest = SHOP
    assert not agreed.beside("ilse's rack", state, nature, known(0))        # being there does nothing


def test_sparing_gives_way_only_to_need_and_only_by_leave():
    nature = Village(1).minds["ada"].nature
    may = {"agreed": {"may": {"the mill's hearth": {}}}}
    def left(cold, state=may, thing="the mill's hearth"):
        p = {"nature": nature, "deficit": {**dict.fromkeys(nature.body, 0.0), "warmth": cold}, "seen": {}}
        return Goals().in_want({thing: 0.9}, state, {thing: {"kind": "burning hearth"}}, p).get(thing, 0)
    assert left(0.3) == 0.9 and abs(left(0.6) - 0.45) < 1e-9 and left(0.9) == 0
    assert left(0.9, {}) == 0.9 and left(0.9, thing="hearth") == 0.9


def test_nobody_gets_up_half_warm():
    nature, g, state = Village(1).minds["ada"].nature, Goals(), {"agreed": {"may": {"his": {}}}}
    def spared(cold, far):
        return bool(g.in_want({"his": 0.9}, state, {"his": {"kind": "burning hearth"}}, {"nature": nature, "deficit": {**dict.fromkeys(nature.body, 0.0), "warmth": cold}, "seen": {"his": {"minutes": far}}}))
    assert [spared(c, 0) for c in (0.3, 0.9, 0.3, 0.15, 0.05, 0.15)] == [True, False, False, False, True, True]
    spared(0.9, 0)
    assert spared(0.3, 5) and spared(0.3, 0)        # once one has left, it holds again


def test_one_stays_by_the_fire_until_one_is_warm():
    from enough import Enough
    nature, e, out = Village(1).minds["ada"].nature, Enough(), []
    for i in range(40):
        p = {"nature": nature, "deficit": {**dict.fromkeys(nature.body, 0.0), "warmth": 0.9 - i / 120}, "seen": {"his": {"minutes": 0}}}
        out.append(e.step({"commands": [{"do": "wait"}] if i % 5 == 1 else [], "intention": "his", "beside": ["his"], "restraint": {"his": 1.0}, "known": {"his": {"kind": "burning hearth"}}}, p, None)["enough_bids"].get("his", 0.0))
    assert out[0] == 0 and out[-1] > 0.3


def test_sitting_by_it_takes_nothing():
    from mind import Executive
    state = {"known": {"his": {"kind": "rack"}}, "restraint": {"his": 1.0}, "reflex_bids": {"his": 0.8}, "goal_bids": {"his": 0.5}, "goal_acts": {"his": "take"}}
    assert abs(Executive().totals(state)["his"] - 0.3) < 1e-9 and abs(Executive().totals({**state, "beside": ["his"]})["his"] - 0.8) < 1e-9     # what a goal would take from it does not draw


def test_ill_go_is_asked_read_and_done():
    life = Village(1, documents=True, heed="steps", talk=True, finds_out=True, exact=True, invited=True)
    m = next(iter(life.minds.values()))
    talk, state = m.module("talk"), {"known": {"river": {"kind": "river", "state": {}}}, "matters": [], "documents": {}}
    form = lambda: talk.schema("tomas", m.nature, ["river"], {}, [], state, "sonnet")["properties"]
    assert form()["goes"]["enum"] == ["none of these", "river"]
    m.nature.invited = False
    assert "goes" not in form()
    m.nature.invited = True
    life.step(3)
    talk.going = {"to": "river", "until": talk.clock + 120}
    life.step(2)
    assert m.state["going"][0]["steps"][0]["do"] == ["wait", "river"] and any(g["aim"].startswith("go to river") and g["step"] for g in m.state["goals"])
    for _ in range(200):
        if talk.going is None:
            break
        life.step(1)
    assert life.world.bodies["ada"].place == "river" and talk.clock < 119


def test_invited_reaches_everybody_and_is_saved():
    life = Village(1, documents=True, heed="steps", talk=True, exact=True, invited=True)
    assert all(load_mind(save_mind(m), life.world.manifest()).nature.invited for m in life.minds.values()) and not Village(1).minds["ada"].nature.invited


# ---- doing what one has just said (`sees_through`)

def through(**more):
    s = Shop()
    s.mind.nature.sees_through = True
    s.tick(RACK, ILSE, matters=[{"with": "ilse", "kind": "promised me", "what": "bring saws", "from": 1, "by": 60, "needs": {"who": "ilse", "did": "give", "target": "me", "what": ["saws"]}, **more}])
    return s


def how(s, what="bring saws"):
    m = s.mind.module("matters")
    return [x["state"] for x in [*m.over, *m.open] if x["what"] == what]


def test_what_is_laid_in_ones_store_is_given():
    s = through()
    for _ in range(9):
        s.tick(ILSE)
    s.mind.module("people").doing.clear()       # she is not at work on it herself: nothing ever ends in this shop
    s.tick(("my rack", "rack", {"saws": 14}))
    assert how(s) == ["open"]                   # somebody may still be seen to have done it
    for _ in range(7):
        s.tick(("my rack", "rack", {"saws": 14}))
    assert how(s) == ["kept"] and "you did not see it done" in tell_matter(s.mind.module("matters").over[0])


def test_a_life_saved_before_there_was_a_switch_goes_on():
    s = through()
    for name in ("found", "more", "brought"):
        s.mind.module("people").__dict__.pop(name, None)
    s.tick(("my rack", "rack", {"saws": 12}))
    assert how(s) == ["open"] and People.more == [] and People.brought == {}


def test_what_one_sees_put_there_is_given_too_and_settles_one_matter():
    s = through()
    s.mind.module("matters").open.append({**s.mind.module("matters").open[0], "id": "m9", "what": "bring more saws"})
    s.tick(("my rack", "rack", {"saws": 10}), ILSE)
    s.tick(("my rack", "rack", {"saws": 14}), ILSE, events=[{"type": "saw", "by": "ilse", "did": "oil", "target": "my rack", "what": "saws", "text": "ilse put saws in my rack"}])
    for _ in range(9):
        s.tick(("my rack", "rack", {"saws": 14}), ILSE)
    assert sorted(how(s) + how(s, "bring more saws")) == ["kept", "open"]


def test_without_the_switch_only_from_hand_to_hand():
    s = through()
    s.mind.nature.sees_through = False
    for _ in range(9):
        s.tick(ILSE)
    for _ in range(60):
        s.tick(("my rack", "rack", {"saws": 14}))
    assert how(s) == ["broken"]


def test_who_has_not_been_home_does_not_call_it_broken():
    s = through()
    for _ in range(70):
        s.tick(ILSE)
    assert how(s) == ["due"]
    for _ in range(9):
        s.tick(RACK)
    assert how(s) == ["broken"]                 # home, and nothing there


def test_having_said_so_ends_the_waiting():
    g = Goals()
    g.looked = {"shed": (100, "bare", 1440)}
    g.clock = 200
    assert not g.may_be_back("shed", {}, {"seen": {}})
    g.said_to_go = {"shed": 150}
    assert g.may_be_back("shed", {}, {"seen": {}})
    g.looked = {"shed": (180, "bare", 1440)}            # one has been there since
    assert not g.may_be_back("shed", {}, {"seen": {}})


def test_what_kept_one_is_told():
    life = Village(1, documents=True, heed="steps", talk=True, finds_out=True, exact=True, invited=True, sees_through=True)
    m = life.minds["ada"]
    talk = m.module("talk")
    life.step(3)
    talk.going = {"to": "fallen wood", "until": talk.clock + 120, "said": talk.clock}
    life.world.bodies["ada"].warmth = .2
    for _ in range(8):
        life.world.bodies["ada"].warmth = .2
        life.step(1)
    assert talk.going["until"] - talk.going["said"] > 120        # the time does not run while the cold keeps her
    assert "your warmth was low and came first" in " ".join(tell_kept_from(m.state)) and tell_kept_from({}) == []


def test_one_talk_one_plan():
    from planning import Planner
    p = Planner(talking=True)
    p.clock, p.noticed, p.reasons = 100, 95, {"heed! 1": "she said"}
    assert p.held_up({"in_talk": True}, None) and not p.held_up({"in_talk": False}, None) and not p.held_up({}, None)
    p.noticed = 10
    assert not p.held_up({"in_talk": True}, None)         # not for ever
    p.noticed, p.reasons = 95, {"heed! 1": "she said", "danger": "x"}
    assert not p.held_up({"in_talk": True}, None)


def test_sees_through_reaches_everybody_and_is_saved():
    life = Village(1, documents=True, heed="steps", talk=True, exact=True, invited=True, sees_through=True)
    assert all(load_mind(save_mind(m), life.world.manifest()).nature.sees_through for m in life.minds.values()) and not Village(1).minds["ada"].nature.sees_through


# ---- sharing a fire and an evening (`shares`)

def sharing(may=("ilse",), **first):
    """One's own rack, in which a press uses up saws where they lie."""
    s = Shop()
    s.mind.nature.shares = True
    s.mind.nature.verbs = {**s.mind.nature.verbs, "press": {"text": "press", "on": ["rack", "busy rack"], "serves": ["food"], "minutes": 5, "into": {"what": "saws", "shows": "busy rack", "at_most": 8}}}
    people = s.mind.module("people")
    return s, people, s.mind.nature, {"my rack": dict.fromkeys(may, {})} if may else {}


def lost(people, nature, lets, kind, was, now, before="rack", near_by="ilse"):
    people.clock += 30
    people.own, people.looked, people.spent = {"my rack saws": [was, people.clock - 30, 0.0, was]}, {"my rack": before}, set()
    people.person(near_by)["seen"] = {"when": people.clock - 10, "at": ["my rack"]}
    people.look_after(nature, {"seen": {"my rack": {"kind": kind, "minutes": 0, "state": {"saws": now}}}, "events": []}, {"my rack"}, ["my rack"], [], [], lets)
    return people.missing


def test_what_went_into_the_fire_is_told_as_that_and_as_one_thing():
    s, people, nature, lets = sharing()
    lost(people, nature, lets, "busy rack", 20, 16)
    x = lost(people, nature, lets, "busy rack", 16, 12, before="busy rack")
    assert len(x) == 1 and (x[0]["times"], x[0]["much"]) == (2, 8) and "went into the busy rack" in tell_loss(x[0]) and "ilse was near" in tell_loss(x[0])


def test_what_a_fire_cannot_explain_is_still_a_loss():
    for kind, was, now, before, may in (("rack", 20, 16, "rack", ("ilse",)), ("busy rack", 30, 16, "rack", ("ilse",)), ("busy rack", 20, 16, "busy rack", ())):
        s, people, nature, lets = sharing(may)
        assert not lost(people, nature, lets, kind, was, now, before)[0].get("into"), (kind, was, now, before, may)
    s, people, nature, lets = sharing()
    nature.shares = False
    assert not lost(people, nature, lets, "busy rack", 20, 16)[0].get("into")


def evening(minutes, hours=1, gone=(), asleep=()):
    """Ilse promised to be at one's rack for so long. Minutes in `gone` she is not seen there, and in `asleep` one sees nobody."""
    s = Shop()
    s.mind.nature.verbs = {**s.mind.nature.verbs, "nap": {"text": "nap", "on": ["rack"], "serves": ["rest"], "unaware": True}}
    m = s.mind.module("matters")
    x = {"id": "m1", "with": "ilse", "kind": "promised me", "what": "sit with me", "from": 0, "by": 90, "needs": {"who": "ilse", "at": "my rack", "hours": hours}, "state": "open", "said": 0, "there": 0, "minutes": 0, "rose": [], "then": {}, "trace": None, "steps": None, "own": False}
    m.open, m.clock = [x], 0
    for t in range(minutes):
        m.clock += 1
        seen = {"my rack": {"kind": "rack", "minutes": 0}, **({} if t in gone or t in asleep else {"ilse": {"kind": "person", "minutes": 0, "state": {}}})}
        if x in m.open:
            m.stays(x, x["needs"], {"errand": "nap", "intention": "my rack"} if t in asleep else {}, {"nature": s.mind.nature, "seen": seen}, [])
    return x


def test_an_evening_is_not_over_on_arrival():
    assert evening(1)["state"] == "open" and evening(50)["state"] == "kept"


def test_who_leaves_at_once_has_not_kept_it_and_who_leaves_early_is_known_to():
    assert evening(70, gone=range(2, 99))["state"] == "broken"
    x = evening(70, gone=range(30, 99))
    assert x["state"] == "kept" and "stayed for 30 minutes of the 1 hours" in tell_matter(x)


def test_what_one_slept_through_is_not_held_against_anybody():
    assert evening(50, asleep=range(5, 45))["state"] == "kept" and evening(50, asleep=range(5, 45))["stayed"] >= 45
    x = evening(70, asleep=range(5, 40), gone=range(40, 99))
    assert x["state"] == "kept" and "at least 5 minutes" in tell_matter(x) and "for 35 minutes more you were asleep or out" in tell_matter(x)


def test_shares_reaches_everybody_and_is_saved():
    life = Village(1, documents=True, heed="steps", talk=True, exact=True, shares=True)
    assert all(load_mind(save_mind(m), life.world.manifest()).nature.shares for m in life.minds.values()) and not Village(1).minds["ada"].nature.shares


# ---- what weighs on one comes up (`speaks_up`)

def at_a_loss(looks="forest floor", pull=.45, hour=12, carrying="nothing", below=15):
    """Ada at home with little wood. How the forest looked when she was last there."""
    from hamlet import DAY
    from villager import Life
    life = Life(0).step(2)
    m, b = life.minds["ada"], life.world.bodies["ada"]
    life.world.t, goals = hour * 60, m.module("goals")
    b.carrying, b.amount = carrying, 0 if carrying == "nothing" else 4
    p = m.sense(life.world.observe()["ada"], [])
    known = {**m.state["known"], **p["seen"]}
    known["hearth"] = {**known["hearth"], "state": {**known["hearth"].get("state", {}), "wood": 9}}
    for t in ("fallen wood", "driftwood"):
        if t in known:
            known[t] = {**known[t], "kind": looks}
    goal = {"aim": "wood at home", "skill": "fetch wood", "pull": pull, "while": [{"thing": "hearth", "state": "wood", "below": below}]}
    from goals import skills_of
    return goals, goals.at_a_loss([goal], [], skills_of(m.state, m.nature), known, p)


def test_to_know_no_source_is_to_be_at_a_loss():
    goals, out = at_a_loss()
    assert [(x["lacks"], x["left"], x["for"]) for x in out] == [("hearth wood", 9, 0)] and "fallen wood" in out[0]["bare"]
    assert at_a_loss("firewood")[1] == []           # there is some to be had


def test_darkness_is_no_loss_and_a_fish_in_hand_is_no_way():
    assert at_a_loss("firewood", hour=1)[1] == []
    assert at_a_loss(carrying="food")[1] != []


def test_only_what_is_important_and_short_weighs_on_one():
    assert at_a_loss(pull=.25)[1] == [] and at_a_loss(below=5)[1] == []


LOSS = {"aim": "saws at hand", "lacks": "my rack saws", "thing": "my rack", "what": "saws", "left": 2, "bare": ["the yard"], "for": 200}


def weighing(loss=LOSS, seen=None, clock=9000, **state):
    talk, nature = Talk(), Shop().mind.nature
    talk.clock = clock
    state = {"people": {"ilse": {}}, "matters": [], "at_a_loss": [loss] if loss else [], "known": {"my rack": {"kind": "rack"}, "ilse's rack": {"kind": "rack"}}, **state}
    again = lambda: (talk.bring_up({"ilse": seen or {"state": {}}}, state, nature), [i["text"] for i in talk.items.get("ilse", ())])[1]
    return talk, state, again


def test_meeting_somebody_brings_it_to_mind():
    _, _, again = weighing()
    assert len(again()) == 1 and len(again()) == 1 and "2 saws" in again()[0] and "the yard" in again()[0]      # it does not pile up
    assert weighing(seen={"state": {"asleep": True}})[2]() == [] and weighing({**LOSS, "for": 30})[2]() == [] and weighing(people={})[2]() == []


def test_it_does_not_come_up_all_the_time():
    talk, state, again = weighing()
    talk.brought_up = {("ilse", "my rack saws"): (8900, 2)}
    assert again() == []
    talk.clock = 8900 + 1500
    assert again() == []
    state["at_a_loss"] = [{**LOSS, "left": 1}]      # half of it is gone since
    assert len(again()) == 1
    state["at_a_loss"], talk.clock = [LOSS], 8900 + 4 * 1440
    assert len(again()) == 1


def test_not_while_something_about_it_is_open_or_one_has_leave():
    m = {"with": "ilse", "kind": "promised me", "what": "bring some saws", "needs": {"what": ["saws"]}}
    assert weighing(matters=[m])[2]() == [] and len(weighing(matters=[{**m, "what": "sing", "needs": None}])[2]()) == 1
    assert weighing(agreed={"may": {"ilse's rack": {}}})[2]() == []


def test_words_that_nobody_heard_did_not_bring_it_up():
    talk, _, _ = weighing()
    talk.brought_up = {("ilse", "my rack saws"): (8900, 2)}
    talk.keep_for_later({"with": "ilse", "words": "Have you any saws?", "items": [{"lacks": ("my rack saws", 2)}]})
    assert talk.brought_up == {}


def tired(may=(), rest=.4, asleep=False, near=True):
    """Ada tired beside Ilse's cot. Her own is far off, in a room gone cold."""
    talk, nature = Talk(), Shop().mind.nature
    talk.clock, nature.temperament = 9000, {**nature.temperament, "mine": ["my cot"], "theirs": {"ilse": ["her cot"]}}
    nature.uses, nature.serves = lambda kind: ["nap"] if kind == "cot" else [], lambda kind, senses=None: ["rest"] if kind == "cot" else []
    cot = lambda m: {"kind": "cot", "minutes": m, "pos": None}
    state = {"people": {"ilse": {}}, "matters": [], "known": {"my cot": cot(20), "her cot": cot(0), "my lamp": {"kind": "dead lamp"}}, "agreed": {"may": dict.fromkeys(may, {})},
             "harsh": {"my cot": {"needs": ["rest"], "price": .4, "beside": ["my lamp"]}}}
    percept = {"deficit": {"rest": rest}, "seen": {"her cot": cot(0)} if near else {}, "pos": None}
    talk.bring_up({"ilse": {"state": {"asleep": asleep}}}, state, nature, percept)
    return [i["text"] for i in talk.items.get("ilse", ())]


def test_to_need_a_bed_beside_somebody_s_bed_comes_up():
    assert len(tired()) == 1 and all(x in tired()[0] for x in ("my cot", "20 minutes", "dead lamp", "her cot", "no leave"))
    assert tired(may=["her cot"]) == tired(rest=.1) == tired(asleep=True) == tired(near=False) == []


def test_speaks_up_reaches_everybody_and_is_saved():
    life = Village(1, documents=True, heed="steps", talk=True, plans=True, speaks_up=True)
    assert all(load_mind(save_mind(m), life.world.manifest()).nature.speaks_up for m in life.minds.values()) and not Village(1).minds["ada"].nature.speaks_up


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
