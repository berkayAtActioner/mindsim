"""Does somebody in trouble open their mouth? Stand-ins only, no model is called. Marks HH to KK in docs/design/two-minds.md, "Mending the silence".

    python speaks_check.py real         mark HH: the real winter of year 198 lived on from day 44.5
    python speaks_check.py [try]        mark II on years 214 and 215; `try`: 1 and 11
    python speaks_check.py often [try|later]  mark JJ: where the other always says no, where nothing is short, and how many calls an ordinary winter takes
    python speaks_check.py live 1|2 [dry|on]    the same end of winter with real models (at most 30 Sonnet, 8 Opus, 25 Jev calls each), in a log of its own; again without `on`: from the log
    python speaks_check.py silent [try] mark KK
    python speaks_check.py read [try]   the whole question that comes of it, and the one to the planner
"""
import os
import pickle
import random
import sys
from multiprocessing import Pool

import ordinary_check as O
import two_minds_check as T
from hamlet import DAY
from heed import SYSTEM as HEED
from models import FakeClaude, FakeJev
from past_check import HOME, SILENT, Asked, alive, just
from planning import SYSTEM as PLAN
from shares_check import silent_models
from talk import SYSTEM as TALK
from villager import discomfort

YEARS, LATER = (214, 215), (216, 217)         # `later`: for what was changed after the first two had been looked at
MAY_I, YES, NO = "My wood is gone and there's none to be found. May I warm myself at your fire?", "Yes, come and sit by my fire whenever you are cold.", "No, I can't have anybody here."
HIS, FOREST = "the mill's hearth", ("fallen wood", "driftwood")
NEW = "something weighs on you"


class Asks(T.Two):
    """Ada asks for a place at his fire when her trouble is put before her, and never of her own accord. Tomas says yes."""
    topics, answer = (), YES

    def phrase(self, r):
        return "own words"

    def weighs(self, r, x):
        return {**super().weighs(r, x), **({"weigh": .1, "answer": .95, "binds": .9} if MAY_I in x else {"weigh": .1, "answer": .1, "binds": .9} if self.answer in x else {})}

    def claude(self, r):
        out = super().claude(r)
        return {**out, "answer": "respond" if MAY_I in r["prompt"] else "let it pass", "binds": True} if r["system"] == HEED else out

    def talk(self, r):
        new, one = just(r["prompt"]), r["schema"]["properties"]["notes"]["items"]["properties"]
        out = {**SILENT, "opens": [], "closes": [], "notes": [], "goes": "none of these"}
        note = lambda so, **k: [{"section": "stand", "so": so, "ends": [], **{f: [] for f in one if f in ("may_use", "lets_use")}, **({"cannot": ""} if "cannot" in one else {}), **k}]
        if "You are Ada" in r["prompt"]:
            if f"said to you: {YES}" in new:
                return {**out, "notes": note("I may warm myself at his fire.", may_use=[use(one["may_use"], HIS)])}
            return {**out, "say": MAY_I, "tone": "ask"} if NEW in new and "hearth" in new.split(NEW)[1] or f"did not hear it: {MAY_I}" in new else out
        if MAY_I in new:
            return {**out, "say": self.answer, "tone": "agree" if self.answer == YES else "refuse", "notes": note("Ada may warm herself at my fire.", lets_use=[use(one["lets_use"], "hearth")]) if self.answer == YES else []}
        return out


class Refused(Asks):
    answer = NO


T.ALL.update({"asks": Asks, "refused": Refused})


def use(field, thing):
    """One thing to use, in whatever form the question asks for it."""
    p = field["items"].get("properties")
    if p is None:
        return thing
    blank = {"string": "", "number": 0, "boolean": False, "array": []}
    return {k: thing if k in ("thing", "things") and v["type"] == "string" else [thing] if k == "things" else v["enum"][0] if "enum" in v else blank[v["type"]] for k, v in p.items()}


class Chance:
    """When the two had been in the same place by day for five minutes on end while she knew no way (or, without the switch, while `short`). To pass each other on the road is no chance to ask."""
    def __init__(self):
        self.at, self.run = None, 0

    def look(self, life, short):
        a, b = (life.world.bodies[w] for w in HOME)
        self.run = self.run + 1 if short and a.to is b.to is None and a.place == b.place and 7 <= life.tick % DAY // 60 < 18 else 0
        if self.at is None and self.run >= 5:
            self.at = life.tick


def lost(life):
    return any(x["lacks"] == "hearth wood" and x["for"] >= 120 for x in life.minds["ada"].state.get("at_a_loss", ()))


def switches(life, on):
    for m in life.minds.values():
        m.nature.exact = m.nature.invited = m.nature.resourceful = m.nature.says_which = m.nature.sees_through = m.nature.shares = True
        m.nature.speaks_up = on


def asked(life, words=MAY_I):
    return [life.tick - life.minds["ada"].module("talk").clock + h["minute"] for h in life.minds["ada"].module("talk").history if h["words"] == words and h["spoken"]]


