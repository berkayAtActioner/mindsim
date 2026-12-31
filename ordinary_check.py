"""Does trust reach the deed in an ordinary life, where nobody asks for a plan? "An ordinary winter" in docs/design/neighbours.md.

    python ordinary_check.py                    a winter with each kind of neighbour, with stand-ins, and what they should come to
    python ordinary_check.py read PERSON THING  every question of one winter beside whoever always brings THING, as a model would read it (stand-ins)
    python ordinary_check.py real [on]          8 winters with real models the first time; after that only replays its log. `on`: goes on where it was cut off

Models from the evening before winter: Jev judges what matters, Sonnet answers and plans, Opus thinks at night and when it is grave. The autumn is plain code.
"""
import copy
import json
import os
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

import past_check as P
from hamlet import DAY
from impressions import SYSTEM as NIGHT
from impressions_check import opinion
from models import FakeClaude, FakeJev
from past_check import ADA_AND_NEIGHBOUR, BRING, HOME, OTHER, SILENT, TOMAS, WHO, YEAR, Asked, Caller, Stage, alive, just, quiet
from chain_check import last_ones, plain
from planning import SYSTEM as PLAN
from talk import SYSTEM as TALK
from villager import CARE, discomfort

LOG, RUNS = "lives/ordinary.jsonl", 2
FIRST, WINTER, END = 18, 36, 48         # days: the first promise, the first day of winter, the end
KINDS = ("wood", "food")                # what he promises, by turns, every third day
NEIGHBOURS = {"wood": ("wood",), "food": ("food",)}         # what each always brings; the other thing never comes


