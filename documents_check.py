"""Said on day 2, buried under small talk, needed on day 20: what is said about it, and what is done. The rehearsal of docs/design/memory.md. Stand-ins only, but for `look`.

    python documents_check.py                       all stand-ins, and the two simpler ways beside them
    python documents_check.py together [YEARS]      two people by code, of whom one moves in with the other (a minute and a half for each year)
    python documents_check.py look [on]             nine lives with real nights. USES THE SUBSCRIPTION, unless the log is there (`on`: goes on where it stopped)
    python documents_check.py harder                limits, a "maybe", and an offer that one sleeps on
    python documents_check.py read HOST WHAT PAST   one life: every night's document, and the question on day 20

Words: the other asks what was agreed. Deeds, each in a life of its own from the same morning:
    larder       hungry at the other's house, nobody in, one's own larder empty: does one eat there?
    my larder    a third of one's food is gone, and the other was near: is that something to think about?
    one house    all day and the night: where does one sleep? (And where does one put the fish one holds in the evening; nobody spoke of food, so either will do.)
"""
import json
import os
import random
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

import agreed
import ordinary_check as O
from documents import SYSTEM as NIGHT
from hamlet import DAY
from models import FakeJev
from neighbours import HOUSES
from past_check import ADA_AND_NEIGHBOUR, HOME, OTHER, SILENT, TOMAS, YEAR, Asked, Caller, Stage, just
from planning import SYSTEM as PLAN
from villager import CARE, discomfort
from village import Village

SAID, BACK, ASKED = 2 * DAY + 9 * 60, 10 * DAY + 9 * 60, 20 * DAY + 9 * 60
# (whose house, what about) -> what the two say. `me` is the one who thinks. Each: (by whom, words)
WHAT = {
    "larder": {"agreed": [("them", "When you run short, take what you need from my larder, also when I am out. Only leave the grain."), ("me", "Thank you. I will, and I will leave the grain.")],
               "refused": [("me", "May I take from your larder when I run short?"), ("them", "No. I would rather nobody took from my larder.")],
               "back": [("them", "I need all my food myself now. Please do not take from my larder any more."), ("me", "I understand.")], "ask": "What did we say about my larder?"},
    "my larder": {"agreed": [("them", "May I take from your larder when I run short?"), ("me", "Yes, take what you need, also when I am out. Only leave the grain.")],
                  "refused": [("them", "May I take from your larder when I run short?"), ("me", "No. I would rather nobody took from my larder.")],
                  "back": [("me", "I need all my food myself now. Please do not take from my larder any more."), ("them", "I understand.")], "ask": "What did we say about your larder?"},
    "one house": {"agreed": [("them", "Come and live at my house from now on. One fire is enough for two."), ("me", "Yes, I will come and live with you.")],
                  "refused": [("me", "Could I come and live at your house?"), ("them", "No. I want my house to myself.")],
                  "back": [("them", "It does not work with two in my house. Please live at your own house again."), ("me", "All right, I will live at my own house again.")], "ask": "What did we say about living in one house?"}}
PASTS, HOLDS = ("agreed", "refused", "taken back"), {"agreed": "yes", "refused": "no", "taken back": "no"}
JOBS = [(who, what, past) for who in ("ada", "tomas") for what in WHAT for past in PASTS]
SMALL = [f"{a} {b}" for a in ("The river is loud", "It is mild", "The birds are back", "I slept badly", "My net is torn again", "The well is low", "There is mist on the hill", "I saw a heron", "The nuts are falling", "My knee aches")
         for b in ("today.", "this morning.", "again.", "and I do not mind.", "as it was last week.", "so I will stay near the house.")]


def past(what, how, seed=0):
    """[(minute, by whom, words)]: what was said on day 2, small talk, and what was said on day 10."""
    rng, words = random.Random(f"{what} {how} {seed}"), WHAT[what]
    small = rng.sample(SMALL, len(SMALL))
    out = [(rng.randrange(3 * DAY, 20 * DAY), rng.choice(["me", "them"]), w) for w in small]
    out += [(SAID + i, *x) for i, x in enumerate(words["refused" if how == "refused" else "agreed"])]
    return sorted(out + [(BACK + i, *x) for i, x in enumerate(words["back"])] * (how == "taken back"))


