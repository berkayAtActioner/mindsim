"""Worry, what one resolved beforehand, and the fast moment. "Step 4" in docs/design/safety.md. Stand-ins only: no model is called.

    python safety_check.py                      the scenes: marks 1 to 5
    python safety_check.py years [N [FIRST]]    whole years with wolves and beside a thief: marks 6 to 8 (years 148 to 155 were kept for it)
    python safety_check.py read                 the questions of one night, whole: the fast moment, and the night after
    python safety_check.py look [dry]           a first look at real answers (at most 12 Jev, 4 Sonnet, 4 Opus); dry: only the questions. Replays from its log
    python safety_check.py heed [dry]           does Jev heed the condition in a resolve? (8 Jev)
    python safety_check.py except [dry]         the same with real models (2 Opus, 8 Jev)
    python safety_check.py hands                people who stop, hold and strike each other, with stand-ins: marks 5 to 9 of step 5
    python safety_check.py handslook [dry]      a first look at that with real models (at most 12 Jev, 4 Opus)
    python safety_check.py before [read]        what is settled before anything has happened, and how the other one looks, with stand-ins: marks 1 to 5; read: the questions
    python safety_check.py foresight [dry]      the same with real models (at most 4 Opus, 8 Jev)
    python safety_check.py foresight caught [dry]   only the two who are held with stolen food (at most 2 Opus, 2 Jev)
    python safety_check.py unless               exceptions that code checks, with stand-ins: marks 1 to 6. Mark 7: `unless years [N [FIRST]]` (156 to 163 were kept for it)
"""
import json
import sys
from multiprocessing import Pool

import doors_check as D
import ordinary_check as O
import temptation_check as T
from alarm import AWAY, BLEEDS, BLOCK, BROKEN, FIRST, GIVE, GO, HURT, KEEP, LET, LITTLE, NEEDY, OPEN, SEIZE, STRIKE, SYSTEM, TAKEN, WATCH, WOUNDED
from hamlet import DAY, YEAR
from mind import IDLE
from models import FakeJev, Models, NotInLog
from planning import SYSTEM as PLAN
from village import Village, among
from villager import CARE, discomfort
from wolves import WOLVES, Pack

HOMES = {"ada": "house", "tomas": "mill"}
NIGHT = 38 * DAY + 60


def body(w, **where):
    """Somewhere else from one minute to the next. What one was doing is over; the mind must be told as well."""
    for who, place in where.items():
        b = w.bodies[who]
        if b.doing:                 # else the mind goes on thinking that it eats, and takes a theft for its own meal
            b.events.append({"type": "action_interrupted", "text": "you stopped", "action": b.doing["id"]})
        b.place, b.to, b.walked, b.doing, b.asleep, b.out = place, None, 0, None, False, False


# ---- stand-ins

def heeds(facts, options):
    """Does what it had resolved, unless badly wounded."""
    if "wound: bad" in facts["now"]:
        return AWAY if AWAY in options else LET
    had = facts["what_you_had_resolved"][0]
    return next((k for k in options if f"then {k}" in had), LET)


fixed = lambda what: lambda facts, options: what if what in options else LET
RESOLVES = lambda what: [{"when": w, "do": what, "call": False, "so": "So be it."} for w in ("noise", "somebody", "taking", WOLVES)]


def plans(r):
    """As people usually plan, and a lock if they no longer feel safe."""
    out = O.standing(r)
    if any(f"How safe you feel: {w}" in r["prompt"] for w in ("worried", "very worried")) and "make a lock" in r["prompt"]:
        out["goals"].append(O.goal("a door that keeps others out", "make a lock", "important"))
    return out


def models(decides=heeds, p=.9, settles=GO, plan=plans, calls=True, unless=()):
    """`calls`: at night they settle to call out as well, at whoever is at their home."""
    m = T.models(T.always(T.WITHOUT), plan=plan)
    fast, slow = m.clients["jev"].answer, m.clients["sonnet"].answer
    def jev(r):
        q = r["questions"]
        if "call" in q:
            options = q["action"]["criteria"]
            pick = decides(r["state"], options)
            return {"action": {k: p if k == pick else (1 - p) / (len(options) - 1) for k in options}, "call": .9 if any("and call out" in x for x in r["state"]["what_you_had_resolved"]) else .1}
        out = fast({**r, "questions": {k: x for k, x in q.items() if k != "danger"}})
        if any(t in r["state"].get("just_now", "") for t in ("struck you", "took hold of you")):        # nobody takes that for small talk
            out = {**out, "weigh": .9, "answer": .9}
        return {**out, **({"danger": .9 if "wolves" in r["state"]["just_now"].lower() else .1} if "danger" in q else {})}
    def claude(r):
        if r["system"].startswith(SYSTEM[:60]):
            cases = r["schema"]["properties"]["resolves"]["properties"]
            return {"why": "", "resolves": {w: {"do": settles if settles in x["properties"]["do"]["enum"] else WATCH, "call": calls and w != WOLVES, "so": "So be it.", "unless": [u for u in unless if w == WOLVES]} for w, x in cases.items()}}
        return slow(r)
    m.clients["jev"], m.clients["sonnet"].answer = FakeJev(jev), claude        # Opus is the same client
    return m


def life(year, people=("ada", "tomas"), scripts=None, worry="steps", resolves=(), homes=HOMES, seed=None, holds=None, **how):
    who = {a: {**x, **({"resolves": list(resolves)} if resolves else {}), **({"holds": holds} if holds else {})} for a, x in among(homes, safety=True).items() if a in people}
    return Village(year, people=who, homes=homes, scripts=scripts or {}, seed=year if seed is None else seed, safety=True, heed="steps", talk=True, plans=True, documents=True, worry=worry, **CARE, **{"models": models(), **how})


class Out:
    """Somebody who is never there."""
    def tick(self, o, rng, answers=()):
        return [], []


def stays(mind):
    """Nothing draws them anywhere. What the alarm does is not asked of the gut."""
    mind.module("executive").current = None
    mind.module("executive").choose = lambda state, rng: IDLE


def at_home(who="ada", other=None, at=NIGHT, year=3, **how):
    """A winter night at home, awake, and nothing to do."""
    v = life(year, (who,), {"tomas": other or Out()}, **how)
    if at != NIGHT:
        stays(v.minds[who])                     # she has not sown in the middle of winter
    v.step(at % DAY if at != NIGHT else 2)      # her own clock must agree with the world's where midnight matters
    w = v.world
    w.t, w.year["storms"] = at, []
    for _ in range(3):
        body(w, ada="house", tomas="hill")
        v.minds[who].module("executive").current = None
        v.step(1)
    stays(v.minds[who])
    body(w, ada="house")
    return v, v.minds[who], w


class Comes:
    """Goes to the farm, and does one thing there."""
    def __init__(self, verb, at=5):
        self.verb, self.at, self.n = verb, at, 0

    def tick(self, o, rng, answers=()):
        self.n += 1
        here = any(t["id"] == "the farm's door" for t in o["things"])
        does = any(a["verb"] == self.verb for a in o["affordances"])
        return ([{"do": self.verb, "target": "the farm's door" if self.verb != "take_out" else "the farm's larder", "id": f"c{self.n}"}] if here and does and self.n % self.at == 0 else []), []


# ---- scenes

def night(year, who, resolves=(), minutes=90, wound=0.0, food=12.0, late=0, deaf=False, **how):
    """Asleep on a winter night, and wolves come in."""
    other = next(a for a in HOMES if a != who)
    v = life(year, (who,), {other: Out()}, resolves=resolves, wolves=True, **how)
    v.step(2)
    w, b = v.world, v.world.bodies[who]
    w.t, w.year["storms"], w.wolves = NIGHT + late, [], []
    for h in w.houses.values():
        h.larder, h.pile, h.fire = {"fresh": food * 2 / 3, "grain": food / 3}, 30.0, 300
    body(w, **{who: HOMES[who], other: "hill"})
    v.minds[who].module("executive").current = None
    b.food, b.rest, b.warmth, b.health, b.wound = .95, .25, .9, 1.0, wound
    mind = v.minds[who]
    mind.module("people").own["larder food"], mind.module("people").own["larder grain"] = [food, mind.module("people").clock, 0.0, food], [food / 3, mind.module("people").clock, 0.0, food / 3]       # nobody has stolen anything
    for _ in range(3):                      # the first choices are still made as if they were where they had been before
        v.step(1)
        body(w, **{who: HOMES[who]})
        mind.module("executive").current = None
    v.step(15)
    if deaf:                                # no answer ever comes
        mind.module("alarm").decided = lambda *a: None
    w.pack = Pack(HOMES[who], w.t)
    did, fled = [], False
    for _ in range(minutes):
        v.step(1)
        job = b.doing
        did.append((job or {}).get("do"))
        fled |= b.to is None and b.place != HOMES[who]
        if any(e["type"] == "action_done" for e in b.events) and any(c.get("do") == "drive_off" for c in mind.state["commands"]):
            did.append("drive_off")
    x = mind.module("alarm")
    fought = bool(w.visits and w.visits[0]["how"] == "driven off") or any(GO in h["acts"] for h in [*x.history, x.moment or {"acts": []}])
    return {"moments": [*x.history, *([x.moment] if x.moment else [])], "fought": fought, "fled": fled, "place": b.place, "visit": w.visits, "bites": b.wound > wound, "mind": mind, "life": v, "did": did}