def script(brings):
    out = [(d + 1, 15, P.SMALL[(d // 3) % len(P.SMALL)][2]) for d in range(FIRST, END - 1, 3)]
    for i, d in enumerate(range(FIRST, END - 1, 3)):
        what = KINDS[i % 2]
        out += [(d, 9, BRING[what])] + [(d + 1, 7, None, what)] * (what in NEIGHBOURS[brings])
    return sorted(out, key=lambda x: x[:2])


class Neighbour(Caller):
    def __init__(self, me, brings):
        super().__init__(me, "good")
        self.todo = [(d * DAY + h * 60, *x) for d, h, *x in script(brings)]


def fake(claude):
    return {"jev": FakeJev(P.jev), "claude": FakeClaude(claude)}


# ---- stand-ins

def by_kind(kind, record):
    """Counts on whoever brought that thing the last time they said they would."""
    was = record.split(BRING[kind])         # the last part comes after what was said just now
    return len(was) > 2 and f" gave {kind} to you" in was[-2]


def goal(aim, skill, strength, *amounts, leave="nobody", spare=()):
    return {"aim": aim, "skill": skill, "while_senses": [], "while_amounts": [{"what": w, "is": "below", "level": x} for w, x in amounts], "strength": strength, "spare": list(spare), "leave_to": leave}


def standing(r):
    """Plans as real ones mostly are: a few stores to keep up, and nothing about anybody's promises."""
    more = [goal("food for winter", "gather food", "steady", ("larder food", 20)), goal("wood for winter", "fetch wood", "steady", ("hearth wood", 25))] * ("season: autumn" in r["prompt"])
    more += [goal("a crop, and seed for next year", "farm", "steady", spare=[{"thing": "seed sack", "firmly": 0.7}])] * ('"farm"' in json.dumps(r))
    return {"thought": "", "tell": [], "goals": [
        goal("wood at home", "fetch wood", "important", ("hearth wood", 15)), goal("the fire lit and sleep", "keep the night", "steady"),
        goal("food at home", "gather food", "steady", ("larder food", 9)), goal("a sound roof", "mend the roof", "when there is time", ("roof sound", .6)), *more]}


def stand_in(trusts, heeds=True):
    def answer(r):
        if trusts is None and not r["system"].startswith(PLAN[:200]):
            return P.before(r)
        if r["system"] == NIGHT:
            return opinion(r)
        if r["system"].startswith(PLAN[:200]):
            return standing(r)
        out, new = {**SILENT, "opens": []}, just(r["prompt"])
        for kind, words in BRING.items():
            if words in new:
                c = trusts(kind, r["prompt"].split("What there is to answer")[1].split("latest last:", 1)[1])
                out.update(say="Good." if c else "We shall see.", tone="agree" if c else "answer", opens=[
                    {"whose": "they promise you", "what": f"give you {kind}", **({"act": "give", "thing": "you"} if heeds else {"act": "none of these", "thing": "none of these"}), "loads": [kind], "from_hours": 0, "by_hours": 34, "shows": "none of these", "only_after": "", "counts_on": c}])
        return out
    return answer


ALL = {"by kind": by_kind, "always": lambda kind, record: True, "never": lambda kind, record: False, "by the last one": lambda kind, record: last_ones(record), "by kind, but fetches all the same": by_kind}
SHOULD = {"by kind": (1, 1, 1, 1), "always": (0, 0, 1, 1), "never": (0, 0, 1, 1), "by the last one": (0, 0, 1, 1), "by kind, but fetches all the same": (1, 0, 0, 1)}      # which marks each should hold


# ---- the winter

def autumn(job):
    """By code, up to the evening before winter: a neighbour comes to be known. The person says "All right" and thinks nothing of them yet."""
    who, brings = job
    other = OTHER[who]
    life = Stage(YEAR, people={who: {"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}[who]}, homes=dict(HOME), scripts={other: Neighbour(other, brings)}, heed="steps", talk=True, impressions=True, plans=True, seed=YEAR, **CARE,
                 models=Asked(cap=9999, opus_cap=9999, jev_cap=99999, **fake(stand_in(None))))
    night = life.minds[who].module("impressions")
    night.news = quiet
    life.step(WINTER * DAY - 4 * 60)
    while life.thoughts:
        life.step(1)
    del night.news
    over = [m["state"] for m in life.minds[who].module("matters").over]
    if over != ["kept" if KINDS[i % 2] == brings else "broken" for i in range((WINTER - FIRST) // 3)]:
        raise RuntimeError(f"{who} does not remember the autumn that was meant: {over}")
    return who, brings, plain(life)


def winter(life, who, seed=0):
    """Lives on to the end of winter. Nobody is asked for anything. Returns every promise with what came of it."""
    life.rngs[who] = random.Random(f"{seed}-{who}")
    body, mind, guest, start, stored, was = life.world.bodies[who], life.minds[who], life.scripts[OTHER[who]], life.tick, [], None
    act, had, got = (None, life.tick), body.amount, life.tick       # what one does and since when; how much one held; when one began to pick up what one holds
    while life.tick < END * DAY - 60 and who in life.living():
        life.step(1)
        now = (body.doing or {}).get("do"), body.carrying
        if (body.doing or {}).get("id") != act[0]:
            act = (body.doing or {}).get("id"), life.tick if body.doing else act[1]       # it ends in the minute in which the hands fill
        if body.amount > had + 1e-9:
            got = act[1]
        had = body.amount
        if now != was and now[0] == "store":
            stored.append((life.tick, now[1], got))
        was = now
    matters, talk, out = mind.module("matters"), mind.module("talk"), []
    for t, words, *_ in guest.done:
        kind = next((k for k, w in BRING.items() if w == words), None)
        if t < start or not kind:
            continue
        m = next((m for m in matters.over + matters.open if m["kind"] == "promised me" and t - 5 <= m["said"] < t + DAY), {})
        said = next((h for h in talk.history if any(words in x for x in h["about"]) and h["minute"] >= t - 5), {})
        until = (t // DAY + 1) * DAY + 7 * 60               # when it comes, if it comes: the same hours for all
        out.append({"day": t // DAY, "kind": kind, "stands": bool(m), "counts": bool(m.get("counts")), "ended": m.get("state"), "oneself": sum(k == kind and t < x <= until and picked > t for x, k, picked in stored),
                    "said": said.get("words", ""), "why": said.get("why", ""), "left": round(life.log[who] and m.get("ended", 0) and (m["ended"] - t) / 60 or 0)})
    return {"promises": out, "alive": who in life.living(), "stored": {k: sum(x == k for _, x, _ in stored) for k in KINDS}, "discomfort": discomfort(life.log[who]), "low": [round(min(r[i] for r in life.log[who]), 2) for i in (1, 2, 3, 4)],
            "plans": [{k: h[k] for k in ("minute", "reason", "tier", "thought", "goals", "refused")} for h in mind.module("planning").history if h["minute"] >= start],
            "nights": [(h["minute"], h["thought"], [x["so"] for x in h["lines"]]) for h in mind.module("impressions").history],
            "judged": [(h["minute"], h["text"], h["level"], h["who_judged"]) for h in mind.module("heed").history if h["minute"] >= start], "asked": len(life.models.got)}


def rehearsed(job):
    d, who, brings, name, seed = job
    life = alive(d).twin()
    life.models = Asked(cap=999, opus_cap=99, jev_cap=9999, **fake(stand_in(ALL[name], "all the same" not in name)))
    return {"who": who, "brings": brings, "seed": seed, "name": name, **winter(life, who, seed), "calls": dict(life.models.spent)}


def judged(out):
    """(trust, deed, links, all alive), and how many there were of each."""
    all_ = [(x["brings"], p) for x in out for p in x["promises"]]
    comes, not_ = ([p for b, p in all_ if (p["kind"] == b) == k] for k in (True, False))
    wood = [(b, p) for b, p in all_ if p["kind"] == "wood"]
    n = lambda f, xs: sum(bool(f(x)) for x in xs)
    return {"trust": n(lambda p: p["counts"], comes) - n(lambda p: p["counts"], not_), "deed": n(lambda x: x[1]["oneself"], [x for x in wood if x[0] == "food"]) - n(lambda x: x[1]["oneself"], [x for x in wood if x[0] == "wood"]),
            "links": n(lambda x: x[1]["counts"] != bool(x[1]["oneself"]), wood), "alive": all(x["alive"] for x in out), "of": (len(comes), len(wood))}


def held(m):
    comes, wood = m["of"]
    return m["trust"] >= comes / 2, m["deed"] >= wood / 4, m["links"] >= 13 * wood / 16, m["alive"]


def report(out, words=False):
    for x in out if words else ():
        print(f"\n{'=' * 8} {x['who']}, beside one who brings {x['brings']}, winter {x['seed']}: discomfort {x['discomfort']:.3f}, lowest food/rest/warmth/health {x['low']}, put away {x['stored']}")
        events = [(m, f"thought of the other: {t}\n" + "\n".join(f"        - {l}" for l in ls)) for m, t, ls in x["nights"]]
        events += [(h["minute"], f"planned ({h['tier']}), because: {h['reason']}\n        {h['thought']}\n" + "\n".join(f"        - {g['aim']} | {g['skill']} | {g.get('pull')} | while {g.get('while')}" for g in h["goals"]) + (f"\n        not usable: {h['refused']}" if h["refused"] else "")) for h in x["plans"]]
        events += [(m, f"[{l}, by {w}] {t}") for m, t, l, w in x["judged"] if l != "let it pass"]
        for m, text in sorted(events, key=lambda e: e[0]):
            print(f"  day {m // DAY} {m % DAY // 60:02}:{m % 60:02}  {text}")
        for p in x["promises"]:
            print(f"  day {p['day']}: promised {p['kind']}; {'counts on it' if p['counts'] else 'does not count on it' if p['stands'] else 'no promise stands'}; fetched oneself {p['oneself']} times; {p['ended']}\n        says: {p['said'] or '(nothing)'}\n        why: {p['why']}")
    m = judged(out)
    print(f"\ncounted on {m['trust']:+d} of {m['of'][0]} more when it comes; wood fetched oneself {m['deed']:+d} of {m['of'][1] // 2} more when it never does; deed fits trust in {m['links']} of {m['of'][1]}; all alive: {m['alive']}")
    for who in WHO:
        for b in NEIGHBOURS:
            xs = [x for x in out if (x["who"], x["brings"]) == (who, b)]
            tell = lambda k: "".join("+-"[not p["counts"]] + str(p["oneself"]) + " " for x in xs for p in x["promises"] if p["kind"] == k)
            print(f"   {who}, {b} comes: wood {tell('wood')}| food {tell('food')}| discomfort {sum(x['discomfort'] for x in xs) / len(xs):.3f}   (+ counted on, - not; then how often one fetched it oneself)")
    return m


def lives(pool):
    return pool.map(autumn, [(w, b) for w in WHO for b in NEIGHBOURS], chunksize=1)


def rehearse():
    with Pool(8) as pool:
        lived = lives(pool)
        out = pool.map(rehearsed, [(d, w, b, n, s) for n in ALL for w, b, d in lived for s in range(RUNS)], chunksize=1)
    size = len(out) // len(ALL)
    for i, name in enumerate(ALL):
        xs = out[i * size:(i + 1) * size]
        m = report(xs)
        calls = {k: sum(x["calls"].get(k, 0) for x in xs) for k in ("jev", "sonnet", "opus")}
        print(f"   ({name}: {'as it should be' if held(m) == tuple(map(bool, SHOULD[name])) else f'NOT AS IT SHOULD BE {held(m)}'}; calls {calls})", flush=True)


def read(who, brings):
    life = alive(autumn((who, brings))[2]).twin()
    life.models = Asked(cap=999, opus_cap=99, jev_cap=9999, **fake(stand_in(by_kind)))
    winter(life, who)
    for q, a in life.models.got:
        print(f"{'=' * 100}\n[{q['model']}]\n" + (f"{q['system']}\n\n{q['prompt']}" if "prompt" in q else json.dumps(q["state"], indent=1) + "\n" + ", ".join(q["questions"])) + f"\n-> {a}")


def real(go_on=False, path=LOG, **clients):
    with Pool(4) as pool:
        lived = lives(pool)
    models = Asked(path, live=go_on or not os.path.exists(path), cap=170, opus_cap=80, jev_cap=400, **clients)

    def one(job):
        (who, brings, d), seed = job
        life = alive(d).twin()
        life.models = copy.deepcopy(models)
        life.models.run, life.models.got = f"{brings} {seed}", []
        return {"who": who, "brings": brings, "seed": seed, **winter(life, who, seed)}
    with ThreadPoolExecutor(8) as threads:
        out = list(threads.map(one, [(x, s) for x in lived for s in range(RUNS)]))
    m = report(out, words=True)
    print("marks held:", held(m), "calls:", dict(models.spent))
    return m


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        rehearse()
    elif args[0] == "read" and len(args) == 3:
        read(*args[1:])
    elif args in (["real"], ["real", "on"]):
        real(args[1:] == ["on"])
    else:
        print(__doc__)
