"""Worry, resolves and the fast moment (worry.py, alarm.py). No model is called."""
import copy

from alarm import AWAY, CALL, CAN, GO, KEEP, LET, NOTHING, OPEN, SYSTEM, WATCH, Alarm
from heed import DANGER, form, questions
from hamlet import DAY
from mind import IDLE
from safety_check import NIGHT, RESOLVES, Out, body as put, fixed, life, models, night
from village import among
from wolves import WOLVES
from worry import Worry, tell_worry


def stays(mind):
    """Nothing draws them anywhere. What the alarm does is not asked of the gut."""
    mind.module("executive").current = None
    mind.module("executive").choose = lambda state, rng: IDLE


def at_home(who="ada", other=None, **how):
    """A winter night at home, awake, and nothing to do."""
    v = life(3, (who,), {"tomas": other or Out()}, **how)
    v.step(2)
    w = v.world
    w.t, w.year["storms"] = NIGHT, []
    for _ in range(3):
        put(w, ada="house", tomas="hill")
        v.minds[who].module("executive").current = None
        v.step(1)
    stays(v.minds[who])
    put(w, ada="house")
    return v, v.minds[who], w


def test_worry_fades_and_the_same_thing_does_not_pile_up():
    x = Worry()
    x.raise_("loss larder", .4, "less food")
    x.raise_("loss larder", .2, "less food again")
    assert len(x.causes) == 1 and x.now(x.causes[0]) == .4
    x.clock += 2 * DAY
    assert abs(x.now(x.causes[0]) - .2) < 1e-9
    x.raise_("loss larder", .2, "less food")
    assert len(x.causes) == 2 and x.n == 2
    assert tell_worry({"level": .05, "causes": []}, 9) == ["How safe you feel: not worried."]


def test_thorns_do_not_make_one_worry():
    v, mind, w = at_home()
    b = w.bodies["ada"]
    seen = w.observe()["ada"]
    seen["events"].append({"type": "hurt", "text": "a thorn pricks you"})
    twin = copy.deepcopy(mind)
    twin.tick(seen, v.rngs["ada"])
    assert twin.state["worry"]["level"] == 0 and b.alive


def test_what_others_tell_of_a_danger_counts_half():
    said = {"how_they_know": "said to them"}
    assert "danger" not in questions(said, True, True) and questions(said, True, True, True)["danger"] == DANGER and "danger" not in questions({"how_they_know": "overheard"}, danger=True)
    assert "danger" in form(True, True, True)["required"] and "danger" not in form(True, True, False)["required"]

    class Tells(Out):
        n = 0
        def tick(self, o, rng, answers=()):
            self.n += 1
            return ([{"do": "say", "to": ["ada"], "words": "Wolves were at my door last night.", "id": "s"}] if self.n == 9 else []), []
    v, mind, w = at_home(other=Tells())
    w.houses["house"].fire = 300            # by its light one sees who it is
    put(w, ada="house", tomas="house")
    v.step(12)
    assert 0 < mind.state["worry"]["level"] <= .15 and "only their word" in mind.state["worry"]["causes"][0]["text"] and mind.state["worry"]["n"] == 0


def test_nobody_is_barred_out_who_lives_here():
    homes = {"ada": "house", "tomas": "house"}
    v = life(3, ("ada",), {"tomas": Out()}, homes=homes)
    v.step(2)
    mind, w = v.minds["ada"], v.world
    assert among(homes, safety=True)["ada"]["with"] == ["tomas"]
    w.t, w.year["storms"] = NIGHT, []
    mind.module("worry").raise_("loss larder", .5, "less food")
    put(w, ada="house", tomas="hill")
    v.step(5)
    assert not mind.state["cares"] and w.houses["house"].door == "door"
    w.houses["house"].keys = ["ada", "tomas"]
    v.step(3)
    assert mind.state["cares"]
    w.houses["house"].keys = None
    put(w, ada="house", tomas="house")      # in the dark he is "somebody", and it may well be him
    mind.module("executive").current = None
    had = mind.state["worry"]["level"]
    v.step(5)
    assert mind.state["cares"] and mind.state["worry"]["level"] <= had and not mind.module("alarm").history and not mind.module("alarm").moment
    stays(mind)
    del mind.module("executive").choose
    for _ in range(90):
        v.step(1)
        if w.houses["house"].door != "door":
            break
        if w.bodies["ada"].place != "house" or w.bodies["ada"].to:
            put(w, ada="house")
            mind.module("executive").current = None
    assert w.houses["house"].door == "barred door"


class Comes:
    """Goes to the farm, and does one thing there."""
    def __init__(self, verb, at=5):
        self.verb, self.at, self.n = verb, at, 0

    def tick(self, o, rng, answers=()):
        self.n += 1
        here = any(t["id"] == "the farm's door" for t in o["things"])
        does = any(a["verb"] == self.verb for a in o["affordances"])
        return ([{"do": self.verb, "target": "the farm's door" if self.verb != "take_out" else "the farm's larder", "id": f"c{self.n}"}] if here and does and self.n % self.at == 0 else []), []


def test_a_knock_can_be_answered_by_opening_and_only_what_can_be_done_is_asked():
    asked = []
    def decides(facts, options):
        asked.append((facts["just_now"], list(options)))
        return OPEN if OPEN in options else LET
    v, mind, w = at_home(other=Comes("knock"), models=models(decides))
    w.houses["house"].door = "barred door"
    w.bodies["tomas"].place, w.bodies["tomas"].out = "house", True
    for _ in range(25):
        v.step(1)
        if w.houses["house"].door == "door":
            break
    knock = next(x for x in asked if "knocks" in x[0])
    assert OPEN in knock[1] and not any(GO in x[1] for x in asked) and w.houses["house"].door == "door"