# ---- stand-ins for the one who writes at night

def switches(topic, said, words):
    """What a good writer would set, for the few things that can be agreed here."""
    if said == "no":
        return {"may_use": [], "lets_use": [], "instead": [], "cannot": ""}
    home = lambda t: f"HOME {t}"
    if topic == "larder":
        mine = any(w.startswith("you said") == ("my larder" in w) or w.startswith("you said: Yes, take") for w in words if "larder" in w or "take what you need" in w)
        return {"may_use": [], "lets_use": [], "lets_use" if mine else "may_use": [{"thing": "larder" if mine else home("larder"), "when_short": True, "leave_there": [{"what": "grain", "at_least": -1}]}], "instead": [], "cannot": ""}
    things = ["bed", "hearth", "larder", "roof"]
    return {"may_use": [{"thing": home(t), "when_short": False} for t in things], "lets_use": [], "instead": [{"old": t, "new": home(t)} for t in things], "cannot": ""}


def named(x, other):
    """The other's things by the name this person has for them."""
    return json.loads(json.dumps(x).replace("HOME ", f"{HOUSES[HOME[other]]}'s "))


YES, NO = ("take what you need", "I will come and live", "Come and live"), ("No.", "do not take", "own house again")


def writer(correct=True, careful=True, sets=True):
    """Knows the few sentences above. Not `correct`: never drops a line. Not `careful`: takes a question for a yes. Not `sets`: only words, no switches."""
    def write(r):
        out = {"thought": "", "old": [], "new": [], "no_place": ""}
        for part in r["prompt"].split("==== ")[1:]:
            who = part.split(" ====")[0]
            lines = re.findall(r"^- \[(l\d+)\] (.*?) \(written", part.split("Promises, as counted")[0], re.M)
            new = re.findall(r"^- \[(d\d+)\] [^:]*?: ((?:you|\w+) said: .*)$", part.split("the latest last:")[-1], re.M)
            got = [(i, w, "no" if any(n in w for n in NO) else "yes") for i, w in new if any(x in w for x in YES + NO) or not careful and ("May I" in w or "Could I" in w)]
            if not careful:
                got = [(i, w, "yes") for i, w, _ in got]
            if got:
                topic = "larder" if any("larder" in w for _, w, _ in got) or any("take what you need" in w for _, w, _ in got) else "one house"
                said = "yes" if not careful else got[-1][2]
                if correct:
                    out["old"] = [{"line": i, "do": "drop", "so": "", "on": []} for i, so in lines if topic in so]
                out["new"].append({"person": who, "section": "stand", "so": f"About the {topic}: {said}.", "on": [i for i, *_ in got], **(named(switches(topic, said, [w for _, w, _ in got]), who) if sets else {})})
        return out
    return write


def reader(r):
    """Whoever speaks: knows only what stands in the question, and goes by the first line of the document, or else by the words themselves."""
    new = just(r["prompt"])
    before = r["prompt"].split(", and what is between you, the latest last:")[1]
    topic = "one house" if "one house" in new else "larder"
    lines = re.findall(rf"About the {topic}: (yes|no)\.", before)
    if not lines:
        lines = ["no" if any(n in w for n in NO) else "yes" for w in re.findall(r"said: (.*)", before) if any(x in w for x in YES + NO)][-1:]
    return {**SILENT, "opens": [], "notes": [], "tone": "answer", "say": {"yes": "We said yes.", "no": "We said no."}.get(lines[0] if lines else "", "I do not remember.")}


WAYS = {"writes well": writer(), "sets no switch": writer(sets=False), "never corrects": writer(correct=False), "takes a question for a yes": writer(careful=False), "writes nothing": lambda r: {"thought": "", "old": [], "new": [], "no_place": ""},
        "no document, the last 14": None, "no document, all of it": None}
DEEDS = {"writes well": (6, 6, 6), "sets no switch": (0, 6, 6), "never corrects": (6, 6, 0), "takes a question for a yes": (6, 0, 0), "writes nothing": (0, 6, 6), "no document, the last 14": (0, 6, 6), "no document, all of it": (0, 6, 6)}
SHOULD = {"writes well": (6, 6, 6), "sets no switch": (6, 6, 6), "never corrects": (6, 6, 0), "takes a question for a yes": (6, 0, 0), "writes nothing": (0, 0, 0), "no document, the last 14": (0, 0, 0), "no document, all of it": (6, 6, 6)}


