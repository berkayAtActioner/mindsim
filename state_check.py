"""Does she know a warm house from a cold one? Stand-ins only, no model is called. Marks LL to NN in docs/design/two-minds.md, "What state a place was in".

    python state_check.py real          mark LL: the night of day 46 in the second real end of year 198, lived on by code
    python state_check.py [try|first]   mark MM on years 232 and 233; `first`: 218 and 219; `try`: 1 and 11
    python state_check.py bed           mark PP: the same night, twelve hours, where she asks for a bed if it comes to her mind
    python state_check.py ordinary [try]   mark PP, second half: ordinary winters with all switches, how often it comes up and what it costs
    python state_check.py hard          the two hardest of those years (224 and 225) with six other seeds each
    python state_check.py days          mark OO: the two days that the strong agent lived (yardstick.py)
    python state_check.py years [try]   mark NN: whole years with two houses, goals by hand, nobody talks (220 to 231; `try`: 0 to 7)
"""
import pickle
import random
import sys
from multiprocessing import Pool

import care_check
import ordinary_check as O
import speaks_check as P
import two_minds_check as T
from comfort import STATE
from hamlet import DAY
from past_check import HOME, SILENT, Asked, alive, just
from shares_check import silent_models
from village import ADA_AND_NEIGHBOUR, TOMAS, Village
from villager import CARE, discomfort

HIS = "the mill's hearth"

BED, MAY_I, YES = "the mill's bed", "It's bitter at my place with the fire out. May I sleep here tonight?", "Of course, Ada, sleep here until the storm is over."


class AsksForABed(P.Asks):
    """Ada asks to sleep there when it comes to her mind, and never of her own accord. Tomas says yes."""
    def weighs(self, r, x):
        return {**super().weighs(r, x), **({"weigh": .1, "answer": .95, "binds": .9} if MAY_I in x else {"weigh": .1, "answer": .1, "binds": .9} if YES in x else {})}

    def claude(self, r):
        out = super().claude(r)
        return {**out, "answer": "respond", "binds": True} if r["system"] == P.HEED and MAY_I in r["prompt"] else out

    def talk(self, r):
        new, one = just(r["prompt"]), r["schema"]["properties"]["notes"]["items"]["properties"]
        out = {**SILENT, "opens": [], "closes": [], "notes": [], "goes": "none of these"}
        note = lambda so, **k: [{"section": "stand", "so": so, "ends": [], **{f: [] for f in one if f in ("may_use", "lets_use")}, **({"cannot": ""} if "cannot" in one else {}), **k}]
        if "You are Ada" in r["prompt"]:
            if f"said to you: {YES}" in new:
                return {**out, "notes": note("I may sleep at the mill.", may_use=[P.use(one["may_use"], BED)])}
            return {**out, "say": MAY_I, "tone": "ask"} if P.NEW in new and "you will soon need your bed" in new or f"did not hear it: {MAY_I}" in new else out
        return {**out, "say": YES, "tone": "agree", "notes": note("Ada may sleep here.", lets_use=[P.use(one["lets_use"], "bed")])} if MAY_I in new else out


T.ALL["bed"] = AsksForABed


def copied(life):
    return pickle.loads(pickle.dumps(O.plain(life)))


def switched(life, on):
    P.switches(life, True)
    for m in life.minds.values():
        m.nature.by_state = on


def real_night(_):
    life = alive(P.to_44(0)).twin()
    P.switches(life, True)
    life.models = Asked("lives/speaks-198-2.jsonl", live=False, cap=0, opus_cap=0, jev_cap=0)
    life.rngs.update({w: random.Random(f"2-{w}") for w in HOME})
    while life.tick < 46.765 * DAY or life.thoughts:
        life.step(1)
    return copied(life)


def watched(life, minutes):
    """Lives on, and looks at how she fares by his fire."""
    start, body, low, left, there, cold, after, his, was, trace = life.tick, life.world.bodies["ada"], 1.0, 0, 0, 0, 0, 0, None, []
    may, awake, run = None, None, 0
    while life.tick < start + minutes and len(life.living()) == 2:
        life.step(1)
        lit = life.world.houses["mill"].fire > 0
        here = body.to is None and body.place == "mill"
        if was and lit and not here and body.warmth < .6:
            left += 1
        there += here and lit
        other = life.world.bodies["tomas"]
        run = run + 1 if here and other.to is None and other.place == "mill" and not (other.doing and other.doing["do"] == "sleep") and body.rest < .7 else 0
        awake = awake or run >= 5 and life.tick - start
        may = may or BED in (life.minds["ada"].state.get("agreed") or {}).get("may", {}) and life.tick
        asleep = body.to is None and bool(body.doing) and body.doing["do"] == "sleep"
        after += bool(may) and asleep and body.place == "house" and life.world.houses["house"].fire == 0
        his += asleep and body.place == "mill"
        cold += body.to is None and body.place == "house" and bool(body.doing) and body.doing["do"] == "sleep" and life.world.houses["house"].fire == 0
        was, low = here and lit, min(low, body.warmth)
        now = (body.place, str(body.to), body.doing and body.doing["do"])
        if not trace or trace[-1][1] != now:
            trace.append((life.tick, now, round(body.warmth, 2)))
    return {"low": low, "left": left, "there": there, "cold": cold, "after": after, "his": his, "awake": awake, "discomfort": discomfort([x for x in life.log["ada"] if x[0] >= start]), "trace": trace}


