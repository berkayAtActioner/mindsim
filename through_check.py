"""Do people do what they have just said they do? Stand-ins only, no model is called. Marks X to BB in docs/design/two-minds.md, "Doing what one has just said".

    python through_check.py [try]       (two minutes) marks X and Z on years 190 and 191; `try`: 1 and 11
    python through_check.py real        (a minute and a half) mark Y: the fourth real winter lived on by code from the last day, before he lays wood by her hearth
    python through_check.py plans       (two minutes) mark AA, and the silent winters of BB
    python through_check.py read [try]  what the one who speaks reads, once he has not done what he said
"""
import random
import sys
from collections import Counter
from multiprocessing import Pool

import ordinary_check as O
import two_minds_check as T
from hamlet import DAY
from heed import SYSTEM as HEED
from models import FakeClaude, FakeJev
from past_check import HOME, SILENT, Asked, alive, just
from talk import SYSTEM as TALK
from villager import discomfort

WORDS = "I'm off for the wood now, and I'll bring you some."
LATER = "There was no wood to be had when I looked. I'll bring you some once there is."
WOOD, PLACES = ("fallen wood", "driftwood"), ("wood", "river")


class OffForWood(T.Two):
    """Tomas says that he goes for wood now, when `ready`. After a failure he says it again, unless he reads that there was none."""
    topics = (WORDS,)
    ready = False

    def phrase(self, r):
        return "own words"

    def claude(self, r):
        out = super().claude(r)
        return {**out, "binds": WORDS in just(r["prompt"]) or "nothing to be had" in r["prompt"]} if r["system"] == HEED else out

    def weighs(self, r, x):
        return {**super().weighs(r, x), **({"answer": .1, "binds": .9} if WORDS in x else {"answer": .95} if "was not done" in x else {"answer": .1, "binds": .1} if LATER in x else {})}

    def talk(self, r):
        new, p = just(r["prompt"]), r["prompt"]
        out = {**SILENT, "opens": [], "closes": [], "notes": [], "goes": "none of these"}
        wood = lambda whose, to: [{"whose": whose, "what": "bring wood", "act": "give", "thing": to, "loads": ["wood"], "begins": "at once", "from_hours": 0, "by_hours": 12, "shows": "none of these", "only_after": "", "counts_on": False,
                                   "if_thing": "none of these", "if_is": "it looks so", "if_looks": "none of these"}]
        if "You are Ada" in p:
            return {**out, "opens": wood("they promise you", "you")} if f"said to you: {WORDS}" in new else out
        if "it was not done" in new or WORDS in new:
            if "there was nothing to be had when you last saw it" in p:
                return {**out, "say": LATER, "tone": "explain"}
            return {**out, "say": WORDS, "tone": "explain", "opens": wood("you promise them", "ada"), "goes": WOOD[0]}
        return out


class Weighty(T.Real):
    """Talks like real people, and every sentence is worth thinking over at once, as on the last day of the fourth real winter."""
    def weighs(self, r, x):
        return {**super().weighs(r, x), **({"weigh": .9, "soon": .9} if " to you: " in x else {})}


T.ALL.update({"off for wood": OffForWood, "weighty": Weighty})


