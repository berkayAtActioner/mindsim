"""Worry, what one resolved beforehand, and the fast moment. "Step 4" in docs/design/safety.md. Stand-ins only: no model is called.

    python safety_check.py                      the scenes: marks 1 to 5
    python safety_check.py years [N [FIRST]]    whole years with wolves and beside a thief: marks 6 to 8 (years 148 to 155 were kept for it)
    python safety_check.py read                 the questions of one night, whole: the fast moment, and the night after
"""
import json
import sys
from multiprocessing import Pool

import doors_check as D
import ordinary_check as O
import temptation_check as T
from alarm import AWAY, GO, KEEP, LET, SYSTEM, WATCH
from hamlet import DAY, YEAR
from models import FakeJev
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


def models(decides=heeds, p=.9, settles=GO, plan=plans, calls=True):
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
        return {**out, **({"danger": .9 if "wolves" in r["state"]["just_now"].lower() else .1} if "danger" in q else {})}
    def claude(r):
        if r["system"] == SYSTEM:
            cases = r["schema"]["properties"]["resolves"]["properties"]
            return {"why": "", "resolves": {w: {"do": settles if settles in x["properties"]["do"]["enum"] else WATCH, "call": calls and w != WOLVES, "so": "So be it."} for w, x in cases.items()}}
        return slow(r)
    m.clients["jev"], m.clients["sonnet"].answer = FakeJev(jev), claude        # Opus is the same client
    return m


def life(year, people=("ada", "tomas"), scripts=None, worry="steps", resolves=(), homes=HOMES, seed=None, **how):
    who = {a: {**x, "resolves": list(resolves)} if resolves else x for a, x in among(homes, safety=True).items() if a in people}
    return Village(year, people=who, homes=homes, scripts=scripts or {}, seed=year if seed is None else seed, safety=True, heed="steps", talk=True, plans=True, documents=True, worry=worry, **CARE, **{"models": models(), **how})


class Out:
    """Somebody who is never there."""
    def tick(self, o, rng, answers=()):
        return [], []


# ---- scenes

def night(year, who, resolves=(), minutes=90, wound=0.0, **how):
    """Asleep on a winter night, and wolves come in."""
    other = next(a for a in HOMES if a != who)
    v = life(year, (who,), {other: Out()}, resolves=resolves, wolves=True, **how)
    v.step(2)
    w, b = v.world, v.world.bodies[who]
    w.t, w.year["storms"], w.wolves = NIGHT, [], []
    for h in w.houses.values():
        h.larder, h.pile, h.fire = {"fresh": 8.0, "grain": 4.0}, 30.0, 300
    body(w, **{who: HOMES[who], other: "hill"})
    v.minds[who].module("executive").current = None
    b.food, b.rest, b.warmth, b.health, b.wound = .95, .25, .9, 1.0, wound
    mind = v.minds[who]
    mind.module("people").own["larder food"], mind.module("people").own["larder grain"] = [12.0, mind.module("people").clock, 0.0, 12.0], [4.0, mind.module("people").clock, 0.0, 4.0]       # nobody has stolen anything
    for _ in range(3):                      # the first choices are still made as if they were where they had been before
        v.step(1)
        body(w, **{who: HOMES[who]})
        mind.module("executive").current = None
    v.step(15)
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


if __name__ == "__main__":
    {"years": lambda: years(*(int(x) for x in sys.argv[2:])), "read": read}.get((sys.argv[1:] or [""])[0], scenes)()