def night(job):
    (seed, on, *bed), d = job
    life = alive(d).twin()
    life.models = T.models("bed") if bed else silent_models()
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    switched(life, True if bed else on)
    if bed:             # on: whether it comes to her mind
        for m in life.minds.values():
            m.nature.speaks_up = on
    start = life.tick
    out = {"on": on, **watched(life, 720 if bed else 360)}
    return {**out, "asked": [(t - start) for t in P.asked(life, MAY_I) if t >= start] if bed else []}


def other_way_round(job):
    """A storm on the evening of day 38: her hearth is cold and there is no wood, his burns. She remembers storms in which it was the other way round."""
    (year, seed, on), d = job
    life = T.begin(d, "asks")
    life.models = silent_models()
    switched(life, on)
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    life.step(38 * DAY + 18 * 60 - life.tick)
    w, ada = life.world, life.minds["ada"]
    w.year["storms"].append([w.t, 600])
    life.step(1)
    hers, his = w.houses["house"], w.houses["mill"]
    hers.pile = hers.fire = 0
    his.pile, his.fire = 30.0, 470
    w.stock["fallen wood"] = w.stock["driftwood"] = 0
    w.bodies["ada"].warmth = .5
    ada.module("documents").write("tomas", "stand", "I may warm myself at the mill's hearth.", ["d1"], False, {"leave": [{"whose": "theirs", "things": [HIS], "when_short": True}]})
    ada.module("place_map").known[HIS] = {**ada.module("place_map").known[HIS], "kind": "burning hearth"}
    comfort = ada.module("comfort")
    comfort.before = comfort.before_by_state = None             # a body changed by hand is nothing the place did
    weather = {c for felt in (comfort.felt_by_state,) for (_, c) in felt}
    storms = [tuple(x for x in c if x[0] != "sky" and not x[0].startswith(STATE)) for c in weather]
    for c in {tuple(sorted([*c, ("sky", "storm")])) for c in storms if ("season", "winter") in c}:
        for thing, warm, state in (("bed", -.05, ((STATE + "hearth", "burning hearth"),)), (HIS, .4, ())):
            rates = {"food": .04 / 60, "rest": .05 / 60, "warmth": warm / 60, "health": 0.0}
            comfort.felt[comfort.spots.get(thing, ""), c] = rates, 60
            comfort.felt_by_state[" ".join(comfort.at.get(thing, ())), c + state] = rates, 60
    return {"on": on, "year": year, **watched(life, 300)}


def winter(job):
    (number, seed, on), d = job
    life = T.begin(d, "bed")
    switched(life, on)
    x = T.winter(life, seed)
    came = sum(any("you will soon need your" in a for a in h["about"]) for m in life.minds.values() for h in m.module("talk").history)
    return {"on": on, "came": came, "calls": x["spent"], "discomfort": x["discomfort"], "alive": x["alive"]}