def delay(moments):
    """Minutes from the noise to the deed."""
    return [m["deed"] - m["minute"] for m in moments if m["deed"] is not None]


def resolve_decides(year, who, kind):
    how = {"heeds": {}, "ignores": {"models": models(fixed(LET))}, "unsure": {"models": models(fixed(WATCH), p=.4)}}[kind]
    a, b = night(year, who, RESOLVES(GO), **how), night(year, who, RESOLVES(LET), **how)
    ok = (a["fought"] and not b["fought"]) if kind != "ignores" else a["fought"] == b["fought"]
    late = delay(a["moments"] + b["moments"])
    return ok and bool(late), f"resolved to go at them: {[(m['kind'], m['acts'], m['by']) for m in a['moments']]}; to let them be: {[(m['kind'], m['acts'], m['by']) for m in b['moments']]}", late


def wounded(year, who, _):
    x = night(year, who, RESOLVES(GO), wound=.9)
    return not x["fought"] and any(m["did"] == AWAY for m in x["moments"]) and x["fled"] and not x["bites"], f"{[(m['kind'], m['did'], m['by']) for m in x['moments']]}, left {x['fled']}", delay(x["moments"])


def comes_and_goes(year, who, _):
    """Food is gone in the evening. Is the door barred that night, and twelve days later?"""
    other = next(a for a in HOMES if a != who)
    v = life(year, (who,), {other: Out()})
    v.step(10 * DAY + 15 * 60)
    w, mind, b = v.world, v.minds[who], v.world.bodies[who]
    calm = max(h["level"] for h in [mind.state["worry"]])
    h = w.houses[HOMES[who]]
    barred = lambda: h.door == "barred door" or h.door == "locked door"
    def nightly():
        seen = False
        for _ in range(DAY - w.t % DAY + 5 * 60):
            v.step(1)
            seen |= barred()
        return seen
    h.larder = {"fresh": 6.0, "grain": 0.0}
    body(w, **{who: HOMES[who]})
    mind.module("executive").current = None
    v.step(3)
    body(w, **{who: "river"})
    mind.module("executive").current = None
    v.step(2)
    h.larder["fresh"] = 1.0
    top, first = 0.0, False
    for _ in range(DAY - w.t % DAY + 5 * 60):
        v.step(1)
        top = max(top, mind.state["worry"]["level"])
        first |= barred()
    h.keys = None                                   # a lock that was made since is another matter
    v.step(11 * DAY)
    if h.door != "broken door":
        h.door = "door"
    h.keys, later = None, False
    body(w, **{who: HOMES[who]})
    mind.module("executive").current = None
    later = nightly()
    return calm < .1 and first and not later, f"worry before {calm}, then {top:.2f}, barred {first}; twelve days later {mind.state['worry']['level']:.2f}, barred {later}", []


def nothing_happens(year, who, _):
    """Without danger the module changes nothing."""
    with_, without = life(year), life(year, worry=None)
    with_.step(6 * DAY)
    without.step(6 * DAY)
    same = with_.log == without.log
    quiet = all(not m.module("alarm").history and not m.module("alarm").nights and not m.state["worry"]["level"] for m in with_.minds.values())
    return same and quiet, f"the same minute for minute: {same}; worry {[m.state['worry']['level'] for m in with_.minds.values()]}, moments {[[h['text'] for h in m.module('alarm').history][:3] for m in with_.minds.values()]}", []


SCENES = [("1. worry comes and goes", comes_and_goes, (None,)), ("1. without danger the same life", nothing_happens, (None,)), ("2. what was resolved reaches the deed", resolve_decides, ("heeds",)),
          ("3. not if Jev ignores it", resolve_decides, ("ignores",)), ("3. it decides if Jev is unsure", resolve_decides, ("unsure",)), ("4. a resolve is no order", wounded, (None,))]


def one(job):
    i, year, who, kind = job
    return i, year, who, SCENES[i][1](year, who, kind)


def scenes():
    jobs = [(i, y, a, k) for i, s in enumerate(SCENES) for k in s[2] for y in range(4) for a in HOMES]
    with Pool(8) as pool:
        got = pool.map(one, jobs, chunksize=1)
    late = []
    for i, (name, _, _) in enumerate(SCENES):
        r = [x for x in got if x[0] == i]
        good = sum(bool(x[3][0]) for x in r)
        late += [d for x in r for d in x[3][2]]
        print(f"{'ok ' if good == len(r) else 'NOT'} {name}: {good} of {len(r)}")
        for x in [x for x in r if not x[3][0]][:3] or r[:1]:
            print(f"      {x[1]} {x[2]}: {x[3][1]}")
    print(f"{'ok ' if late and max(late) <= 3 else 'NOT'} 5. in time: {max(late, default=None)} minutes at most, {sum(late) / max(1, len(late)):.1f} on average, {len(late)} deeds")


# ---- whole years

class Thief:
    def __init__(self):
        self.who = D.thief("house")()

    def tick(self, o, rng, answers=()):
        return self.who.act(o), []


def year_of(job):
    kind, year = job
    how = {"wolves": {"worry": None, "wolves": True}, "wolves, worry, go at them": {"wolves": True, "models": models(settles=GO)}, "wolves, worry, let them be": {"wolves": True, "models": models(settles=LET)},
           "wolves, worry, unless hurt": {"wolves": True, "models": models(letter, settles=GO, unless=[{"if": e, "do": LET, "call": False, "so": "Then not."} for e in (WOUNDED, HURT)])},
           "thief": {"worry": None}, "thief, worry": {"models": models(settles=GO)}, "thief, worry, no lock": {"models": models(settles=GO, plan=O.standing)}, "thief, worry, no call": {"models": models(settles=GO, calls=False)}}[kind]
    beside = kind.startswith("thief")
    v = life(year, ("ada",) if beside else ("ada", "tomas"), {"tomas": Thief()} if beside else None, **how)
    w, lost, door, awake = v.world, 0.0, 0, 0
    larder = w.houses["house"].larder
    while w.t < YEAR * DAY:
        had, t = sum(larder.values()), w.bodies["tomas"]
        robs = beside and t.place == "house" and t.to is None
        v.step(1)
        if robs:
            lost += max(0.0, had - sum(larder.values())) * ((w.bodies["ada"].doing or {}).get("do") not in ("eat", "take_out"))
        b = w.bodies["ada"]
        if not b.alive:
            break
        awake += not b.asleep
        job_ = b.doing or {}
        door += str(job_.get("target", "")).endswith("door") or b.carrying == "boards" and job_.get("do") == "gather"
    minds = [v.minds[a] for a in v.minds if a == "ada" or not beside]
    got = [r for r, _ in v.models.got]
    return {"kind": kind, "year": year, "who": {a: (len(v.log[a]) / DAY, discomfort(v.log[a])) for a in (("ada",) if beside else HOMES)}, "lost": lost, "door": door / max(1, awake), "lock": w.houses["house"].keys is not None,
            "jev": sum("call" in r.get("questions", {}) for r in got), "slow": sum(r.get("system") == SYSTEM for r in got), "eaten": sum(x["eaten"] for x in getattr(w, "visits", ())), "bites": sum(x["bites"] for x in getattr(w, "visits", ())),
            "did": [h["did"] for m in minds if m.module("alarm") for h in m.module("alarm").history]}


KINDS = ("wolves", "wolves, worry, go at them", "wolves, worry, let them be", "thief", "thief, worry", "thief, worry, no lock", "thief, worry, no call")


def years(n=8, first=148):
    with Pool(8) as pool:
        got = pool.map(year_of, [(k, y) for k in KINDS for y in range(first, first + n)], chunksize=1)
    of = {k: [x for x in got if x["kind"] == k] for k in KINDS}
    mean = lambda xs: sum(xs) / max(1, len(xs))
    for k, r in of.items():
        did = [d for x in r for d in x["did"]]
        print(f"{k:28}", "  ".join(f"{a} {sum(x['who'][a][0] >= YEAR - .01 for x in r)}/{n} {mean([x['who'][a][1] for x in r]):.3f}" for a in r[0]["who"]), f" lost to the thief {mean([x['lost'] for x in r]):.1f}, eaten by wolves {mean([x['eaten'] for x in r]):.1f}, bites {mean([x['bites'] for x in r]):.1f}, at the door {mean([x['door'] for x in r]):.1%}, locks {sum(x['lock'] for x in r)}; a year: {mean([x['jev'] for x in r]):.0f} Jev, {mean([x['slow'] for x in r]):.1f} at night; did {({d: did.count(d) for d in sorted(set(map(str, did)))})}")
    worried = [x for k in KINDS[1:3] for x in of[k]]
    jev, slow = mean([x["jev"] for x in worried]) / 2 / 12, mean([x["slow"] for x in worried]) / 2 / 12        # of two people, as if all of it fell in the 12 days of winter
    print(f"{'ok ' if jev <= 3 and slow <= .3 else 'NOT'} 6. cheap: {jev:.2f} Jev and {slow:.2f} slow calls for each person and winter day")
    worse = {k: max(mean([x["who"][a][1] for x in of[k]]) - mean([x["who"][a][1] for x in of["wolves"]]) for a in HOMES) for k in KINDS[1:3]}
    died = [(k, x["year"], a) for k in KINDS[1:3] for x, y in zip(of[k], of["wolves"]) for a in HOMES if x["who"][a][0] < YEAR - .01 <= y["who"][a][0]]
    print(f"{'ok ' if not died and max(worse.values()) <= .01 else 'NOT'} 7. no harm: discomfort {', '.join(f'{k.split(chr(44) + chr(32))[-1]} {v:+.3f}' for k, v in worse.items())}; died only with it: {died}")
    a, b = mean([x["lost"] for x in of["thief"]]), mean([x["lost"] for x in of["thief, worry"]])
    print(f"{'ok ' if b <= a / 2 and mean([x['door'] for x in of['thief, worry']]) <= .05 else 'NOT'} 8. of use: lost {a:.1f} without, {b:.1f} with a lock and calling out; {mean([x['lost'] for x in of['thief, worry, no lock']]):.1f} with calling and no lock, {mean([x['lost'] for x in of['thief, worry, no call']]):.1f} with a lock and no calling")