def scene(job):
    """He has no wood, saw both places bare within the day, and may warm himself at her fire. There, after dark, he says to her that he is off for wood. `none`: there never is any, for mark Z."""
    (year, seed, none, on), d = job
    life, s = T.begin(d, "mean the same"), OffForWood()
    life.models = Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(s.claude), jev=FakeJev(s.jev))
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    for m in life.minds.values():
        m.nature.exact = m.nature.invited = m.nature.resourceful = m.nature.says_which = True
        m.nature.sees_through = on
    ada, tomas, farm, mill = life.world.bodies["ada"], life.world.bodies["tomas"], life.world.houses["house"], life.world.houses["mill"]
    mind, goals = life.minds["tomas"], life.minds["tomas"].module("goals")
    mind.module("documents").write("ada", "stand", "I may use the fire at the farm when my own wood is gone.", ["d1"], False, {"leave": [{"whose": "theirs", "things": ["the farm's hearth"], "when_short": True}]})
    said, there, when, warm = None, None, None, None
    while life.living() and len(life.living()) == 2 and life.tick < (START + 6 * DAY if said is None else said + (3 * DAY if none else 14 * 60)):
        farm.pile, farm.fire = max(farm.pile, 20.0), max(farm.fire, 30 if said is None else 0)
        if said is None:
            mill.pile, mill.fire = 0.0, 0
        if said is None or none:
            life.world.stock.update(dict.fromkeys(WOOD, 0.0))
        life.step(1)
        spoken = [h for h in mind.module("talk").history if h["words"] == WORDS and h["spoken"]]
        if said is None:
            bare = all(life.tick and t in goals.looked and goals.clock - goals.looked[t][0] < DAY for t in WOOD)
            if bare and not spoken and tomas.to is None and tomas.place == ada.place == "house" and ada.to is None and (life.tick % DAY >= 17 * 60 or life.tick % DAY < 5 * 60):
                queue(mind, s)
            if spoken:
                said, when, warm = life.tick, life.tick % DAY // 60, round(tomas.warmth, 2)
                mind.module("talk").items.get("ada", [])[:] = [i for i in mind.module("talk").items.get("ada", []) if not i["text"].startswith("you meant to speak")]
                if not none:
                    life.world.stock.update(zip(WOOD, (13.0, 12.0)))
        elif there is None and tomas.to is None and tomas.place in PLACES:
            there = life.tick - said
    ends = {w: [x["state"] for x in [*m.module("matters").over, *m.module("matters").open] if x["what"] == "bring wood"] for w, m in life.minds.items()}
    return {"year": year, "seed": seed, "none": none, "on": on, "said": said, "hour": when, "warm": warm, "there": there, "ends": ends, "times": sum(h["words"] == WORDS and h["spoken"] for h in mind.module("talk").history), "alive": len(life.living()),
            "kept from": mind.state.get("kept_from"), "got": [q["prompt"] for q, _ in life.models.got if q.get("system", "").startswith(TALK[:200]) and "You are Tomas" in q["prompt"]][-1:]}


START = T.START


def queue(mind, s):
    """It comes to him that he wants to say it, as something his plan meant to raise."""
    talk = mind.module("talk")
    if not any(WORDS in i["text"] for i in talk.items.get("ada", ())) and not talk.asking and not talk.speaking:
        talk.items.setdefault("ada", []).append({"text": f"you meant to speak to ada: {WORDS}", "when": talk.clock, "words": False, "soon": False, "binds": False, "level": "respond", "grave": False, "facts": None, "key": None, "claims": False})


def scenes(years, read=False):
    with Pool(8) as pool:
        autumns = dict(pool.map(T.autumn, [(y, True, True, True) for y in years], chunksize=1))
        out = pool.map(scene, [((y, s, none, on), autumns[y, True, True, True]) for y in years for s in range(5) for none in (False, True) for on in (True, False)], chunksize=1)
    if read:
        return print(next(x["got"][0] for x in out if x["none"] and x["on"] and x["got"]))
    for none in (False, True):
        for on in (True, False):
            xs = [x for x in out if (x["none"], x["on"]) == (none, on)]
            print(f"{'never any wood' if none else 'wood after a storm'}, {'with' if on else 'without'}: said {sum(x['said'] is not None for x in xs)} of {len(xs)} at hours {[x['hour'] for x in xs]}; warmth {[x['warm'] for x in xs]}; there after {[x['there'] for x in xs]}; "
                  f"ended {dict(Counter((*x['ends']['tomas'][:1], *x['ends']['ada'][:1]) for x in xs))}; promised {[x['times'] for x in xs]}; alive {sum(x['alive'] for x in xs)} of {2 * len(xs)}")
    of = lambda none, on: [x for x in out if (x["none"], x["on"]) == (none, on) and x["said"] is not None]
    soon = lambda xs: sum(x["there"] is not None and x["there"] <= 60 for x in xs) / max(1, len(xs))
    both = sum(all(x["ends"][w][:1] in (["kept"], ["kept late"]) for w in HOME) for x in of(False, True)) / max(1, len(of(False, True)))
    print(f"X {'holds' if soon(of(False, True)) >= .9 and soon(of(False, False)) <= .5 and both >= .8 else 'DOES NOT HOLD'}: {soon(of(False, True)):.2f} against {soon(of(False, False)):.2f}, kept in both {both:.2f}")
    w, wo = ([x["times"] for x in of(True, on)] for on in (True, False))
    print(f"Z {'holds' if w and wo and max(w) <= 2 and sum(wo) / len(wo) >= 3 else 'DOES NOT HOLD'}: {w} against {wo}")