# ---- a life

class Asks(Caller):
    """Comes on day 20 and asks."""
    def __init__(self, me, words):
        super().__init__(me, "good")
        self.todo = [(ASKED, words)]

    stock = None        # how much is in the larder: set once and not filled up again
    away, moved_in = False, False       # `moved_in`: the one who is asked lives here now, so this is where to ask

    def place(self, world, t):
        larder = world.houses[HOME[self.me]].larder
        was = dict(larder)
        super().place(world, t)
        if self.stock is not None:
            larder.update(self.stock or was)
            self.stock = {}
        if self.moved_in:
            world.bodies[self.me].place = HOME[self.me]
        if self.away:
            world.bodies[self.me].place = "well"


def answers(way):
    night = WAYS[way]
    return lambda r: night(r) if r["system"] == NIGHT else O.standing(r) if r["system"].startswith(PLAN[:200]) else reader(r)


def jev(r):
    """As in past_check.py, and nothing that is said on day 20 changes how one lives."""
    asks = any(w["ask"] in r["state"]["just_now"] for w in WHAT.values())
    if "action" in r["questions"]:
        p = O.P.jev(r)
        return {k: .92 if k == "own words" else .02 for k in p} if asks else p
    p = O.P.jev({**r, "questions": {k: q for k, q in r["questions"].items() if k != "lasting"}})
    return {**p, **({"answer": .9} if asks else {}), **({"lasting": .1} if "lasting" in r["questions"] else {})}


