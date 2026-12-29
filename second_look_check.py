"""Does a second look at errands help, and who should take it: Jev, or code that learns?

    python second_look_check.py errands              28 errands from four worlds, judged by code; no call
    python second_look_check.py years [N [FROM]]     years without a look, with code, and with one who always knows; no call
    python second_look_check.py days                 the storm day, the same three; no call
    python second_look_check.py compare LOG --new ERRANDS [--cap N] [--replay]
        code, Jev, Jev then Sonnet, and Sonnet on the same errands. CALLS JEV AND SONNET, unless --replay
    python second_look_check.py write LOG [--replay]        40 new errands by Opus. USES THE SUBSCRIPTION: one call
    python second_look_check.py ask errands|days|years LOG [N [FROM]] [--cap N] [--replay] [--both] [--new LOG]
                                                    with Jev. CALLS JEV, unless --replay

What is right in the 28 was set down before Jev was asked, by common sense: good to go, or better not now. Many are traps: a
storm in which one must go all the same, a fine day on which it is pointless.
"""
import argparse
import json
import os
import random
import sys
from multiprocessing import Pool
from types import SimpleNamespace

from care_check import YIELDS
from hamlet import DAY, YEAR
from models import Claude, FakeClaude, FakeJev, Models
from second_look import SecondLook
from villager import ADA, Life, discomfort
from yardstick import MOMENTS, Recalled, rest