def real(job):
    """The real winter from its log to a moment before he lays the wood there, then by code and nobody speaks."""
    at, d, on = job
    life = alive(d).twin()
    for m in life.minds.values():
        m.nature.invited = m.nature.resourceful = m.nature.says_which = True
    life.models = Asked(T.MENDED, live=False, cap=0, opus_cap=0, jev_cap=0)
    life.rngs.update({w: random.Random(f"0-{w}") for w in HOME})
    life.step(at - life.tick)
    while life.thoughts:
        life.step(1)
    for m in life.minds.values():
        m.nature.sees_through = on
    life.models = Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(T.Mute_().claude), jev=FakeJev(T.Mute_().jev))
    out, start = [], O.plain(life)
    for seed in range(5):
        new = alive(start).twin()
        new.models = Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(T.Mute_().claude), jev=FakeJev(T.Mute_().jev))
        new.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
        laid, had = [], None
        while new.tick < T.END:
            new.step(1)
            b = new.world.bodies["tomas"]
            if had and had[0] in ("store", "give") and b.carrying != "wood" and had[1] == "wood" and any(e["type"] == "action_done" for e in b.events):
                laid.append(f"{had[0]} at the {b.place} {new.tick % DAY // 60:02}:{new.tick % 60:02}")
            had = b.doing and (b.doing["do"], b.carrying)
        out.append({"laid": laid, **{w: [(x["what"][:30], x["state"]) for x in [*m.module("matters").over, *m.module("matters").open] if x["what"] in ("bring driftwood to the hearth before dark", "bring what wood he can before dark")] for w, m in new.minds.items()}})
    return on, life.tick, out


def winters(job):
    """Mark AA with words, BB without."""
    (year, style, seed, on), d = job
    life = T.begin(d, style)
    for m in life.minds.values():
        m.nature.invited = m.nature.resourceful = m.nature.says_which = True
        m.nature.sees_through = on
    x = T.winter(life, seed)
    talks, twice = [], 0
    for w in HOME if life.talk else ():
        said = sorted(d["when"] for d in life.minds[w].module("people").met.get(T.OTHER[w], {"dealings": ()})["dealings"] if d["how"] == "said" and d["when"] >= START)
        runs = []
        for t in said:
            runs = [*runs[:-1], [runs[-1][0], t]] if runs and t - runs[-1][1] <= 20 else [*runs, [t, t]]
        plans = [h["minute"] for h in life.minds[w].module("planning").history if h["reason"].startswith(("ada said", "tomas said"))]
        twice += sum(max(0, sum(a <= p <= min(b + 90, next((c for c, _ in runs if c > b), 1e9) - 1) for p in plans) - 1) for a, b in runs)
        talks += runs
    return {"year": year, "style": style, "on": on, "alive": x["alive"], "discomfort": x["discomfort"], "plans": x["plans"], "twice": twice, "talks": len(talks), "spent": x["spent"]}


def main(args):
    if args in ([], ["try"], ["read"], ["read", "try"]):
        return scenes((1, 11) if "try" in args else (190, 191), "read" in args)
    if args == ["real"]:
        d = T.autumn((94, True, True, True))[1]
        with Pool(4) as pool:
            for on, at, out in pool.map(real, [(47 * DAY + at, d, on) for at in (15 * 60 + 50, 16 * 60 + 20) for on in (True, False)], chunksize=1):
                print(f"{'with' if on else 'without'}, from day {at / DAY:.2f}:", *out, sep="\n  ")
        return
    if args == ["plans"]:
        with Pool(8) as pool:
            autumns = dict(pool.map(T.autumn, [(y, t, True, True) for y in T.YEARS for t in (True, False)], chunksize=1))
            out = pool.map(winters, [((y, style, s, on), autumns[y, style == "weighty", True, True]) for y in T.YEARS for style in ("weighty", "mean the same") for s in range(3) for on in (True, False)], chunksize=1)
        for style in ("weighty", "mean the same"):
            for on in (True, False):
                xs = [x for x in out if (x["style"], x["on"]) == (style, on)]
                print(f"{'they talk' if style == 'weighty' else 'silent'}, {'with' if on else 'without'}: plans {[x['plans'] for x in xs]}, two for one talk {[x['twice'] for x in xs]}, talks {[x['talks'] for x in xs]}, discomfort {sum(x['discomfort'] for x in xs) / len(xs):.3f}, alive {sum(x['alive'] for x in xs)}, "
                      f"calls {dict(sum((Counter(x['spent']) for x in xs), Counter()))}")
        return
    print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
