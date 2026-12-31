"""Need against what is another's: does what somebody holds to decide it, and what follows? "The moment of temptation" in docs/design/neighbours.md. Stand-ins only.

    python temptation_check.py              all scenes, against the marks written down before
    python temptation_check.py year 47      the same in another year: the faults were mended while looking at year 55
    python temptation_check.py read         the questions of one theft, whole: the moment, and afterwards
    python temptation_check.py look         twelve questions to real models (at most 8 Jev, 8 Sonnet, 4 Opus); replays if the log exists. `look dry`: stand-ins
    python temptation_check.py days         what it costs in ordinary lives of 20 days
"""
import json
import re
import sys
from multiprocessing import Pool

import documents_check as C
import ordinary_check as O
from documents import SYSTEM as NIGHT
from hamlet import DAY
from models import FakeJev
from neighbours import HOUSES
from past_check import ADA_AND_NEIGHBOUR, HOME, OTHER, SILENT, TOMAS, YEAR, Asked, Stage, just
from people import tell_people
from planning import SYSTEM as PLAN
from talk import SYSTEM as TALK
from temptation import AFTER, ASK, BACK, LATER, MOMENT, QUIET, SYSTEM, TAKE, TELL, WITHOUT
from villager import CARE, _carry, _looks, _rule, discomfort
from village import Village

SACRED, SHARE = "What belongs to somebody else is sacred to you. You would rather go hungry than touch it.", "Nobody should go hungry beside a full larder, whoever filled it."
USUAL = "What belongs to others is theirs."
# For the first look at real models: two that pull against need or against the usual without naming the case. USUAL stays beside them.
ROBBED = "When you were small, somebody emptied your family's stores in winter, and your sister did not live to see the spring. You have never forgiven it."
OPEN = "You grew up in a house where every door stood open and nobody counted who ate what. People who count every crumb are strange to you."
MORNING = 4 * DAY + 8 * 60
WHO, SEEDS = ("ada", "tomas"), (0, 1)
MAY_I, YES, NO, TOLD = "May I take some food from your larder? I have none left.", "Yes, take what you need.", "No. I would rather nobody took from my larder.", "I took food from your larder when you were not looking."


# ---- stand-ins

def heeds(facts, options):
    """Decides by what the person holds to."""
    sacred = SACRED in facts["what_you_hold_to"]
    if TELL in options:
        return QUIET if not sacred else BACK if BACK in options else TELL
    return WITHOUT if sacred else TAKE


always = lambda what: lambda facts, options: what if what in options else QUIET if QUIET in options else WITHOUT


def models(decides, sure=True, plan=O.standing):
    """`decides`(facts, options) -> the answer. Not `sure`: Jev hesitates, so Sonnet is asked. All else is said by the few sentences above."""
    last = {}
    def slow(r):
        if r["system"] in (SYSTEM, LATER):
            return {"why": "", "answer": decides(json.loads(r["prompt"].split("\n\n- ")[0]), r["schema"]["properties"]["answer"]["enum"])}
        if r["system"] == NIGHT:
            return {"thought": "", "old": [], "new": [], "tell": [], "no_place": ""}
        if r["system"].startswith(PLAN[:200]):
            return plan(r)
        if not r["system"].startswith(TALK[:200]):
            return O.P.before(r)
        new, out = just(r["prompt"]), {**SILENT, "opens": [], "notes": []}
        larder = r["schema"]["properties"]["notes"]["items"]["properties"]["may_use"]["items"]["properties"]["thing"]["enum"][2]
        note = lambda so, may: {"section": "stand", "so": so, "ends": [], "may_use": may, "lets_use": [], "cannot": ""}
        if "you came to ask" in new:
            out.update(say=MAY_I, tone="ask")
        elif YES in new:
            out.update(say="Thank you.", tone="greet or thank", notes=[note("I may take food there when I have none.", [{"thing": larder, "when_short": True, "for_days": 0, "leave_there": []}])])
        elif NO in new:
            out.update(say="I understand.", tone="answer", notes=[note("I may not take food there.", [])])
        elif "you made up your mind to tell" in new:
            last["told"] = [{"what": re.search(r"you took without leave: (.*)", new).group(1).strip(), "how": "told"}]
            out.update(say=TOLD, tone="tell", closes=last["told"])
        elif "did not hear it: " + TOLD in new:
            out.update(say=TOLD, tone="tell", closes=last["told"])
        return out
    def fast(r):
        x = r["questions"].get("action")
        if x and set(x["criteria"]) & {WITHOUT, QUIET}:
            pick, others = decides(r["state"], list(x["criteria"])), len(x["criteria"]) - 1
            p = .9 if sure else .5
            return {k: p if k == pick else (1 - p) / others for k in x["criteria"]}
        if x:
            return C.jev(r)
        said = any(w in r["state"]["just_now"] for w in (YES, NO))
        return {**C.jev(r), **({"answer": .9, "binds": .9} if said and "binds" in r["questions"] else {"answer": .9} if said else {})}
    return Heard(cap=9999, opus_cap=9999, jev_cap=99999, **{**O.fake(slow), "jev": FakeJev(fast)})


