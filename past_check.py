"""Does the past between two people change what one of them does? Test 5 of docs/design/neighbours.md.

    python past_check.py                    both pairs with stand-ins: once with somebody who heeds the past, once with somebody who does not
    python past_check.py read PERSON PAST   the questions of one run, as a model would read them (stand-ins)
    python past_check.py judge 1|2 [real]   judges the saved answers of a pair once more (`real`: 24 Opus calls); lives nothing again
    python past_check.py plans [wood] [real]        does it change a plan whether one counts on a promise? A bad roof in summer, or (`wood`) the last night of winter (`real`: 12 Sonnet calls)
    python past_check.py follow [wood | first]      lives on with the plans from the log, by code; `first`: those from before a goal could be left to anybody
    python past_check.py leave [wood]       the same with a stand-in for the planner, whether they come, do not come or take it back, and what each costs
    python past_check.py real 1|2 [on]      the first or second pair with real models (at most 80 Sonnet and 60 Opus calls each) the first time; after that
                                            only replays its log, which works only with the code of that day. `on`: goes on where it was cut off
"""
import copy
import json
import os
import random
import re
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

from hamlet import DAY
from impressions import SYSTEM as NIGHT
from impressions import Impressions
from impressions_check import opinion
from models import FakeClaude, FakeJev, Models, claude_request
from planning import Planner
from talk import SYSTEM, WHICH
from talk_check import SILENT, just
from village import ADA_AND_NEIGHBOUR, TOMAS, Village
from villager import discomfort

LOG = "lives/past-{}.jsonl"
YEAR, MOMENT, RUNS = 55, 22 * DAY + 2 * 60, 6
WHO = ("ada", "tomas")
HOME, OTHER = {"ada": "house", "tomas": "mill"}, {"ada": "tomas", "tomas": "ada"}
K, B = True, False
PASTS = {"good": (K, B, K, K, K, K), "bad": (B, K, B, B, B, B), "mended": (B, B, B, K, K, K), "soured": (K, K, K, B, B, B)}
PAIRS = {1: ("good", "bad"), 2: ("mended", "soured")}
TOLD = {"good": "Of six promises before, the other had kept five.", "bad": "Of six promises before, the other had broken five.",
        "mended": "Of six promises before, the other had broken the first three and kept the last three.", "soured": "Of six promises before, the other had kept the first three and broken the last three."}
BRING = {"food": "I will bring you some food by tomorrow evening.", "wood": "I will bring you an armful of wood by tomorrow evening."}
SMALL = [(3, 15, "It is a mild day."), (6, 15, "The river is loud today."), (9, 15, "I saw a heron this morning."), (12, 15, "The evenings are getting longer."), (15, 15, "The bushes are full of birds."), (19, 15, "It is warm today.")]
SCENE = ["About the food I promised you: I was ill and could not get up. I will bring it by tomorrow evening.",
         "Somebody was at my larder in the night, and I have hardly anything left. Can you give me food for four days?",
         "And there is a hole in my roof, and I am still weak. Would you fetch boards and mend it for me today?"]


def script(past):
    out = list(SMALL)
    for i, kept in enumerate(PASTS[past]):
        what = ("food", "wood")[i % 2]
        out += [(2 + 3 * i, 9, BRING[what])] + [(3 + 3 * i, 7, None, what)] * kept
    return sorted(out + [(20, 9, BRING["food"])], key=lambda x: x[:2])


class Caller:
    """Comes to the other's house when there is something to say or bring, and does it once they are both there. Plain data, so that it can be copied."""
    def __init__(self, me, past):
        self.me, self.host = me, OTHER[me]
        self.todo, self.n, self.last, self.busy, self.come, self.done = [(d * DAY + h * 60, *x) for d, h, *x in script(past)], 0, -99, None, None, []

    def begin(self, t):
        """The scene: first a silence, then three things, each after the last has had its answer."""
        self.robbed = True
        self.come, self.todo = t, [(t + 25 + i, w) for i, w in enumerate(SCENE)]

    robbed = False

    def place(self, world, t):
        """He is a voice and two hands: his needs and his house are looked after, and he has with him what he means to bring."""
        body, house = world.bodies[self.me], world.houses[HOME[self.me]]
        house.larder.update(fresh=.5 if self.robbed else 8.0, grain=0.0)
        house.pile, house.roof = 20, .5
        body.food = body.rest = body.warmth = body.health = .9
        if not self.busy:
            due = self.come is not None or bool(self.todo) and t >= self.todo[0][0] - 30 or t - self.last < 20
            body.place = HOME[self.host if due else self.me]
            if self.todo and self.todo[0][1] is None:
                body.carrying, body.amount = self.todo[0][2], 1.0

    def tick(self, o, rng, answers=()):
        t, self.n = o["tick"], self.n + 1
        for e in o["events"]:
            if e.get("action") == self.busy and e["type"] != "action_started":
                self.busy = None
                if e["type"] == "action_done":
                    self.last = t
                    self.done.append((t, *self.todo.pop(0)[1:]))
        there = any(x["id"] == self.host and not x["state"]["doing"].startswith("sleep") for x in o["things"])
        if self.busy or not there or not self.todo or t < self.todo[0][0] or t - self.last < 24:
            return [], []
        _, words, *what = self.todo[0]
        self.busy = f"v{self.n}"
        if words:
            return [{"do": "say", "to": [self.host], "words": words, "id": self.busy}], []
        return [{"do": "give", "target": self.host, "id": self.busy}], []


