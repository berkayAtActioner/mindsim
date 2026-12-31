"""python test_documents.py     (no network, no subscription use)"""
import json
import random

import documents_check as C
import talk_check
from controller import load_mind, save_mind
from documents import MOST, SYSTEM, Documents
from mind import Mind
from people import Matters, People, Restraint, tell_people
from test_people import ILSE, ME, RACK, SHOP, saw
from village import Village

NOTHING = {"thought": "", "old": [], "new": [], "no_place": ""}
GIVES = saw("give", "you", "saw")


def said(words, by="ilse"):
    return {"type": "heard", "by": by, "to": ["you"], "words": words, "text": f"{by} said to you: {words}"}


def line(section="think", so="Ilse lends her saw.", on=("d1",), person="ilse"):
    return {"person": person, "section": section, "so": so, "on": list(on)}


class Nights:
    """The workshop, and what is made of each day. `says`(request) -> what Opus answers"""
    def __init__(self, says=lambda r: NOTHING):
        self.m = Documents()
        self.mind, self.t, self.rng, self.says, self.asked, self.answers = Mind(SHOP, ME, extra=[People(), Restraint(), Matters(), self.m]), 0, random.Random(1), says, [], []

    def tick(self, *events):
        o = {"tick": self.t, "body": {"strength": 100, "calm": 90}, "senses": {"carrying": "nothing"}, "events": list(events), "affordances": [],
             "things": [{"id": n, "kind": k, "minutes_away": 0, "state": s} for n, k, s in (RACK, ILSE)], "paths": {"my rack": 0, "ilse's rack": 3, "ilse's tea": 3}}
        self.t += 1
        _, thoughts = self.mind.tick(o, self.rng, self.answers)
        mine = [x for x in thoughts if x["id"].startswith("i")]
        self.asked += [x["request"] for x in mine]
        self.answers = [{"id": x["id"], "answer": self.says(x["request"])} for x in mine]
        return self

    def night(self):
        for _ in range((self.t // 1440 + 1) * 1440 + 5 - self.t):
            self.tick()
        return self

    def lines(self, who="ilse"):
        return {i: x["so"] for i, x in self.m.of.get(who, {"lines": {}})["lines"].items()}


def test_a_day_without_anything_between_two_needs_no_call():
    s = Nights().tick(GIVES).night().night()
    assert len(s.asked) == 1                # the first night only
    assert s.tick(said("Good day.")).night().asked[1:]


def test_the_document_from_before_and_the_day_go_in_and_lines_stay_word_for_word():
    s = Nights(lambda r: {**NOTHING, "new": [line()]}).tick(GIVES).night()
    s.says = lambda r: NOTHING
    s.tick(said("The well is low.")).night().tick(said("It rains.")).night()
    p = s.asked[-1]["prompt"]
    assert s.lines() == {"l1": "Ilse lends her saw."} and "[l1] Ilse lends her saw." in p and "It rains." in p and "The well is low." not in p
    assert "[d1]" in p.split("What the older lines rest on:")[1].split("What this day brought")[0]        # what a line rests on is always shown again


def test_keep_change_and_drop():
    s = Nights(lambda r: {**NOTHING, "new": [line(so="one"), line(so="two"), line(so="three")]}).tick(GIVES).night()
    s.says = lambda r: {**NOTHING, "old": [{"line": "l1", "do": "keep", "so": "ignored", "on": []}, {"line": "l2", "do": "change", "so": "two, but late", "on": ["d2"]}, {"line": "l3", "do": "drop", "so": "", "on": []}]}
    s.tick(GIVES).night()
    assert s.lines() == {"l1": "one", "l4": "two, but late"} and [x["so"] for x in s.m.gone] == ["three", "two"]
    assert {k: s.m.history[-1][k] for k in ("kept", "changed", "dropped", "new")} == {"kept": 1, "changed": 1, "dropped": 1, "new": 0}


def test_what_cannot_stand_is_refused():
    bad = [line(on=[]), line(on=["d77"]), line(so=""), line(so="x" * 900), line(person="nobody"), line(section="moments", on=["d2"]), line(so="good"), line(so="good")]
    s = Nights(lambda r: {**NOTHING, "new": [*bad, line("stand", "I lend her my saw.", ["d2"])], "old": [{"line": "l99", "do": "drop", "so": "", "on": []}]}).tick(GIVES)
    s.mind.state["people"]["ilse"]["dealings"].append({"id": "d2", "when": 1, "by": "me", "how": "said", "to": ["ilse"], "text": "You may take my saw."})
    s.night()
    assert list(s.lines().values()) == ["good", "I lend her my saw."] and len(s.m.history[0]["refused"]) == 8
    assert "I lend her my saw. (since just now; only you have said this)" in "\n".join(tell_people(s.mind.state, s.m.clock))
    s.says = lambda r: {**NOTHING, "new": [line(so=f"line {i}", on=["d3"]) for i in range(9)]}
    s.m.of, s.mind.module("people").noted = {}, 2
    s.tick(GIVES).night()
    assert len(s.lines()) == MOST["think"]              # a night makes room or leaves it


def test_one_call_for_all_who_had_a_part_in_the_day():
    s = Nights(lambda r: {**NOTHING, "new": [line(on=["d2"]), line(person="jon", so="Jon is short with me.", on=["d2"])]})
    s.tick(GIVES).tick(said("Out of my way.", by="jon")).night()
    assert len(s.asked) == 1 and "==== ilse ====" in s.asked[0]["prompt"] and "==== jon ====" in s.asked[0]["prompt"]
    assert not s.lines() and s.lines("jon") == {"l1": "Jon is short with me."}      # what Jon said shows nothing about Ilse


def test_what_is_agreed_is_written_down_at_once_and_replaces_what_it_ends():
    s = Nights().tick(said("Take my saw when you like."))
    note = lambda n, so, ends=(): s.mind.state.update(noted_down={"n": n, "notes": [{"with": "ilse", "section": "stand", "so": so, "ends": list(ends)}]})
    note(1, "I may take her saw.")
    s.tick().tick()
    assert s.lines() == {"l1": "I may take her saw."} and s.m.of["ilse"]["lines"]["l1"]["on"] == ["d1"]
    note(2, "", ["l1"])
    s.tick(said("I need my saw myself.")).tick()
    assert not s.lines() and s.m.gone[0]["so"] == "I may take her saw."


def test_all_that_came_after_the_document_is_told_with_it():
    s = Nights(lambda r: {**NOTHING, "new": [line(), line("moments", "She gave me her saw in the storm.")]}).tick(GIVES).night()
    for i in range(20):
        s.tick(said(f"word {i}"))
    told = lambda **k: "\n".join(tell_people(s.mind.state, s.m.clock, **k))
    assert all(f"word {i}" in told(last=5) for i in range(20)) and "[l1]" in told(ids=True) and "[l1]" not in told()
    assert "in the storm" in told() and "in the storm" not in told(sections=("stand", "open"))


def test_promises_are_counted_by_kind_and_in_order():
    m = lambda state, what, ended, kind="promised me": {"with": "ilse", "kind": kind, "what": "x", "state": state, "ended": ended, "needs": {"who": "ilse", "did": "give", "target": "me", "what": [what]}}
    state = {"people": {"ilse": {"seen": None, "dealings": []}}, "documents": {}, "settled": [m("kept", "wood", 9), m("broken", "wood", 5), m("broken", "fish", 7), m("kept", "oil", 8, "promised by me")]}
    told = "\n".join(tell_people(state, 100))
    assert "promises, ilse to you: give wood: 1 of 2 kept (in this order, the latest last: broken, kept)" in told and "give fish: 0 of 1 kept" in told and "you to ilse: give oil: 1 of 1 kept" in told


def test_a_mind_can_be_saved_with_its_documents():
    s = Nights(lambda r: {**NOTHING, "new": [line()]}).tick(GIVES).night().tick(GIVES)
    twin = load_mind(json.loads(json.dumps(save_mind(s.mind))), SHOP)
    assert twin.module("documents").of == s.m.of and json.dumps(save_mind(twin)) == json.dumps(save_mind(s.mind))


def test_without_documents_nothing_is_asked_or_told_differently():
    life = Village(3, seed=3).step(5)
    assert "documents" not in life.minds["ada"].state and "noted_down" not in life.minds["ada"].state


def test_a_document_is_private():
    """Two minds who talk every day. What one has written about the other is never in a question that is asked for the other."""
    secret = lambda a: f"THOUGHT OF {a.upper()} ALONE"

    def answer(r):
        if r["system"] == SYSTEM:
            me = "ada" if "You are Ada" in r["prompt"] else "tomas"
            new = r["schema"]["properties"]["new"]["items"]["properties"]
            return {**NOTHING, "new": [{"person": p, "section": "think", "so": secret(me), "on": new["on"]["items"]["enum"]} for p in new["person"]["enum"]]}
        out = talk_check.chatters(r)
        return {**out, "notes": []} if "say" in out else out
    make = Village.__init__
    Village.__init__ = lambda self, *a, **k: make(self, *a, **{**k, "documents": True})
    try:
        life = talk_check.both(46, claude=answer, days=4)
    finally:
        Village.__init__ = make
    asked = [(a, str(r)) for _, a, r in life.models.requests]
    for a, b in (("ada", "tomas"), ("tomas", "ada")):
        assert life.minds[a].state["documents"][b]["lines"]["l1"]["so"] == secret(a)
        assert any(secret(a) in r for who, r in asked if who == a)          # it is really used
        assert not any(secret(a) in r for who, r in asked if who == b)


def test_whoever_speaks_can_write_it_down_and_it_holds_once_it_was_heard():
    def answer(r):
        if r["system"] == SYSTEM:
            return NOTHING
        out = talk_check.chatters(r)
        first = "say" in out and "[l" not in r["prompt"]
        return {**out, "notes": [{"section": "stand", "so": "We share the net.", "ends": ["none of these"]}, {"section": "think", "so": "not from here", "ends": []}] * first} if "say" in out else out
    make = Village.__init__
    Village.__init__ = lambda self, *a, **k: make(self, *a, **{**k, "documents": True})
    try:
        life = talk_check.both(46, claude=answer, days=2)
    finally:
        Village.__init__ = make
    for a, b in (("ada", "tomas"), ("tomas", "ada")):
        lines = life.minds[a].state["documents"][b]["lines"]
        assert [x["so"] for x in lines.values()] == ["We share the net."] and all(x["on"] for x in lines.values())
        assert any("not written down" in x for h in life.minds[a].module("talk").history for x in h["refused"])


def test_said_on_day_2_and_asked_on_day_20():
    d = C.base(("tomas", True))[1]
    for how, words in (("agreed", "We said yes."), ("refused", "We said no."), ("taken back", "We said no.")):
        x = C.lived(("tomas", "larder", how, "writes well", d))
        assert x["said"] == words and x["alive"] and not x["shown"] and not x["refused"]
    assert C.lived(("tomas", "larder", "taken back", "never corrects", d))["said"] == "We said yes."


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