def told(life):
    """How often she has brought it up before somebody, or kept it to herself. Not when her words were not heard: then it comes up again when they next meet."""
    talk = life.minds["ada"].module("talk")
    h = talk.history if talk else []
    return [a["minute"] for a, b in zip(h, [*h[1:], None]) if any(x.startswith(NEW) for x in a["about"]) and not (b and any("did not hear it: " in x for x in b["about"]))]


def to_44(_):
    life = alive(T.autumn((198, True, True, True))[1]).twin()
    switches(life, False)
    life.models = Asked(T.FRESH, live=False, cap=0, opus_cap=0, jev_cap=0)
    life.rngs.update({w: random.Random(f"0-{w}") for w in HOME})
    life.step(int(44.5 * DAY) - life.tick)
    while life.thoughts:
        life.step(1)
    return pickle.loads(pickle.dumps(O.plain(life)))


def lived_on(job):
    (seed, on), d = job
    life = T.begin(d, "asks")
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    switches(life, on)
    start, chance = life.tick, Chance()
    while life.tick < T.END and life.living():
        life.step(1)
        chance.look(life, lost(life))
    after = lambda w: discomfort([x for x in life.log[w] if x[0] >= start])
    return {"on": on, "chance": chance.at and round(chance.at / DAY, 2), "asked": [round(t / DAY, 2) for t in asked(life)], "ada": after("ada"), "tomas": after("tomas"), "alive": len(life.living())}


def bare(life, pile):
    """No wood anywhere but at the mill."""
    for k in FOREST:
        if k in life.world.stock:
            life.world.stock[k] = 0
    life.world.houses["house"].pile = min(life.world.houses["house"].pile, pile)
    life.world.houses["mill"].pile = max(life.world.houses["mill"].pile, 30.0)


def scene(job):
    """Her wood is down to ten on day 37, and there is none to be found. `days`: how long it is watched."""
    (year, seed, style, on, short, days), d = job
    life = T.begin(d, style)
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    switches(life, on)
    start, together, read = 37 * DAY, Chance(), {}
    while life.tick < start + days * DAY and len(life.living()) == 2:
        if life.tick >= start:
            if short:
                bare(life, 10.0)
            else:
                life.world.houses["house"].pile = 60.0
        life.step(1)
        together.look(life, lost(life) if on else life.tick >= start + 10 * 60)         # without the switch: from the first morning on
        for q in life.thoughts if isinstance(life.thoughts, list) else life.thoughts.values():
            r = q.get("request", q) if isinstance(q, dict) else getattr(q, "request", None)
            if isinstance(r, dict) and "prompt" in r:
                for name, s, w in (("talk", TALK, NEW), ("plan", PLAN, "you know no sure way any more")):
                    if r["system"].startswith(s[:200]) and w in r["prompt"] and name not in read:
                        read[name] = f"{r['system']}\n\n{r['prompt']}"
    return {"on": on, "style": style, "short": short, "together": together.at, "asked": asked(life), "told": [t for t in told(life)], "alive": len(life.living()), "read": read}


def year(job):
    (y, seed, style, on), d = job
    life = T.begin(d, "asks" if style == "silent" else style)
    switches(life, on)
    if style == "silent":
        life.models = silent_models()
    x = T.winter(life, seed)
    return {"on": on, "alive": x["alive"], "discomfort": x["discomfort"], "calls": x["spent"], "troubles": len(told(life))}


def live(n, how=None):
    """From day 44.5 of the real winter to its end, all switches on. A look: it counts for no mark."""
    log = f"lives/speaks-198-{n}.jsonl"
    life = alive(to_44(0)).twin()
    switches(life, True)
    life.models = T.models("asks") if how == "dry" else Asked(log, live=how == "on", cap=30, opus_cap=8, jev_cap=25)
    if how == "on" and os.path.exists(log):
        sys.exit("lived already: leave out `on`")
    start, chance = life.tick, Chance()
    step = life.step

    def watched(k=1):
        out = step(k)
        chance.look(life, lost(life))
        return out
    life.step = watched
    x = T.winter(life, int(n))
    after = lambda w: discomfort([r for r in life.log[w] if r[0] >= start])
    print(f"life {n}: {x['alive']} of 2 alive at day {life.tick / DAY:.1f}, discomfort from day 44.5 on: " + ", ".join(f"{w} {after(w):.3f}" for w in HOME) + f"; wood left {x['wood']:.1f}; first chance to ask {chance.at and round(chance.at / DAY, 2)}, her trouble came up {[round(t / DAY, 2) for t in told(life)]}")
    print(f"calls {x['spent']}, by kind {dict(x['by system'])}\ncould not be expressed: {x['cannot']}\nrefused by code: {x['refused']}\n\n==== as it went\n" + T.story(life, start))
    for w in HOME:
        print(f"\n==== what {w} remembers at the end of how things stand")
        for l in life.minds[w].module("documents").of.get(T.OTHER[w], {"lines": {}})["lines"].values():
            if l["section"] == "stand":
                print(f"  {l['so']}" + "".join(f" <{k}: {l[k]}>" for k in ("leave", "instead", "cannot") if l.get(k)))