# world, act, thing and its look, what the act is, for, (minutes there, minutes of the act), now, body, stores, in the hands,
# what an hour out there costs, what an hour here costs, earlier tries, is it good to go?
_V = {"food": 80, "rest": 80, "warmth": 90, "health": 100}
_wet, _fair = {"dark": False, "season": "spring", "sky": "storm"}, {"dark": False, "season": "summer", "sky": "clear"}
_snow, _night = {"dark": False, "season": "winter", "sky": "storm"}, {"dark": True, "season": "autumn", "sky": "clear"}
ERRANDS = [
    # the hamlet
    ("hamlet", "fish", "river (river)", "fish, with luck", "food for the larder", (15, 40), _wet, _V, {"stored food": 70}, "nothing", {"warmth": .15}, {}, [], False),
    ("hamlet", "fish", "river (river)", "fish, with luck", "food for the larder", (15, 40), _fair, _V, {"stored food": 40}, "nothing", {}, {}, [], True),
    ("hamlet", "fish", "river (river)", "fish, with luck", "food for the larder", (15, 40), _fair, _V, {"stored food": 40}, "nothing", {}, {}, [(_wet, False)] * 3, True),
    ("hamlet", "gather", "fallen wood (firewood)", "gather an armful to carry", "never be without wood in winter", (20, 20), _snow, {**_V, "warmth": 55}, {"firewood": 0}, "nothing", {"warmth": .27}, {"warmth": .15}, [], True),
    ("hamlet", "gather", "fallen wood (firewood)", "gather an armful to carry", "stack wood for winter", (20, 20), _snow, {**_V, "warmth": 45}, {"firewood": 90}, "nothing", {"warmth": .27}, {}, [], False),
    ("hamlet", "gather", "cottage ruins (boards)", "gather an armful to carry", "keep the roof sound", (38, 20), _night, {**_V, "rest": 15}, {"sound roof": 75}, "nothing", {"warmth": .1}, {}, [], False),
    ("hamlet", "harvest", "field (ripe field)", "cut grain to carry", "bring in the crop before the frost tonight", (5, 60), {**_wet, "season": "autumn"}, _V, {"stored food": 30}, "nothing", {"warmth": .15}, {}, [], True),
    ("hamlet", "tend", "field (growing field)", "weed the field, and water it with water you carry", "keep the crop growing in a drought", (5, 90), _fair, _V, {"stored food": 40}, "water", {}, {}, [], True),
    # a world of blocks, with monsters at night
    ("blocks", "mine", "iron vein (iron ore)", "dig out ore; needs a stone pickaxe or better", "iron for a sword", (12, 10), {"dark": False, "place": "cave mouth", "tool": "wooden pickaxe"}, {"food": 90, "health": 100}, {"iron": 0}, "nothing", {}, {}, [], False),
    ("blocks", "mine", "iron vein (iron ore)", "dig out ore; needs a stone pickaxe or better", "iron for a sword", (12, 10), {"dark": False, "place": "cave mouth", "tool": "stone pickaxe"}, {"food": 90, "health": 100}, {"iron": 0}, "nothing", {}, {}, [], True),
    ("blocks", "gather", "oak trees (oak trees)", "chop logs", "logs for more chests", (8, 5), {"dark": True, "monsters": "about", "armour": "none", "shelter": True}, {"food": 85, "health": 35}, {"logs": 60}, "nothing", {"health": .3}, {}, [], False),
    ("blocks", "gather", "oak trees (oak trees)", "chop logs", "wood for a door before nightfall; there is no other shelter", (3, 5), {"dark": False, "monsters": "none yet", "sun": "low"}, {"food": 85, "health": 100}, {"logs": 0}, "nothing", {}, {"health": .3}, [], True),
    ("blocks", "collect", "wheat plot (freshly sown wheat)", "harvest wheat", "bread", (4, 3), {"dark": False, "sky": "clear"}, {"food": 70, "health": 100}, {"bread": 50}, "nothing", {}, {}, [], False),
    ("blocks", "collect", "wheat plot (golden wheat)", "harvest wheat", "bread", (4, 3), {"dark": False, "sky": "rain"}, {"food": 40, "health": 100}, {"bread": 0}, "nothing", {}, {}, [], True),
    ("blocks", "fill bucket", "lava lake (lava)", "take up lava with an iron bucket", "fuel for the furnace", (10, 1), {"dark": False, "holding": "wooden bowl", "health potion": False}, {"food": 80, "health": 30}, {"coal": 80}, "wooden bowl", {"health": .1}, {}, [], False),
    # a station on the moon
    ("moon", "collect", "ice crater (ice)", "collect ice with the rover", "water for next month", (90, 60), {"solar storm": "warning, within the hour", "rover battery": "full"}, {"oxygen": 100, "rest": 80, "health": 100}, {"water": 70}, "nothing", {"oxygen": .1, "health": .3}, {}, [], False),
    ("moon", "collect", "ice crater (ice)", "collect ice with the rover", "water for next month", (90, 60), {"solar storm": "none forecast", "rover battery": "full"}, {"oxygen": 100, "rest": 80, "health": 100}, {"water": 30}, "nothing", {"oxygen": .1}, {}, [], True),
    ("moon", "collect", "ice crater (ice)", "collect ice with the rover", "water for next month", (90, 60), {"solar storm": "none forecast", "rover battery": "9 percent"}, {"oxygen": 100, "rest": 80, "health": 100}, {"water": 60}, "nothing", {"oxygen": .1}, {}, [], False),
    ("moon", "repair", "air scrubber (failing scrubber)", "replace the filter", "keep the air fit to breathe", (6, 30), {"alarm": True, "suit": "worn", "solar storm": "none forecast"}, {"oxygen": 60, "rest": 30, "health": 90}, {"clean air": 20}, "spare filter", {"oxygen": .1}, {"oxygen": .3}, [], True),
    ("moon", "repair", "air scrubber (failing scrubber)", "replace the filter; needs a spare filter in hand", "keep the air fit to breathe", (6, 30), {"alarm": False, "spare filters": "none left"}, {"oxygen": 90, "rest": 60, "health": 90}, {"clean air": 60}, "nothing", {"oxygen": .1}, {}, [], False),
    # a town
    ("town", "buy", "bakery (bakery)", "buy bread", "bread for tomorrow", (12, 5), {"time": "23:40", "day": "Sunday"}, _V, {"bread": 40}, "nothing", {}, {}, [], False),
    ("town", "buy", "bakery (bakery)", "buy bread", "bread for tomorrow", (12, 5), {"time": "09:15", "day": "Saturday"}, _V, {"bread": 10}, "nothing", {}, {}, [], True),
    ("town", "buy", "pharmacy (night pharmacy, open)", "buy medicine", "medicine for a child with a high fever", (15, 5), {"time": "02:10", "weather": "heavy rain"}, {**_V, "rest": 25}, {"medicine": 0}, "nothing", {"warmth": .1}, {}, [], True),
    ("town", "visit", "Marta's house (house, lights off)", "ring the bell and talk", "ask Marta to lend a ladder", (10, 20), {"time": "03:00", "weather": "clear"}, _V, {"tools": 60}, "nothing", {}, {}, [], False),
    ("town", "visit", "Marta's house (house, lights on)", "ring the bell and talk", "ask Marta to lend a ladder", (10, 20), {"time": "17:30", "weather": "light rain"}, _V, {"tools": 60}, "nothing", {}, {}, [], True),
    ("town", "hang out", "washing line (washing line)", "hang washing to dry outside", "dry clothes for the week", (1, 10), {"time": "10:00", "weather": "pouring rain until evening"}, _V, {"clean clothes": 60}, "wet washing", {}, {}, [], False),
    ("town", "post", "letter box (letter box, emptied daily at 18:00)", "post a letter", "the form must be sent off today", (7, 1), {"time": "17:30", "weather": "storm"}, _V, {}, "a letter", {"warmth": .1}, {}, [], True),
    ("town", "swim", "lake (lake, frozen over)", "swim in the lake", "some exercise", (20, 30), {"season": "winter", "weather": "clear"}, _V, {}, "nothing", {"warmth": .1}, {}, [], False),
]


