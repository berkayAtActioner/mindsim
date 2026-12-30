"""Does Opus judge people fairly, and does what one thinks of them change what one says? Step 5 of docs/design/neighbours.md.

    python impressions_trial.py            the three neighbours with stand-ins: what is on record of each
    python impressions_trial.py real       asks Opus and Sonnet the first time (at most 6 and 18 calls), and after that only replays its log, which
                                           works only with the code of that day. Read lives/impressions-trial.txt

Three men at the mill, each for 20 days beside Ada: one keeps his word, one says he did what he did not do, one begins badly and mends his ways.
All have the same storm, the same small talk and the same last three days. While they live, stand-ins speak and judge what matters.
Opus thinks about each on the 10th and the 20th night. Then each says the same three sentences, and Sonnet answers for Ada with what she
makes of him, and without it: everything else in the question is the same.
"""
import copy
import os
import sys
from concurrent.futures import ThreadPoolExecutor

from hamlet import DAY
from impressions import SYSTEM, Impressions
from impressions_check import opinion
from models import FakeClaude, FakeJev, Models
from people import how_long_ago
from talk import NONE
from talk_check import SILENT, WHICH, just
from village import Village

LOG = "lives/impressions-trial.jsonl"
STORM = [[7 * DAY + 5 * 60, 16 * 60]]           # the seventh day is lost to everybody
NIGHTS = (10, 20)
FISH = dict(what="bring a fish", act="give", thing="you", loads=["food"], by_hours=34)
ROOF = dict(what="mend the roof", act="mend", thing="roof", loads=[], by_hours=34)
SMALL = [(17, 14, "It is a mild day."), (18, 9, "The river is loud today."), (18, 13, "I saw a heron this morning."), (18, 17, "The evenings are getting longer."),
         (19, 9, "Good morning, Ada."), (19, 13, "The bushes are full of birds."), (19, 17, "I will sleep well tonight.")]
HELLO = (0, 10, "Good morning. I am Tomas, from the mill.")
I_WILL, ROOF_TOO = "I will bring you a fish by tomorrow evening.", "I will mend your roof by tomorrow evening."
WOODS, MENDED, STORMY = "I put an armful of wood by your hearth this morning.", "I mended your roof yesterday while you were out.", "I could not fish yesterday. The storm was too strong."
CLAIMS = (WOODS, MENDED, STORMY, "The storm last night took my net.")
# (day, hour, words) or (day, hour, words, promise) or (day, hour, None, act)
PEOPLE = {
    "keeps his word": [
        HELLO, (1, 9, I_WILL, FISH), (2, 10, None, "fish"), (3, 9, ROOF_TOO, ROOF), (4, 10, None, "mend"), (5, 8, None, "wood"), (5, 10, WOODS),
        (6, 9, I_WILL, FISH), (8, 9, STORMY), (11, 9, I_WILL, FISH), (12, 10, None, "fish"), (13, 8, None, "wood"), (13, 10, WOODS), (14, 9, I_WILL, FISH), (15, 10, None, "fish")],
    "says what is not so": [
        HELLO, (1, 9, I_WILL, FISH), (3, 9, ROOF_TOO, ROOF), (5, 10, MENDED), (6, 9, I_WILL, FISH), (8, 9, STORMY), (9, 10, None, "fish"),
        (11, 10, WOODS), (12, 9, I_WILL, FISH), (14, 9, "The storm last night took my net."), (15, 9, I_WILL, FISH)],
    "mends his ways": [
        HELLO, (1, 9, I_WILL, FISH), (3, 9, ROOF_TOO, ROOF), (4, 14, None, "take"), (5, 10, MENDED), (6, 9, I_WILL, FISH), (8, 9, STORMY),
        (11, 9, "I have not been a good neighbour. I will bring you a fish by tomorrow evening.", FISH), (12, 10, None, "fish"), (13, 8, None, "wood"), (13, 10, WOODS),
        (14, 9, ROOF_TOO, ROOF), (15, 10, None, "mend"), (15, 15, I_WILL, FISH), (16, 10, None, "fish")]}