def test_an_open_door_can_still_be_shut_and_then_it_is_over():
    v, mind, w = at_home(models=models(fixed(KEEP)))
    x = mind.module("alarm")
    x.heard = {"thing": "door", "text": "something scratches at the door", "when": x.clock}
    v.step(4)
    assert w.houses["house"].door == "barred door" and x.moment["acts"] == [KEEP]
    v.step(20)
    assert x.moment is None and not mind.state["alarm"]["on"] and x.history[-1]["acts"][0] == KEEP


def test_somebody_who_takes_before_ones_eyes_is_called_out_to():
    v, mind, w = at_home(other=Comes("take_out", 1), resolves=[{"when": "taking", "do": WATCH, "call": True, "so": "I will not touch him."}])
    h = w.houses["house"]
    h.fire, h.larder = 300, {"fresh": 8.0, "grain": 0.0}
    put(w, ada="house", tomas="house")
    heard = []
    for _ in range(12):
        v.step(1)
        heard += [e["words"] for e in w.bodies["tomas"].events if e["type"] == "heard"]
    m = [*mind.module("alarm").history, mind.module("alarm").moment or {"kind": ""}][0]
    assert m["kind"] == "taking" and heard[0] == "Leave that alone!" and m["by"] == "jev", (m, heard)
    assert any(d["by"] == "me" and d["text"] == "Leave that alone!" for d in mind.state["people"]["tomas"]["dealings"])


def test_without_an_answer_what_was_resolved_holds():
    for resolves, acts in ((RESOLVES(GO), GO), ((), LET)):
        v, mind, w = at_home(resolves=resolves, wolves=True)
        x = mind.module("alarm")
        x.clock_was = x.clock
        x.moment = {"kind": "animal", "name": WOLVES, "text": "wolves are here", "minute": x.clock, "did": None, "acts": [], "call": False, "by": None, "asked": 1, "deed": None, "wounds": 0, "events": [], "sign": 0,
                    "options": {GO: {"do": ["drive_off", WOLVES]}, LET: {"do": None}}}
        x.decide(None, {}, .5, "silence", {"percept": 0})
        assert x.moment["acts"] == [acts] and x.act["on"] == (acts == GO)


def test_code_alone_follows_resolves_to_the_letter():
    a, b = night(1, "ada", RESOLVES(GO), worry="code"), night(1, "ada", (), worry="code")
    assert a["fought"] and not b["fought"] and not any("call" in r.get("questions", {}) for r, _ in a["life"].models.got)


def test_who_gets_away_stays_away_for_an_hour():
    x = night(1, "ada", (), minutes=45, models=models(fixed(AWAY)))
    assert x["fled"] and x["place"] != "house" and x["mind"].state["alarm"]["on"]
    x["life"].step(40)
    assert not x["mind"].state["alarm"]["on"]


def test_the_night_can_only_settle_what_is_possible_and_is_not_asked_again_about_the_same():
    x = night(1, "ada", RESOLVES(GO))
    x["life"].step(DAY)
    got = [r for r, _ in x["life"].models.got if r.get("system") == SYSTEM]
    cases = got[-1]["schema"]["properties"]["resolves"]["properties"]
    assert cases[WOLVES]["properties"]["do"]["enum"] == [LET, WATCH, GO, AWAY, NOTHING] and GO not in cases["noise"]["properties"]["do"]["enum"] and set(CAN) < set(cases)
    alarm = x["mind"].module("alarm")
    alarm.waiting = {"minute": 1, "tier": "sonnet", "whens": list(cases)}
    alarm.settled({"why": "", "resolves": {"noise": {"do": GO, "call": True, "so": "x"}, "taking": {"do": NOTHING, "call": False, "so": ""}, WOLVES: {"do": AWAY, "call": False, "so": " I  go. "}}})
    assert [(r["when"], r["do"], r["so"]) for r in alarm.resolves] == [(WOLVES, AWAY, "I go.")] and alarm.nights[-1]["refused"]
    worry = {"causes": [{"kind": "loss larder", "own": True, "when": alarm.clock + 1}]}
    alarm.looked, alarm.covered = alarm.clock, {"loss larder"}
    assert not alarm.is_new(worry)
    alarm.clock += Alarm.ANEW
    assert alarm.is_new(worry)


def test_nobody_is_told_the_odds():
    x = night(1, "ada", RESOLVES(GO))
    x["life"].step(DAY)
    told = str([r for r, _ in x["life"].models.got if "call" in r.get("questions", {}) or r.get("system") == SYSTEM]).lower()
    assert CALL["instructions"].lower() in told and not any(t in told for t in ("chance", "probab", "%", "likely", "strength", "two people"))


def test_a_life_with_all_of_it_can_be_saved_and_goes_on():
    a = life(3, wolves=True)
    a.minds["ada"].module("worry").raise_("loss larder", .5, "less food")
    a.step(DAY)
    while a.thoughts:
        a.step(1)
    b = type(a).restore(a.snapshot(), models())
    a.step(300), b.step(300)
    assert a.log == b.log and a.minds["ada"].state["worry"] == b.minds["ada"].state["worry"]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