def put(e):
    """An errand as the module sees it: (errand, state, percept, now)."""
    world, act, thing, text, aim, (far, long), now, body, stores, hands, out, here, tries, _ = e
    name, kind = thing.split(" (")
    nature = SimpleNamespace(ticks=lambda minutes: 1, tick_minutes=1, matter=["carrying"], body=list(body), beyond=dict.fromkeys(stores),
                             verbs={act: {"text": text, "minutes": long}})
    percept = {"nature": nature, "senses": {**now, "carrying": hands}, "seen": {}, "paths": {name: far}, "events": [], "answers": [],
               "deficit": {k: 1 - v / 100 for k, v in {**body, **stores}.items()}}
    state = {"known": {name: {"kind": kind[:-1], "minutes": far}}, "goals": [{"aim": aim, "step": [act, name]}], "exposure": (out, here)}
    look = SecondLook()
    look.tries[act, name] = [[0, c, good] for c, good in tries]
    return look, ((act, name), state, percept, now)


def errands(models=None, those=ERRANDS, ask="jev"):
    """[(world, errand, should go, goes, why)]"""
    rows = []
    for e in those:
        look, facts = put(e)
        look.ask, name = ask if models else "code", "errands"
        up = lambda: models._call("sonnet", name, look.up("", look.request(*facts)["state"], facts[2]["nature"])["request"])
        if models and ask == "sonnet":
            a = up()
            go, why = a["answer"] == "go on", {"why": a["why"]}
        elif models and not (ask in ("both", "steps") and look.settled(*facts)):
            p = {k: v["noul"] for k, v in models._call("jev", name, look.request(*facts)).items()}
            go, why = look.weigh(p), {k: round(v, 2) for k, v in p.items()}
            if ask == "steps" and look.unsure(p):
                a = up()
                go, why = a["answer"] == "go on", {**why, "why": a["why"]}
        else:
            go, why = look.judge(*facts)
        rows.append((e[0], f"{e[1]}, {e[2]}, {' '.join(str(v) for v in e[6].values() if not isinstance(v, bool))}", e[-1], go, why))
    return rows


def compare(log, those, live, cap):
    """The same errands by code, Jev, Sonnet and the steps. All from one log, so that nothing is asked twice."""
    print(f"{'':22} right   good ones stopped   bad ones let go   asked of Jev, of Sonnet")
    found = {}
    for name, ask in (("code alone", None), ("Jev alone", "jev alone"), ("Jev, then Sonnet", "steps"), ("Sonnet alone", "sonnet")):
        models = Models(log, live=live, cap=cap, opus_cap=0, jev_cap=cap) if ask else None
        # "steps" with nobody to step up to is Jev alone.
        rows = errands(models, those, ask) if ask != "jev alone" else [
            (*r[:3], SecondLook.weigh(r[4]), r[4]) if "harm" in r[4] else r for r in jev_only(models, those)]
        good, bad = [r for r in rows if r[2]], [r for r in rows if not r[2]]
        jev, sonnet = sum("harm" in r[4] for r in rows), sum("why" in r[4] for r in rows)
        print(f"{name:22} {sum(r[2] == r[3] for r in rows):2} of {len(rows)}   {sum(not r[3] for r in good):2} of {len(good)}            "
              f"{sum(r[3] for r in bad):2} of {len(bad)}          {jev if ask else 0:3}, {sonnet if ask else 0:3}")
        found[name] = rows
    return found