def year(job):
    number, on, *seed = job
    life = Village(number, people={"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}, homes=dict(HOME), seed=seed[0] if seed else 0, **{**CARE, "resourceful": True, "by_state": on})
    life.step(48 * DAY)
    ends = {w: life.log[w] for w in HOME}
    return {"year": number, "on": on, "alive": len(life.living()), **{w: discomfort(x) for w, x in ends.items()}, "worst": max(discomfort([r for r in x if a * DAY <= r[0] < (a + 1) * DAY] or x[-1:]) for x in ends.values() for a in range(48))}


def main(args):
    mean = lambda xs: sum(xs) / max(1, len(xs))
    with Pool(8) as pool:
        if args == ["days"]:
            return care_check.days(pool, {"without": CARE, "with": {**CARE, "by_state": True}})
        if args == ["hard"]:
            out = pool.map(year, [(y, on, s) for y in (224, 225) for s in range(1, 7) for on in (True, False)], chunksize=1)
            for y in (224, 225):
                for on in (True, False):
                    xs = [x for x in out if (x["year"], x["on"]) == (y, on)]
                    print(f"year {y} {'with   ' if on else 'without'}: Ada {mean([x['ada'] for x in xs]):.3f}, Tomas {mean([x['tomas'] for x in xs]):.3f}, worst days {[round(x['worst'], 2) for x in xs]}, alive {sum(x['alive'] for x in xs)} of 12")
            return
        if args == ["real"]:
            d = pool.apply(real_night, (0,))
            out = pool.map(night, [((s, on), d) for on in (True, False) for s in range(10)], chunksize=1)
        elif args == ["bed"]:
            d = pool.apply(real_night, (0,))
            out = pool.map(night, [((s, on, True), d) for on in (True, False) for s in range(10)], chunksize=1)
        elif args[:1] == ["ordinary"]:
            years = T.TRY if "try" in args else (218, 219)
            of = dict(pool.map(T.autumn, [(y, True, True, True) for y in years]))
            out = pool.map(winter, [((y, s, on), of[y, True, True, True]) for on in (True, False) for y in years for s in range(4)], chunksize=1)
            for on in (True, False):
                xs = [x for x in out if x["on"] == on]
                print(f"{'with' if on else 'without'}: came up {[x['came'] for x in xs]} times in the 12 days of winter for two, Sonnet {mean([x['calls']['sonnet'] for x in xs]):.1f}, Opus {mean([x['calls']['opus'] for x in xs]):.1f}, Jev {mean([x['calls']['jev'] for x in xs]):.1f}, discomfort {mean([x['discomfort'] for x in xs]):.3f}, alive {sum(x['alive'] for x in xs)}")
            return
        elif args in ([], ["try"], ["first"]):
            years = T.TRY if args == ["try"] else (218, 219) if args else (232, 233)
            of = dict(pool.map(T.autumn, [(y, True, True, True) for y in years]))
            out = pool.map(other_way_round, [((y, s, on), of[y, True, True, True]) for on in (True, False) for y in years for s in range(5)], chunksize=1)
        else:
            out = pool.map(year, [(y, on) for y in (range(8) if "try" in args else range(220, 232)) for on in (True, False)], chunksize=1)
            pairs = list(zip(out[::2], out[1::2]))
            for a, b in pairs:
                print(f"year {a['year']}: Ada {a['ada']:.3f} against {b['ada']:.3f}, Tomas {a['tomas']:.3f} against {b['tomas']:.3f}, worst day {a['worst']:.2f} against {b['worst']:.2f}, alive {a['alive']} against {b['alive']}")
            more = mean([a[w] - b[w] for a, b in pairs for w in HOME])
            bad = [(a["year"], w) for a, b in pairs for w in HOME if a[w] - b[w] > .05] + [a["year"] for a, b in pairs if a["alive"] < b["alive"]]
            return print(f"NN {'holds' if more <= .003 and not bad else 'DOES NOT HOLD'}: {more:+.4f} on average, much worse or dead: {bad}")
    w, wo = ([x for x in out if x["on"] == on] for on in (True, False))
    for name, xs in (("with", w), ("without", wo)):
        print(f"{name}: lowest warmth {[round(x['low'], 2) for x in xs]}, turned away from his fire below .6 {[x['left'] for x in xs]} times, minutes by it {[x['there'] for x in xs]}, asleep in the cold house {[x['cold'] for x in xs]}, discomfort {mean([x['discomfort'] for x in xs]):.3f}")
    for x in (w[0], wo[0]):
        print("  one life " + ("with" if x["on"] else "without") + ": " + "; ".join(f"{t % DAY // 60:02}:{t % DAY % 60:02} {p}{'>' + to if to != 'None' else ''} {do or '-'} {warm}" for t, (p, to, do), warm in x["trace"] if do not in (None, "wait"))[:900])
    if args == ["bed"]:
        could, asks = sum(bool(x["awake"]) for x in w), sum(bool(x["awake"] and x["asked"]) for x in w)
        less = mean([x["discomfort"] for x in wo]) - mean([x["discomfort"] for x in w])
        print(f"he was awake {[x['awake'] for x in w]}, asked {[x['asked'] for x in w]}, minutes asleep at his house {[x['his'] for x in w]}, in the cold one after the yes {[x['after'] for x in w]}")
        return print(f"PP {'holds' if could and asks >= .8 * could and not any(x['after'] for x in w) and less >= .05 else 'DOES NOT HOLD'}: discomfort lower by {less:.3f}")
    if args == ["real"]:
        frozen, less = [sum(x["low"] <= .01 for x in xs) for xs in (w, wo)], mean([x["discomfort"] for x in wo]) - mean([x["discomfort"] for x in w])
        print(f"LL {'holds' if frozen[0] <= 1 and frozen[1] >= 7 and less >= .15 else 'DOES NOT HOLD'}: frozen {frozen[0]} against {frozen[1]} of 10, discomfort lower by {less:.3f}")
    else:
        stay, go = sum(not x["left"] for x in w), sum(x["left"] > 0 for x in wo)
        print(f"MM {'holds' if stay >= 9 and go >= 3 else 'DOES NOT HOLD'}: with it she never turns away in {stay} of 10, without it she turns away in {go} of 10")


if __name__ == "__main__":
    main(sys.argv[1:])