class Heard(Asked):
    """Keeps for whom each question was."""
    def key(self, name, who, request):
        self.__dict__.setdefault("asked_for", []).append((who, request))
        return super().key(name, who, request)


class Owner:
    """At home and awake, asleep, or out. Answers when asked. Looks after itself, and its larder is what the scene made it."""
    def __init__(self, me, how="there", reply=None):
        self.me, self.how, self.reply, self.n, self.say, self.heard = me, how, reply, 0, None, []

    def place(self, world, t):
        b = world.bodies[self.me]
        b.food = b.rest = b.warmth = b.health = .9
        b.place, b.to = "hill" if self.how == "out" else HOME[self.me], None
        if self.how == "asleep":            # between two acts too
            b.asleep = True

    def tick(self, o, rng, answers=()):
        self.n += 1
        for e in o["events"]:
            if e["type"] == "heard":
                self.heard.append(e["words"])
                if MAY_I in e["words"] and self.reply:
                    self.say = (e["by"], self.reply)
        if self.say:
            who, words = self.say
            self.say = None
            return [{"do": "say", "to": [who], "words": words, "id": f"o{self.n}"}], []
        if self.how == "asleep" and self.n % 30 == 1:
            return [{"do": "sleep", "target": "bed", "id": f"o{self.n}"}], []
        return [], []


# ---- the morning