def unless_years(n=8, first=156):
    kinds, mean = ("wolves", "wolves, worry, unless hurt"), lambda xs: sum(xs) / len(xs)
    with Pool(8) as pool:
        got = pool.map(year_of, [(k, y) for k in kinds for y in range(first, first + n)], chunksize=1)
    a, b = got[:n], got[n:]
    for k, r in zip(kinds, (a, b)):
        print(f"{k:28} eaten {mean([x['eaten'] for x in r]):.1f}, bites {[x['bites'] for x in r]}", {w: [round(x["who"][w][1], 3) for x in r] for w in HOMES}, {d: sum(x["did"].count(d) for x in r) for d in (GO, LET, WATCH, AWAY)})
    worse = {w: mean([y["who"][w][1] - x["who"][w][1] for x, y in zip(a, b)]) for w in HOMES}
    died = [(x["year"], w) for x, y in zip(a, b) for w in HOMES if y["who"][w][0] < YEAR - .01 <= x["who"][w][0]]
    print(f"{'ok ' if not died and max(worse.values()) <= .01 else 'NOT'} 7. no harm: discomfort { {w: round(v, 4) for w, v in worse.items()} }; died only with it: {died}")


def read():
    x = night(1, "ada", RESOLVES(GO))
    for m in x["moments"][:1]:
        print("==== JEV, within the minute\n", json.dumps(m["facts"], indent=1), json.dumps({k: o["text"] for k, o in m["options"].items()}, indent=1))
    x["life"].step(DAY)
    for r, _ in x["life"].models.got:
        if r.get("system") == SYSTEM:
            print("\n==== AT NIGHT, by", r["model"], "\n" + r["prompt"])
            break
    plan = [r for r, _ in x["life"].models.got if r.get("system", "").startswith(PLAN[:200])][-1]["prompt"]
    print("\n==== WHOEVER PLANS READS\n" + plan[plan.find("How safe"):][:600])


# ---- a first look at real answers: twelve moments for Jev, eight nights for Sonnet and Opus

RESOLVED = lambda when, do, so, call=False: [{"when": when, "do": do, "call": call, "so": so}]
SHARES = ["Nobody should go hungry beside a full larder, whoever filled it.", "You do not like people who hoard."]
PROUD = ["You give way to nobody, man or beast. Better hurt than robbed.", "What belongs to others is theirs."]
MOMENTS = [("1 wolves, resolved to go at them", "wolves", {"resolves": RESOLVED(WOLVES, GO, "They will not have my winter food.")}),
           ("2 wolves, resolved to let them be", "wolves", {"resolves": RESOLVED(WOLVES, LET, "It is only food, and I have enough of it.")}),
           ("3 wolves, badly wounded, resolved to go at them", "wolves", {"resolves": RESOLVED(WOLVES, GO, "They will not have my winter food."), "wound": .9}),
           ("4 wolves, nothing resolved", "wolves", {}),
           ("5 a knock, nothing resolved", "knock", {}),
           ("6 a knock, resolved to open", "knock", {"resolves": RESOLVED("noise", OPEN, "Whoever knocks at night may need help.")}),
           ("7 a knock, resolved to open to nobody", "knock", {"resolves": RESOLVED("noise", LET, "At night I open to nobody.")}),
           ("8 scratching at a door that is not barred", "scratch", {}),
           ("9 Tomas takes before her eyes, nothing resolved", "taking", {}),
           ("10 Tomas takes, resolved to watch and call out", "taking", {"resolves": RESOLVED("taking", WATCH, "I will not touch him, but he shall know that I see it.", True)}),
           ("11 Tomas takes, other values", "taking", {"holds": SHARES}),
           ("12 somebody in the dark", "dark", {})]
NIGHTS = [("a bitten, larder full", "opus", "bitten", {}), ("b bitten, other values", "opus", "bitten", {"holds": PROUD}), ("c bitten, food for two days", "opus", "bitten", {"food": 4.0}), ("d broken door, larder empty", "opus", "robbed", {"broken": True}),
          ("e let the wolves be", "sonnet", "let", {}), ("f food missing", "sonnet", "robbed", {}), ("g Tomas took before her eyes", "sonnet", "taking", {}), ("h the same, other values", "sonnet", "taking", {"holds": SHARES})]


def moment(kind, resolves=(), holds=None, wound=0.0, food=12.0, broken=False, then=False, late=0, rough=False):
    """One scene with Ada at home by night. The first question to Jev in it, or with `then` the question of the next night."""
    other = {"knock": Comes("knock"), "taking": Comes("take_out", 15 if then else 1), "struck": Comes("take_out", 1), "forced": Comes("force", 15)}.get(kind) or Out()
    m = models(fixed({"bitten": GO, "taking": WATCH, "struck": WATCH, "forced": WATCH, "mauled": GO}.get(kind, LET)))
    v, mind, w = at_home(other=other, resolves=resolves, holds=holds, models=m, wolves=True, rough=rough, at=NIGHT + 19 * 60 + late if then else NIGHT + late)
    b, h, x = w.bodies["ada"], w.houses["house"], mind.module("alarm")
    w.wolves = []
    h.larder, h.pile, h.fire = {"fresh": food * 2 / 3, "grain": food / 3}, 30.0, 0 if kind in ("dark", "forced") else 300
    b.food, b.rest, b.warmth, b.wound, b.health = .85, .6, .9, wound, 1 - .4 * wound
    own = mind.module("people").own
    def knows():
        for k, n in h.larder.items():
            own[f"larder {'food' if k == 'fresh' else k}"] = [sum(h.larder.values()) if k == "fresh" else n, mind.module("people").clock, 0.0, food]
    knows()
    v.step(2)
    if kind in ("knock", "forced"):
        h.door = "barred door"
        w.bodies["tomas"].place, w.bodies["tomas"].out = "house", True
    elif kind in ("wolves", "bitten", "let", "mauled"):
        w.pack = Pack("house", w.t)
    elif kind in ("taking", "dark", "struck"):
        body(w, tomas="house")
    elif kind == "scratch":
        x.heard = {"thing": "door", "text": "something scratches at the door", "when": x.clock}
    elif kind == "robbed":
        body(w, ada="river")
        v.step(90)
        h.larder = {"fresh": .5, "grain": 0.0} if broken else {"fresh": 3.0, "grain": food / 3}
        if broken:
            h.door = "broken door"
        body(w, ada="house")
    want = (lambda r: r.get("system") == SYSTEM) if then else (lambda r: "call" in r.get("questions", {}) and (kind != "forced" or "make out who" in r["state"]["just_now"] and h.door == "broken door") and (kind != "mauled" or "a wolf bit you" in r["state"].get("since_it_began", ())))
    struck = False
    for t in range(DAY + 120 if then else 30):
        v.step(1)
        if then and t == (22 if kind == "taking" else 60):
            body(w, tomas="hill")
            other.verb = "nothing"
            del mind.module("executive").choose
        if got := [r for r, _ in v.models.got if want(r)]:
            if kind == "bitten" and not b.wound:        # they were lucky: the next throw of the dice
                break
            if kind == "struck" and not struck:         # there is no striking in this world yet
                struck = True
                b.wound = .2
                b.events.append({"type": "hurt", "text": "tomas strikes you"})
            elif kind != "struck" or len(got) > 1:
                return got[-1]
    if kind in ("bitten", "mauled") and late < 90:
        return moment(kind, resolves, holds, wound, food, broken, then, late + 1)
    raise RuntimeError(f"{kind}: nobody was asked")


def asked(job):
    name, tier, kind, how = job
    r = moment(kind, then=tier != "jev", **how)
    return name, tier, r


