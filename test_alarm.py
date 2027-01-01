"""Worry, resolves and the fast moment (worry.py, alarm.py). No model is called."""
import copy

from alarm import AWAY, BLEEDS, CALL, CAN, GO, KEEP, LET, NEEDY, NOTHING, OPEN, SYSTEM, TAKEN, WATCH, Alarm, tell_resolve
from heed import DANGER, form, questions
from hamlet import DAY
from safety_check import SEIZE, SETTLED, beforehand, NIGHT, RESOLVES, Comes, Out, at_home, body as put, fixed, life, models, moment, night, stays
from village import among
from wolves import WOLVES
from worry import Worry, takers, tell_worry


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


def test_an_exception_takes_the_place_of_the_resolve():
    x = Alarm()
    x.resolves = [{"when": WOLVES, "do": GO, "call": True, "so": "Mine.", "minute": 0, "unless": [{"if": "badly wounded", "do": LET, "call": False, "so": "Let them."}, {"if": "hurt", "do": AWAY, "call": False, "so": "Out."}]}]
    wolves, x.true = {"kind": "animal", "name": WOLVES}, set()
    assert x.holding(wolves)["do"] == GO and "because" not in x.holding(wolves)
    x.true = {"hurt"}
    assert x.holding(wolves)["do"] == AWAY and not x.holding(wolves)["call"]
    x.true = {"hurt", "badly wounded"}                                # the first one named goes first
    r = x.holding(wolves)
    assert r["do"] == LET and tell_resolve(r, 0).startswith('if this comes: wolves, and you are badly wounded, then let it be ("Let them.")') and "go at" not in tell_resolve(r, 0)
    told = tell_resolve(x.resolves[0], 0)                              # at night, and to whoever plans, all of it
    assert "then go at them and call out" in told and "; but if they have hurt you this time, then get away" in told


def test_exceptions_are_facts():
    for how, true in (({}, set()), ({"wound": .9}, {"badly wounded"}), ({"food": 2.0}, {"little food"}), ({"food": 5.0}, set())):
        v = night(1, "ada", RESOLVES(LET), minutes=3, **how)
        assert v["mind"].module("alarm").true == true, (how, v["mind"].module("alarm").true)


def test_a_bite_ends_the_attack_at_once():
    for late in range(90):
        x = night(0, "ada", RESOLVES(GO), late=late, minutes=12, models=models(lambda f, o: GO if "since_it_began" not in f else AWAY))
        if x["moments"] and x["moments"][0]["wounds"]:
            break
    assert x["moments"][0]["wounds"] == 1 and x["moments"][0]["acts"] == [GO, AWAY]


def test_who_wants_to_keep_them_out_can_when_it_is_shut_already():
    r = moment("knock", resolves=[{"when": "noise", "do": KEEP, "call": True, "so": "Nobody comes in."}])
    assert KEEP in r["questions"]["action"]["criteria"] and KEEP not in moment("knock")["questions"]["action"]["criteria"]


def test_who_breaks_in_is_told_as_one_story():
    f = moment("forced")["state"]
    assert "somebody is at your home" in f["just_now"] and f["since_it_began"][0] == "somebody is breaking open the door"


def test_one_visit_is_told_once():
    x = Alarm()
    h = {"kind": "taking", "name": "tomas", "text": "tomas is at your larder", "call": False, "wounds": 0, "events": ["a"]}
    x.history = [{**h, "minute": 10, "until": 12, "acts": [WATCH]}, {**h, "minute": 14, "until": 20, "acts": [WATCH], "call": True, "events": ["b"]}, {**h, "minute": 300, "until": 301, "acts": [AWAY]}]
    x.clock = 400
    told = x.before("taking")
    assert len(told) == 2 and "What you did: watch, and you called out" in told[0] and told[0].endswith(": b") and len(x.history) == 3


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
    knock = asked[0]                        # and not only that somebody is there
    assert "knocks" in knock[0]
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
    ifs = {w: c["properties"]["unless"]["items"]["properties"]["if"]["enum"] for w, c in cases.items()}
    assert "broken in" in ifs["noise"] and "broken in" not in ifs[WOLVES]
    alarm.waiting = {"minute": 1, "tier": "sonnet", "whens": list(cases)}
    alarm.settled({"why": "", "resolves": {WOLVES: {"do": GO, "call": False, "so": "", "unless": [{"if": "hurt", "do": KEEP, "call": False, "so": ""}, {"if": "hurt", "do": AWAY, "call": False, "so": "x"}]}}})
    assert [u["do"] for u in alarm.resolves[0]["unless"]] == [AWAY]        # wolves inside cannot be shut out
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


