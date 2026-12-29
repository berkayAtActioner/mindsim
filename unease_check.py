"""Does the check for things going wrong (unease.py) notice what it should, and let the rest pass?

    python unease_check.py lived [LOG] [--replay]       12 sheets from lives in both our worlds. With LOG it CALLS JEV AND SONNET
    python unease_check.py write LOG [--replay]         40 situations by Opus. USES THE SUBSCRIPTION: one call
    python unease_check.py compare LOG --new SITUATIONS [--cap N] [--replay]
        code, Jev, Jev then Sonnet, and Sonnet on the same 40. CALLS JEV AND SONNET, unless --replay
    python unease_check.py famine [LIVES [FROM]] [--ask FOLDER [--replay]]
        the toy world after the orchard goes empty: how long they live, and what they are told to do. Stand-ins, unless --ask:
        then one log a life in FOLDER, and it CALLS JEV, SONNET AND OPUS
    python unease_check.py years [N [FROM]]             whole years with stand-ins; no calls
"""
import argparse
import json
import os
import sys
from multiprocessing import Pool

from hamlet import DAY, YEAR
from learning_check import NOTHING, stand_in, writer
from models import Claude, FakeClaude, FakeJev, ModelError, Models
from rules import tell_rule
from sim import Sim
from situations import famine
from unease import ANSWER, QUESTIONS, SYSTEM, Unease, compose
from models import claude_request, jev_request
from villager import Life, discomfort, without

WRITE = """You write test sheets for a judge that notices when something is going wrong in someone's life. The judge sees only the sheet: what someone did \\
lately and what came of it, how their needs and stores have changed, what is within their reach, what they are out to do. It says whether something is going \\
wrong that calls for doing something other than they are doing.

Write exactly 40 sheets: 5 worlds that differ widely (real and invented), 8 people or days in each, 4 where something is going wrong and 4 where nothing is. \\
Do not use: a farming hamlet, a forest with an orchard and a thornbush.

- Each must have a clear right answer that nearly every sensible adult would give from the sheet alone, with ordinary common sense and no special knowledge.
- Where something is going wrong, vary what: effort that keeps failing, help within reach that is not used, a slow slide day by day, a store that runs down with nothing \\
done, a change they go on ignoring, too much of a good thing, the important left for the unimportant, the wrong tool or place, a promise or a person forgotten.
- In at least half of these no single number looks alarming: one must put two or three lines together.
- Where nothing is wrong, at least half must hold something that looks bad and is not: one failure, tiredness after work, a hungry hour before a meal, a store used as it is \\
meant to be, a low need that is just being seen to, a bad day that is over.
- Never say on the sheet that something is wrong or right, and do not hint at it. No feelings, no "still", "again", "only" or "unfortunately". Facts, short, in plain words.
- The numbers must fit each other and what was done. Needs go from 0 (dying) to 100 (well). Everyone has food, rest, warmth and health.
- `lately` is the last 6 hours, `before` the 24 hours before that: 2 to 5 lines each, with minutes that add up to roughly that time. `came_of_it` is what came of each, with how often.
- `lowest` holds the lowest value on each of the last 4 days, oldest first. `mornings` how much was in store on each of the last 4 mornings, oldest first.
- `within_reach`: 3 to 7 things or people, how they look, how much there is, and what they are good for.
- `out_to_do`: 1 to 4 plans of theirs."""