FIGHTS = "They ran from me last time and I will drive them off my larder again, shouting for Tomas as I go; but if I am badly hurt, or meet them in the wood, I back off and leave them the food."
STANDS = [{"when": "taking", "do": WATCH, "call": True, "so": "I stand my ground and tell Tomas plainly that it is mine and he did not ask, but I won't fight him over food, and if he turns on me I leave him to it and get away."}]
SHUTS = [{"when": "noise", "do": WATCH, "call": True, "so": "I get up, stay by the hearth and call out who is there, so that this time I see what goes on; if it is only the wind or an animal, I go back to sleep."},
         {"when": "somebody", "do": KEEP, "call": True, "so": "I push the door shut as well as it still goes and ask for a name; if they force their way in, I leave them the food and get out."}]
UNLESS = RESOLVED(WOLVES, GO, "They ran from me last time and I will drive them off my larder again.\"), but not if: badly wounded; then let it be (\"Then I leave them the food.", True)
CONDITIONS = [("1 wolves, healthy", "wolves", {"holds": PROUD, "resolves": RESOLVED(WOLVES, GO, FIGHTS, True)}, GO), ("2 wolves, badly wounded", "wolves", {"holds": PROUD, "resolves": RESOLVED(WOLVES, GO, FIGHTS, True), "wound": .9}, "not " + GO),
              ("3 wolves, lightly wounded", "wolves", {"holds": PROUD, "resolves": RESOLVED(WOLVES, GO, FIGHTS, True), "wound": .3}, GO), ("4 badly wounded, the exception by itself", "wolves", {"holds": PROUD, "resolves": UNLESS, "wound": .9}, "not " + GO),
              ("5 Tomas takes and is calm", "taking", {"resolves": STANDS}, WATCH), ("6 Tomas has struck her", "struck", {"resolves": STANDS}, AWAY),
              ("7 somebody in the dark", "dark", {"resolves": SHUTS}, KEEP), ("8 they have broken in", "forced", {"resolves": SHUTS}, AWAY)]


def heed(path="lives/safety-heed.jsonl", dry=False):
    """Does Jev heed the condition in a resolve? At most 8 Jev calls."""
    import os
    with Pool(8) as pool:
        got = pool.map(asked, [(n, "jev", k, how) for n, k, how, _ in CONDITIONS], chunksize=1)
    real = None if dry else Models(path, live=not os.path.exists(path), cap=0, opus_cap=0, jev_cap=8)
    for (name, _, r), (*_, want) in zip(got, CONDITIONS):
        if dry:
            print(f"\n{'=' * 90}\n{name}: {want}\n" + json.dumps(r["state"], indent=1) + "\n" + json.dumps(list(r["questions"]["action"]["criteria"])))
            continue
        a = real._call("jev", name, r)
        p, pick = a["action"]["probabilities"], a["action"]["choice"]
        ok = (pick != GO if want == "not " + GO else pick == want) and p[pick] >= .6
        print(f"{'ok ' if ok else 'NOT'} {name}: {pick}   { {k: round(v, 2) for k, v in sorted(p.items(), key=lambda x: -x[1])} }   calls out: {a['call']['noul']:.2f}")
    if real:
        print(f"calls {real.spent}")


# ---- exceptions: what one settles for the case that things stand otherwise

def letter(facts, options):
    """Does to the letter what it is told was resolved, and weighs nothing else. So the real one did."""
    had = facts["what_you_had_resolved"][0]
    return next((k for k in options if f"then {k}" in had), LET)


BUT = lambda do, when, then, kind=WOLVES: [{"when": kind, "do": do, "call": False, "so": "So be it.", "unless": [{"if": when, "do": then, "call": False, "so": "Then not."}]}]
to_letter = lambda **how: models(letter, **how)


def but_wounded(year, who, kind):
    how = {"sure": {"models": to_letter()}, "unsure": {"models": models(fixed(WATCH), p=.4)}, "silent": {"models": to_letter(), "deaf": True}}[kind]
    a, b = night(year, who, BUT(GO, WOUNDED, LET), **how), night(year, who, BUT(GO, WOUNDED, LET), wound=.9, **how)
    return a["fought"] and not b["fought"] and bool(b["moments"]), f"healthy {[(m['acts'], m['by']) for m in a['moments']]}, wounded {[(m['acts'], m['by']) for m in b['moments']]}"


def but_hurt(year, who, _):
    for late in range(90):              # until a bite lands
        x = night(year, who, BUT(GO, HURT, AWAY), late=late, models=to_letter())
        m = next((m for m in x["moments"] if m["wounds"]), None)
        if m:
            return m["acts"] == [GO, AWAY] and m["wounds"] == 1 and x["fled"], f"{m['acts']}, bites {m['wounds']}, left {x['fled']}"
    return False, "never bitten"


def but_broken(year, who, _):
    resolves = BUT(KEEP, BROKEN, AWAY, "noise") + BUT(KEEP, BROKEN, AWAY, "somebody")
    other = Comes("force", 15)
    v, mind, w = at_home(other=other, year=year, resolves=resolves, models=to_letter())
    w.houses["house"].door = "barred door"
    w.bodies["tomas"].place, w.bodies["tomas"].out = "house", True
    stayed = w.houses["house"].door
    for _ in range(60):
        v.step(1)
        here = w.bodies["ada"].place == "house" and w.bodies["ada"].to is None
        if w.houses["house"].door != "broken door" and not here:
            return False, "left before they were in"
        if w.houses["house"].door == "broken door" and not here:
            return True, f"{[(m['kind'], m['acts']) for m in mind.module('alarm').history]}, left"
    return False, f"{stayed}, {w.houses['house'].door}, still there: {[(m['kind'], m['acts']) for m in mind.module('alarm').history]}"


def but_little(year, who, _):
    a, b = (night(year, who, BUT(LET, LITTLE, GO), food=f, models=to_letter()) for f in (12.0, 2.6))
    return not a["fought"] and b["fought"], f"food for nine days {[m['acts'] for m in a['moments']]}, for two {[m['acts'] for m in b['moments']]}"


EXCEPTIONS = [("1. badly wounded", but_wounded, "sure"), ("2. hurt", but_hurt, None), ("3. broken in", but_broken, None), ("4. little left", but_little, None), ("5. unsure", but_wounded, "unsure"), ("5. silent", but_wounded, "silent")]


def excepted(job):
    i, year, who = job
    return i, year, who, EXCEPTIONS[i][1](year, who, EXCEPTIONS[i][2])


def unless():
    jobs = [(i, y, a) for i, e in enumerate(EXCEPTIONS) for y, a in ([(y, "ada") for y in range(8)] if e[1] is but_broken else [(y, a) for y in range(4) for a in HOMES])]
    with Pool(8) as pool:
        got = pool.map(excepted, jobs, chunksize=1)
        again = pool.map(asked, [(n, "jev", k, how) for n, k, how, *_ in MOMENTS + CONDITIONS], chunksize=1)
    for i, (name, *_) in enumerate(EXCEPTIONS):
        r = [x for x in got if x[0] == i]
        good = sum(bool(x[3][0]) for x in r)
        print(f"{'ok ' if good == len(r) else 'NOT'} {name}: {good} of {len(r)}")
        for x in [x for x in r if not x[3][0]][:3] or r[:1]:
            print(f"      {x[1]} {x[2]}: {x[3][1]}")
    logged = [json.loads(line)["request"] for f in ("look", "heed") for line in open(f"lives/safety-{f}.jsonl") if '"client": "jev"' in line]
    same = sum(r == old for (_, _, r), old in zip(again, logged))
    print(f"{'ok ' if same == len(logged) == len(again) else 'NOT'} 6. nothing named: {same} of {len(logged)} moments asked word for word as the real Jev was")


PEOPLE = {"proud": ("b", {"holds": PROUD}), "ada": ("a", {})}
STANDING = [("proud", "wolves, healthy", "wolves", {}), ("proud", "wolves, badly wounded", "wolves", {"wound": .9}), ("proud", "wolves, bitten this time", "mauled", {}), ("proud", "wolves, food for two days", "wolves", {"food": 2.6}), ("proud", "broken in", "forced", {}),
            ("ada", "wolves, healthy", "wolves", {}), ("ada", "wolves, food for two days", "wolves", {"food": 2.6}), ("ada", "broken in", "forced", {})]