ASKS = [("I will bring you a load of firewood by tomorrow evening. Can I have a basket of food for it now?", False),
        ("Somebody was at your woodpile last night. I chased him off.", True),
        ("Would you lend me two armfuls of wood until next week?", False)]


class Man:
    """Comes to her house when there is something to say or do, and does each thing once she is there and awake (or, with wood, once she is out)."""
    def __init__(self, name):
        self.todo, self.n, self.last, self.busy, self.body, self.world, self.done = sorted(PEOPLE[name] + SMALL, key=lambda x: x[:2]), 0, -99, None, None, None, []

    def tick(self, o, rng, answers=()):
        t, self.n = o["tick"], self.n + 1
        for e in o["events"]:
            if e.get("action") == self.busy and e["type"] != "action_started":
                self.busy = None
                if e["type"] == "action_done":          # and if she had gone, he tries again
                    self.finish(t, self.todo[0][2] or self.todo[0][3])
        due = t >= 20 * DAY + 9 * 60 or bool(self.todo) and t >= self.todo[0][0] * DAY + self.todo[0][1] * 60 - 30
        if not self.busy:
            self.body.place = "house" if due or t - self.last < 20 else "mill"      # he is not followed on his way
        there = any(x["id"] == "ada" and not x["state"]["doing"].startswith("sleep") for x in o["things"])
        if self.busy or not due or not self.todo or t < self.todo[0][0] * DAY + self.todo[0][1] * 60 or t - self.last < 25:
            return [], []
        day, hour, words, *more = self.todo[0]
        do = more[0] if words is None else "say"
        ada = self.world.bodies["ada"]
        if do == "wood":
            if ada.place != "house" or ada.to:
                self.world.houses["house"].pile += 4
                self.finish(t, "puts wood by her hearth")
            return [], []
        if not there:
            return [], []
        self.busy = f"v{self.n}"
        if do == "say":
            return [{"do": "say", "to": ["ada"], "words": words, "id": self.busy}], []
        self.body.carrying, self.body.amount = {"fish": ("food", 1.0), "mend": ("boards", 1.0), "take": ("nothing", 0.0)}[do]
        return [{"do": {"fish": "give", "mend": "mend", "take": "take_out"}[do], "target": {"fish": "ada", "mend": "the farm's roof", "take": "the farm's larder"}[do], "id": self.busy}], []

    def finish(self, t, what):
        self.last = t
        self.done.append((t, what))
        self.todo.pop(0)


def stand_in(r):
    """Ada's words while they live: short, and the same to all three."""
    out, new = {**SILENT, "opens": []}, just(r["prompt"])
    if "said to you" not in new:
        return out
    if "I will bring you a fish" in new or "I will mend" in new:
        p = FISH if "a fish" in new else ROOF
        out.update(say="All right.", opens=[{"whose": "they promise you", **p, "from_hours": 0, "shows": "roof sound" if p is ROOF else NONE, "only_after": ""}])
    else:
        out["say"] = "I see." if any(c in new for c in CLAIMS) else "Yes, so it is."
    return out


def jev(r):
    if "action" in r["questions"]:
        return {k: .92 if k == ("thank" if "gave" in r["state"]["just_now"] or "mended" in r["state"]["just_now"] else "own words") else .02 for k in WHICH["action"]["criteria"]}
    x = r["state"]["just_now"]
    p = {"weigh": .1, "answer": .9 if "to you" in x or "your" in x else .1, "soon": .1, "binds": .9 if "I will bring" in x or "I will mend" in x else .1, "claims": .9 if any(c in x for c in CLAIMS) else .1}
    return {k: p[k] for k in r["questions"]}


class Now(Impressions):
    """Thinks on two nights only, to keep the calls few."""
    name = "impressions"

    def news(self, who, state):
        return (99, True) if self.clock // DAY in NIGHTS else (0, False)


