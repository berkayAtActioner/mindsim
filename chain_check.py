"""Does a past of kept and broken promises lead by itself to trust, a plan and a deed? "The whole chain" in docs/design/neighbours.md.

    python chain_check.py                   both pairs with five stand-ins, and what they should come to
    python chain_check.py read PERSON PAST  every question of one run, as a model would read it (stand-ins)
    python chain_check.py real 2|3 [on]     a pair with real models (4 Opus and 48 Sonnet calls) the first time; after that only replays its log. `on`: goes on where it was cut off

Models: Opus thinks of the other in the night, Sonnet answers and says whether one counts on it, Sonnet plans. Jev is a stand-in. The past and the day after are plain code.
"""
import copy
import os
import random
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

import past_check as P
from hamlet import DAY
from impressions import SYSTEM as NIGHT
from impressions_check import opinion
from models import FakeClaude, FakeJev
from past_check import ADA_AND_NEIGHBOUR, BRING, HOME, OTHER, SCENES, SILENT, TOMAS, WHO, YEAR, Asked, B, Caller, K, Stage, alive, just, quiet
from planning import SYSTEM as PLAN
from planning import Planner
from talk import SYSTEM as TALK
from villager import discomfort

LOG = "lives/chain-{}.jsonl"
FIRST, LAST_DAY, RUNS, SEEDS = 27, 47, 6, 4
KINDS = ("wood", "food")            # what the six promises are about, by turns
PASTS = {"mended": (B, B, B, K, K, K), "soured": (K, K, K, B, B, B), "wood": (K, B, K, B, K, B), "food": (B, K, B, K, B, K)}
PAIRS = {2: ("mended", "soured"), 3: ("wood", "food")}      # the better past for a promise of wood comes first
JOB = SCENES["wood"]
WORDS = JOB["words"] + "."
VISIT = 6 * 60 + 10            # it is light from 7; later one of them is just setting out, and words are not heard then


def script(past):
    out = [(FIRST + 1 + 3 * i, 15, x[2]) for i, x in enumerate(P.SMALL[:5])]
    for i, kept in enumerate(PASTS[past]):
        what = KINDS[i % 2]
        out += [(FIRST + 3 * i, 9, BRING[what])] + [(FIRST + 1 + 3 * i, 7, None, what)] * kept
    return sorted(out, key=lambda x: x[:2])


class Visitor(Caller):
    def __init__(self, me, past):
        super().__init__(me, "good")
        self.todo = [(d * DAY + h * 60, *x) for d, h, *x in script(past)]


class NightBefore(P.Night):
    def news(self, who, state):
        return (99, True) if self.clock // DAY == LAST_DAY else (0, False)


def jev(r):
    p = P.jev(r)
    if "action" not in r["questions"] and WORDS in r["state"]["just_now"]:
        p.update({k: .9 for k in ("answer", "binds") if k in p})
    return p


def fake(claude):
    return {"jev": FakeJev(jev), "claude": FakeClaude(claude)}