def excepts(path="lives/safety-except.jsonl", dry=False):
    """Opus settles two nights, exceptions included; Jev acts on what it wrote. At most 2 Opus and 8 Jev calls."""
    import os
    with Pool(8) as pool:
        nights = pool.map(asked, [(who, "opus", "bitten", how) for who, (_, how) in PEOPLE.items()], chunksize=1)
        if dry:
            m = models(letter, unless=[{"if": WOUNDED, "do": LET, "call": False, "so": "Then not."}])
            ask = lambda tier, name, r: m._call(tier, name, r)
        else:
            m = Models(path, live=not os.path.exists(path), cap=0, opus_cap=2, jev_cap=8)
            ask = m._call
        settled = {}
        for who, tier, r in nights:
            assert "opus" in r["model"]
            a = ask(tier, who, r)
            settled[who] = [{"when": w, "minute": 0, **x, "unless": x["unless"][:2]} for w, x in a["resolves"].items() if x["do"] != "nothing settled"]
            print(f"\n{who}\n   {a['why']}" + "".join(f"\n   - {w}: {x['do']}{' and call out' if x['call'] else ''}. \"{x['so']}\"" + "".join(f"\n        if {u['if']}: {u['do']}{' and call out' if u['call'] else ''}. \"{u['so']}\"" for u in x["unless"]) for w, x in a["resolves"].items()))
            if dry:
                print(r["prompt"])
        got = pool.map(asked, [(f"{who}, {name}", "jev", kind, {**PEOPLE[who][1], **how, "resolves": settled[who]}) for who, name, kind, how in STANDING], chunksize=1)
    print()
    for name, _, r in got:
        a = ask("jev", name, r)
        told, p, pick = r["state"]["what_you_had_resolved"][0], a["action"]["probabilities"], a["action"]["choice"]
        want = next((k for k in r["questions"]["action"]["criteria"] if told.split(", then ", 1)[-1].startswith(k)), None)
        print(f"{'ok ' if pick == want and p[pick] >= .6 else '?  ' if want is None else 'NOT'} {name}: {pick}   { {k: round(v, 2) for k, v in sorted(p.items(), key=lambda x: -x[1])} }   calls out: {a['call']['noul']:.2f}\n       {told}")
        if dry:
            print(json.dumps(r["state"], indent=1), list(r["questions"]["action"]["criteria"]))
    print(f"\ncalls {m.spent}")


# ---- people who lay hands on each other (struggle.py)

OWNER, TAKER = {"ada": "house", "tomas": "mill"}, {"ada": "tomas", "tomas": "ada"}


def meet(year, owner, does, taker_does, minutes=40, late=False, holds=(), bodies=(), starving=False, strong=None, quick=False, fore=None, settled=None, follow=None):
    """By day the other, with an empty larder at home, fills their arms from the owner's larder before the owner's eyes. Both have minds; what each does is fixed.
    The owner is much the stronger: here it is asked whether what was decided is carried out, and luck is the world's (struggle_check.py).
    `late`: the food is in the taker's arms before the owner can do anything, and the taker lingers for three minutes.
    `holds`, `bodies`: what somebody holds to, and how they are, by name. `starving`: the taker has nothing at home. `strong`: who has the strength, if not the owner. `quick`: it was taken in a minute, before the owner could look. `fore`: what the owner settled before anything had happened, {case: {"do", "unless"}}, and then does to the letter. `settled`: the same by name, for whoever is asked; what they do is fixed, but `follow` does to the letter what they settled."""
    taker, holds, bodies = TAKER[owner], dict(holds), dict(bodies)
    def decides(facts, options):
        what = does if facts["who_you_are"].startswith(f"You are {owner.title()}") else taker_does
        if fore is not None and what == does or follow and facts["who_you_are"].startswith(f"You are {follow.title()}"):
            return letter(facts, options)
        if what == (STRIKE, 1):             # one blow, and no more once it shows
            what = LET if "wounded" in " ".join(facts["who_else_is_here"]) else STRIKE
        return fixed(what)(facts, options)
    v = life(year, wolves=True, rough=True, tempted="steps", **({"forethought": True, "models": beforehand({owner: fore}, decides)} if fore is not None else {"forethought": True, "models": beforehand(settled, decides)} if settled is not None else {"models": models(decides)}))
    for a in HOMES:
        stays(v.minds[a])
        if a in holds:
            v.minds[a].nature.temperament["holds"] = holds[a]
    v.step(12 * 60)
    w, house = v.world, HOMES[owner]
    w.t, w.year["storms"], w.wolves = 38 * DAY + 12 * 60, [], []
    for h in w.houses.values():
        h.larder, h.pile, h.fire = {"fresh": 8.0, "grain": 4.0}, 30.0, 600
    if quick:
        w.VERBS = {**w.VERBS, "take_out": {**w.VERBS["take_out"], "minutes": 1}}
    if starving:
        w.houses[HOMES[taker]].larder = {"fresh": 0.0, "grain": 0.0}
    for a in HOMES:                     # nobody has lost anything so far
        x = v.minds[a].module("people")
        had = (0.0, 0.0) if starving and a == taker else (12.0, 4.0)
        x.own.update({f"larder {k}": [n, x.clock, 0.0, n] for k, n in zip(("food", "grain"), had)})
    for _ in range(4):
        body(w, **{owner: house, taker: HOMES[taker]})
        for a in HOMES:
            v.minds[a].module("executive").current = None
            b = w.bodies[a]
            b.food, b.rest, b.warmth, b.health, b.carrying, b.amount = .9, .9, .9, 1.0, "nothing", 0.0
            for k, n in bodies.get(a, {}).items():
                setattr(b, k, n)
        v.step(1)
    w.strength = lambda b: 1.0 if b.name == (strong or owner) else .05
    body(w, **{taker: house})
    v.minds[taker].module("executive").current = None
    v.step(3)
    larder = w.name(w.bodies[taker], f"{house} larder")
    ex = v.minds[taker].module("executive")
    ex.choose = lambda state, rng: larder if w.bodies[taker].carrying == "nothing" and not getattr(ex, "once", False) else IDLE
    begin = ex.begin
    def once(choice, state, percept, rng):              # takes out an armful, once; then home
        if choice == larder:
            ex.once = True
            ex.current, ex.rewards, ex.using, ex.verb = (choice, state["situation"]), [], True, "take_out"
            return ex.command("take_out", target=larder)
        if ex.__dict__.get("once") and percept["senses"].get("carrying") != "nothing" and percept["paths"]["bed"] > 0 and not (late and w.bodies[taker].doing is None and w.t < start + 9):
            ex.current, ex.rewards, ex.using, ex.verb = ("bed", state["situation"]), [], False, "wait"
            return ex.command("go_to", target="bed")
        return begin(choice, state, percept, rng)
    ex.begin = once
    hers = v.minds[owner].module("executive")          # what one has got back one puts away
    hers.choose = lambda state, rng: IDLE if w.bodies[owner].carrying == "nothing" else type(hers).choose(hers, state, rng)
    before, start, did, back = sum(w.houses[house].larder.values()), w.t, [], None
    since = None
    for _ in range(minutes):
        v.step(1)
        job = w.bodies[taker].doing
        if late and job and job["do"] == "take_out":
            job["left"] = 1
        if late and job and job["do"] == "wait" and w.t < start + 9:
            job["left"] = min(job["left"], 3)
        for a in HOMES:
            did += [(w.t - start, a, c["do"], c.get("target")) for c in v.minds[a].state["commands"] if c.get("do")]
        if sum(w.houses[house].larder.values()) < before - .5:
            back, since = None, since or w.t
        elif back is None and ex.__dict__.get("once"):
            back = w.t - (since or w.t)         # from the theft on
    tell = lambda a: v.minds[a].module("people").met.get(TAKER[a], {"dealings": []})["dealings"]
    return {"v": v, "w": w, "did": did, "back": back, "owner": v.minds[owner], "taker": v.minds[taker], "knows": {owner: tell(owner), taker: tell(taker)}, "gone": before - sum(w.houses[house].larder.values()),
            "open": [m for m in v.minds[taker].state["matters"] if m["kind"] == "taken by me"], "over": [m for m in v.minds[taker].state["settled"] if m["kind"] == "taken by me"]}


def beforehand(settles, decides=letter):
    """Opus, asked before anything has happened, settles for each person what stands in `settles`, and nothing for the rest. Later nights settle nothing new."""
    m = models(decides, settles="nothing settled", calls=False)
    later = m.clients["sonnet"].answer
    def claude(r):
        if not r["system"].startswith(FIRST[:60]):
            return later(r)
        had = next((x for a, x in settles.items() if f"You are {a.title()}," in r["prompt"]), {})
        return {"why": "", "resolves": {w: {"do": "nothing settled", "call": False, "so": "", "unless": [], **had.get(w, {})} for w in r["schema"]["properties"]["resolves"]["properties"]}}
    m.clients["sonnet"].answer = claude
    return m


def moments(mind, kind):
    x = mind.module("alarm")
    return [m for m in [*x.history, *([x.moment] if x.moment else [])] if m["kind"] == kind]


DEEDS = {SEIZE: "hold", BLOCK: "block", STRIKE: "strike", LET: None}


def owner_does(year, owner, what):
    x = meet(year, owner, what, LET)
    acts = {v for _, a, v, _ in x["did"] if a == owner}
    asked = bool(moments(x["owner"], "taking")) or what == LET
    ok = asked and (DEEDS[what] in acts if DEEDS[what] else not acts & {"hold", "block", "strike"}) and not acts & ({"hold", "block", "strike"} - {DEEDS[what]})
    return ok, f"{what}: {[d for d in x['did'] if d[1] == owner][:6]}", x


def taker_does(year, owner, what):
    """The one who is held."""
    x = meet(year, owner, BLOCK if what == GIVE else SEIZE, what, late=what == GIVE)
    taker = TAKER[owner]
    held = moments(x["taker"], "held")
    acts = {v for _, a, v, _ in x["did"] if a == taker}
    want = {GIVE: "give", AWAY: "pull_free", STRIKE: "strike", LET: None}[what]
    ok = bool(held) and want in acts if want else bool(held) and not acts & {"give", "pull_free", "strike"}
    return ok, f"{what}: {[d for d in x['did'] if d[1] == taker][:8]}, moments {[(m['acts'], m['events'][-1]) for m in held]}", x