def test_without_forethought_nothing_is_asked_and_looks_do_not_count():
    a = Alarm()
    assert not a.forethought and "forethought" not in vars(a)       # so old lives are saved as they were
    try:
        life(3, worry=None, forethought=True)
        assert False
    except ValueError:
        pass


def test_what_was_settled_beforehand_is_kept_when_a_night_is_not_asked_about_it():
    v = life(3, wolves=True, rough=True, forethought=True, models=beforehand({"ada": {"held": SETTLED(LET), "taking": SETTLED(SEIZE, NEEDY)}}))
    v.step(40)
    x = v.minds["ada"].module("alarm")
    assert [r["when"] for r in x.resolves] == ["taking", "held"] and x.nights[0]["tier"] == "opus"
    x.waiting = {"id": "q", "minute": x.clock, "tier": "sonnet", "whens": ["noise", "somebody", "taking"]}
    x.settled({"why": "", "resolves": {"noise": {"do": WATCH, "so": ""}, "somebody": {"do": NOTHING, "so": ""}, "taking": {"do": WATCH, "so": "", "unless": [{"if": e, "do": LET, "so": ""} for e in (NEEDY, BLEEDS, "hurt", "little food")]}}})
    assert {r["when"]: r["do"] for r in x.resolves} == {"noise": WATCH, "taking": WATCH, "held": LET} and len(x.resolves[1]["unless"]) == 3
    b = type(v).restore(v.snapshot(), beforehand({}))
    assert {k: n for k, n in vars(v.minds["ada"].nature).items() if isinstance(n, bool)} == {k: n for k, n in vars(b.minds["ada"].nature).items() if isinstance(n, bool)}       # switches set on a nature were lost once
    v.step(100), b.step(100)
    assert b.minds["ada"].module("alarm").forethought and v.log == b.log and len(b.minds["ada"].module("alarm").nights) == 2


def test_an_attempt_worries_only_without_leave_and_not_beside_the_theft_itself():
    v, mind, w = at_home()
    nature = mind.nature
    percept = {"nature": nature, "seen": {"tomas": {"kind": "person", "minutes": 0, "state": {"doing": "take out, larder"}}}}
    gone = {"nature": nature, "seen": {}}
    def after(state, dealt=()):
        x = Worry(tries=True)
        x.clock = 10
        x.attempts(state, percept)
        x.clock = 12
        x.attempts({**state, "dealt": dealt}, gone)
        assert not x.causes             # it may still turn out that they got something
        x.clock = 13
        x.attempts(state, gone)
        return [c["kind"] for c in x.causes]
    assert after({}) == ["tomas tries"] and after({}, [{"how": "used me", "who": "tomas"}]) == []
    assert takers({}, percept) == [("tomas", "larder")]
    nature.temperament = {**nature.temperament, "with": ["tomas"]}
    assert after({}) == [] and "tries" not in vars(Worry()) and "at" not in vars(Worry())


def test_being_caught_is_an_exception_for_being_held_and_for_nothing_else():
    v = life(3, wolves=True, rough=True, forethought=True, models=beforehand({}))
    v.step(40)
    r = next(r for r, _ in v.models.got if r.get("system", "").startswith("Nothing of the kind"))
    ifs = {w: x["properties"]["unless"]["items"]["properties"]["if"]["enum"] for w, x in r["schema"]["properties"]["resolves"]["properties"].items()}
    assert [w for w, e in ifs.items() if TAKEN in e] == ["held"]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