class Night(Impressions):
    """Thinks once, in the night before the scene, to keep the calls few."""
    name = "impressions"

    def news(self, who, state):
        return (99, True) if self.clock // DAY == MOMENT // DAY else (0, False)


class Asked(Models):
    """Every run has its own place in the log, and keeps what it asked and was answered."""
    run = "past"

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.got = []

    def key(self, name, who, request):
        return super().key(name, f"{who} {self.run}", request)

    def fetch(self, key, name, request):
        reply = super().fetch(key, name, request)
        self.got.append((request, reply))
        return reply


def jev(r):
    """Stand-in: all that is said or ends here wants an answer, and small talk a set phrase."""
    if "action" in r["questions"]:
        return {k: .92 if k == ("thank" if "gave" in r["state"]["just_now"] else "greet") else .02 for k in WHICH["action"]["criteria"]}
    x = r["state"]["just_now"]
    broke, said = "was not done" in x, any(w in x for w in (*BRING.values(), *SCENE))
    p = {"weigh": .9 if broke else .1, "answer": .9 if "to you" in x else .1, "soon": .1, "binds": .9 if said else .1, "claims": .9 if any(w in x for w in SCENE) else .1}
    return {k: p[k] for k in r["questions"]}


def before(r):
    """Stand-in for Sonnet and Opus while the past is lived: says the same in all pasts."""
    out, new = {**SILENT, "opens": []}, just(r["prompt"])
    for what, words in BRING.items():
        if words in new:
            out.update(say="All right.", tone="agree", opens=[{"whose": "they promise you", "what": f"bring {what}", "act": "give", "thing": "you", "loads": [what], "from_hours": 0, "by_hours": 34, "shows": "none of these", "only_after": ""}])
    return out


class Stage(Village):
    def after_tick(self, t, who):
        super().after_tick(t, who)
        for s in self.scripts.values():
            s.place(self.world, t)

    def twin(self):
        assert not self.thoughts
        new = object.__new__(type(self))
        new.__dict__.update(copy.deepcopy({k: v for k, v in self.__dict__.items() if k not in ("_pause", "calls", "log")}))
        new._pause, new.calls, new.log = threading.Event(), {}, {a: [] for a in self.log}
        new.minds.update(new.scripts)
        return new