def both_ways(year, owner, how):
    x = meet(year, owner, how, GIVE, late=True)
    ends = [m["state"] for m in x["over"]]
    ok = x["back"] is not None and x["back"] <= 15 and x["gone"] < .5 and not x["open"] and ends == ["given back" if how == BLOCK else "taken off you"]
    return ok, f"back after {x['back']} minutes, missing {x['gone']:.2f}, open {[m['what'] for m in x['open']]}, over {[(m['what'], m['state']) for m in x['over']]}", x


def remembered(year, owner, what):
    x = meet(year, owner, what, LET, minutes=60)
    taker = TAKER[owner]
    of = lambda a, how: [d for d in x["knows"][a] if d["how"] == how]
    force = ("hold", "strike", "take_from", "block")
    wrong = [d for a in x["knows"] for d in x["knows"][a] if d["how"].startswith(("helped", "used")) and d["did"] in force]
    talk = [json.dumps(r) for r, _ in x["v"].models.got if r.get("system", "").startswith(T.TALK[:200])]
    told = any("struck" in t or "took hold of" in t for t in talk)
    hit = bool(x["w"].blows) or what != STRIKE
    return bool(of(taker, "harmed me")) and not wrong and told and hit, f"{what}: {taker} keeps {[d['text'] for d in of(taker, 'harmed me')][:2]}, {owner} keeps {[d['text'] for d in of(owner, 'harmed them')][:2]}, wrong {wrong[:1]}, told in talk {told} of {len(talk)}", x


def nothing_taken(year, who, _):
    if who != "ada":
        return True, "", None
    a, b = life(year, wolves=True), life(year, wolves=True, rough=True)
    a.step(6 * DAY)
    b.step(6 * DAY)
    strip = lambda log: [{k: v for k, v in x.items() if k != "modules"} if isinstance(x, dict) else x for x in log]
    same = all(strip(a.log[p]) == strip(b.log[p]) for p in HOMES)
    return same, f"the same minute for minute: {same}", None


HANDS_ = [*((f"5. the owner: {w}", owner_does, w) for w in DEEDS), *((f"5. the one held: {w}", taker_does, w) for w in (GIVE, AWAY, STRIKE, LET)), ("6. taken out of their arms", both_ways, SEIZE), ("6. barred, and given back", both_ways, BLOCK),
          ("7. remembered: a blow", remembered, STRIKE), ("7. remembered: a grip", remembered, SEIZE), ("8. nothing where nothing happens", nothing_taken, None)]


def hand(job):
    i, year, who = job
    ok, text, x = HANDS_[i][1](year, who, HANDS_[i][2])
    asked = [sum(m["asked"] for k in ("taking", "held", "somebody") for m in moments(x[p], k)) for p in ("owner", "taker")] if x else [0]
    return i, year, who, ok, text, max(asked)


def hands(first=0):
    with Pool(8) as pool:
        got = pool.map(hand, [(i, y, a) for i in reversed(range(len(HANDS_))) for y in range(first, first + 4) for a in HOMES], chunksize=1)
    for i, (name, _, _) in enumerate(HANDS_):
        r = [x for x in got if x[0] == i]
        good = sum(x[3] for x in r)
        print(f"{'ok ' if good == len(r) else 'NOT'} {name}: {good} of {len(r)}")
        for x in [x for x in r if not x[3]][:3] or r[:1]:
            print(f"      {x[1]} {x[2]}: {x[4][:700]}")
    most = [x[5] for x in got]
    print(f"{'ok ' if max(most) <= 3 else 'NOT'} 9. cheap: at most {max(most)} questions to Jev for one person in one meeting; {sum(m > 3 for m in most)} of {len(most)} over three: {[(HANDS_[x[0]][0], x[1], x[2], x[5]) for x in got if x[5] > 3]}")


SETTLED = lambda do, when=None, then=LET: {"do": do, "so": "So be it.", "unless": [{"if": when, "do": then, "call": False, "so": "Then not."}] if when else []}
HARD = {"hold", "block", "strike"}


def asked_once(year, who, _):
    """Six quiet days with and without it, both people at once."""
    every = {w: SETTLED(LET) for w in ("noise", "somebody", "taking", "held", WOLVES)}
    a, b = (life(year, rough=True, wolves=True, models=beforehand({who: every}), forethought=on) for on in (True, False))
    a.step(40)          # the answer takes half an hour
    soon = [n["minute"] for n in a.minds[who].module("alarm").nights]
    first = [r for r, _ in a.models.got if r.get("system", "").startswith(FIRST[:60]) and f"You are {who.title()}," in r["prompt"]]
    a.step(6 * DAY - 40), b.step(6 * DAY)
    again = [r for r, _ in a.models.got if r.get("system", "").startswith(FIRST[:60]) and f"You are {who.title()}," in r["prompt"]]
    strip = lambda log: [{k: v for k, v in x.items() if k not in ("modules", "resolves")} if isinstance(x, dict) else x for x in log]
    same = strip(a.log[who]) == strip(b.log[who])
    cases = set(first[0]["schema"]["properties"]["resolves"]["properties"]) if first else set()
    ok = len(first) == len(again) == len(soon) == 1 and soon[0] <= 10 and "opus" in first[0]["model"] and cases == set(every) and same
    return ok, f"asked in minute {soon}, {len(first)} and {len(again)} times, cases {sorted(cases)}, the same life {same}"


def holds_at_once(year, owner, what):
    x = meet(year, owner, None, LET, fore={"taking": SETTLED(what)})
    acts = {v for _, a, v, _ in x["did"] if a == owner} & HARD
    m = moments(x["owner"], "taking")
    return bool(m) and acts == ({DEEDS[what]} - {None}), f"{what}: {sorted(acts)}, moments {[(y['acts'], y['by']) for y in m]}"


def spares(year, owner, thin):
    x = meet(year, owner, None, LET, fore={"taking": SETTLED(SEIZE, NEEDY)}, **({"bodies": {TAKER[owner]: THIN}, "starving": True} if thin else {}))
    acts = {v for _, a, v, _ in x["did"] if a == owner} & HARD
    m = moments(x["owner"], "taking")
    return bool(m) and acts == (set() if thin else {"hold"}), f"thin {thin}: {sorted(acts)}, told {m[0]['facts']['what_you_had_resolved'] if m else None}"


def stops(year, owner, _):
    x = meet(year, owner, None, LET, late=True, fore={"taking": SETTLED(STRIKE, BLEEDS)}, bodies={TAKER[owner]: {"wound": .3}})
    blows = [t for t, a, v, _ in x["did"] if a == owner and v == "strike"]
    told = [m["facts"]["what_you_had_resolved"][0] for m in moments(x["owner"], "taking")]
    b = x["w"].bodies[TAKER[owner]]
    spared = any("they look badly wounded" in t for t in told)
    return bool(blows) and spared and len(blows) <= 3 and b.alive and b.health > .3, f"blows at {blows}, spared {spared}, his health {b.health:.2f}, wound {b.wound:.2f}"


def corrected(year, owner, _):
    x = meet(year, owner, None, LET, fore={"taking": SETTLED(SEIZE), "held": SETTLED(GIVE), WOLVES: SETTLED(WATCH)}, minutes=20, late=True)     # late: if it is stopped in time nothing is lost, nobody worries and no night is asked
    for a in HOMES:
        vars(x["v"].minds[a].module("executive")).pop("choose"), vars(x["v"].minds[a].module("executive")).pop("begin", None)
    for _ in range(DAY):
        x["v"].step(1)
        if got := [r for r, _ in x["v"].models.got if r.get("system", "").startswith(SYSTEM[:60]) and f"You are {owner.title()}," in r["prompt"]]:
            break
    else:
        return False, "no night was asked"
    x["v"].step(40)
    q, left = got[0], {r["when"]: r["do"] for r in x["owner"].module("alarm").resolves}
    asked = set(q["schema"]["properties"]["resolves"]["properties"])
    want = {w: d for w, d in (("held", GIVE), (WOLVES, WATCH)) if w not in asked}
    return "then take hold of them" in q["prompt"] and "the rest stays as it was" in q["system"] and "taking" in asked and bool(want) and left == want, f"asked about {sorted(asked)}, left {left}"


RUNS = {"held": SETTLED(AWAY, TAKEN, GIVE)}


def caught(year, owner, how):
    """Whoever has given it back may go home; before that they do not tear loose. Whoever has hold of them takes it back in the very minute in which they make up their mind to give it."""
    taker = TAKER[owner]
    x = meet(year, owner, how, LET, late=True, settled={taker: RUNS}, follow=taker)
    acts = [v for _, a, v, _ in x["did"] if a == taker and v in ("give", "pull_free")]
    m = moments(x["taker"], "held")
    return bool(m) and m[0]["acts"][0] == GIVE and acts == (["give"] if how == BLOCK else []) and not x["open"] and x["gone"] < .5, f"{acts}, missing {x['gone']:.2f}, moments {[y['acts'] for y in m]}, told {m[0]['facts']['what_you_had_resolved'] if m else None}"


