"""python test_impressions.py     (no network, no subscription use)"""
import json

from controller import load_mind, save_mind
from heed import Heed
from impressions import SYSTEM, Impressions
from impressions_check import lives, opinion
from mind import PERSON, Mind
from people import Matters, People, Restraint, tell_people
from test_people import ILSE, ME, RACK, SHOP, saw
from village import Village
from models import FakeClaude, FakeJev, Models
from people_check import Tomas
from planning import SYSTEM as PLAN
from talk_check import Polite, jev, understands
import random


class Nights:
    """The workshop with a short day: what happens, and what is made of it. `says`(prompt) -> what Opus answers"""
    def __init__(self, says=opinion):
        self.m = Impressions()
        self.mind, self.t, self.rng, self.says, self.asked, self.answers = Mind(SHOP, ME, extra=[People(), Restraint(), Matters(), self.m]), 0, random.Random(1), says, [], []
        self.n = 0

    def tick(self, *events, promise=None, things=(RACK, ILSE)):
        if promise:
            self.n += 1
            self.mind.state["understood"] = {"n": self.n, "matters": [{"with": "ilse", "kind": "promised me", "what": f"{promise} {self.n}", "from": self.t, "by": self.t + 60, "needs": {"who": "ilse", "did": "give", "target": "me", "what": "saw"}}]}
        o = {"tick": self.t, "body": {"strength": 100, "calm": 90}, "senses": {"carrying": "nothing"}, "events": list(events), "affordances": [],
             "things": [{"id": n, "kind": k, "minutes_away": 0, "state": s} for n, k, s in things], "paths": {"my rack": 0, "ilse's rack": 3, "ilse's tea": 3}}
        self.t += 1
        _, thoughts = self.mind.tick(o, self.rng, self.answers)
        mine = [x for x in thoughts if x["id"].startswith("i")]
        self.asked += mine
        self.answers = [{"id": x["id"], "answer": self.says(x["request"])} for x in mine]
        return self

    def until_night(self):
        for _ in range((self.t // 1440 + 1) * 1440 + 5 - self.t):
            self.tick()
        return self

    def thinks(self):
        return [x["so"] for x in self.m.of.get("ilse", {"lines": []})["lines"]]


GIVES = saw("give", "you", "saw")


def test_nothing_new_and_nothing_is_asked():
    s = Nights().until_night().until_night()
    assert not s.asked and "impressions" in s.mind.state


def test_an_opinion_can_change():
    s = Nights()
    for _ in range(3):
        s.tick(promise="a saw").until_night()
    assert s.thinks() == ["NOT TO BE RELIED ON"]
    for _ in range(4):
        s.tick(promise="a saw").tick(GIVES).until_night().until_night()
    assert s.thinks() == ["CAN BE RELIED ON"] and len(s.m.of["ilse"]["lines"][0]["against"]) == 3        # and the old is not forgotten


def test_it_is_told_with_how_much_it_rests_on():
    s = Nights().tick(promise="a saw").until_night()
    told = "\n".join(tell_people(s.mind.state, s.t))
    assert "what you make of ilse: NOT TO BE RELIED ON (rests on 1 thing between you)" in told
    assert "impressions" not in Mind(SHOP, ME, extra=[People(), Restraint(), Matters()]).state


def test_what_cannot_stand_is_refused_and_the_old_stays():
    line = lambda **x: {"so": "a line", "on": ["d1"], "against": [], **x}
    s = Nights(lambda r: {"thought": "", "lines": [{"so": "kept it", "on": ["m1"], "against": []}]}).tick(promise="a saw").tick(GIVES).until_night()
    assert s.thinks() == ["kept it"]
    mine = {"id": "d99", "when": s.t, "by": "me", "how": "said", "to": ["ilse"], "text": "Thank you for the oil."}
    s.mind.state["people"]["ilse"]["dealings"].append(mine)
    s.says = lambda r: {"thought": "", "lines": [line(on=["d99"]), line(on=[]), line(on=["d77"]), line(so=""), line(so="x" * 900), line(against=["m9"])]}
    s.tick(promise="a saw").until_night()
    assert s.thinks() == ["kept it"] and len(s.m.history[-1]["refused"]) == 6
    s.says = lambda r: {"thought": "", "lines": []}
    s.tick(promise="a saw").until_night()
    assert s.thinks() == []                 # but to think nothing of somebody any more is an answer


def test_two_days_between_unless_it_is_grave():
    s = Nights().tick(GIVES).tick(GIVES).until_night().tick(GIVES).tick(GIVES).until_night()
    assert len(s.asked) == 1
    s.tick(saw("take", "my rack", "saw")).until_night()
    assert len(s.asked) == 2 and "[d" in s.asked[-1]["request"]["prompt"].split("What weighed before that")[1]


def test_a_promise_and_the_gift_that_keeps_it_are_one_thing():
    s = Nights().tick(promise="a saw").tick(GIVES).until_night()
    assert [e[0] for e in s.m.entries("ilse", s.mind.state)] == ["m1"] and s.m.of["ilse"]["lines"][0]["on"] == ["m1"]


def test_a_claim_is_shown_beside_what_was_known():
    s = Nights().tick({"type": "heard", "by": "ilse", "to": ["you"], "words": "I oiled it.", "text": "ilse said to you: I oiled it."})
    s.mind.state["heeded"] = [{"by": "ilse", "text": "ilse said to you: I oiled it.", "claims": True}]
    s.tick()
    s.mind.state["heeded"], s.mind.state["weighed"] = [], [{"by": "ilse", "text": "ilse said to you: I oiled it.", "beside": "my rack shine 3"}]
    s.tick(GIVES)
    s.mind.state["weighed"] = []
    s.until_night()
    assert "ilse said: I oiled it. (you have only their word for it; you knew then: my rack shine 3)" in s.asked[0]["request"]["prompt"]


def test_a_mind_can_be_saved_while_it_thinks():
    s = Nights().tick(GIVES).tick(GIVES)
    while not s.asked:
        s.tick()
    twin = load_mind(json.loads(json.dumps(save_mind(s.mind))), SHOP)
    assert twin.module("impressions").waiting["who"] == "ilse" and json.dumps(save_mind(twin)) == json.dumps(save_mind(s.mind))


def test_whoever_plans_reads_it_too():
    plans = []
    def slow(r):
        if r["system"] == SYSTEM:
            return opinion(r)
        if r["system"].startswith(PLAN):
            plans.append(r["prompt"])
            return {"thought": "", "goals": [], "tell": []}
        return words(r)
    tomas = Tomas(True)
    life = Village(46, scripts={"tomas": tomas}, heed="steps", talk=True, plans=True, impressions=True, seed=46, models=Models(cap=999, opus_cap=99, claude=FakeClaude(slow), jev=FakeJev(jev(lambda f: "own words"))))
    tomas.__class__ = Polite
    words = understands(lambda: life.minds["ada"].module("talk").clock)
    life.step(9 * 1440)
    assert "what you make of tomas" not in plans[0] and "what you make of tomas" in plans[-1]


def test_a_life_beside_the_scripted_neighbour():
    out = lives(46)
    assert out["alive"] and out["asked"] and not out["late"] + out["lost"] + out["empty"] and not out["arrived"][False] and out["arrived"][True]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