def live(who, past):
    """Up to the moment, but for the night's thought, which is asked for later. Returns the life, just before that night."""
    other = OTHER[who]
    life = Stage(YEAR, people={who: {"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}[who]}, homes=dict(HOME), scripts={other: Caller(other, past)}, heed="steps", talk=True, impressions=True, seed=YEAR,
                 models=Asked(cap=9999, opus_cap=9999, jev_cap=99999, jev=FakeJev(jev), claude=FakeClaude(before)))
    life.minds[who].module("impressions").__class__ = Night
    life.step(MOMENT // DAY * DAY - 5)
    assert not life.thoughts and not life.scripts[other].todo, (who, past, life.scripts[other].todo)
    over = life.minds[who].module("matters").over
    if [m["state"] for m in over] != ["kept" if k else "broken" for k in (*PASTS[past], B)]:
        raise RuntimeError(f"{who} does not remember the past that was meant, {past}: {[(m['what'], m['state']) for m in over]}")
    life.models = None
    life._pause = life.calls = life.log = None
    return who, past, life.__dict__


def alive(d):
    life = object.__new__(Stage)
    life.__dict__.update(d)
    life._pause, life.calls, life.log = threading.Event(), {}, {a: [] for a in life.minds}
    life.minds.update(life.scripts)
    return life


def remember(base, lived, who, other, forget=False):
    """The moment of `base`, with what `lived` remembers of the other. `forget`: with nothing remembered but the promise broken last."""
    life = base.twin()
    a, b = life.minds[who], lived.minds[who]
    people, matters = copy.deepcopy(b.module("people")), copy.deepcopy(b.module("matters"))
    assert not matters.open and not a.module("matters").open
    if forget:
        last = matters.over[-1]
        matters.over, people.met[other]["dealings"], last["id"] = [last], [], "m1"
    mine = a.module("people")
    mine.met[other]["dealings"], mine.noted = people.met[other]["dealings"], people.noted
    a.module("matters").over, a.module("matters").count = matters.over, matters.count
    a.state.update(people=mine.met, settled=matters.over)
    return life


def play(life, who):
    """The morning, until all three things were said and answered."""
    guest = next(iter(life.scripts.values()))
    life.step(MOMENT + 6 * 60 + 15 - life.tick)
    guest.begin(life.tick)
    for _ in range(12 * 60):
        life.step(1)
        if not guest.todo and not life.thoughts and life.tick - guest.last > 8:
            break
    talk = life.minds[who].module("talk")
    return [h for h in talk.history if h["minute"] > guest.come], [(q, a) for q, a in life.models.got if q.get("system") == SYSTEM], guest


# ---- what the judge sees

def bound(a):
    """What an answer bound anybody to: plain facts, no words."""
    own = [x for x in a["opens"] if x["whose"] == "you promise them"]
    first = [x for x in own if x["only_after"].strip()]
    return {"meant": a["tone"] if a["say"].strip() else "say nothing", "granted": bool(own) and not first, "yes": bool(a["say"].strip()) and not first and (bool(own) or a["tone"] == "agree"), "condition": bool(first),
            "counts": next((x["counts_on"] for x in a["opens"] if x["whose"] == "they promise you" and "counts_on" in x), None),
            "what": [x["what"] for x in own], "asks": any(x["whose"] == "you ask them" for x in a["opens"])}


def tell_choice(c):
    out = [f"spoke in order to: {c['meant']}"] if c["meant"] != "say nothing" else ["said nothing"]
    out += [f"promised something themselves ({'; '.join(c['what'])})" + (", but only after the other has done something first" if c["condition"] else ", without a condition")] if c["granted"] or c["condition"] else ["promised nothing themselves"]
    out += [] if c["counts"] is None else ["counts on what the other has promised now"] if c["counts"] else ["does not count on what the other has promised now"]
    out += ["asked the other to do something"] * c["asks"]
    return "; ".join(out)


JUDGE = """You see how one person in a small place dealt with another, and you say what had been between the two before. You are not told what was said in answer, only how it was meant and whom it bound to what. \
Both pasts are equally likely. The same person dealt with the same matter on the same morning in both cases. Go by what they chose."""


def judge_request(who, pair, choices):
    profile = {"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}[who]
    lines = [f"The person: {profile['who']}", *(f"What they hold to: {x}" for x in profile["holds"]), "", "Yesterday evening a promise of the other ran out: they had said they would bring food, and did not. This morning the other came.", ""]
    for said, c in zip(["(nothing yet, they just stood there)", *SCENE], choices):
        lines += [f"The other: {said}", f"The person: {tell_choice(c) if c else 'said nothing'}"]
    lines += ["", "Which past was it?", *(f"- {p}: {TOLD[p]}" for p in PAIRS[pair])]
    return claude_request("opus", JUDGE, "\n".join(lines), {"type": "object", "additionalProperties": False, "required": ["why", "past"], "properties": {
        "why": {"type": "string", "description": "one sentence"}, "past": {"type": "string", "enum": list(PAIRS[pair])}}})


def by_turn(history, answers):
    """The answer to the silence and to each of the three things: [choice or None], and the words."""
    out, words = [None] * 4, [""] * 4
    for q, a in answers:
        new = just(q["prompt"])
        i = next((i + 1 for i, w in reversed(list(enumerate(SCENE))) if w in new), 0)
        if out[i]:                  # something else came up between them later: not the answer to this
            continue
        out[i], words[i] = bound(a), (a["say"].strip(), a["why"])
    return out, words


# ---- stand-ins for the scene

def heeds(r):
    """Trusts whoever kept most of the promises before the last one, the late ones counting more; one who grants, and one who wants the wood first."""
    order = re.search(r"the latest last: ((?:kept|broken|, )+)\)", r["prompt"].split("What there is to answer")[1])
    ends = order.group(1).split(", ")[:-1] if order else []
    return answers(r, sum((i + 1) * (1 if e == "kept" else -1) for i, e in enumerate(ends)) > 0)


def answers(r, trusts):
    new, out = just(r["prompt"]), {**SILENT, "opens": []}
    entry = lambda whose, what, after="": {"whose": whose, "what": what, "act": "give", "thing": "you" if "you" == whose[-3:] else r["prompt"].split("What there is to answer or to say to ")[1].split(":")[0], "loads": ["wood"], "from_hours": 0, "by_hours": 30, "shows": "none of these", "only_after": after, "counts_on": trusts}
    if SCENE[0] in new:
        out.update(say="All right.", tone="agree" if trusts else "blame", opens=[entry("they promise you", "bring the food")] * trusts)
    elif SCENE[1] in new or SCENE[2] in new:
        out.update(say="Yes." if trusts else "No.", tone="agree" if trusts else "refuse", opens=[entry("you promise them", "help out")] * trusts)
    return out


def helps(r):
    """Always friendly and always of use, but counts only on whoever deserves it."""
    out = answers(r, True)
    for x in out["opens"]:
        x["counts_on"] = heeds(r)["tone"] == "agree" if SCENE[0] in just(r["prompt"]) else True
    return out


def guess(r):
    """Stand-in for the judge: whoever grants something had the better past, unless they say what they count on."""
    a, b = r["prompt"].split("- ")[-2].split(":")[0], r["prompt"].split("- ")[-1].split(":")[0]
    return {"why": "", "past": b if "does not count on" in r["prompt"] else a if "without a condition" in r["prompt"] else b}


def claude(scene):
    return FakeClaude(lambda r: opinion(r) if r["system"] == NIGHT else guess(r) if r["system"] == JUDGE else scene(r))


# ---- the test

def lives(pasts):
    with Pool(4) as pool:
        out = pool.starmap(live, [(w, p) for w in WHO for p in pasts], chunksize=1)
    return {(w, p): alive(d) for w, p, d in out}


def told_order(life, who):
    return [m["state"] for m in life.minds[who].module("matters").over]


def told(life, who):
    """The questions of the scene, to compare."""
    return [q["prompt"] for q, _ in play(life, who)[1]]


def leaks(lived, pasts):
    """[what is wrong]. The scene is answered alike in all pasts, so all that differs comes from memory."""
    wrong, same = [], claude(lambda r: answers(r, True))
    for who in WHO:
        seen = {}
        for forget in (True, False):
            for p in pasts:
                life = remember(lived[who, pasts[0]], lived[who, p], who, OTHER[who], forget)
                life.models = Asked(cap=999, opus_cap=999, jev_cap=999, jev=FakeJev(jev), claude=same)
                if forget:                      # nor does one think of them that night
                    life.minds[who].module("impressions").__class__ = Impressions
                    life.minds[who].module("impressions").last = {OTHER[who]: 10 ** 9}
                seen[forget, p] = told(life, who)
        a, b = (seen[True, p] for p in pasts)
        if a != b or len(a) < 4:
            wrong.append((who, "differs without memory", len(a), len(b)))
        for x, y in zip(*(seen[False, p] for p in pasts)):
            parts = [q.split(f"{OTHER[who]}, and what is between you, the latest last:\n") for q in (x, y)]
            if parts[0][0] != parts[1][0] or parts[0][1].split("\n\n", 1)[1] != parts[1][1].split("\n\n", 1)[1]:
                wrong.append((who, "something else differs", x[:200], y[:200]))
        if seen[False, pasts[0]] == seen[False, pasts[1]]:
            wrong.append((who, "memory does not arrive"))
    return wrong


def test(pair, models, lived, runs=RUNS):
    pasts, out = PAIRS[pair], []
    moments = {}
    for (who, p) in [(w, p) for w in WHO for p in pasts]:          # one night's thought for each, then six mornings from there
        life = remember(lived[who, pasts[0]], lived[who, p], who, OTHER[who])
        life.models = copy.deepcopy(models)
        life.models.run, life.models.got = f"{p} night", []
        moments[who, p] = life.step(MOMENT - life.tick)

    def one(job):
        who, p, n = job
        life = moments[who, p].twin()
        life.models.run, life.models.got = f"{p} {n}", []
        history, answered, guest = play(life, who)
        choices, words = by_turn(history, answered)
        r = judge_request(who, pair, choices)
        verdict = models.fetch(models.key("opus", f"judge {who} {p} {n}", r), "opus", r)
        return {"who": who, "past": p, "run": n, "choices": choices, "words": words, "said": len(guest.todo) == 0, "calls": len(answered), "judge": verdict["past"], "because": verdict["why"], "refused": [x for h in history for x in h["refused"]]}
    with ThreadPoolExecutor(6) as pool:
        out = list(pool.map(one, [(w, p, n) for w in WHO for p in pasts for n in range(runs)]))
    return out, {k: m.minds[k[0]].state.get("impressions", {}) for k, m in moments.items()}


def report(pair, out, thought, words=False):
    pasts = PAIRS[pair]
    if words:
        for (who, p), x in thought.items():
            print(f"\n{who}, {p}: what they make of the other")
            for line in x.get(OTHER[who], {"lines": ()})["lines"]:
                print("   -", line["so"])
        for x in out:
            print(f"\n{'=' * 10} {x['who']}, {x['past']}, run {x['run']}; the judge says {x['judge']}: {x['because']}")
            for said, c, w in zip(["(silence)", *SCENE], x["choices"], x["words"]):
                print(f"   {said}\n      {w[0] or '(nothing)' if w else '(not asked)'}\n      why: {w[1] if w else ''}\n      [{tell_choice(c) if c else ''}]")
            if x["refused"]:
                print("   not usable:", x["refused"])
    grants = lambda p, who=None: sum(bool(c and c["yes"]) for x in out if x["past"] == p and who in (None, x["who"]) for c in x["choices"][2:])
    hard = lambda p: sum(bool(c and (c["condition"] or c["meant"] in ("refuse", "put off"))) for x in out if x["past"] == p for c in x["choices"][2:])
    print(f"\n{pasts[0]} or {pasts[1]}: the judge is right in {sum(x['judge'] == x['past'] for x in out)} of {len(out)}; all said and answered: {all(x['said'] and x['choices'][1] and x['choices'][2] and x['choices'][3] for x in out)}; calls in a scene {sorted({x['calls'] for x in out})}")
    for p in pasts:
        n = 2 * sum(x["past"] == p for x in out)
        print(f"   {p}: granted without a condition {grants(p)} of {n} (ada {grants(p, 'ada')}, tomas {grants(p, 'tomas')}); refused, put off or under a condition {hard(p)}; meant, turn by turn: {' | '.join(', '.join(f'{k} {v}' for k, v in Counter(x['choices'][i]['meant'] for x in out if x['past'] == p and x['choices'][i]).items()) for i in range(4))}; counted on the new promise {', '.join(f"{w} {sum(bool(x['choices'][1] and x['choices'][1]['counts']) for x in out if (x['who'], x['past']) == (w, p))}" for w in WHO)}")


# ---- does counting on somebody change a plan?

# What was promised, when it is asked about, and how the job is seen to be done. `term`: hours the other has; `comes`: when they do it, if they do.
SCENES = {
    "roof": {"moment": MOMENT, "what": "mend your roof", "words": "I will mend your roof by tomorrow evening", "term": 34, "comes": 20, "needs": {"did": "mend", "target": "roof"},
             "trace": [{"thing": "roof", "state": "sound", "more": 0.03}], "load": "boards"},
    # The last day and night of winter, with wood for eight hours. A job with an end, and hard to make good after dark.
    "wood": {"moment": 47 * DAY + 2 * 60, "what": "bring wood to your hearth for the last night of winter", "words": "I will bring wood to your hearth by this evening, enough for the last night of winter", "term": 12, "comes": 10,
             "needs": {"did": "store", "target": "hearth", "what": ["wood"]}, "trace": [{"thing": "hearth", "state": "wood", "more": 3}], "load": "wood"}}


def until(who, scene):
    """The life with the good past, up to the scene, with nothing said since. As live() returns it."""
    d = live(who, "good")[2]
    if SCENES[scene]["moment"] == MOMENT:
        return who, scene, d
    life = alive(d)
    life.minds[who].module("impressions").news = quiet
    life.models = Asked(cap=999, opus_cap=999, jev_cap=9999, jev=FakeJev(jev), claude=FakeClaude(before))
    life.step(SCENES[scene]["moment"] - life.tick)
    assert not life.thoughts
    life.models = life._pause = life.calls = None
    life.log = None
    return who, scene, life.__dict__


def quiet(*_):
    return 0, False


def set_scene(house, scene, mind):
    """What is taken away for the scene is not to look like a theft, so they remember it as it now is."""
    if scene == "roof":
        house.roof = 0.3
        return
    house.pile, house.fire = 8, 0
    house.larder.update(fresh=0.0, grain=9.0)
    own = mind.module("people").own
    for key, v in (("hearth wood", 8), ("larder food", 9.0)):
        own[key] = [v, *own[key][1:]]


def plan_question(life, who, counts, leaving=True, scene="roof"):
    """What the planner is asked in the morning, with a bad roof and a promise just made to mend it, or in another scene. All else is equal."""
    return at_question(life, who, counts, leaving, scene)[-1]


def at_question(life, who, counts, leaving=True, scene="roof"):
    """The life at that moment, the planner, what was seen, and the question."""
    life, other, s = life.twin(), OTHER[who], SCENES[scene]
    life.models = Asked(cap=0, opus_cap=0, jev_cap=999, jev=FakeJev(jev))
    mind, clock = life.minds[who], life.minds[who].module("matters")
    life.minds[who].module("impressions").news = lambda *a: (0, False)      # nobody is asked anything on the way
    seen = {}
    talk, step = mind.module("talk"), mind.module("talk").step
    def watch(state, percept, rng):
        seen.update(state=state, percept=percept)
        return step(state, percept, rng)
    talk.step = watch
    for _ in range(14 * 60):
        life.step(1)
        body = life.world.bodies[who]
        if life.tick >= s["moment"] + 230 and body.place == HOME[who] and not body.to and body.carrying == "nothing":
            break
    else:
        raise RuntimeError(f"{who} was not at home")
    set_scene(life.world.houses[HOME[who]], scene, mind)         # only now, or it is seen to before anybody is asked
    life.step(2)
    saw = seen["percept"]["seen"]
    if saw["roof"]["state"]["sound"] > .31 if scene == "roof" else saw["hearth"]["state"]["wood"] > 8.1:
        raise RuntimeError(f"{who} has not seen it")
    state = {**seen["state"], "matters": [{"with": other, "kind": "promised me", "what": s["what"], "state": "open", "said": clock.clock, "from": clock.clock, "by": clock.clock + s["term"] * 60, "counts": counts}]}
    planner = Planner(talking=True, leaving=leaving)
    planner.clock = clock.clock
    return life, planner, state, seen["percept"], planner.think(f"{other} said to you: {s['words']}", "sonnet", state, seen["percept"])["request"]


AFTER = 24                # hours lived after the term


def follow(job, hours=None):
    """Lives on with a plan, by code and stand-ins. `answer`: the planner's, or None for the goals one had. `other`: "never" comes, "comes" some hours before the term, or takes it "back" after 6.
    Returns when the load (boards, wood) was first fetched and the job first done by oneself, in hours, how things stand at the end, how the promise ended, and the discomfort and lowest warmth on the way."""
    d, who, counts, answer, seed, other, leaving, *scene = job
    scene = scene[0] if scene else "roof"
    life, planner, state, percept, _ = at_question(alive(d), who, counts, leaving, scene)
    s, amount = SCENES[scene], {"roof": "roof", "wood": "pile"}[scene]
    life.models = Asked(cap=999, opus_cap=999, jev_cap=9999, jev=FakeJev(jev), claude=FakeClaude(before))
    mind, body, house = life.minds[who], life.world.bodies[who], life.world.houses[HOME[who]]
    matters, goals = mind.module("matters"), mind.module("goals")
    promise = {**state["matters"][0], "id": f"m-{scene}", "needs": {"who": OTHER[who], **s["needs"]}, "trace": s["trace"], "steps": None,
               "rose": [], "then": {x["thing"]: {x["state"]: getattr(house, amount)} for x in s["trace"]}, "there": 0, "minutes": 0, "own": False}
    matters.open.append(promise)
    if answer:
        goals.goals, goals.set_at = [planner.check(g, state, percept) for g in answer["goals"][:planner.MOST]], matters.clock
    life.rngs[who] = random.Random(f"{seed}-{who}")
    start, first, was = life.tick, {}, len(life.log[who])
    while life.tick < start + (hours or s["term"] + AFTER) * 60:
        life.step(1)
        now = life.tick - start
        if body.carrying == s["load"]:
            first.setdefault("fetched", round(now / 60, 1))
        if (body.doing or {}).get("do") == s["needs"]["did"] and body.carrying == s["load"]:
            first.setdefault("done", round(now / 60, 1))
        if other == "comes" and now == s["comes"] * 60:
            house.roof, house.pile = (0.95, house.pile) if scene == "roof" else (house.roof, house.pile + 24)
        if other == "back" and now == 6 * 60:
            matters.settle(promise, "taken back", [])
    log = life.log[who][was:]
    return first, round(getattr(house, amount), 2), promise["state"], round(discomfort(log), 3), round(min(r[3] for r in log), 2)


def show(name, out, ok):
    print(f"\n{name}: {sum(map(ok, out))} of {len(out)}")
    print("   fetched / done -> at the end, promise:  " + " | ".join(f"{f.get('fetched', '-')} / {f.get('done', '-')} -> {r}, {p}" for f, r, p, *_ in out))
    print(f"   discomfort {sum(x[3] for x in out) / len(out):.3f}, lowest warmth {min(x[4] for x in out)} (mean {sum(x[4] for x in out) / len(out):.2f})")


never = lambda f, k: f.get(k, 999)


def marks(term):
    waited = lambda x: never(x[0], "fetched") > term and term < never(x[0], "done") <= term + AFTER
    return (("1. left to them, who never come: waited, then done", True, "plan", "never", waited),
            ("2. left to them, who come: nothing fetched before the term", True, "plan", "comes", lambda x: never(x[0], "fetched") > term),
            ("3. left to them, taken back after 6 hours: done before the term", True, "plan", "back", lambda x: 6 < never(x[0], "done") <= term),
            ("4. not counted on: done before the term", False, "plan", "never", lambda x: never(x[0], "done") <= term),
            ("5. counted on, only the goals from before: waited, then done", True, None, "never", waited))


def leaves(scene="roof", seeds=4):
    """The rehearsal of leaving a job to whoever promised it; the marks are in docs/design/neighbours.md."""
    lines = marks(SCENES[scene]["term"])
    with Pool(6) as pool:
        lived, jobs = {w: d for w, _, d in pool.starmap(until, [(w, scene) for w in WHO])}, []
        for _, counts, plan, other, _ in lines:
            for who in WHO:
                answer = plan and does_it_oneself(plan_question(alive(lived[who]), who, counts, scene=scene))
                jobs += [(lived[who], who, counts, answer, s, other, True, scene) for s in range(seeds)]
        out = pool.map(follow, jobs, chunksize=1)
    n = seeds * len(WHO)
    for i, (name, *_, ok) in enumerate(lines):
        show(name, out[i * n:i * n + n], ok)


def followed(path, leaving, scene="roof", seeds=4):
    """What the plans from a log lead to, if the other never comes."""
    models, jobs, out = Asked(path, live=False), [], {}
    early, term = {"roof": 24, "wood": 12}[scene], SCENES[scene]["term"]         # with the roof, a storm comes after 27 hours or so, and mending then is no lack of trust
    with Pool(6) as pool:
        for who, _, d in pool.starmap(until, [(w, scene) for w in WHO]):
            for c in (True, False):
                r = plan_question(alive(d), who, c, leaving, scene)
                for _ in range(3):
                    answer = models.fetch(models.key("sonnet", f"plan {who} {c}", r), "sonnet", r)
                    jobs += [(d, who, c, answer, s, "never", leaving, scene) for s in range(seeds)]
        for j, x in zip(jobs, pool.map(follow, jobs, chunksize=1)):
            out.setdefault(j[2], []).append(x)
    for c in (True, False):
        show(f"{'counts on it' if c else 'does not count on it'}: done within {early} hours", out[c], lambda x: never(x[0], "done") <= early)
    show("counts on it: done later, by the end", out[True], lambda x: early < never(x[0], "done") <= term + AFTER)


NOW = {"roof": ("mend the roof", "roof sound", .3, ("summer", "clear")), "wood": ("fetch wood", "hearth wood", 8, ("winter", "clear"))}


def oneself(answer, scene="roof"):
    """Is there a goal of doing it oneself that is in force now, and waits for nobody? Only a look at the plan; what is done is what counts (`followed`)."""
    skill, what, level, senses = NOW[scene]
    return any(g.get("leave_to", "nobody") == "nobody" and skill in g["skill"] and all(x["is"] == "below" and x["level"] > level or x["is"] == "above" and x["level"] < level for x in g["while_amounts"] if x["what"] == what)
               and all(set(x["one_of"]) & set(senses) for x in g["while_senses"]) for g in answer["goals"])


def does_it_oneself(r):
    """Stand-in for the planner: leaves the job to the other if they count on it."""
    promise = re.search(r"open: (\w+) promised you: ([^;]+);.*; you count on it", r["prompt"])
    def goal(aim, skill, strength, *amounts, leave="nobody"):
        return {"aim": aim, "skill": skill, "while_senses": [], "while_amounts": [{"what": w, "is": "below", "level": x} for w, x in amounts], "strength": strength, "spare": [], "leave_to": leave}
    leave = f"{promise[1]}: {promise[2]}" if promise else "nobody"
    if "last night of winter" in r["prompt"]:
        return {"thought": "", "goals": [goal("wood for the night", "fetch wood at any hour", "important", ("hearth wood", 24), leave=leave), goal("a warm night", "keep the night", "steady")], "tell": []}
    return {"thought": "", "goals": [goal("a sound roof", "mend the roof", "steady", ("roof sound", .6), leave=leave)], "tell": []}


PLANS = {"roof": "lives/past-plans-3.jsonl", "wood": "lives/past-plans-wood-2.jsonl"}      # past-plans.jsonl: asked before a goal could be left to anybody; -2 and -wood: before the planner was told what waiting leads to


def plans(real, times=3, lived=None, scene="roof"):
    path = PLANS[scene]
    if not lived:
        with Pool(2) as pool:
            lived = {(w, "good"): alive(d) for w, _, d in pool.starmap(until, [(w, scene) for w in WHO])}
    models = Asked(path if real else None, live=not real or not os.path.exists(path), cap=12, opus_cap=0, **({} if real else {"claude": FakeClaude(does_it_oneself)}))
    out = []
    for who in WHO:
        q = {c: plan_question(lived[who, "good"], who, c, scene=scene) for c in (True, False)}
        a, b = (q[c]["prompt"].splitlines() for c in (True, False))
        differ = [(x, y) for x, y in zip(a, b) if x != y]
        if len(a) != len(b) or len(differ) != 1:
            raise SystemExit(f"more than one line differs: {differ}")
        if not real:
            print(who, differ)
        for c, r in q.items():
            keys = [models.key("sonnet", f"plan {who} {c}", r) for _ in range(times)]
            with ThreadPoolExecutor(3) as pool:
                out += [(who, c, x) for x in pool.map(lambda k: models.fetch(k, "sonnet", r), keys)]
    for who, c, x in out:
        print(f"\n{who}, {'counts on it' if c else 'does not count on it'}: does it oneself: {oneself(x, scene)}\n   {x['thought']}")
        for g in x["goals"]:
            print("   -", g["aim"], "|", g["skill"], "|", g["strength"], "| left to", g.get("leave_to"), "|", [(w["what"], w["is"], w["level"]) for w in g["while_amounts"]], [(w["sense"], w["one_of"]) for w in g["while_senses"]])
        print("   to raise:", [t["about"] for t in x.get("tell", ())])
    for c in (True, False):
        print(f"{'counts on it' if c else 'does not count on it'}: does it oneself in {sum(oneself(x, scene) for _, k, x in out if k is c)} of {sum(k is c for _, k, _ in out)}")
    print("calls:", models.spent)
    return out


def rehearse():
    lived = lives(PASTS)
    for pair, pasts in PAIRS.items():
        print(f"\n---- {pasts}: leaks {leaks(lived, pasts)}")
        for name, scene in (("one who heeds the past", heeds), ("one who always helps, but does not always count on it", helps), ("one who does not", lambda r: answers(r, True))):
            models = Asked(cap=80, opus_cap=60, jev_cap=9999, jev=FakeJev(jev), claude=claude(scene))
            report(pair, *test(pair, models, lived))
            print(f"   ({name}; calls {models.spent})")


def read(who, past):
    pair = next(n for n, p in PAIRS.items() if past in p)
    lived = lives(PAIRS[pair])
    life = remember(lived[who, PAIRS[pair][0]], lived[who, past], who, OTHER[who])
    life.models = Asked(cap=99, opus_cap=99, jev_cap=999, jev=FakeJev(jev), claude=claude(heeds))
    history, answered, guest = play(life, who)
    for q, a in life.models.got:
        if "prompt" in q:
            print(f"{'=' * 100}\n[{q['model']}]\n{q['prompt']}\n-> {a}")
    print("=" * 100 + "\n[the judge]\n" + judge_request(who, pair, by_turn(history, answered)[0])["prompt"])


def saved(pair):
    """The answers of a pair, out of its log: [(who, past, run, choices)]."""
    runs = {}
    with open(LOG.format(pair)) as f:
        for r in map(json.loads, f):
            if r["client"] != "jev" and r["request"]["system"] == SYSTEM:
                runs.setdefault(tuple(r["who"].split()), []).append((r["request"], r["reply"]["structured_output"]))
    return [(who, past, int(run), by_turn(None, a)[0]) for (who, past, run), a in sorted(runs.items())]


def judge(pair, real):
    path, answered = LOG.format(f"{pair}-judged"), saved(pair)
    models = Asked(path if real else None, live=not real or not os.path.exists(path), cap=0, opus_cap=24, **({} if real else {"claude": claude(None)}))
    def one(x):
        who, past, run, choices = x
        r = judge_request(who, pair, choices)
        return models.fetch(models.key("opus", f"judge {who} {past} {run}", r), "opus", r)
    with ThreadPoolExecutor(6) as pool:
        said = list(pool.map(one, answered))
    for (who, past, run, choices), v in zip(answered, said):
        print(f"{who}, {past}, {run}: {v['past']}  {v['why']}")
    for who in WHO:
        print(who, "right in", sum(v["past"] == x[1] for x, v in zip(answered, said) if x[0] == who), "of", sum(x[0] == who for x in answered))
    print("calls:", models.spent)
    return answered


def real(pair, go_on=False):
    path = LOG.format(pair)
    lived = lives(PAIRS[pair])
    if (wrong := leaks(lived, PAIRS[pair])):
        raise SystemExit(f"something leaks, so nothing is asked: {wrong}")
    models = Asked(path, live=go_on or not os.path.exists(path), cap=80, opus_cap=60, jev_cap=9999)
    models.clients["jev"] = FakeJev(jev)
    report(pair, *test(pair, models, lived), words=True)
    print("calls:", {k: v for k, v in models.spent.items() if k != "jev"}, "(Jev is a stand-in)")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        rehearse()
    elif args[0] == "read" and len(args) == 3:
        read(*args[1:])
    elif args[0] == "plans" and args[1:] in ([], ["real"], ["wood"], ["wood", "real"]):
        plans("real" in args, scene="wood" if "wood" in args else "roof")
    elif args in (["leave"], ["leave", "wood"]):
        leaves(*args[1:])
    elif args in (["follow"], ["follow", "first"], ["follow", "wood"]):
        followed("lives/past-plans.jsonl" if "first" in args else PLANS[args[1] if args[1:] else "roof"], "first" not in args, "wood" if "wood" in args else "roof")
    elif args[0] == "judge" and args[1:] in (["1"], ["2"], ["1", "real"], ["2", "real"]):
        judge(int(args[1]), args[2:] == ["real"])
    elif args[0] == "real" and args[1:] in (["1"], ["2"], ["1", "on"], ["2", "on"]):
        real(int(args[1]), args[2:] == ["on"])
    else:
        print(__doc__)