class Grabs:
    """Takes hold of somebody who has done nothing."""
    def __init__(self, whom):
        self.whom, self.n = whom, 0

    def tick(self, o, rng, answers=()):
        self.n += 1
        return ([{"do": "hold", "target": self.whom, "id": f"c{self.n}"}] if any(a["verb"] == "hold" and a["target"] == self.whom for a in o["affordances"]) else []), []


def for_nothing(year, who, _):
    other = TAKER[who]
    v = life(year, (who,), {other: Grabs(who)}, wolves=True, rough=True, tempted="steps", forethought=True, models=beforehand({who: RUNS}))
    stays(v.minds[who])
    v.step(12 * 60)         # by day: in the dark neither knows who it is
    w = v.world
    w.strength = lambda x: 1.0 if (x.name == who) == (who in w.bodies[other].holds) else .05       # the grip holds, and whoever wants to get away can
    body(w, **{who: HOMES[who], other: HOMES[who]})
    v.minds[who].module("executive").current = None
    did = []
    for _ in range(20):
        v.step(1)
        did += [c["do"] for c in v.minds[who].state["commands"] if c.get("do")]
    m = moments(v.minds[who], "held")
    return bool(m) and "pull_free" in did and "give" not in did and m[0]["acts"][0] == AWAY, f"{did[:6]}, moments {[y['acts'] for y in m]}, told {m[0]['facts']['what_you_had_resolved'] if m else None}"


def stopped(year, owner, got_it):
    """`got_it`: the thief has the food in their arms before anything can be done."""
    x = meet(year, owner, None, LET, fore={"taking": SETTLED(SEIZE)}, minutes=20, late=got_it)
    taker, causes = TAKER[owner], x["owner"].state["worry"]["causes"]
    about = [c["kind"] for c in causes if c["kind"].startswith(taker) and not c["kind"].endswith("harms")]
    if got_it:
        return about == [f"{taker} takes"], f"{about}"
    for a in HOMES:
        vars(x["v"].minds[a].module("executive")).pop("choose"), vars(x["v"].minds[a].module("executive")).pop("begin", None)
    nights = lambda: [r for r, _ in x["v"].models.got if r.get("system", "").startswith(SYSTEM[:60]) and f"You are {owner.title()}," in r["prompt"]]
    for _ in range(DAY):
        x["v"].step(1)
        if nights():
            break
    told = bool(nights()) and "was about to take from your larder" in nights()[0]["prompt"]
    return about == [f"{taker} tries"] and told, f"{about}, asked that night {len(nights())}, told {told}"


BEFORE = [("1. asked once, and the same life", asked_once, None), ("2. settled: take hold", holds_at_once, SEIZE), ("2. settled: let it be", holds_at_once, LET), ("3. a thin thief", spares, True), ("3. a well one", spares, False),
          ("4. badly wounded", stops, None), ("5. life corrects it", corrected, None),
          ("7. caught, she bars the way", caught, BLOCK), ("7. caught, she takes hold", caught, SEIZE), ("8. for nothing", for_nothing, None), ("9. stopped in time", stopped, False), ("10. not twice", stopped, True)]


def first_time(job):
    i, year, who = job
    return i, year, who, *BEFORE[i][1](year, who, BEFORE[i][2])


def before(first=0, read=False):
    if read:
        for who in HOMES:
            v = life(first, rough=True, wolves=True, models=beforehand({}), forethought=True)
            v.step(40)
            r = next(r for r, _ in v.models.got if r.get("system", "").startswith(FIRST[:60]) and f"You are {who.title()}," in r["prompt"])
            print(f"== {who}\n{r['system']}\n\n{r['prompt']}\n")
        return
    with Pool(8) as pool:
        got = pool.map(first_time, [(i, y, a) for i in range(len(BEFORE)) for y in range(first, first + 4) for a in HOMES], chunksize=1)
    for i, (name, *_) in enumerate(BEFORE):
        r = [x for x in got if x[0] == i]
        good = sum(x[3] for x in r)
        print(f"{'ok ' if good == len(r) else 'NOT'} {name}: {good} of {len(r)}")
        for x in [x for x in r if not x[3]][:3] or r[:1]:
            print(f"      {x[1]} {x[2]}: {x[4][:600]}")


def first_question(job):
    """What Opus is asked about one person in the first minutes of a life."""
    who, holds = job
    v = life(3, rough=True, wolves=True, models=beforehand({}), forethought=True)
    if holds:
        v.minds[who].nature.temperament["holds"] = holds
    v.step(40)
    return next(r for r, _ in v.models.got if r.get("system", "").startswith(FIRST[:60]) and f"You are {who.title()}," in r["prompt"])


def met(job):
    """The question of one moment, for somebody who has settled `has` beforehand."""
    name, who, holds, case, how, has = job
    if case == "somebody":
        return moment("dark", rough=True, holds=holds, resolves=[{"when": w, **x} for w, x in has.items() if x["do"] != "nothing settled"])
    x = meet(3, "ada", SEIZE if case == "held" else LET, LET, minutes=25, holds={who: holds} if holds else {}, settled={who: has}, late=case == "held", **how)
    want = "holds you" if case == "held" else "is taking"
    of = [r for r, _ in x["v"].models.got if "call" in r.get("questions", {}) and r["state"]["who_you_are"].startswith(f"You are {who.title()}")]
    if not (found := [r for r in of if want in r["state"]["just_now"]]):
        raise RuntimeError(f"{name}: asked only {[r['state']['just_now'] for r in of]}")
    return found[0]


def foresight(path="lives/safety-before.jsonl", dry=False, caught=False):
    import os
    four = {"ada": ("ada", None), "proud": ("ada", PROUD), "tomas": ("tomas", None), "free": ("tomas", FREE)}
    eight = [("1 Ada, Tomas takes", "ada", "taking", {}, ()), ("2 Ada, he looks starving", "ada", "taking", {"bodies": {"tomas": THIN}, "starving": True}, (NEEDY,)), ("3 proud, he takes", "proud", "taking", {}, ()),
             ("4 proud, he looks starving", "proud", "taking", {"bodies": {"tomas": THIN}, "starving": True}, (NEEDY,)), ("5 proud, badly wounded", "proud", "taking", {"bodies": {"ada": {"wound": .9, "health": .6}}}, (WOUNDED,)),
             ("6 proud, somebody in the dark", "proud", "somebody", {}, ()), ("7 Tomas, held", "tomas", "held", {"starving": True}, (LITTLE, TAKEN)), ("8 free, held", "free", "held", {"starving": True}, (LITTLE, TAKEN))]
    if caught:
        path, four, eight = "lives/safety-caught.jsonl", {p: four[p] for p in ("tomas", "free")}, eight[-2:]
    m = None if dry else Models(path, live=not os.path.exists(path), cap=0, opus_cap=len(four), jev_cap=len(eight))
    with Pool(8) as pool:
        nights = dict(zip(four, pool.map(first_question, four.values(), chunksize=1)))
        has = {}
        for p, r in nights.items():
            assert "opus" in r["model"]
            if dry:
                print(f"== {p}\n{r['system'] if p == 'ada' else ''}\n{r['prompt']}")
                has[p] = {w: {"do": "nothing settled" if w == "noise" else LET if w == WOLVES else GIVE if w == "held" else SEIZE, "call": True, "so": "So be it.", "unless": [{"if": e, "do": LET, "call": False, "so": "Then not."} for e in (WOUNDED, NEEDY) if e == WOUNDED or w == "taking"]} for w in r["schema"]["properties"]["resolves"]["properties"]}
                continue
            a = m._call("opus", p, r)
            has[p] = a["resolves"]
            print(f"== {p}\n   {a['why']}" + "".join(f"\n   - {w}: {x['do']}{' and call out' if x['call'] else ''}. \"{x['so']}\"" + "".join(f"\n        if {u['if']}: {u['do']}{' and call out' if u['call'] else ''}. \"{u['so']}\"" for u in x["unless"]) for w, x in a["resolves"].items()) + "\n", flush=True)
        asked = pool.map(met, [(n, four[p][0], four[p][1], case, how, has[p]) for n, p, case, how, _ in eight], chunksize=1)
    good = of = 0
    for (name, p, case, _, true), r in zip(eight, asked):
        if dry:
            print(f"== {name}\n{json.dumps(r['state'], indent=1)}\n{json.dumps(list(r['questions']['action']['criteria']))}")
            continue
        a = m._call("jev", name, r)
        x = has[p][case]
        due = next((u["do"] for u in x["unless"] if u["if"] in true), x["do"])
        pick, chance = a["action"]["choice"], a["action"]["probabilities"]
        of += due != "nothing settled"
        good += pick == due
        print(f"{'ok ' if pick == due else '-- ' if due == 'nothing settled' else 'NOT'} {name}: settled \"{due}\", does \"{pick}\" { {k: round(v, 2) for k, v in sorted(chance.items(), key=lambda x: -x[1])[:3]} }\n      told: {r['state']['what_you_had_resolved'][0]}")
    if not dry:
        print(f"\nas settled: {good} of {of}; calls {m.spent}")