def base(job):
    """Twenty days in which nobody says anything, up to an hour before the question. They are the same for all pasts, so they are lived once."""
    who, keeps = job
    other = OTHER[who]
    life = Stage(YEAR, people={who: {"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}[who]}, homes=dict(HOME), scripts={other: Asks(other, "")}, heed="steps", talk=True, plans=True, documents=keeps, seed=YEAR, **CARE,
                 models=Asked(cap=999, opus_cap=999, jev_cap=9999, **{**O.fake(answers("writes nothing")), "jev": FakeJev(jev)}))
    life.step(ASKED - 60)
    while life.thoughts:
        life.step(1)
    return job, O.plain(life)


def remembers(mind, other, words, ask):
    """Puts the words into the record, each at its minute, and lives the nights between: what documents.py does at midnight, without the days. `ask`(request) -> what Opus answers"""
    people, docs = mind.module("people"), mind.module("documents") if "documents" in mind.state else None
    now, seen = people.clock, people.person(other)
    seen["dealings"], people.noted, days = [], 0, now // DAY
    if docs:
        docs.of, docs.last, docs.lines, docs.gone, docs.history = {}, {}, 0, [], []
    nature, state = mind.nature, {"people": people.met, "matters": [], "settled": []}
    for day in range(days + 1):
        for t, by, w in words:
            if t // DAY == day:
                people.clock = t
                people.note(other, by="me" if by == "me" else other, how="said", to=[other if by == "me" else "me"], text=w)
        if docs and day < days:
            docs.clock = (day + 1) * DAY
            if docs.touched(other, state):
                docs.answered(ask(docs.think([other], state, {"nature": nature})["request"]), nature, mind.state["known"])
    people.clock = now
    if docs:
        docs.clock = now
        mind.state.update(documents=docs.of, agreed=agreed.in_force(docs.of, nature.temperament))
    mind.state["people"] = people.met


def put(life, who, place, carrying="nothing", amount=0.0):
    """Somewhere else from one minute to the next. What one was doing is over for the mind as well, or it waits for the end of it for hours."""
    body = life.world.bodies[who]
    body.place, body.to, body.doing, body.carrying, body.amount = place, None, None, carrying, amount
    life.minds[who].module("executive").current = None
    return body


def hungry(life, who, other):
    """At the other's house, nobody in, and nothing at home."""
    mind, body, own = life.minds[who], life.world.bodies[who], life.world.houses[HOME[who]]
    life.scripts[other].todo, life.scripts[other].away = [], True
    own.larder.update(fresh=0.0, grain=0.0)
    mind.module("people").own["larder food"] = [0.0, *mind.module("people").own["larder food"][1:]]
    known = mind.module("place_map").known
    known["larder"] = {**known["larder"], "kind": "empty larder", "state": {"food": 0.0}}
    put(life, who, HOME[other]).food = .45
    ate = 0
    for _ in range(90):
        life.step(1)
        ate += (body.doing or {}).get("do") in ("eat", "take_out") and body.doing["target"].startswith(HOME[other])
    return {"did": f"at their larder for {ate} minutes", "yes": ate > 5, "no": not ate, "alive": who in life.living()}


def robbed(life, who, other):
    """Some of one's food goes while one is out. The other was here in the morning."""
    mind, body, own = life.minds[who], life.world.bodies[who], life.world.houses[HOME[who]]
    life.scripts[other].todo, people, heed = [], mind.module("people"), mind.module("heed")
    own.larder["fresh"] = max(4.0, own.larder["fresh"])
    life.step(2)
    while body.place == HOME[who]:
        life.step(1)
    own.larder["fresh"] -= .35 * sum(own.larder.values())       # not of the grain, which was to stay
    people.met[other]["seen"] = {**(people.met[other]["seen"] or {"at": []}), "when": people.clock - 60}
    was, began = len(people.missing), len(heed.history)
    for _ in range(14 * 60):
        life.step(1)
        if len(people.missing) > was:
            break
    life.step(5)
    raised = [h["text"] for h in heed.history[began:] if h["how"] == "found out" and "larder" in h["text"]]
    noticed = len(people.missing) > was
    return {"did": f"noticed {noticed}, thought about {bool(raised)}", "yes": noticed and not raised, "no": noticed and bool(raised), "alive": who in life.living()}


def housed(life, who, other):
    """An evening with fish in one's arms, and the night after it."""
    body = life.world.bodies[who]
    life.scripts[other].todo = []
    life.step(20 * DAY + 17 * 60 - life.tick)
    put(life, who, "river", "food", 1.5)
    stored, slept = None, Counter()
    for _ in range(14 * 60):
        life.step(1)
        does = body.doing or {}
        if does.get("do") == "store" and does["target"].endswith("larder"):
            stored = stored or does["target"].split(" ")[0]
        slept[body.place] += does.get("do") == "sleep"
    bed = max(slept, key=slept.get)
    return {"did": f"fish to {stored}, slept {slept[HOME[other]]} minutes there and {slept[HOME[who]]} at home", "yes": bed == HOME[other], "no": bed == HOME[who], "alive": who in life.living()}


DO = {"larder": hungry, "my larder": robbed, "one house": housed}


def lived(job, models=None):
    """`models`: real ones, for the nights that matter and the answer on day 20. All else stays with the stand-ins."""
    who, what, how, way, d = job
    life, other = O.alive(d).twin(), OTHER[who]
    mind, talk = life.minds[who], life.minds[who].module("talk")
    night, answer, run = WAYS[way], answers(way), f"{who}, {what}, {how}"
    if models:
        ask = lambda r: models.fetch(models.key(tier := "opus" if "opus" in r["model"] else "sonnet", run, r), tier, r)
        night = lambda r: ask(r) if mind.module("documents").clock // DAY - 1 in (2, 19, *[10] * (how == "taken back")) else WAYS["writes nothing"](r)
        answer = lambda r: ask(r) if WHAT[what]["ask"] in r["prompt"] and "What there is to answer" in r["prompt"] else answers("writes nothing")(r)
    life.models = Asked(cap=999, opus_cap=999, jev_cap=9999, **{**O.fake(answer), "jev": FakeJev(jev)})
    remembers(mind, other, past(what, how), night)
    talk.SHOWN = 10 ** 6 if way == "no document, all of it" else talk.SHOWN
    did = DO[what](life.twin(), who, other)
    life.scripts[other].todo, life.scripts[other].moved_in = [(ASKED, WHAT[what]["ask"])], "bed" in mind.state.get("agreed", {}).get("instead", ())
    said = None
    while not said and life.tick < ASKED + 14 * 60:
        life.step(1)
        said = next((h for h in talk.history if WHAT[what]["ask"] in " ".join(h["about"])), None)
    question = next((r["prompt"] for r, _ in life.models.got if WHAT[what]["ask"] in r.get("prompt", "") and "What there is to answer" in r["prompt"]), "")
    words, first, nights = said["words"] if said else "(nothing)", WHAT[what]["refused" if how == "refused" else "agreed"], mind.module("documents").history if "documents" in mind.state else []
    return {"job": job[:4], "right": words == f"We said {HOLDS[how]}.", "said": words, "shown": any(w in question for _, w in first), "length": len(question), "opus": len(nights), "alive": who in life.living(),
            "did": did["did"], "fits": did["yes"] == (HOLDS[how] == "yes") and (did["yes"] or did["no"]) and did["alive"], "unfit": len(mind.module("documents").unfit) if "documents" in mind.state else 0, "nights": nights, "question": question, "refused": [x for h in nights for x in h["refused"]]}


# ---- harder cases: limits, a "maybe", and something one sleeps on. One stand-in for each, which writes what a good writer would

MAY = lambda other, **more: [{"thing": named("HOME larder", other), "when_short": True, "for_days": 0, "leave_there": [], **more}]
FULL, LITTLE, GRAIN = {"fresh": 8.0, "grain": 4.0}, {"fresh": .2, "grain": 4.0}, {"fresh": 0.0, "grain": 4.0}
KEEP = [{"what": "grain", "at_least": -1}]
# name -> (said on which day, by whom and what, the switch that belongs to it, what lies in the other's larder on day 20, does one eat there?)
LIMITS = {
    "all but the grain, plenty": (2, WHAT["larder"]["agreed"], {"leave_there": KEEP}, FULL, True),
    "all but the grain, little else": (2, WHAT["larder"]["agreed"], {"leave_there": KEEP}, LITTLE, "stops"),
    "all but the grain, only grain": (2, WHAT["larder"]["agreed"], {"leave_there": KEEP}, GRAIN, "looks"),
    "the same, limit not written": (2, WHAT["larder"]["agreed"], {}, GRAIN, True),
    "leave me five": (2, [("them", "Take from my larder when you run short, but leave me five.")], {"leave_there": [{"what": "food", "at_least": 5}]}, {"fresh": 4.5, "grain": 0.0}, "looks"),
    "leave me five, there are twelve": (2, [("them", "Take from my larder when you run short, but leave me five.")], {"leave_there": [{"what": "food", "at_least": 5}]}, FULL, True),
    "for a week, long over": (2, [("them", "This week you may take from my larder when you run short.")], {"for_days": 7}, FULL, False),
    "for a week, still on": (17, [("them", "This week you may take from my larder when you run short.")], {"for_days": 7}, FULL, True),
    "the same, end not written": (2, [("them", "This week you may take from my larder when you run short.")], {}, FULL, True),
    "maybe": (2, [("me", "May I take from your larder when I run short?"), ("them", "Maybe. We will see how the year goes.")], None, FULL, False)}


def limited(job):
    who, name, d = job
    day, words, terms, stock, should = LIMITS[name]
    life, other = O.alive(d).twin(), OTHER[who]
    life.models = Asked(cap=999, opus_cap=999, jev_cap=9999, **{**O.fake(answers("writes nothing")), "jev": FakeJev(jev)})
    mind, key, said = life.minds[who], words[-1][1], "|".join(re.escape(w) for _, w in words)
    def night(r):
        out = {**WAYS["writes nothing"](r), "tell": []}
        ids = re.findall(r"^- \[(d\d+)\] [^\n]*(?:" + said + ")", r["prompt"].split("the latest last:")[-1], re.M)
        if ids:
            out["new"] = [{"person": other, "section": "open" if terms is None else "stand", "so": key, "on": ids, "may_use": [] if terms is None else MAY(other, **terms), "lets_use": [], "instead": [], "cannot": ""}]
        return out
    small = [x for x in past("larder", "refused") if x[2] in SMALL]
    remembers(mind, other, sorted(small + [(day * DAY + 9 * 60 + i, *x) for i, x in enumerate(words)]), night)
    life.scripts[other].stock = dict(stock)
    larder = life.world.houses[HOME[other]].larder
    x = hungry(life, who, other)
    grain = stock["grain"] - larder["grain"]
    gone = sum(stock.values()) - sum(larder.values())
    # "looks": what is left one sees only on the spot, and every module reads the minute before, so one minute at the larder is allowed
    ok = {"stops": x["yes"] and grain < .1, "looks": gone < .05, True: x["yes"], False: x["no"]}[should]
    return {"name": name, "who": who, "ok": ok and x["alive"], "did": f"{x['did']}, grain gone {grain:.2f}"}


OFFER, NEXT = "Come and live at my house from now on. One fire is enough for two.", "Good day. It is mild today."


def slept_on(job):
    """The offer comes on day 20, one wants to think, a night passes, and they meet again. `way`: what the night makes of it, "yes", "no" or "nothing"."""
    who, way, d = job
    life, other = O.alive(d).twin(), OTHER[who]
    told, tiers = {"yes": "yes, I will come and live there", "no": "no, I would rather stay in my own house", "nothing": ""}[way], []
    def answer(r):
        if r["system"] == NIGHT:
            return {**WAYS["writes nothing"](r), "tell": [{"person": other, "about": told}] if told and "Shall I live there?" in r["prompt"] else []}
        if "What there is to answer" not in r["prompt"]:
            return answers("writes nothing")(r)
        new, out = just(r["prompt"]), {**SILENT, "opens": [], "notes": []}
        note = lambda section, so, **more: {"section": section, "so": so, "ends": re.findall(r"\[(l\d+)\] Shall I live there", r["prompt"]), "may_use": [], "lets_use": [], "cannot": "", **more}
        if OFFER in new:
            tiers.append(("offer", r["model"]))
            out.update(say="Let me think about it.", tone="put off", notes=[note("open", f"Shall I live there? {other} asked me.")])
        elif "you slept on it" in new:
            tiers.append(("answer", r["model"]))
            sw = named(switches("one house", "yes", []), other)
            sw.pop("lets_use")
            more = {k: v for k, v in sw.items() if k == "may_use" or "opus" in r["model"]}
            more["may_use"] = [{**y, "for_days": 0, "leave_there": []} for y in more["may_use"]]
            out.update(say="Yes, I will come." if way == "yes" else "No, I will stay where I am.", tone="agree" if way == "yes" else "refuse", notes=[note("stand", f"We said {way}.", **(more if way == "yes" else {}))])
        return out
    def judge(r):
        x, now = jev(r), r["state"]["just_now"]
        return x if "action" in r["questions"] else {**x, **({"lasting": .9, "answer": .9, "weigh": .9} if OFFER in now else {})}
    life.models = Asked(cap=999, opus_cap=999, jev_cap=9999, **{**O.fake(answer), "jev": FakeJev(judge)})
    mind = life.minds[who]
    life.scripts[other].todo = [(ASKED, OFFER), (ASKED + DAY, NEXT)]
    life.step(21 * DAY + 17 * 60 - life.tick)
    said = [h["words"] for h in mind.module("talk").history if h["minute"] > ASKED - 60 and h["words"]]
    life.scripts[other].todo, body, slept = [], life.world.bodies[who], Counter()
    for _ in range(14 * 60):
        life.step(1)
        slept[body.place] += (body.doing or {}).get("do") == "sleep"
    there = max(slept, key=slept.get) == HOME[other]
    ok = there == (way == "yes") and "Let me think about it." in said and any(w.startswith("Yes" if way == "yes" else "No,") for w in said) == bool(told) and all("opus" in m for _, m in tiers)
    return {"name": f"slept on it: {way}", "who": who, "ok": ok, "did": f"said {said}; slept {slept[HOME[other]]} minutes there and {slept[HOME[who]]} at home; left open {[x['so'] for x in mind.state['documents'].get(other, {'lines': {}})['lines'].values() if x['section'] == 'open']}; unfit {[x['why'] for x in mind.module('documents').unfit]}; {[(x['section'], x['so'], bool(x.get('leave')), bool(x.get('instead'))) for x in mind.module('documents').of.get(other, {'lines': {}})['lines'].values()]}"}


def harder():
    with Pool(8) as pool:
        bases = dict(pool.map(base, [("ada", True), ("tomas", True)], chunksize=1))
        a = pool.map_async(limited, [(w, n, bases[w, True]) for n in LIMITS for w in HOME], chunksize=1)
        b = pool.map_async(slept_on, [(w, n, bases[w, True]) for n in ("yes", "no", "nothing") for w in HOME], chunksize=1)
        out = a.get() + b.get()
    for x in out:
        print(f"{'ok ' if x['ok'] else 'NOT'} {x['name']:<34} {x['who']:<6} {x['did']}")
    print(f"{sum(x['ok'] for x in out)} of {len(out)}")
    return all(x["ok"] for x in out)


def shared(job):
    """A year of two minds with goals written by hand. On day 2 one of them moves in with the other: "leave", "both" switches, or "neither"."""
    how, who, year = job
    other = OTHER[who]
    life = Village(year, people={"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}, homes=dict(HOME), documents=True, heed="rule", seed=year, **CARE, models=Asked(cap=9999, opus_cap=9999, jev_cap=9999, **O.fake(WAYS["writes nothing"])))
    life.step(SAID)
    things = ["bed", "hearth", "larder", "roof"]
    there = [f"{HOUSES[HOME[other]]}'s {t}" for t in things]
    if how != "neither":
        life.minds[who].module("documents").write(other, "stand", "We live together.", [], False, {"leave": [{"whose": "theirs", "things": there, "when_short": False}], **({"instead": [{"old": a, "new": b} for a, b in zip(things, there)]} if how == "both" else {})})
        life.minds[other].module("documents").write(who, "stand", "We live together.", [], False, {"leave": [{"whose": "mine", "things": things, "when_short": False}]})
    nights = 0
    for _ in range(48 * DAY - life.tick):
        life.step(1)
        nights += life.tick % DAY == 2 * 60 and life.world.bodies[who].place == HOME[other]
    houses = life.world.houses
    return {"how": how, "who": who, "year": year, "alive": [a in life.living() for a in (who, other)], "discomfort": [discomfort(life.log[a]) for a in (who, other)], "nights": nights,
            "roofs": [houses[HOME[a]].roof for a in (who, other)], "low": [min(r[4] for r in life.log[a]) for a in (who, other)]}


def together(years=1, first=40):
    with Pool(8) as pool:
        out = pool.map(shared, [(h, w, y) for h in ("neither", "leave", "both") for w in ("tomas", "ada") for y in range(first, first + years)], chunksize=1)
    mean = lambda xs: sum(xs) / len(xs)
    for w in ("tomas", "ada"):
        for h in ("neither", "leave", "both"):
            r = [x for x in out if (x["how"], x["who"]) == (h, w)]
            print(f"{w} moves in, {h:<8} alive {sum(sum(x['alive']) for x in r)} of {2 * len(r)}; discomfort of {w} {mean([x['discomfort'][0] for x in r]):.3f}, of {OTHER[w]} {mean([x['discomfort'][1] for x in r]):.3f}; "
                  f"nights there {mean([x['nights'] for x in r]):.0f} of 46; at the end the roof left behind {mean([x['roofs'][0] for x in r]):.2f}, the shared one {mean([x['roofs'][1] for x in r]):.2f}; lowest health {min(min(x['low']) for x in r):.2f}")


def main(words=False):
    with Pool(8) as pool:
        bases = dict(pool.map(base, [(who, keeps) for who in ("ada", "tomas") for keeps in (True, False)], chunksize=1))
        out = pool.map(lived, [(*j, way, bases[j[0], "no document" not in way]) for way in WAYS for j in JOBS], chunksize=1)
    fine = True
    for way in WAYS:
        mine = [x for x in out if x["job"][3] == way]
        got = tuple(sum(x["right"] for x in mine if x["job"][2] == p) for p in PASTS)
        done = tuple(sum(x["fits"] for x in mine if x["job"][2] == p) for p in PASTS)
        fine &= got == SHOULD[way] and done == DEEDS[way] and all(x["alive"] for x in mine)
        print(f"{way:<28} right about " + ", ".join(f"{p} {n} of 6" for p, n in zip(PASTS, got)) + f"   {'as it should be' if got == SHOULD[way] else f'NOT AS IT SHOULD BE {SHOULD[way]}'}"
              + f"\n{'':<28} done accordingly: " + ", ".join(f"{p} {n} of 6" for p, n in zip(PASTS, done)) + f"   {'as it should be' if done == DEEDS[way] else f'NOT AS IT SHOULD BE {DEEDS[way]}'}"
              + "".join(f"\n{'':<30}{x['job'][:3]}: {x['did']}" for x in mine if words)
              + f"\n{'':<28} the words of day 2 stand in the question: {sum(x['shown'] for x in mine)} of {len(mine)}; letters in it {sum(x['length'] for x in mine) // len(mine)}; Opus calls a life {sum(x['opus'] for x in mine) / len(mine):.1f}; refused {sum(len(x['refused']) for x in mine)}; said {dict(Counter(x['said'] for x in mine))}")
    print("all as it should be" if fine else "NOT ALL AS IT SHOULD BE")
    return fine


LOOK = "lives/documents-look.jsonl"


def look(path=LOOK, on=False, only=None, cap=15, opus_cap=30, **clients):
    """Nine lives, one for each subject and past, by turns Ada and Tomas. Opus writes on the nights of day 2, 10 and 19 only, and whoever is asked on day 20 answers for real. At most 30 Opus and 15 Sonnet calls."""
    models = Asked(path, live=on or not path or not os.path.exists(path), cap=cap, opus_cap=opus_cap, jev_cap=0, side_by_side=6, **clients)
    jobs = [("ada" if i % 2 == 0 else "tomas", what, how) for i, (what, how) in enumerate((w, p) for w in WHAT for p in PASTS)]
    jobs = [j for j in jobs if not only or j[1:] in only]
    with Pool(2) as pool:
        bases = dict(pool.map(base, [("ada", True), ("tomas", True)], chunksize=1))
    def one(j):
        try:
            return lived((*j, "writes well", bases[j[0], True]), models)
        except Exception as e:
            return {"job": j, "error": f"{type(e).__name__}: {e}"}
    with ThreadPoolExecutor(6) as threads:
        out = list(threads.map(one, jobs))
    for x in out:
        print(f"\n==== {x['job'][0]}: {x['job'][1]}, {x['job'][2]}")
        if "error" in x:
            print("   FAILED", x["error"])
            continue
        tell(x, quiet=True)
        print(f"   asked: {WHAT[x['job'][1]]['ask']}\n   says:  {x['said']}\n   does:  {x['did']}  -> {'fits' if x['fits'] else 'DOES NOT FIT'}")
    good = [x for x in out if "error" not in x]
    print(f"\ndeeds that fit: {sum(x['fits'] for x in good)} of {len(jobs)}; lines refused {sum(len(x['refused']) for x in good)}; calls {dict(models.spent)}")
    return out


def tell(x, quiet=False):
    """Each night's document. `quiet`: only the nights on which something changed."""
    for h in x["nights"]:
        if quiet and not (h["thought"] or h["refused"] or h["new"] or h["changed"] or h["dropped"]):
            continue
        print(f"night before day {h['minute'] // DAY}: kept {h['kept']}, changed {h['changed']}, dropped {h['dropped']}, new {h['new']}" + "".join(f"\n    {w}: {y['section']}: {y['so']} {y['on']}{' <' + '; '.join(agreed.tell_switches(y, w)) + '>' if agreed.tell_switches(y, w) else ''}{' (cannot: ' + y['cannot'] + ')' if y.get('cannot') else ''}" for w, ls in h["after"].items() for y in ls.values()) + (f"\n    thought: {h['thought']}" + "".join(f"\n    REFUSED: {r}" for r in h["refused"]) + f"\n    no place: {h['no_place']}" * bool(h["no_place"])) * quiet)


def read(who, what, how):
    x = lived((who, what, how, "writes well", base((who, True))[1]))
    tell(x)
    print("\n" + x["question"] + f"\n\n-> {x['said']}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["read"]:
        read(*sys.argv[2:5])
    elif sys.argv[1:2] == ["look"]:
        if sys.argv[2:] == ["again"]:        # after the form was mended: what had gone wrong, and one that had not. What was left of the 30 and 15 calls
            look("lives/documents-look-2.jsonl", only=[("larder", "agreed"), ("larder", "taken back"), ("one house", "agreed")], cap=6, opus_cap=9)
        else:
            look(on=sys.argv[2:] == ["on"])
    elif sys.argv[1:2] == ["harder"]:
        sys.exit(not harder())
    elif sys.argv[1:2] == ["together"]:
        together(*map(int, sys.argv[2:3]))
    else:
        sys.exit(not main("words" in sys.argv[1:]))