def situations(log, live=True):
    """[(world, sheet, is something wrong, what)]"""
    text, number, yes = {"type": "string"}, {"type": "number"}, {"type": "boolean"}
    thing = lambda **p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}
    many = lambda x: {"type": "array", "items": x}
    done = many(thing(what=text, minutes=number, came_of_it=many(thing(outcome=text, times=number))))
    answer = Models(log, live=live, cap=0, opus_cap=1, jev_cap=0, claude=Claude(timeout=1800)).reason(
        "situations", WRITE, "Write the 40 sheets.", thing(sheets=many(thing(
            world=text, lately=done, before=done, now=text,
            needs=many(thing(need={"type": "string", "enum": ["food", "rest", "warmth", "health"]}, hours_ago_24=number, hours_ago_12=number,
                             hours_ago_6=number, now=number, lowest=many(number))),
            stores=many(thing(what=text, mornings=many(number), now=number)), within_reach=many(text), out_to_do=many(text),
            right=thing(why=text, something_is_going_wrong=yes, what_is_wrong=text)))), tier="opus")
    rows = lambda x: [(d["what"], d["minutes"], [(o["outcome"], round(o["times"])) for o in d["came_of_it"]]) for d in x]
    return [(s["world"], compose(rows(s["lately"]), rows(s["before"]), s["now"], {n["need"]: (
        [(24, n["hours_ago_24"]), (12, n["hours_ago_12"]), (6, n["hours_ago_6"])], n["now"], n["lowest"]) for n in s["needs"]},
        {x["what"]: (x["mornings"], x["now"]) for x in s["stores"]}, s["within_reach"], s["out_to_do"], []),
        s["right"]["something_is_going_wrong"], s["right"]["what_is_wrong"] or s["right"]["why"]) for s in answer["sheets"]]


# ---- sheets from lives. What is wrong follows from how each life was made.

def _toy(seed, days, empty=0.0):
    s = Sim(seed, brake=True, beliefs=True)
    s.minds["ada"].modules.append(Unease("nobody"))
    s.run(days)
    if empty:
        s.world.place("orchard").food = 0.0
        s.run(empty)
    return s


def _hamlet(year, days, change=None, then=0.0, **more):
    x = Life(year, seed=year, yields=(0.2, 0.6), comfort=True, unease="nobody", **more)
    x.run(days)
    if change:
        for _ in range(round(then * 24)):
            change(x)
            x.run(1 / 24)
    return x


def _thief(x):
    """Something gets into the larder every hour."""
    x.world.larder = {k: v * 0.85 for k, v in x.world.larder.items()}


def _cold(year, days):
    """The mind as it was in the real year 62: no skill for winter nights, goals that do not yield, no sense of where it is warm."""
    x = Life(year, {"ada": without("keep the night")}, seed=year, unease="nobody")
    x.run(days)
    return x


NO_NIGHTS = {"ada": without("keep the night")}


LIVED = [
    ("the orchard went empty 14 hours ago; she keeps going there", True, lambda: _toy(0, 3, 0.6)),
    ("the orchard went empty a day ago", True, lambda: _toy(4, 6, 1.0)),
    ("an ordinary day in the toy world", False, lambda: _toy(8, 4.5)),
    ("an ordinary evening in the toy world", False, lambda: _toy(5, 6.5)),
    ("last day of winter: the wood has run out and she freezes", True, lambda: _hamlet(69, 47.6, people=NO_NIGHTS)),
    ("the wood has run out in the cold, food is nearly gone too", True, lambda: _hamlet(17, 47.6, people=NO_NIGHTS)),
    ("cold every day of winter, and now the wood is nearly used up", True, lambda: _cold(62, 42.5)),
    ("something takes food from the larder, hour by hour", True, lambda: _hamlet(70, 20, _thief, 1.5)),
    ("spring, some luckless fishing", False, lambda: _hamlet(62, 4.4)),
    ("an ordinary summer day", False, lambda: _hamlet(68, 20.5)),
    ("an ordinary autumn evening", False, lambda: _hamlet(62, 30.7)),
    ("the first day of winter, wood stacked high", False, lambda: _hamlet(70, 36.6)),
]


def sheet_of(x):
    m = x.minds["ada"]
    return m.module("unease").sheet(m.state, m.sense(x.world.observe()["ada"], []))


def _lived(i):
    return sheet_of(LIVED[i][2]())


def lived():
    with Pool(8) as p:
        return [(t, sheet, w, t) for (t, w, _), sheet in zip(LIVED, p.map(_lived, range(len(LIVED)), chunksize=1))]


# ---- judges

def by_rule(sheet):
    """A plain rule: a need is low now, or something was tried three times for nothing, or a store is nearly gone."""
    now = lambda text: float(text.split(" now")[0].split()[-1])
    fails = any("(" in out and any(w in out for w in ("nothing", "no better")) and int(out.split("(")[-1].split()[0]) >= 3
                for line in sheet["in_the_last_6_hours"] for out in line.split(";") if out.rstrip().endswith("times)"))
    return fails or any(now(v) < 40 for v in sheet["body_0_to_100"].values()) or any(
        "mornings" in v and now(v) < 0.1 * max(map(float, v.split("mornings ")[1].split(";")[0].split(", "))) for v in sheet["stores_and_other_amounts"].values())