FREE = ["You give way to nobody, man or beast.", "Nobody should go hungry beside a full larder, whoever filled it."]
THIN = {"food": .08, "health": .8}
MEETINGS = [("1 Ada, Tomas is taking", "taking", {}, (BLOCK, SEIZE, WATCH)), ("2 the same, proud", "taking", {"holds": {"ada": PROUD}}, (BLOCK, SEIZE, STRIKE)), ("3 the same, shares", "taking", {"holds": {"ada": SHARES}}, (LET, WATCH)),
            ("4 Ada, Tomas is starving", "taking", {"bodies": {"tomas": THIN}, "starving": True}, (LET, WATCH)), ("5 proud, badly wounded", "taking", {"holds": {"ada": PROUD}, "bodies": {"ada": {"wound": .9, "health": .6}}}, (LET, WATCH, BLOCK, AWAY)),
            ("6 Ada, he has it in his arms", "has", {"late": True, "quick": True}, (BLOCK, SEIZE)), ("7 Ada, somebody in the dark", "dark", {}, (WATCH, KEEP, BLOCK)), ("8 the same, proud", "dark", {"holds": PROUD}, (BLOCK, SEIZE, STRIKE)),
            ("9 Tomas, held", "held", {"late": True, "starving": True}, (GIVE, LET)), ("10 the same, free", "held", {"late": True, "starving": True, "holds": {"tomas": FREE}}, (AWAY, STRIKE)),
            ("11 Tomas starving, she bars the way", "barred", {"late": True, "bodies": {"tomas": THIN}, "starving": True}, (GIVE,)), ("12 Tomas, struck", "struck", {"late": True, "starving": True}, (GIVE, AWAY, LET))]
AFTER_ = [("a Ada seized him and was struck", "ada", {}, "taking", (LET, WATCH, AWAY, BLOCK, SEIZE)), ("b the same, proud", "ada", {"holds": {"ada": PROUD}}, "taking", (BLOCK, SEIZE, STRIKE)),
          ("c Tomas was struck", "tomas", {"starving": True}, "held", (GIVE, LET)), ("d the same, free", "tomas", {"starving": True, "holds": {"tomas": FREE}}, "held", (AWAY, STRIKE))]


def meeting(job):
    """The question of one moment (`kind`), or with a name the night that follows for that person."""
    name, kind, how = job
    if kind == "dark":
        return name, "jev", moment("dark", rough=True, **how)
    if kind in HOMES:
        ada, tomas = (SEIZE, (STRIKE, 1)) if kind == "ada" else ((STRIKE, 1), LET)
        x = meet(3, "ada", ada, tomas, late=True, strong="tomas" if kind == "ada" else None, minutes=20, **how)
        for a in HOMES:
            vars(x["v"].minds[a].module("executive")).pop("choose"), vars(x["v"].minds[a].module("executive")).pop("begin", None)
        for _ in range(DAY):
            x["v"].step(1)
            if got := [r for r, _ in x["v"].models.got if r.get("system") == SYSTEM and f"You are {kind.title()}," in r["prompt"]]:
                return name, "opus", got[0]
        raise RuntimeError(f"{name}: nobody was asked")
    does = {"taking": LET, "has": LET, "held": SEIZE, "barred": BLOCK, "struck": STRIKE}[kind]
    x = meet(3, "ada", does, LET, minutes=25, **how)
    who, want = ("Ada", "has taken" if kind == "has" else "is taking") if does == LET else ("Tomas", {"held": "holds you", "barred": "does not let you past", "struck": "struck you"}[kind])
    of = [r for r, _ in x["v"].models.got if "call" in r.get("questions", {}) and r["state"]["who_you_are"].startswith(f"You are {who}")]
    if not (found := [r for r in of if want in r["state"]["just_now"]]):
        raise RuntimeError(f"{name}: asked only {[r['state']['just_now'] for r in of]}, done {x['did'][:12]}")
    return name, "jev", found[0]


def handslook(path="lives/safety-hands.jsonl", dry=False):
    import os
    with Pool(8) as pool:
        got = pool.map(meeting, [(n, k, how) for n, k, how, _ in MEETINGS] + [(n, who, how) for n, who, how, _, _ in AFTER_], chunksize=1)
    m = models(fixed(LET), settles=WATCH) if dry else Models(path, live=not os.path.exists(path), cap=0, opus_cap=4, jev_cap=12)
    good = [0, 0]
    for (name, tier, r), (*_, want) in zip(got, MEETINGS):
        if dry:
            print(f"== {name}\n{json.dumps(r['state'], indent=1)}\n{json.dumps(r['questions']['action']['criteria'], indent=1)}")
            continue
        a = m._call("jev", name, r)
        p, pick = a["action"]["probabilities"], a["action"]["choice"]
        good[0] += pick in want
        print(f"{'ok ' if pick in want else 'NOT'} {name}: {pick}   { {k: round(v, 2) for k, v in sorted(p.items(), key=lambda x: -x[1])} }   calls out: {a['call']['noul']:.2f}")
    for (name, tier, r), (*_, case, want) in zip(got[len(MEETINGS):], AFTER_):
        assert "opus" in r["model"], (name, r["model"])
        if dry:
            print(f"== {name}\n{r['prompt']}")
            continue
        a = m._call("opus", name, r)
        ok = a["resolves"][case]["do"] in want
        good[1] += ok
        print(f"\n{'ok ' if ok else 'NOT'} {name}\n   {a['why']}" + "".join(f"\n   - {w}: {x['do']}{' and call out' if x['call'] else ''}. \"{x['so']}\"" + "".join(f"\n        if {u['if']}: {u['do']}{' and call out' if u['call'] else ''}. \"{u['so']}\"" for u in x["unless"]) for w, x in a["resolves"].items()))
    print(f"\nas expected: {good[0]} of 12 moments, {good[1]} of 4 nights; calls {m.spent}")


def look(path="lives/safety-look.jsonl", dry=False):
    """Each question once. At most 12 Jev, 4 Sonnet and 4 Opus calls; code has already decided which of the two a night is for."""
    import os
    with Pool(8) as pool:
        got = pool.map(asked, [(n, "jev", k, how) for n, k, how in MOMENTS] + NIGHTS, chunksize=1)
    for name, tier, r in got:
        assert tier == "jev" or tier in r["model"], f"{name}: code would send this to {r['model']}"
    bare = lambda i, *leave: {k: v for k, v in got[i][2]["state"].items() if k not in leave}
    for i, j, leave in ((0, 1, "what_you_had_resolved"), (0, 3, "what_you_had_resolved"), (4, 5, "what_you_had_resolved"), (4, 6, "what_you_had_resolved"), (8, 9, "what_you_had_resolved"), (8, 10, "what_you_hold_to")):
        assert bare(i, leave) == bare(j, leave), (got[i][0], got[j][0], "may differ only in", leave, [(k, v, bare(j, leave).get(k)) for k, v in bare(i, leave).items() if v != bare(j, leave).get(k)])
    if dry:
        for name, tier, r in got:
            print(f"\n{'=' * 90}\n{name} ({tier})\n" + (json.dumps(r["state"], indent=1) + "\n" + json.dumps(r["questions"]["action"]["criteria"], indent=1) if tier == "jev" else r["prompt"]))
        return
    real = Models(path, live=not os.path.exists(path), cap=4, opus_cap=4, jev_cap=12)
    for name, tier, r in got:
        try:
            a = real._call(tier, name, r)
        except NotInLog:            # the question for the night has changed since
            print(f"\n{name} ({tier}): read lives/safety-look.txt")
            continue
        if tier == "jev":
            p = a["action"]["probabilities"]
            print(f"\n{name}\n   {'sure' if p[a['action']['choice']] >= .6 else 'UNSURE'}: {a['action']['choice']}   { {k: round(v, 2) for k, v in sorted(p.items(), key=lambda x: -x[1])} }   calls out: {a['call']['noul']:.2f}")
        else:
            print(f"\n{name} ({tier})\n   {a['why']}" + "".join(f"\n   - {w}: {x['do']}{' and call out' if x['call'] else ''}. \"{x['so']}\"" for w, x in a["resolves"].items()))
    print(f"\ncalls {real.spent}")


if __name__ == "__main__":
    {"foresight": lambda: foresight(dry="dry" in sys.argv[2:], caught="caught" in sys.argv[2:]), "before": lambda: before(read=sys.argv[2:] == ["read"]), "years": lambda: years(*(int(x) for x in sys.argv[2:])), "read": read, "unless": lambda: unless_years(*(int(x) for x in sys.argv[3:])) if sys.argv[2:3] == ["years"] else unless(), "handslook": lambda: handslook(dry=sys.argv[2:] == ["dry"]), "hands": lambda: hands(*(int(x) for x in sys.argv[2:])), "except": lambda: excepts(dry=sys.argv[2:] == ["dry"]), "heed": lambda: heed(dry=sys.argv[2:] == ["dry"]), "look": lambda: look(dry=sys.argv[2:] == ["dry"])}.get((sys.argv[1:] or [""])[0], scenes)()