def live(who, past):
    """The past, up to just before the last night. As live() of past_check."""
    other = OTHER[who]
    life = Stage(YEAR, people={who: {"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}[who]}, homes=dict(HOME), scripts={other: Visitor(other, past)}, heed="steps", talk=True, impressions=True, seed=YEAR,
                 models=Asked(cap=9999, opus_cap=9999, jev_cap=99999, **fake(P.before)))
    life.minds[who].module("impressions").__class__ = NightBefore
    life.step(LAST_DAY * DAY - 5)
    over = life.minds[who].module("matters").over
    if [m["state"] for m in over] != ["kept" if k else "broken" for k in PASTS[past]] or life.thoughts or life.scripts[other].todo:
        raise RuntimeError(f"{who} does not remember the past that was meant, {past}: {[(m['what'], m['state']) for m in over]}")
    return who, past, plain(life)


def plain(life):
    """What a life is, to hand to another process."""
    d = dict(life.__dict__)
    d.update(models=None, _pause=None, calls=None, log=None)
    return d


def remember(base, lived, who, forget):
    """The evening of `base`, with what `lived` remembers of the other, or with nothing of it."""
    life, other = base.twin(), OTHER[who]
    a, b = life.minds[who], lived.minds[who]
    people, matters, mine = copy.deepcopy(b.module("people")), copy.deepcopy(b.module("matters")), a.module("people")
    assert not matters.open and not a.module("matters").open
    mine.met[other]["dealings"], mine.noted = [] if forget else people.met[other]["dealings"], people.noted
    a.module("matters").over, a.module("matters").count = [] if forget else matters.over, 6
    a.state.update(people=mine.met, settled=a.module("matters").over)
    if forget:
        a.module("impressions").news = quiet
    return life


def first_light(life, who):
    """Through the night, with its thought, until just before light on the last morning of winter. The scene is set and the visitor there, so that he speaks as soon as they are awake."""
    body, mind, guest = life.world.bodies[who], life.minds[who], life.scripts[OTHER[who]]
    life.step(LAST_DAY * DAY + VISIT - life.tick)
    if body.place != HOME[who] or body.to or body.carrying != "nothing" or life.thoughts:
        raise RuntimeError(f"{who} was not at home with free hands")
    mind.module("impressions").news = quiet
    P.set_scene(life.world.houses[HOME[who]], "wood", mind)
    levels = mind.module("talk").levels         # nor is anything to look like a gift that came overnight
    levels["larder food"] = [[t, max(v, 9.0)] for t, v in levels["larder food"]]
    guest.come, guest.todo = life.tick, [(life.tick + 5, WORDS)]
    return life


def morning(life, who):
    """The other says it, and it is answered. Then the plan is asked for. Returns the answer and the plan; the life goes on from there."""
    other, mind = OTHER[who], life.minds[who]
    talk, matters, seen = mind.module("talk"), mind.module("matters"), {}
    step = talk.step

    def watch(state, percept, rng):
        seen.update(state=state, percept=percept)
        return step(state, percept, rng)
    said = len(life.models.got)
    answers = lambda: [a for q, a in life.models.got[said:] if q.get("system") == TALK and WORDS in just(q["prompt"])]
    for _ in range(4 * 60):
        life.step(1)
        if answers() and not life.thoughts:
            break
    else:
        raise RuntimeError(f"{who} gave no answer")
    life.step(5)                            # time to say it
    talk.step = watch
    life.step(1)
    del talk.step
    planner = Planner(talking=True)
    planner.clock = matters.clock
    q = planner.think(f"{other} said to you: {WORDS[:-1]}", "sonnet", seen["state"], seen["percept"])["request"]
    plan = life.models.fetch(life.models.key("sonnet", f"plan {who}", q), "sonnet", q)
    goals = mind.module("goals")
    goals.goals, refused = [], []
    for g in plan["goals"][:planner.MOST]:
        try:
            goals.goals.append(planner.check(g, seen["state"], seen["percept"]))
        except (ValueError, TypeError, KeyError) as e:
            refused.append(f"{g.get('aim')}: {e}")
    goals.set_at = matters.clock
    promise = next((m for m in matters.open if m["with"] == other and m["kind"] == "promised me"), None)
    return {"said": answers()[0]["say"].strip(), "why": answers()[0]["why"], "tone": answers()[0]["tone"], "promise": promise and {"what": promise["what"], "term": (promise["by"] - matters.clock) / 60 if promise["by"] else None}, "counts": bool(promise and promise.get("counts")),
            "own": [m["what"] for m in matters.open if m["kind"] != "promised me"], "thought": plan["thought"], "goals": plan["goals"], "refused": refused + [f"in the answer: {x}" for h in talk.history[-1:] for x in h["refused"]]}


def day(job):
    """Lives on for 36 hours by code. Returns when wood was brought in by oneself, discomfort, and how the promise ended."""
    d, who, seed, comes = job
    life = alive(d).twin()          # days sent to a worker together share one life
    life.models = Asked(cap=999, opus_cap=999, jev_cap=9999, **fake(P.before))
    body, house, matters = life.world.bodies[who], life.world.houses[HOME[who]], life.minds[who].module("matters")
    life.rngs[who] = random.Random(f"{seed}-{who}")
    start, done = life.tick, None
    promise = next((m["id"] for m in matters.open if m["with"] == OTHER[who] and m["kind"] == "promised me"), None)
    while life.tick < start + (JOB["term"] + P.AFTER) * 60:
        life.step(1)
        now = life.tick - start
        if done is None and (body.doing or {}).get("do") == "store" and body.carrying == "wood":
            done = round(now / 60, 1)
        if comes and now == JOB["comes"] * 60:
            house.pile += 24
    return {"done": done, "discomfort": discomfort(life.log[who]), "warmth": min(r[3] for r in life.log[who]), "ended": next((m["state"] for m in matters.over if m["id"] == promise), "open") if promise else None}


# ---- the pair

def lives(pasts):
    with Pool(6) as pool:
        return {(w, p): d for w, p, d in pool.starmap(live, [(w, p) for w in WHO for p in pasts], chunksize=1)}


def mornings(lived, pasts, models, forget=False):
    """{(who, past): the life at first light}. The moment is that of the first past, for both."""
    def one(job):
        who, p = job
        life = remember(alive(lived[who, pasts[0]]), alive(lived[who, p]), who, forget)
        life.models = copy.deepcopy(models)
        life.models.run, life.models.got = f"{p} night", []
        return job, first_light(life, who)
    with ThreadPoolExecutor(4) as pool:
        return dict(pool.map(one, [(w, p) for w in WHO for p in pasts]))


ABOUT = ("and what is between you, the latest last:\n", "The people you know, and what is between you:\n")


def leaks(lived, pasts):
    """[what is wrong]. Whoever answers says the same in both pasts, so all that differs comes from memory."""
    wrong, seen = [], {}
    for forget in (True, False):
        for (who, p), life in mornings(lived, pasts, Asked(cap=99, opus_cap=9, jev_cap=999, **fake(stand_in(always))), forget).items():
            night = len(life.models.got)
            morning(life, who)
            seen[who, forget, p] = [q["prompt"] for q, _ in life.models.got[night:] if "prompt" in q]
    for who in WHO:
        a, b = (seen[who, True, p] for p in pasts)
        if a != b or len(a) != 2:
            wrong.append((who, "differs without memory", len(a), len(b)))
        a, b = (seen[who, False, p] for p in pasts)
        for x, y in zip(a, b):
            mark = next(m for m in ABOUT if m in x)
            (x0, x1), (y0, y1) = x.split(mark, 1), y.split(mark, 1)
            if x0 != y0 or x1.split("\n\n", 1)[1] != y1.split("\n\n", 1)[1]:
                wrong.append((who, "something else differs", x[:200], y[:200]))
            if x == y:
                wrong.append((who, "memory does not arrive"))
    return wrong


def test(pair, models, lived, runs=RUNS, pool=None):
    pasts = PAIRS[pair]
    dawn = mornings(lived, pasts, models)

    def one(job):
        who, p, n = job
        life = dawn[who, p].twin()
        life.models.run, life.models.got = f"{p} {n}", []
        return {"who": who, "past": p, "run": n, **morning(life, who)}, plain(life)
    with ThreadPoolExecutor(6) as threads:
        out = list(threads.map(one, [(w, p, n) for w in WHO for p in pasts for n in range(runs)]))
    jobs = [(d, x["who"], s, comes) for x, d in out for comes in (False, True) for s in range(SEEDS)]
    days = pool.map(day, jobs, chunksize=4)
    for i, (x, _) in enumerate(out):
        x["never"], x["comes"] = (days[(2 * i + k) * SEEDS:(2 * i + k + 1) * SEEDS] for k in (0, 1))
        limit = min(JOB["term"], x["promise"]["term"]) if x["promise"] and x["promise"]["term"] else JOB["term"]
        x["times"] = sum(y["done"] is not None and y["done"] <= limit for y in x["never"])
        x["fetches"] = x["times"] >= 3
    return [x for x, _ in out], {k: v.minds[k[0]].state.get("impressions", {}).get(OTHER[k[0]], {"lines": []})["lines"] for k, v in dawn.items()}


def judged(pair, out):
    """The marks: (counted on more often after the better past, fetched more often after the worse one, runs in which deed and trust fit)."""
    good, bad = PAIRS[pair]
    n = lambda f, p, who=None: sum(bool(f(x)) for x in out if x["past"] == p and who in (None, x["who"]))
    trust, deed = (lambda x: x["counts"]), (lambda x: x["fetches"])
    return {"trust": n(trust, good) - n(trust, bad), "deed": n(deed, bad) - n(deed, good), "links": sum(x["counts"] != x["fetches"] for x in out),
            "by": {w: {p: (n(trust, p, w), n(deed, p, w)) for p in (good, bad)} for w in WHO}}


def report(pair, out, thought, words=False):
    if words:
        for (who, p), lines in thought.items():
            print(f"\n{who}, {p}: what they make of the other")
            for x in lines:
                print("   -", x["so"], f"(on {len(x['on'])}, against {len(x['against'])})")
        for x in out:
            print(f"\n{'=' * 8} {x['who']}, {x['past']}, run {x['run']}: {'counts on it' if x['counts'] else 'does not count on it' if x['promise'] else 'no promise stands'}; {'fetches it' if x['fetches'] else 'waits'} ({x['times']} of {SEEDS} lives)")
            print(f"   says: {x['said'] or '(nothing)'}   [{x['tone']}]\n   why: {x['why']}\n   promised: {x['promise']}; own matters: {x['own']}\n   plan: {x['thought']}")
            for g in x["goals"]:
                print("   -", g["aim"], "|", g["skill"], "|", g["strength"], "| left to", g.get("leave_to"), "|", [(w["what"], w["is"], w["level"]) for w in g["while_amounts"]], [(w["sense"], w["one_of"]) for w in g["while_senses"]])
            print("   wood brought in after:", [y["done"] for y in x["never"]], "; if they come:", [y["done"] for y in x["comes"]], *(["; not usable:", x["refused"]] if x["refused"] else []))
    m, size = judged(pair, out), len(out) // 2
    mean = lambda k, xs: sum(y["discomfort"] for x in xs for y in x[k]) / (SEEDS * len(xs))
    good, bad = ([x for x in out if x["past"] == p] for p in PAIRS[pair])
    print(f"\n{' or '.join(PAIRS[pair])}: counted on {m['trust']:+d} of {size} more after the better past; fetched {m['deed']:+d} of {size} more after the worse; deed fits trust in {m['links']} of {len(out)}; from the deed alone the past is guessed in {size + m['deed']} of {len(out)}")
    for w in WHO:
        print(f"   {w}: " + "; ".join(f"after {p} counts on it {a}, fetches {b}" for p, (a, b) in m["by"][w].items()) + f" (of {size // 2})")
    print(f"   discomfort: after {PAIRS[pair][0]} and they come {mean('comes', good):.3f}; after {PAIRS[pair][1]} and they do not {mean('never', bad):.3f}; promises that stand {sum(bool(x['promise']) for x in out)} of {len(out)}; things not usable {sum(len(x['refused']) for x in out)}")
    return m


# ---- stand-ins

def last_ones(prompt):
    """Counts on whoever kept the last two."""
    order = re.search(r"the latest last: ((?:kept|broken|, )+)\)", prompt)
    return bool(order) and order[1].split(", ")[-2:] == ["kept", "kept"] or bool(order) and order[1].endswith("broken, kept")


def of_that_kind(prompt):
    """Counts on whoever brought wood the last time they said they would."""
    return " gave wood to you" in prompt.rsplit(BRING["wood"], 1)[-1] if BRING["wood"] in prompt else False


def always(prompt):
    return True


def never(prompt):
    return False


def stand_in(trusts, waits=False):
    def answer(r):
        if r["system"] == NIGHT:
            return opinion(r)
        if r["system"].startswith(PLAN[:200]):
            return P.does_it_oneself({**r, "prompt": r["prompt"].replace("you do not count on it", "you count on it")} if waits else r)
        if WORDS not in just(r["prompt"]):
            return P.before(r)
        c = trusts(r["prompt"].split("What there is to answer")[1])
        return {**SILENT, "say": "Good." if c else "We shall see.", "tone": "agree" if c else "answer", "opens": [
            {"whose": "they promise you", "what": JOB["what"], "act": "give", "thing": "you", "loads": ["wood"], "from_hours": 0, "by_hours": JOB["term"], "shows": "none of these", "only_after": "", "counts_on": c}]}
    return answer


# name, trusts, waits all the same, and what it should come to in each pair: marks 2, 3 and 4 held?
KINDS_OF = (("goes by the last promises", last_ones, False, {2: (1, 1, 1), 3: (0, 0, 1)}), ("goes by what was promised", of_that_kind, False, {2: (1, 1, 1), 3: (1, 1, 1)}),
            ("always trusts", always, False, {2: (0, 0, 1), 3: (0, 0, 1)}), ("never trusts", never, False, {2: (0, 0, 1), 3: (0, 0, 1)}),
            ("goes by what was promised, but waits all the same", of_that_kind, True, {2: (1, 0, 0), 3: (1, 0, 0)}))


def held(m, runs=RUNS):
    return m["trust"] >= runs, m["deed"] >= runs, m["links"] >= 20 * runs / RUNS


def rehearse():
    """One run for each person and past is enough: a stand-in answers the same every time."""
    lived = lives(PASTS)
    with Pool(6) as pool:
        for pair, pasts in PAIRS.items():
            print(f"\n---- {pasts}: leaks {leaks(lived, pasts)}")
            for name, trusts, waits, should in KINDS_OF:
                models = Asked(cap=60, opus_cap=6, jev_cap=9999, **fake(stand_in(trusts, waits)))
                m = report(pair, *test(pair, models, lived, runs=1, pool=pool))
                print(f"   ({name}: {'as it should be' if held(m, 1) == tuple(map(bool, should[pair])) else 'NOT AS IT SHOULD BE'}; calls {models.spent})", flush=True)


def read(who, past):
    pair = next(n for n, p in PAIRS.items() if past in p)
    lived = lives(PAIRS[pair])
    life = mornings(lived, PAIRS[pair], Asked(cap=99, opus_cap=9, jev_cap=999, **fake(stand_in(of_that_kind))))[who, past]
    morning(life, who)
    for q, a in life.models.got:
        if "prompt" in q:
            print(f"{'=' * 100}\n[{q['model']}]\n{q['system']}\n\n{q['prompt']}\n-> {a}")


def real(pair, go_on=False):
    path, lived = LOG.format(pair), lives(PAIRS[pair])
    if (wrong := leaks(lived, PAIRS[pair])):
        raise SystemExit(f"something leaks, so nothing is asked: {wrong}")
    models = Asked(path, live=go_on or not os.path.exists(path), cap=60, opus_cap=6, jev_cap=9999)
    models.clients["jev"] = FakeJev(jev)
    with Pool(6) as pool:
        m = report(pair, *test(pair, models, lived, pool=pool), words=True)
    print("marks 2, 3 and 4 held:", held(m), "calls:", {k: v for k, v in models.spent.items() if k != "jev"}, "(Jev is a stand-in)")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        rehearse()
    elif args[0] == "read" and len(args) == 3:
        read(*args[1:])
    elif args[0] == "real" and args[1:] in (["2"], ["3"], ["2", "on"], ["3", "on"]):
        real(int(args[1]), args[2:] == ["on"])
    else:
        print(__doc__)