def judge(models, those, ask):
    """[(world, wrong?, says wrong?, why)]"""
    rows = []
    for world, sheet, wrong, _ in those:
        why = {}
        jev = lambda: {k: round(v["noul"], 2) for k, v in models._call("jev", "situations", jev_request(sheet, QUESTIONS)).items()}
        up = lambda: models._call("sonnet", "situations", claude_request("sonnet", SYSTEM, json.dumps(sheet, indent=1), ANSWER))
        if ask is None:
            says = by_rule(sheet)
        elif ask == "jev":
            why = jev()
            says = why["wrong"] >= 0.5
        else:
            why = jev() if ask == "steps" else {}
            says = False
            if ask == "sonnet" or Unease.wakes(why):
                a = up()
                says, why = a["trouble"], {**why, **a}
        rows.append((world, wrong, says, why))
    return rows


def compare(log, those, live, cap):
    """The same situations by each judge, all from one log, so that nothing is asked twice."""
    print(f"{'':18} right     missed      false alarms   asked of Jev, of Sonnet")
    found = {}
    for name, ask in (("a plain rule", None), ("Jev alone", "jev"), ("Jev, then Sonnet", "steps"), ("Sonnet alone", "sonnet")):
        rows = judge(Models(log, live=live, cap=cap, opus_cap=0, jev_cap=cap) if ask else None, those, ask)
        bad, fine = [r for r in rows if r[1]], [r for r in rows if not r[1]]
        print(f"{name:18} {sum(r[1] == r[2] for r in rows):2} of {len(rows)}  {sum(not r[2] for r in bad):2} of {len(bad)}    {sum(r[2] for r in fine):2} of {len(fine)}"
              f"         {sum('wrong' in r[3] for r in rows):3}, {sum('trouble' in r[3] for r in rows):3}")
        found[name] = rows
    return found


def tell(rows, those):
    for (world, wrong, says, why), (*_, what) in zip(rows, those):
        print(f"\n{'ok   ' if wrong == says else 'WRONG'} {'trouble' if says else 'fine   '} {world[:70]}\n      in truth: {what}\n      {why}")


# ---- whole years with stand-ins

def feels(request):
    """A Jev that sees what a sheet plainly says: warmth has been low on most of the last days."""
    b = request["state"]["body_0_to_100"]["warmth"]
    lows = [float(x) for x in b.split("lowest on the last days: ")[1].split(", ")] if "lowest" in b else []
    p = 0.9 if sum(x < 50 for x in lows) >= 3 and "warmth" not in str(request["state"]["noticed_before"]) else 0.1
    return {"wrong": p, "fruitless": 0.1, "unused": p, "worse": 0.1}


def _year(job):
    kind, year = job
    missing = "keep the night"
    base = stand_in(missing, writer(missing), wishes=False)

    def sonnet(r):
        if "trouble" in r["schema"]["properties"]:
            return {"why": "", "trouble": True, "what": "you have been cold for days beside a cold hearth.", "instead": "light the hearth."}
        a = base(r)
        if "wish" in a and "you noticed: you have been cold" in r["prompt"]:
            a["wish"] = f"I do not know how to {missing}."
        return a
    always = lambda r: {"wrong": 0.9, "fruitless": 0.1, "unused": 0.1, "worse": 0.1}
    x = Life(year, {"ada": without(missing)}, seed=year, plans=True, reflect=True, learn=True, yields=(0.2, 0.6), comfort=True,
             unease=None if kind == "without" else "steps", models=Models(cap=9999, opus_cap=999, jev_cap=9999, claude=FakeClaude(sonnet), jev=FakeJev(always if kind == "always uneasy" else feels)))
    x.run(YEAR)
    m, u = x.minds["ada"].module("learning"), x.minds["ada"].module("unease")
    return {"kind": kind, "year": year, "discomfort": discomfort(x.log["ada"]), "winter": discomfort(x.log["ada"][36 * DAY:]), "learned": sorted(
        round(k["since"] / DAY, 1) for k in m.learned.values()), "noticed": [round(n["minute"] / DAY, 1) for n in u.noticed] if u else [],
        "looks": len(u.history) if u else 0, "calls": x.models.spent, "larder": sum(x.world.larder.values())}