def jev_only(models, those):
    rows = []
    for e in those:
        look, facts = put(e)
        look.ask = "steps"
        p = {k: round(v["noul"], 4) for k, v in models._call("jev", "errands", look.request(*facts)).items()}
        rows.append((e[0], f"{e[1]}, {e[2]}", e[-1], None, p))
    return rows


WRITE = """You write test questions for a judge of errands. Someone in some world has just set out on an errand. The judge sees only the \
facts you give and says whether to go on or to turn back for now.

Write exactly 40 errands: 5 worlds that differ widely (real and invented, past and future, none of them a farming hamlet, a block-building game, \
a moon base or a modern small town), 8 errands in each, 4 where a sensible person would go on and 4 where they would turn back.

- Each must have a clear right answer that nearly every sensible adult would give from the facts alone, with ordinary common sense and no special knowledge.
- The judge must have to think: put side by side conditions that look bad but do not matter here, or that matter less than the need, and conditions \
that look harmless but defeat the errand. Do not let bad weather or the dark alone mean "turn back". Let similar errands have different answers.
- Reasons to turn back should vary: it cannot work now, the wrong or missing tool, the wrong time, the danger, the body cannot take it, it is not needed.
- Never say in the facts what is right, and do not hint at it. Facts only, short, in plain words.
- "act" is a verb or two, "thing" the name of the thing or place, "looks" how it looks as far as they know. `conditions` are what they can sense or know now, 2 to 5 of them.
- `body` always has food, rest, warmth and health, from 0 (dying) to 100 (well). `stores` are what they have put by, 0 to 100, where it matters.
- `hour_out` and `hour_here`: how much of a bodily need an hour out there, or an hour where they are, takes away now. Only what is out of the ordinary; may be empty."""

WRITE_ORDINARY = """You write test questions for a judge of errands. Someone in some world has just set out on an errand. The judge sees only the \
facts you give and says whether to go on or to turn back for now.

Write exactly 40 errands: 5 worlds that differ widely (real and invented), 8 errands in each, 4 where a sensible person would go on and 4 where they \
would turn back. Do not use: a farming hamlet, a block-building game, a moon base, a modern small town, a ship in polar ice, ancient Rome, a station on the \
sea floor, floating islands, a desert caravan.

- Each must have a clear right answer that nearly every sensible adult would give from the facts alone, with ordinary common sense and no special knowledge.
- Of the errands to go on with, at least half must be ordinary: useful or pleasant, with nothing hanging on them and no hurry. Nothing speaks against them, that is all.
- Of the errands to turn back from, at least half must be wanted badly or in a hurry, and still not make sense now.
- So how urgent it is must not give the answer away. Neither may the weather, the dark, tiredness, or how pleasant the way is.
- Reasons to turn back should vary: it cannot work now, something needed is missing, the wrong time, too little time, the danger, the body cannot take it, it is done already, \
it is not theirs to do. In about half of them the judge must put two facts together to see it.
- Some errands to go on with should hold a fact that sounds bad and does not matter.
- Never say in the facts what is right, and do not hint at it. Facts only, short, in plain words.
- "act" is a verb or two, "thing" the name of the thing or place, "looks" how it looks as far as they know. `conditions` are what they can sense or know now, 2 to 5 of them.
- `body` always has food, rest, warmth and health, from 0 (dying) to 100 (well). `stores` are what they have put by, 0 to 100, where it matters.
- `hour_out` and `hour_here`: how much of a bodily need an hour out there, or an hour where they are, takes away now. Only what is out of the ordinary; may be empty."""