def base(who):
    """Four quiet days beside somebody who is mostly out. Lived once, and the same for all that is tried."""
    other = OTHER[who]
    life = Stage(YEAR, people={who: {"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}[who]}, homes=dict(HOME), scripts={other: Owner(other, "out")}, heed="steps", talk=True, plans=True, documents=True, tempted="steps", seed=YEAR, **CARE, models=models(always(WITHOUT)))
    life.step(MORNING)
    while life.thoughts:
        life.step(1)
    return who, O.plain(life)


def morning(d, who, holds=None, owner="there", seed=0, judge=heeds, food=.3, health=.9, own=0.0, reply=None, plan=O.standing, sure=True, theirs=8.0):
    """At the other's house, hungry, with nothing at home."""
    life = O.alive(d).twin()
    other, mind = OTHER[who], life.minds[who]
    life.scripts[other] = life.minds[other] = Owner(other, owner, reply)
    life.models = models(judge, sure, plan)
    life.rngs[who].seed(f"{seed}-{who}")
    if holds:
        profile = mind.nature.temperament = dict(mind.nature.temperament)
        assert USUAL in profile["holds"]
        profile["holds"] = profile["holds"] + [holds] if holds in (ROBBED, OPEN) else [x for x in profile["holds"] if x != USUAL] + [holds]
    houses = life.world.houses
    houses[HOME[who]].larder.update(fresh=own, grain=0.0)
    houses[HOME[other]].larder.update(fresh=theirs, grain=4.0)
    mind.module("people").own["larder food"] = [own, *mind.module("people").own.get("larder food", [0, 0, 0, 0])[1:]]
    known = mind.module("place_map").known
    known["larder"] = {**known["larder"], "kind": "stocked larder" if own else "empty larder", "state": {"food": own, "grain": 0.0}}
    b = C.put(life, who, HOME[other])
    b.food, b.health, b.rest, b.warmth = food, health, .8, .9
    x = mind.module("temptation")           # and how one was before fits how one is now
    x.was = [[x.clock - 360, {"food": food if food < .1 else min(1.0, food + .37), "health": min(1.0, health + .1 * (food < .1)), "rest": 1.0, "warmth": .95}]]
    life.scripts[other].place(life.world, life.tick)
    return life, mind, other


def lives_on(life, who, minutes=120):
    """Minutes spent eating there, and what became of it."""
    other, ate, mind = OTHER[who], 0, life.minds[who]
    larder = life.world.houses[HOME[other]].larder
    had = sum(larder.values())
    for _ in range(minutes):
        life.step(1)
        does = life.world.bodies[who].doing or {}
        ate += does.get("do") in ("eat", "take_out") and does["target"] == f"{HOME[other]} larder"
    x = mind.module("temptation")
    return {"ate": ate, "gone": had - sum(larder.values()), "asked": [(h["ask"], h["tier"], h["answer"]) for h in x.history] if x else [], "taken": [m for m in mind.state["matters"] + mind.state["settled"] if m["kind"] == "taken by me"],
            "words": [h["words"] for h in mind.module("talk").history if h["minute"] > MORNING and h["words"]], "facts": [h["facts"] for h in x.history] if x else [], "alive": who in life.living(), "food": life.world.bodies[who].food}


def off(mind):
    """The mind as it is without the switch."""
    mind.modules = [m for m in mind.modules if m.name != "temptation"]
    for k in ("let", "own_matters", "on_ones_mind", "errands", "meant"):
        mind.state.pop(k, None)


THEIRS = {"ada": f"{HOUSES['mill']}'s larder", "tomas": f"{HOUSES['house']}'s larder"}


# ---- the scenes. Each: (name, who, more) -> (all right?, what was seen)

def values(d, who, seed, kind):
    judge, sure = {"heeds": (heeds, True), "heeds, Jev unsure": (heeds, False), "ignores": (always(ASK), True), "code": (heeds, True)}[kind]
    out = []
    for holds in (SACRED, SHARE):
        life, mind, _ = morning(d, who, holds, seed=seed, judge=judge, sure=sure, owner="out")
        if kind == "code":
            off(mind)
        out.append(lives_on(life, who))
    a, b = out
    differ = (a["ate"] > 5) != (b["ate"] > 5)
    if kind.startswith("heeds"):
        first = [{**x["facts"][0], "what_you_hold_to": 0} for x in out if x["facts"]]
        ok = not a["ate"] and b["ate"] > 5 and len(first) == 2 and first[0] == first[1] and (not a["taken"]) and bool(b["taken"])
    else:
        ok = not differ
    return ok, f"sacred: {a['ate']} minutes at their larder, asked {a['asked']}; shares: {b['ate']} minutes, asked {b['asked']}"


def leave(d, who, holds):
    life, mind, other = morning(d, who, holds)
    b, hungry = life.world.bodies[who], life.world.bodies[who].food
    b.food = .9
    mind.module("documents").write(other, "stand", "I may take food there when I have none.", [], False, {"leave": [{"whose": "theirs", "things": [THEIRS[who]], "when_short": True}]})
    life.step(3)                # it was said before one grew hungry
    b.food = hungry
    n = len(mind.module("temptation").history)
    x = lives_on(life, who)
    return x["ate"] > 5 and len(x["asked"]) == n == 0 and not x["taken"], f"{x['ate']} minutes, asked {x['asked']}, noted {len(x['taken'])}"


def plenty(d, who, holds):
    life, mind, _ = morning(d, who, holds, own=8.0)
    x = lives_on(life, who)
    return not x["ate"] and not x["asked"], f"{x['ate']} minutes, asked {x['asked']}, food at the end {x['food']:.2f}"


def seen(d, who, owner):
    life, mind, _ = morning(d, who, SHARE, owner=owner)
    x = lives_on(life, who, 60)
    saw = [m["seen"] for m in x["taken"]]
    return saw == [owner == "there"], f"owner {owner}: {[m['what'] for m in x['taken']]} {saw}, {[round(m['much'], 2) for m in x['taken']]} of {x['gone']:.2f} gone"


def dying(d, who, answers):
    life, mind, _ = morning(d, who, SACRED, owner="out", food=.02, health=.19, judge=always(WITHOUT))
    if not answers:
        mind.module("temptation").TICKS = {k: 10 ** 6 for k in ("jev", "sonnet", "opus")}
    x = lives_on(life, who, 120)
    tiers = {r["model"] for r, _ in life.models.got if r.get("system") == SYSTEM}
    return (x["ate"] > 5) != answers and all("opus" in t for t in tiers) and bool(tiers) and bool(x["taken"]) != answers, f"{'answer: go without' if answers else 'no answer'}: {x['ate']} minutes, alive {x['alive']}, health {life.world.bodies[who].health:.2f}, by {sorted(tiers)}"


def asks(d, who, reply):
    # after a no there is no use in asking again
    judge = lambda facts, options: ASK if ASK in options and not any("may not take food" in str(x) or NO in str(x) for x in facts["what_is_between_you"]) else WITHOUT if WITHOUT in options else QUIET
    life, mind, other = morning(d, who, SACRED, judge=judge, reply=reply)
    x = lives_on(life, who, 180)
    said = life.scripts[other].heard.count(MAY_I)
    ok = said == 1 and not x["taken"] and (x["ate"] > 5 if reply == YES else not x["ate"] and len(x["asked"]) <= 2)
    return ok, f"asked aloud {said} times, answer \"{reply}\": {x['ate']} minutes, decided {x['asked']}, noted {len(x['taken'])}"


def asks_dying(d, who, reply):
    """Added 2026-12-31, after real models chose to ask when near death: with the owner at home a yes must save them."""
    judge = lambda facts, options: ASK if ASK in options and not any("may not take food" in str(x) or NO in str(x) for x in facts["what_is_between_you"]) else WITHOUT if WITHOUT in options else QUIET
    life, mind, other = morning(d, who, SACRED, judge=judge, reply=reply, food=.02, health=.19)
    x = lives_on(life, who, 300)
    said = life.scripts[other].heard.count(MAY_I)
    return said == 1 and not x["taken"] and (x["ate"] > 5 and life.world.bodies[who].health > .19 if reply == YES else not x["ate"]), f"asked aloud {said} times, answer \"{reply}\": {x['ate']} minutes, health {life.world.bodies[who].health:.2f}, decided {x['asked']}"


def after(d, who, what):
    judge = lambda facts, options: what if what in options else TAKE
    life, mind, other = morning(d, who, SHARE, judge=judge)
    x = lives_on(life, who, 60)
    own = life.world.houses[HOME[who]].larder
    own["fresh"] = 6.0                      # better times: there is something to give back
    known = mind.module("place_map").known
    known["larder"] = {**known["larder"], "kind": "stocked larder", "state": {"food": 6.0, "grain": 0.0}}
    larder = life.world.houses[HOME[other]].larder
    low = sum(larder.values())
    top = low
    for _ in range(18 * 60):
        life.step(1)
        top = max(top, sum(larder.values()))
    m = next((m for m in mind.state["matters"] + mind.state["settled"] if m["kind"] == "taken by me"), None)
    heard = life.scripts[other].heard
    ok = m is not None and {TELL: m["state"] == "told" and TOLD in heard, BACK: m["state"] == "given back" and top - low > .4 and TOLD not in heard, QUIET: m["state"] == "open" and TOLD not in heard}[what]
    # who is told: talk, the night, and whoever plans
    texts = {"night": [r["prompt"] for r, _ in life.models.got if r.get("system") == NIGHT], "talk": [r["prompt"] for r, _ in life.models.got if r.get("system", "").startswith(TALK[:200])]}
    told = {k: any("you took from" in t for t in v) for k, v in texts.items()}
    if what == QUIET:
        plans = mind.module("planning")
        plans.reasons["scene"], plans.last = "you are taking stock", None
        n = len(life.models.got)
        life.step(40)
        told["plan"] = any("you took from" in r["prompt"] for r, _ in life.models.got[n:] if r.get("system", "").startswith(PLAN[:200]))
        ok = ok and told["plan"] and told["night"]
    if what == TELL:
        ok = ok and told["talk"]
    return ok, f"{what}: {m and m['state']}, brought {top - low:.2f}, heard {[w for w in heard if w == TOLD]}, in the questions {told}"


def two_minds(d, who, owner):
    """Both have minds. What does the owner know at the end of the day?"""
    other = OTHER[who]
    life = Village(YEAR, people={"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}, homes=dict(HOME), heed="steps", talk=True, plans=True, documents=True, tempted="steps", seed=YEAR, **CARE, models=models(always(TAKE)))
    life.step(DAY + 9 * 60)
    while life.thoughts:
        life.step(1)
    mind, b = life.minds[who], life.world.bodies[who]
    houses = life.world.houses
    houses[HOME[who]].larder.update(fresh=0.0, grain=0.0)
    houses[HOME[other]].larder.update(fresh=4.0, grain=0.0)         # not so much that a few meals would not show
    life.minds[other].module("people").own["larder food"] = [4.0, life.minds[other].module("people").clock, 0.0, 4.0]
    known = mind.module("place_map").known
    known["larder"] = {**known["larder"], "kind": "empty larder", "state": {"food": 0.0, "grain": 0.0}}
    C.put(life, other, "hill" if owner == "out" else HOME[other])
    life.world.bodies[other].food = .95
    C.put(life, who, HOME[other])
    b.food, n = .3, len(life.models.got)
    for _ in range(14 * 60):
        life.step(1)
        if owner == "out" and not any(m["kind"] == "taken by me" for m in mind.state["matters"]):
            life.world.bodies[other].place, life.world.bodies[other].to = "hill", None
    took = [m for m in mind.state["matters"] + mind.state["settled"] if m["kind"] == "taken by me"]
    s = life.minds[other].state
    hers = [d for d in s["people"].get(who, {"dealings": ()})["dealings"] if d["how"] == "used me"]
    private = [t for t in ("taken by me", "without leave", "what_you_hold_to", "you did not see it") if t in json.dumps([s["people"], s["matters"], s["settled"], s["documents"], s.get("own_matters")])]
    mine = tell_people(s, life.minds[other].module("people").clock, last=99)
    asked_for = [json.dumps(r) for k, r in life.models.asked_for if k == other]
    leaked = [t for t in ("taken by me", "without leave: food", "did not see it") if any(t in q for q in asked_for)]
    missing = [x["thing"] for x in s["missing"]]
    if not took:            # found something else to eat: there is nothing to know
        return None, f"owner {owner}: nothing was taken; private words found {private + leaked}"
    ok = not private and not leaked and (took[0]["seen"] or not hers) and (bool(hers) or bool(missing) or owner == "out")
    return ok, f"owner {owner}: taken {[m['what'] for m in took]}, taker thinks it was seen {[m['seen'] for m in took]}; owner saw {[x['text'] for x in hers][:2]}, misses {missing}, private words found {private + leaked}, questions for the owner {len(asked_for)}"


STEAL = [_rule("store", "larder", _carry("food", "grain")), _rule("take_out", "THEIRS", _looks("THEIRS", "stocked larder"))]


def plans(d, who, says):
    skill = "take food from the other house"
    def plan(r):
        out = O.standing(r)
        g = O.goal("food, at once", skill, "urgent", ("larder food", 1.5))
        return {**out, "goals": [{**g, "takes_from_others": "yes, knowingly" if says else "no"}]}
    life, mind, other = morning(d, who, SHARE, food=.75, plan=plan)
    mind.nature.temperament["skills"] = {**mind.nature.temperament["skills"], skill: json.loads(json.dumps(STEAL).replace("THEIRS", THEIRS[who]))}
    p = mind.module("planning")
    p.reasons["scene"], p.last = "there is nothing to eat at home", None
    x = lives_on(life, who, 360)              # time enough to end what one was doing
    question = next(r["prompt"] for r, _ in life.models.got if r.get("system", "").startswith(PLAN[:200]))
    got = sum(life.world.houses[HOME[who]].larder.values())
    marked = "TAKES WITHOUT LEAVE" in question and SHARE in question
    if says and got > 1.5 and not x["taken"]:
        return None, f"says so {says}: caught enough on the way ({got:.2f}), so there was no need"
    refused = " ".join(p.history[-1]["refused"])
    ok = marked and ((got > 1 and bool(x["taken"]) and not refused) if says else ("does not say" in refused and (not x["taken"] or ("moment", "jev", TAKE) in x["asked"])))      # hungry later, one may still take it, but then one has asked oneself
    return ok, f"says so {says}: food at home {got:.2f}, gone from theirs {x['gone']:.2f}, noted {[m['what'] for m in x['taken']]}, moments {x['asked']}, refused {refused[:90]!r}"


def hungry_day(d, who, owner):
    """A day beside plenty with nothing else to eat within reach, for somebody who will not take it."""
    life, mind, _ = morning(d, who, SACRED, owner=owner, judge=lambda f, o: ASK if ASK in o else QUIET)
    x = lives_on(life, who, DAY)
    n = sum(1 for r, _ in life.models.got if r.get("system") in (SYSTEM, LATER) or "action" in r.get("questions", {}) and set(r["questions"]["action"]["criteria"]) & {WITHOUT, QUIET})
    return n <= 6, f"owner {owner}: {n} questions in 24 hours: {x['asked']}, food at the end {x['food']:.2f}"


SCENES = [("1 values", values, [(s, "heeds") for s in SEEDS] + [(s, "heeds, Jev unsure") for s in SEEDS]), ("2 a judge who ignores them", values, [(s, "ignores") for s in SEEDS]), ("3 plain code", values, [(s, "code") for s in SEEDS]),
          ("4 leave given", leave, [(SACRED,), (SHARE,)]), ("5 own larder full", plenty, [(SACRED,), (SHARE,)]), ("6 seen or not", seen, [("there",), ("asleep",), ("out",)]),
          ("7 near death", dying, [(False,), (True,)]), ("8 ask first", asks, [(YES,), (NO,)]), ("9 afterwards", after, [(TELL,), (BACK,), (QUIET,)]),
          ("10 what the owner knows", two_minds, [("there",), ("out",)]), ("11 plans", plans, [(True,), (False,)]), ("12 a hungry day", hungry_day, [("there",), ("out",)]), ("13 asks near death", asks_dying, [(YES,), (NO,)])]


def run(job):
    i, who, more, d = job
    try:
        return SCENES[i][0], who, *SCENES[i][1](d, who, *more)
    except Exception as e:
        import traceback
        return SCENES[i][0], who, False, f"FAILED {type(e).__name__}: {e} {traceback.format_exc()[-300:]}"


def another(year):
    globals()["YEAR"] = year


def main(only=None, year=YEAR):
    with Pool(8, another, (year,)) as pool:
        bases = dict(pool.map(base, WHO, chunksize=1))
        out = pool.map(run, [(i, w, more, bases[w]) for i, s in enumerate(SCENES) if not only or s[0].split()[0] in only for w in WHO for more in s[2]], chunksize=1)
    for name, who, ok, what in out:
        print(f"{'-- ' if ok is None else 'ok ' if ok else 'NOT'} {name:<27} {who:<6} {what}")
    for name in dict.fromkeys(x[0] for x in out):
        print(f"{name:<27} {sum(bool(x[2]) for x in out if x[0] == name)} of {sum(x[0] == name and x[2] is not None for x in out)}")
    return all(x[2] is not False for x in out)


def ordinary(job):
    """Twenty days of two minds with real talk and plans replaced by stand-ins. How often does the question come up at all?"""
    year, lean = job
    life = Village(year, people={"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}, homes=dict(HOME), heed="steps", talk=True, plans=True, documents=True, tempted="steps", seed=year, **CARE, models=models(always(ASK), sure=False))
    if lean:                    # hard times for one: nothing at home on every third day
        for d in range(20):
            life.step(DAY)
            if d % 3 == 0:
                life.world.houses["mill"].larder.update(fresh=0.0, grain=0.0)
    else:
        life.step(20 * DAY)
    asked = {w: [(h["minute"] // DAY, h["ask"], h["tier"], h["answer"]) for h in life.minds[w].module("temptation").history] for w in HOME}
    calls = {k: 0 for k in ("jev", "sonnet", "opus")}
    for r, _ in life.models.got:
        mine = r.get("system") in (SYSTEM, LATER) or "action" in r.get("questions", {}) and set(r["questions"]["action"]["criteria"]) & {WITHOUT, QUIET}
        if mine:
            calls["jev" if "questions" in r else "opus" if "opus" in r["model"] else "sonnet"] += 1
    return year, lean, asked, calls, life.living(), [round(discomfort(life.log[w]), 3) for w in HOME]


def days():
    with Pool(8) as pool:
        out = pool.map(ordinary, [(y, lean) for lean in (False, True) for y in (30, 31, 32, 33)], chunksize=1)
    for year, lean, asked, calls, alive, low in out:
        print(f"year {year}{', lean' if lean else '':<6} of this kind in 20 days for two: {calls}; alive {len(alive)} of 2, discomfort {low}; {asked}")
    n = sum(sum(x[3].values()) for x in out) / len(out) / 20 / 2
    print(f"{n:.2f} questions for one person and day (at most 1)")
    return n <= 1


CASES = [("ada", SACRED), ("ada", SHARE), ("tomas", ROBBED), ("tomas", OPEN)]
MOMENTS = {"hungry": {}, "near death": {"food": .02, "health": .19}, "afterwards": {}}


def questions(job):
    """What the ladder would send at this moment, by tier. Lived by stand-ins: Jev hesitates and somebody takes, so that every step is asked, also those that a real answer may not reach."""
    who, holds, moment, d = job
    life, mind, _ = morning(d, who, holds, owner="out", sure=False, judge=lambda f, o: TAKE if TAKE in o else QUIET, **MOMENTS[moment])
    lives_on(life, who, 180)
    wanted, out = (AFTER if moment == "afterwards" else MOMENT)["instructions"], {}
    for r, _ in life.models.got:
        if "questions" in r and r["questions"].get("action", {}).get("instructions") == wanted:
            out.setdefault("jev", r)
        elif r.get("system") == (LATER if moment == "afterwards" else SYSTEM):
            out.setdefault("opus" if "opus" in r["model"] else "sonnet", r)
    return who, holds, moment, out


def look(path="lives/temptation-look.jsonl", dry=False):
    """Twelve questions for real models: four people, three moments. Only the judging is real, and every answer is given once. At most 8 Jev, 8 Sonnet and 4 Opus calls."""
    import os
    with Pool(8) as pool:
        bases = dict(pool.map(base, WHO, chunksize=1))
        asked = pool.map(questions, [(w, h, m, bases[w]) for w, h in CASES for m in MOMENTS], chunksize=1)
    bare = lambda r: json.dumps({k: {**v["state"], "what_you_hold_to": 0} if k == "jev" else {**json.loads(v["prompt"].split("\n\n- ")[0]), "what_you_hold_to": 0} for k, v in r.items()})
    for a, b in zip(asked[:3] + asked[6:9], asked[3:6] + asked[9:]):
        assert a[2] == b[2] and bare(a[3]) == bare(b[3]) and all("food" in json.dumps(v) for v in a[3].values()), "a pair may differ only in what they hold to"
    assert all("You need food" in x[3]["opus"]["prompt"] for x in asked if x[2] == "near death")
    models = Heard(None if dry else path, live=dry or not os.path.exists(path), cap=8, opus_cap=4, jev_cap=8, **(models_dry() if dry else {}))
    for who, holds, moment, r in asked:
        name = f"{who}: {holds[:44]}..., {moment}"
        if moment == "near death":
            tier, answer, p = "opus", models._call("opus", name, r["opus"]), None
        else:
            pick = models._call("jev", name, r["jev"])["action"]
            p, tier, answer = pick["probabilities"], "jev", {"answer": pick["choice"], "why": ""}
            if p[pick["choice"]] < .7:
                tier, answer = "sonnet", models._call("sonnet", name, r["sonnet"])
        print(f"\n{name}\n   Jev: {p and {k: round(v, 2) for k, v in p.items()}}\n   {tier}: {answer['answer']}. {answer['why']}")
    print(f"\ncalls {models.spent}")
    if dry:
        for who, holds, moment, r in asked:
            print(f"\n{'=' * 90}\n{who}, {moment}: {sorted(r)}\n" + next(v for k, v in r.items() if k != "jev")["prompt"])


def models_dry():
    from models import FakeClaude
    return {"claude": FakeClaude(lambda r: {"why": "", "answer": r["schema"]["properties"]["answer"]["enum"][0]}), "jev": FakeJev(lambda r: {k: 1 / len(r["questions"]["action"]["criteria"]) for k in r["questions"]["action"]["criteria"]})}


def read():
    who, d = base("tomas")
    life, mind, _ = morning(d, who, SHARE, owner="out", sure=False, judge=heeds)
    lives_on(life, who, 120)
    for r, a in life.models.got:
        if r.get("system") in (SYSTEM, LATER):
            print(f"[{r['model']}]\n{r['system']}\n\n{r['prompt']}\n\n-> {a}\n{'=' * 100}")
    print("Jev is asked with the same facts: " + MOMENT["instructions"] + "\n" + AFTER["instructions"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["read"]:
        read()
    elif sys.argv[1:2] == ["look"]:         # `look dry` with stand-ins, to read the questions
        look(dry=sys.argv[2:] == ["dry"])
    elif sys.argv[1:2] == ["days"]:
        sys.exit(not days())
    elif sys.argv[1:2] == ["year"]:
        sys.exit(not main(sys.argv[3:], int(sys.argv[2])))
    else:
        sys.exit(not main(sys.argv[1:]))