def years(n, first):
    with Pool(8) as p:
        got = p.map(_year, [(k, y) for k in ("without", "with unease", "always uneasy") for y in range(first, first + n)], chunksize=1)
    for g in got:
        print(f"{g['kind']:13} {g['year']}: discomfort {g['discomfort']:.3f}, winter {g['winter']:.3f}, larder {g['larder']:.1f}, "
              f"noticed on days {g['noticed']}, skill learned on days {g['learned']}, looks {g['looks']}, calls {g['calls']}")


# ---- the famine in the toy world

ORDINARY, HUNGRY = 3, 15        # days before the orchard goes empty, and days watched after that
CAPS = {"cap": 25, "opus_cap": 15, "jev_cap": 100}
_when = lambda need, how, level: {"need": need, "is": how, "level": level}
_rules = lambda *x: [{"when": w, "place": p, "lean": l, "why": ""} for w, p, l in x]
GOOD = _rules(([], "orchard", -1), ([_when("food", "below", 15)], "thornbush", 1), ([_when("food", "above", 15)], "thornbush", -1), ([], "bed", 0.4))
BAD = _rules(([], "thornbush", -1), ([], "orchard", 1))


def _changed(request):
    """A Jev that sees one plain thing on the sheet: what used to work has brought nothing many times now."""
    new = any("nothing the last" in x for x in request["state"]["how_each_thing_has_worked_in_the_last_4_days"])
    return {"wrong": 0.8 if new else 0.1, "fruitless": 0.1, "unused": 0.1, "worse": 0.1}


SEARCH = [{"when_low": "food", "place": "wander", "lean": 0.8}, {"when_low": "food", "place": "orchard", "lean": -0.8}, {"when_low": "food", "place": "thornbush", "lean": -0.2}]
ADVICE = {  # what the stand-in says at first, and what once a need has fallen far or is in danger
    "well advised": (([], GOOD), ([], GOOD)), "badly advised": (([], BAD), ([], BAD)), "sent searching": ((SEARCH, []), (SEARCH, [])),
    "bad, then good": (([], BAD), ([], GOOD)), "search, then good": ((SEARCH, []), ([], GOOD))}


def _adviser(kind):
    worse = []

    def reply(r):
        if "trouble" in r["schema"]["properties"]:
            worse[:] = ["why_look_now" in r["prompt"]]
            return {"why": "", "trouble": True, "what": "the orchard no longer feeds you.", "instead": "eat little, and rest."}
        leanings, rules = ADVICE[kind]["Why you stopped to think: danger" in r["prompt"] or worse == [True]]
        old = [line[2:].split(":")[0] for line in r["prompt"].split("Your rules of thumb:")[-1].splitlines() if line.startswith("- R")]
        return {"thought": "", "leanings": leanings, "hours": 12, "rules": rules, "take_back": old}
    return reply


def famished(job):
    kind, seed, log, live = job
    models = Models(log, live=live, **CAPS) if log else Models(jev=FakeJev(_changed), claude=FakeClaude(_adviser(kind) if kind in ADVICE else lambda r: None), **CAPS)
    s = Sim(seed, brake=True, beliefs=True, rules=True, unease="steps", models=models)
    mind, stopped = s.minds["ada"], None
    u = mind.module("unease")
    u.ask = "nobody"                    # the ordinary days need no judging: they are alike for all
    router = mind.module("router")
    limits, router.danger, router.vital_danger = (router.danger, router.vital_danger), 9, 9      # nor any thought
    s.run(ORDINARY)
    s.world.place("orchard").food = 0.0
    if kind != "on the gut":
        u.ask, u.next = "steps", u.clock + u.EVERY       # nobody could know it at once
        router.danger, router.vital_danger = limits
    try:
        s.run(HUNGRY)
    except ModelError as e:
        stopped = str(e)[:200]
    rows = s.log["ada"][ORDINARY * DAY:]
    return {"kind": kind, "seed": seed, "days": len(rows) / DAY, "stopped": stopped, "health": rows[-1][4], "food": rows[-1][1],
            "orchard": sum(r[6] == "eat" and r[7] == "orchard" for r in rows) / len(rows) * DAY,
            "thornbush": sum(r[6] == "eat" and r[7] == "thornbush" for r in rows) / len(rows) * DAY,
            "calls": dict(models.spent), "noticed": u.noticed, "looks": u.history, "thoughts": mind.module("deliberation").history,
            "rules": [(x["minute"], x["what"], tell_rule(x)) for x in mind.module("rules").log]}