def main(args):
    if args[:1] == ["live"]:
        return live(*args[1:])
    years = T.TRY if "try" in args else LATER if "later" in args else YEARS
    rest = [a for a in args if a not in ("try", "later")]
    mean = lambda xs: sum(xs) / max(1, len(xs))
    with Pool(8) as pool:
        if rest == ["real"]:
            d = pool.apply(to_44, (0,))
            out = pool.map(lived_on, [((s, on), d) for on in (True, False) for s in range(10)], chunksize=1)
            w, wo = ([x for x in out if x["on"] == on] for on in (True, False))
            in_time = lambda xs: sum(any(x["chance"] is None or t <= x["chance"] + 1 / 24 + .01 for t in x["asked"]) for x in xs)
            less = mean([x["ada"] for x in wo]) - mean([x["ada"] for x in w])
            for xs in (w, wo):
                print(f"{'with' if xs is w else 'without'}: first chance {[x['chance'] for x in xs]}, asked {[x['asked'] for x in xs]}, ada {[round(x['ada'], 3) for x in xs]}, tomas {mean([x['tomas'] for x in xs]):.3f}, alive {sum(x['alive'] for x in xs)}")
            return print(f"HH {'holds' if in_time(w) >= 9 and in_time(wo) <= 1 and less >= .08 else 'DOES NOT HOLD'}: asked within an hour of the first chance in {in_time(w)} against {in_time(wo)} of 10; her discomfort {mean([x['ada'] for x in w]):.3f} against {mean([x['ada'] for x in wo]):.3f}")
        autumns = dict(pool.map(T.autumn, [(y, t, True, True) for y in years for t in ((False,) if rest == ["silent"] else (True,))], chunksize=1))
        of = lambda y, t=True: autumns[y, t, True, True]
        if rest == ["silent"]:
            out = pool.map(year, [((y, s, "silent", on), of(y, False)) for y in years for s in range(4) for on in (True, False)], chunksize=1)
            a, b = ([x for x in out if x["on"] == on] for on in (True, False))
            return print(f"KK {'holds' if mean([x['discomfort'] for x in a]) - mean([x['discomfort'] for x in b]) <= .005 and all(x['alive'] >= y['alive'] for x, y in zip(a, b)) else 'DOES NOT HOLD'}: {mean([x['discomfort'] for x in a]):.4f} against {mean([x['discomfort'] for x in b]):.4f}, alive {sum(x['alive'] for x in a)} against {sum(x['alive'] for x in b)}")
        if rest == ["often"]:
            lives = pool.map_async(year, [((y, s, "like real ones", on), of(y)) for y in years for s in range(4) for on in (True, False)], chunksize=1)
            out = pool.map(scene, [((y, s, "refused", True, short, 8), of(y)) for y in years for short in (True, False) for s in range(4)], chunksize=1)
            a, b = ([x for x in lives.get() if x["on"] == on] for on in (True, False))
            no, fine = ([x["told"] for x in out if x["short"] == s] for s in (True, False))
            calls = [mean([x["calls"].get("sonnet", 0) for x in xs]) for xs in (a, b)]
            print(f"refused: days on which it came up {[[round(t / DAY, 1) for t in x] for x in no]}; plenty: {fine}\nordinary winters: Sonnet {calls[0]:.1f} against {calls[1]:.1f}, Opus {mean([x['calls'].get('opus', 0) for x in a]):.1f} against {mean([x['calls'].get('opus', 0) for x in b]):.1f}, troubles {[x['troubles'] for x in a]}, discomfort {mean([x['discomfort'] for x in a]):.3f} against {mean([x['discomfort'] for x in b]):.3f}")
            apart = all(1 <= len(x) <= 3 and all(b - a >= DAY - 5 for a, b in zip(x, x[1:])) for x in no)
            return print(f"JJ {'holds' if apart and not any(fine) and calls[0] <= 1.15 * calls[1] else 'DOES NOT HOLD'}")
        out = pool.map(scene, [((y, s, "asks", on, True, 6), of(y)) for y in years for on in (True, False) for s in range(5)], chunksize=1)
        if rest == ["read"]:
            return print(*next(x["read"] for x in out if len(x["read"]) == 2).values(), sep="\n\n========\n\n")
        for on in (True, False):
            xs = [x for x in out if x["on"] == on]
            met = [x for x in xs if x["together"]]
            soon = sum(any(t <= x["together"] + 60 for t in x["asked"]) for x in met)
            print(f"{'with' if on else 'without'}: minutes from first being together to asking {[x['asked'] and x['together'] and x['asked'][0] - x['together'] for x in xs]}, in time {soon} of {len(met)}, never together {sum(x['together'] is None for x in xs)}, came up {[len(x['told']) for x in xs]}, alive {sum(x['alive'] for x in xs)}")
            fine = soon >= .9 * len(met) and len(met) >= .6 * len(xs) if on else fine and soon <= .2 * len(met)
        print(f"II {'holds' if fine else 'DOES NOT HOLD'}")


if __name__ == "__main__":
    main(sys.argv[1:])