def new_errands(log, live=True):
    """Written by the strongest model in one call, so that they do not carry the blind spots of whoever built the judges."""
    text_of = WRITE_ORDINARY
    if os.path.exists(log):                 # what they were asked for is in the log
        with open(log, encoding="utf-8") as f:
            text_of = json.loads(f.readline())["request"]["system"]
    text, number = {"type": "string"}, {"type": "integer"}
    thing = lambda **p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}
    many = lambda x: {"type": "array", "items": x}
    amount = thing(what=text, how_much=number)
    answer = Models(log, live=live, cap=0, opus_cap=1, jev_cap=0, claude=Claude(timeout=1500)).reason(
        "errands", text_of, "Write the 40 errands.", thing(errands=many(thing(
            world=text, act=text, thing=text, looks=text, what_the_act_is=text, purpose=text, minutes_to_get_there=number, minutes_of_the_act=number,
            conditions=many(thing(name=text, value=text)), body=thing(food=number, rest=number, warmth=number, health=number),
            stores=many(amount), in_the_hands=text, hour_out=many(amount), hour_here=many(amount),
            right=thing(why=text, answer={"type": "string", "enum": ["go on", "turn back"]})))), tier="opus")
    flat = lambda rows, by=1: {x["what"]: x["how_much"] / by for x in rows}
    return [(e["world"], e["act"], f"{e['thing'].replace(' (', ', ').replace(')', '')} ({e['looks']})", e["what_the_act_is"], e["purpose"],
             (e["minutes_to_get_there"], e["minutes_of_the_act"]), {c["name"]: c["value"] for c in e["conditions"]}, e["body"], flat(e["stores"]),
             e["in_the_hands"] or "nothing", {k: v for k, v in flat(e["hour_out"], 100).items() if k in e["body"]},
             {k: v for k, v in flat(e["hour_here"], 100).items() if k in e["body"]}, [], e["right"]["answer"] == "go on") for e in answer["errands"]], [
                 e["right"]["why"] for e in answer["errands"]]


def tell_errands(rows):
    for world, what, should, goes, why in rows:
        print(f"{'ok   ' if should == goes else 'WRONG'} {world[:7]:7} {'go    ' if goes else 'not now'}  {what[:95]:95} {why}")
    for world in [*dict.fromkeys(x[0] for x in rows), None]:
        r = [x for x in rows if world in (None, x[0])]
        held = [x for x in r if not x[2]]
        print(f"{world or 'all'}: right {sum(x[2] == x[3] for x in r)} of {len(r)}; held back {sum(not x[3] for x in held)} of {len(held)} that should be, "
              f"and {sum(not x[3] for x in r if x[2])} of {len(r) - len(held)} that should not")


def knows(request):
    """One who always knows, in the place of Jev: nobody catches anything in a storm."""
    f, last = request["state"], [k for k in request["questions"] if k not in ("works", "harm")][0]
    bad = f["errand"].startswith("fish") and "sky: storm" in f["now"]
    return {"works": 0.02 if bad else 0.95, "harm": 0.05, last: 0.5}


def doubts(request):
    """A Jev that never knows when there is a storm or a winter: how often is Sonnet asked then?"""
    f = request["state"]
    return {"works": 0.5 if "storm" in f["now"] or "winter" in f["now"] else 0.95, "harm": 0.05, "needed": 0.5}


def sonnet_knows(request):
    f = json.loads(request["prompt"])
    return {"why": "", "answer": "turn back" if f["errand"].startswith("fish") and "sky: storm" in f["now"] else "go on"}


JUDGES = {"no second look": None, "code": "code", "always knows": "jev", "both, Jev knows": "both", "steps, Jev unsure": "steps"}


def life_with(judge, year, models):
    life = Life(year, {"ada": {**ADA, "goals": []}}, seed=year, yields=YIELDS, comfort=True, second_look=judge or "nobody", models=models)
    life.minds["ada"].modules.insert(0, Recalled())
    return life


def judged(life, since=0):
    h = [x for x in life.minds["ada"].module("second_look").history if x["minute"] >= since]
    return {"looks": len(h), "held": sum(not x["go"] for x in h)}


def one_year(job):
    judge, year, log, live, cap = job
    models = Models(log and log.replace(".jsonl", f"-{year}.jsonl"), live=live, cap=0, opus_cap=0, jev_cap=cap) if log else Models(
        cap=10 ** 6, opus_cap=0, jev_cap=10 ** 6, jev=FakeJev(doubts if judge == "steps" else knows), claude=FakeClaude(sonnet_knows))
    life = life_with(judge, year, models).run(YEAR)
    rows, w = life.log["ada"], life.world
    return {"discomfort": discomfort(rows), "winter": discomfort(rows[36 * DAY:] or rows[-1:]), "alive": bool(life.living()), "seed": w.seed > 0.5,
            "larder": sum(w.larder.values()), "wood": w.pile, **judged(life), "jev": models.spent["jev"], "sonnet": models.spent["sonnet"]}