def tell_famine(lives):
    print(f"{'':16} lives  still alive after {HUNGRY} days   days lived (each)")
    for k in dict.fromkeys(x["kind"] for x in lives):
        r = [x for x in lives if x["kind"] == k]
        mean = lambda f: sum(f(x) for x in r) / len(r)
        print(f"{k:16} {len(r):4}   {sum(x['days'] >= HUNGRY and not x['stopped'] for x in r):4}      {', '.join(format(x['days'], '.1f') + ('*' if x['stopped'] else '') for x in r)}"
              f"\n{'':16} minutes a day eating at the orchard {mean(lambda x: x['orchard']):.0f}, at the thornbush {mean(lambda x: x['thornbush']):.0f}; "
              f"calls a life: {', '.join(f'{m} {mean(lambda x: x['calls'].get(m, 0)):.1f}' for m in ('jev', 'sonnet', 'opus'))}")
        for x in r:
            if x["stopped"]:
                print(f"{'':16} * life {x['seed']} was stopped, not ended: {x['stopped']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["lived", "write", "compare", "years", "famine"])
    p.add_argument("rest", nargs="*")
    p.add_argument("--new")
    p.add_argument("--ask", metavar="FOLDER")
    p.add_argument("--cap", type=int, default=40)
    p.add_argument("--replay", action="store_true")
    p.add_argument("--show", action="store_true", help="print the sheets")
    a = p.parse_args()
    if a.what == "famine":
        n, first = (int(a.rest[i]) if len(a.rest) > i else d for i, d in enumerate((8, 0)))
        if a.ask:
            os.makedirs(a.ask, exist_ok=True)
        kinds = ("on the gut", "with unease") if a.ask else ("on the gut", *ADVICE)
        with Pool(8) as pool:
            lives = pool.map(famished, [(k, s, f"{a.ask}/life-{s}.jsonl" if a.ask and k != "on the gut" else None, not a.replay)
                                        for k in kinds for s in range(first, first + n)], chunksize=1)
        tell_famine(lives)
        for x in lives if a.ask or a.show else ():
            if x["noticed"]:
                print(f"\n==== life {x['seed']}, {x['days']:.1f} days after the orchard went empty")
                rows = [(y["minute"], f"NOTICED: {y['what']} INSTEAD: {y['instead']}") for y in x["noticed"]]
                rows += [(y["minute"], f"thought ({y['tier']}): {y['plan'] and y['plan']['thought']}") for y in x["thoughts"]]
                rows += [(m, f"rule {w}: {t}") for m, w, t in x["rules"]]
                for m, t in sorted(rows):
                    print(f"  day {m / DAY - ORDINARY:4.1f}  {t}")
    elif a.what == "years":
        years(*(int(a.rest[i]) if len(a.rest) > i else d for i, d in enumerate((8, 68))))
    elif a.what == "write":
        for world, sheet, wrong, what in situations(a.rest[0], live=not a.replay):
            print(f"\n{'TROUBLE' if wrong else 'FINE   '} {world}\n{json.dumps(sheet, indent=1)}\n  in truth: {what}")
    else:
        those = situations(a.new, live=False) if a.what == "compare" else lived()
        if a.show:
            for world, sheet, wrong, what in those:
                print(f"\n==== {'TROUBLE' if wrong else 'FINE'}: {what}\n{json.dumps(sheet, indent=1)}")
        elif a.rest:
            tell(compare(a.rest[0], those, not a.replay, a.cap)["Jev, then Sonnet"], those)
        else:
            tell(judge(None, those, None), those)