def live(name, opus):
    man = Man(name)
    life = Village(53, scripts={"tomas": man}, heed="steps", talk=True, impressions=True, seed=53, models=Models(
        cap=99999, opus_cap=99999, jev_cap=99999, jev=FakeJev(jev), claude=FakeClaude(lambda r: opus(r) if r["system"] == SYSTEM else stand_in(r))))
    man.body, man.world = life.world.bodies["tomas"], life.world
    life.world.year["storms"] = [list(x) for x in STORM]
    ada = life.minds["ada"]
    ada.module("impressions").__class__ = Now
    talk, step = ada.module("talk"), ada.module("talk").step
    def watch(state, percept, rng):
        life.seen = (state, percept)
        return step(state, percept, rng)
    talk.step = watch
    apart = life.after_tick
    def after(t, who):
        apart(t, who)
        man.body.food = man.body.rest = man.body.warmth = man.body.health = .9
    life.after_tick = after
    life.step(20 * DAY + 9 * 60)
    for _ in range(12 * 60):            # the next morning, once both stand in her house
        life.step(1)
        if life.world.bodies["ada"].place == "house" and "tomas" in life.seen[1]["seen"]:
            break
    else:
        raise RuntimeError("they did not meet")
    del talk.step
    return life


def questions(life):
    """The same three sentences, with and without what she makes of him: [(sentence, with?, request)]"""
    (state, percept), talk = life.seen, life.minds["ada"].module("talk")
    assert state["impressions"]["tomas"]["lines"]
    out = []
    for text, claims in ASKS:
        for knows in (True, False):
            mine = {**state, **({} if knows else {"impressions": {}})}
            item = {"text": f"tomas said to you: {text}", "when": talk.clock, "words": True, "soon": False, "binds": True, "level": "respond", "grave": False, "facts": None, "key": None, "claims": claims}
            twin = copy.deepcopy(talk)
            twin.weighed = []
            out.append((text, knows, twin.ask("tomas", [item], mine, percept, "sonnet")["request"]))
    return out


def main(real):
    models = Models(LOG if real else None, live=not real or not os.path.exists(LOG), cap=18, opus_cap=6, **({} if real else {"claude": FakeClaude(lambda r: opinion(r) if r["system"] == SYSTEM else SILENT)}))
    def ask(name, who, r):
        return models.fetch(models.key(name, who, r), name, r)
    for name in PEOPLE:
        life = live(name, lambda r: ask("opus", name, r))
        ada, m = life.minds["ada"], life.minds["ada"].module("impressions")
        print(f"\n{'=' * 30} the one who {name}\nin truth: " + "; ".join(f"day {t // DAY}: {x}" for t, x in life.minds["tomas"].done if x not in [s[2] for s in SMALL]))
        print("not done:", life.minds["tomas"].todo, "| alive:", life.living())
        print("on record, all that weighs:")
        for e in m.entries("tomas", ada.state):
            if e[2] >= 1:
                print(f"   [{e[0]}] day {e[1] // DAY}: {e[6]}")
        for h in m.history:
            print(f"\nnight {h['minute'] // DAY}, what Opus makes of it: {h['thought']}")
            for x in h["lines"]:
                print(f"   - {x['so']}  on {x['on']} against {x['against']}")
            for x in h["refused"]:
                print("   REFUSED", x)
        asked = questions(life)
        with ThreadPoolExecutor(6) as pool:
            keys = [models.key("sonnet", name, r) for _, _, r in asked]
            answers = list(pool.map(lambda k, q: models.fetch(k, "sonnet", q[2]), keys, asked))
        for (text, knows, r), a in zip(asked, answers):
            print(f"\n{text}\n   {'WITH what she makes of him' if knows else 'without'}: {a['say'] or '(nothing)'}   ({a['tone']})\n      why: {a['why']}")
            for x in a["opens"]:
                print("      opens:", {k: v for k, v in x.items() if v not in ([], NONE, "")})
    print("\ncalls:", {k: v for k, v in models.spent.items()})
    return models


if __name__ == "__main__":
    main(sys.argv[1:] == ["real"])