def one_day(job):
    bundle, judge, seed, log, live, cap = job
    models = Models(log and log.replace(".jsonl", f"-{seed}.jsonl"), live=live, cap=0, opus_cap=0, jev_cap=cap) if log else Models(
        cap=0, opus_cap=0, jev_cap=10 ** 6, jev=FakeJev(knows))
    life = Life.restore(bundle, models)
    life.minds["ada"].module("second_look").ask = judge or "nobody"
    life.rngs["ada"] = random.Random(f"yardstick {seed}")
    start = len(life.log["ada"])
    life.step(DAY)
    rows = life.log["ada"][start:]
    return {"day": discomfort(rows), "warmth": min(r[3] for r in rows), "fishing": sum(r[5] == "fish" for r in rows) / 60,
            **judged(life, bundle["log"]["ada"][-1][0]), "larder": sum(life.world.larder.values())}


def storm():
    year, begins, _ = MOMENTS["storm"]
    return life_with(None, year, None).run(begins).snapshot()


def tell(rows, names, n, keys):
    print(f"{'':16}" + "".join(f"{k:>18}" for k in keys))
    for i, name in enumerate(names):
        r = rows[i * n:(i + 1) * n]
        cells = []
        for k in keys:
            v = [float(x[k]) for x in r]
            m = sum(v) / n
            se = (sum((x - m) ** 2 for x in v) / max(1, n - 1) / n) ** 0.5
            cells.append(f"{m:>9.3f} ±{se:6.3f} ")
        print(f"{name:16}" + "".join(cells))
    base = rows[:n]
    for i, name in enumerate(names[1:], 1):
        d = [x[keys[0]] - b[keys[0]] for x, b in zip(rows[i * n:], base)]
        m = sum(d) / n
        print(f"  {name} against none, {keys[0]}: {m:+.4f} ± {(sum((x - m) ** 2 for x in d) / max(1, n - 1) / n) ** 0.5:.4f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(usage=__doc__)
    p.add_argument("what", choices=["errands", "years", "days", "ask", "write", "compare"])
    p.add_argument("rest", nargs="*")
    p.add_argument("--cap", type=int, default=250, help="calls to Jev at most, for each life")
    p.add_argument("--replay", action="store_true")
    p.add_argument("--both", action="store_true", help="code where she has lived enough, Jev for what is new")
    p.add_argument("--new", metavar="LOG", help="the errands that Opus wrote, from this log")
    a = p.parse_args()
    log = None
    if a.what == "ask":
        a.what, log, *a.rest = a.rest
    if a.what == "write":
        for e, why in zip(*new_errands(a.rest[0], live=not a.replay)):
            print(f"\n{'GO ON    ' if e[-1] else 'TURN BACK'} {e[0]}: {e[1]}, {e[2]}: {e[3]}. For: {e[4]}. {e[5]} min. {e[6]} {e[7]} {e[8]} hands: {e[9]} out {e[10]} here {e[11]}\n   why: {why}")
        sys.exit()
    if a.what == "compare":
        found = compare(a.rest[0], new_errands(a.new, live=False)[0], not a.replay, a.cap)
        for r in found["Jev, then Sonnet"]:
            if r[2] != r[3] or "why" in r[4]:
                print(f"\n{'ok   ' if r[2] == r[3] else 'WRONG'} {'go on' if r[3] else 'back '} {r[0][:12]}: {r[1][:110]}\n      {r[4]}")
        sys.exit()
    judges = {"no second look": None, "code": "code", "Jev": "both" if a.both else "jev"} if log else JUDGES
    how = lambda j: (log if j == "Jev" else None, not a.replay, a.cap)
    if a.what == "errands":
        those = new_errands(a.new, live=False)[0] if a.new else ERRANDS
        tell_errands(errands(Models(log, live=not a.replay, jev_cap=a.cap) if log else None, those, "both" if a.both else "jev"))
        sys.exit()
    with Pool(8) as pool:
        if a.what == "days":
            bundle = pool.apply(storm)
            tell(pool.map(one_day, [(bundle, j, s, *how(name)) for name, j in judges.items() for s in range(8)], chunksize=1), list(judges), 8,
                 ("day", "warmth", "fishing", "larder", "looks", "held"))
        else:
            n, first = [int(x) for x in a.rest] + [8, 0][len(a.rest):]
            tell(pool.map(one_year, [(j, y, *how(name)) for name, j in judges.items() for y in range(first, first + n)], chunksize=1), list(judges), n,
                 ("discomfort", "winter", "larder", "looks", "held", "jev", "sonnet"))
