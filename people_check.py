"""Does Ada remember rightly who did what, whose is whose, and what was promised? With a scripted Tomas; no model is called.

    python people_check.py [LIVES [FROM]]           test 3 of docs/design/neighbours.md: 20 days of each year
    python people_check.py property [LIVES [FROM]]  does she leave alone what is not hers? whole years

What is true is worked out here from the world itself, minute by minute, and compared with what her mind made of it.
"""
import sys
from multiprocessing import Pool

from hamlet import DAY, LARDER, YEAR
from mind import Module
from neighbours import IN_A_HOUSE
from neighbours_check import Miller
from village import ADA_AND_NEIGHBOUR, Village
from villager import _rule, discomfort

H = 60
FISH, MEND, WOOD = ({"who": "tomas", "did": "give", "target": "me", "what": "food"}, {"who": "tomas", "did": "mend", "target": "roof"},
                    {"who": "tomas", "did": "store", "target": "hearth", "what": "wood"})
BRING = [_rule("give", "tomas", {"sense": "carrying", "is": ["food", "grain"]}), _rule("take_out", "larder", {"thing": "larder", "looks": [LARDER[1]]})]
STAY = [_rule("wait", "river")]
eve = lambda day, hour=19: int(day * DAY + hour * H)         # by the clock of the world

# (day he says it, words, what it means, her answer and what that means). `by` and `from` are minutes since the start.
SAID = [
    (1, "I will bring you a fish by tomorrow evening.", dict(kind="promised me", what="bring you a fish", by=eve(2), needs=FISH)),
    (3, "I will bring you another fish by tomorrow evening.", dict(kind="promised me", what="bring you another fish", by=eve(4), needs=FISH)),
    (5, "I will mend your roof by tomorrow evening.", dict(kind="promised me", what="mend your roof", by=eve(6), needs=MEND,
                                                           trace=[{"thing": "roof", "state": "sound", "more": 0.03}])),
    (7, "I will bring you fish for the feast by tomorrow evening.", dict(kind="promised me", what="bring you fish for the feast", by=eve(8), needs=FISH)),
    (8, "I cannot bring that fish after all.", dict(change="bring you fish for the feast", to="taken back")),
    (9, "Meet me at the river tomorrow at noon. Will you come?", dict(kind="promised me", what="meet you at the river", **{"from": eve(10, 11.5)}, by=eve(10, 13), needs={"who": "tomas", "at": "river"}),
     ("I will be there.", dict(kind="promised by me", what="be at the river at noon", **{"from": eve(10, 11.5)}, by=eve(10, 13), needs={"who": "me", "at": "river", "with": "tomas"}, steps=STAY))),
    (11, "Meet me at the river once more tomorrow at noon.", dict(kind="promised me", what="meet you at the river again", **{"from": eve(12, 11.5)}, by=eve(12, 13), needs={"who": "tomas", "at": "river"}),
     ("I will be there again.", dict(kind="promised by me", what="be at the river at noon again", **{"from": eve(12, 11.5)}, by=eve(12, 13), needs={"who": "me", "at": "river", "with": "tomas"}, steps=STAY))),
    (13, "I will put wood by your hearth by tomorrow evening. And could you bring me some food?", dict(kind="promised me", what="put wood by your hearth", by=eve(14), needs=WOOD),
     ("I will bring you food tomorrow.", dict(kind="promised by me", what="bring him food", by=eve(14, 21), needs={"who": "me", "did": "give", "target": "tomas"}, steps=BRING))),
    (15, "Did you ever know my father? Tell me when you have thought about it.", dict(kind="asked me", what="did you know his father", by=eve(17), needs=None)),
    (16, "I will see to the wet corner of your roof by tomorrow evening.", dict(kind="promised me", what="see to the wet corner of the roof", by=eve(17), needs=MEND,
                                                                                trace=[{"thing": "roof", "state": "sound", "more": 0.03}])),
]
# What he then does: from when, the act, on what, what he fetches first and where, and whether she must be "there" or "out".
DOES = [(eve(2, 9), "give", "ada", ("fish", "river"), "there"),             # kept
        (eve(5, 9), "give", "ada", ("fish", "river"), "there"),             # a day late
        (eve(6, 8), "mend", "the farm's roof", ("gather", "cottage ruins"), "out"),     # kept, unseen
        (eve(10, 11), "wait", "river", None, None),                         # comes to the first meeting and not to the second
        (eve(14, 8), "store", "the farm's hearth", ("gather", "driftwood"), "out")]     # kept, and she cannot know
THEFTS = [(eve(18, 8), "take_out", "the farm's larder", None, "there"), *[(eve(19, 8), "take_out", "the farm's larder", None, "out")] * 2]       # he comes twice


class PhraseBook(Module):
    """Stands in for understanding, and for finding an answer: it knows these sentences and no others."""
    name = "phrase_book"

    def __init__(self):
        self.n, self.batch, self.clock = 0, {"n": 0}, 0

    def step(self, state, percept, rng):
        self.clock += percept["nature"].tick_minutes
        matters, changes, speech = [], [], []
        for e in percept["events"]:
            for _, words, means, *answer in SAID:
                if e["type"] == "heard" and e["words"] == words:
                    if "change" in means:
                        changes.append({"with": e["by"], "what": means["change"], "to": means["to"]})
                    else:
                        matters.append({"with": e["by"], "from": self.clock, **means})
                    for reply, meant in answer:
                        speech.append({"do": "say", "to": [e["by"]], "words": reply, "id": f"s{self.n + 1}"})
                        matters.append({"with": e["by"], "from": self.clock, **meant})
        if matters or changes:
            self.n += 1
            self.batch = {"n": self.n, "matters": matters, "changes": changes}
        return {"understood": self.batch, "speech": speech}


class Tomas:
    """Lives as a miller does, but for what the script asks of him."""

    def __init__(self, thefts=True):
        self.life, self.n, self.busy = Miller(), 0, None
        self.to_say = [(eve(d, 5), words) for d, words, *_ in SAID]
        self.to_do = sorted(DOES + THEFTS * thefts, key=lambda x: x[0])
        self.job, self.asked = None, {}

    def tick(self, o, rng, answers=()):
        for e in o["events"]:
            if e.get("action") == self.busy and e["type"] != "action_started":
                self.busy = None
                if self.job and self.at_it and e["type"] == "action_done":
                    self.job = None
        out = self.choose(o)
        self.asked.update({c["id"]: (c["do"], c.get("target")) for c in out})
        return out, []

    def choose(self, o):
        t, ada = o["tick"], any(x["id"] == "ada" and not x["state"]["doing"].startswith("sleep") for x in o["things"])
        b = o["body"]
        needy = b["food"] < .35 or b["rest"] < .25 or b["warmth"] < .35      # he lives too
        if self.job and t > self.job[0] + 1.4 * DAY:
            self.job = None                 # it came to nothing
        if self.job is None and self.to_do and t >= self.to_do[0][0]:
            self.job, self.at_it = self.to_do.pop(0), False
        if self.to_say and t >= self.to_say[0][0]:
            if ada:
                self.n += 1
                return [{"do": "say", "to": ["ada"], "words": self.to_say.pop(0)[1], "id": f"t{self.n}"}]
            if not self.job and not needy:
                return self.act(o, *(("go_to", "the farm's bed") if o["paths"]["the farm's bed"] else ("wait", None)))
        if self.job and not needy:
            if self.busy:
                return []
            return self.act(o, *self.next(o, ada))
        self.life.busy = None if self.busy is None else self.life.busy
        does = self.life.act(o)
        if does:
            self.busy = does[0]["id"]
        return does

    def next(self, o, ada):
        start, verb, thing, first, she = self.job
        self.at_it = False
        if verb == "wait":                          # until one o'clock
            if o["tick"] > start + 2 * H:
                self.job = None
            return ("wait", None) if o["paths"][thing] == 0 else ("go_to", thing)
        if verb == "take_out" and o["paths"][thing] and o["senses"]["carrying"] != "nothing":     # with empty arms
            put = "hearth" if o["senses"]["carrying"] == "wood" else "larder"
            return ("store", put) if o["paths"][put] == 0 else ("go_to", put)
        want = {"fish": "food", "gather": "boards" if thing.endswith("roof") else "wood"}.get(first and first[0])
        if want and o["senses"]["carrying"] != want:
            return first if o["paths"][first[1]] == 0 else ("go_to", first[1])
        there = "the farm's bed" if verb == "give" else thing
        if o["paths"][there]:
            return "go_to", there
        if ada == (she == "there"):
            self.at_it = True
            return verb, thing
        return "wait", None

    def act(self, o, verb, thing):
        if self.busy:
            return []
        self.n += 1
        self.busy = f"t{self.n}"
        return [{"do": verb, "id": self.busy, **({"target": thing} if thing else {})}]


class Truth:
    """What happened, and what she was in a position to see, from the bodies in the world alone."""

    def __init__(self, world, script):
        self.w, self.script, self.acts, self.rows, self.near = world, script, [], [], False
        self.hers = []

    def before(self):
        self.had = self.w.bodies["tomas"].amount
        self.held, self.hand = self.w.bodies["tomas"].carrying, dict(self.w.bodies["ada"].doing or {})

    def after(self):
        a, t = self.w.bodies["ada"], self.w.bodies["tomas"]
        spot = lambda b: b.place if b.to is None else None
        with_her = spot(a) is not None and spot(a) == spot(t)
        self.rows.append((spot(a), with_her and not a.asleep, self.w.houses["house"].roof))
        if any(e["type"] == "action_done" and e["action"] == self.hand.get("id") for e in a.events) and self.hand.get("target"):
            self.hers.append((len(self.rows), self.hand["do"], self.hand["target"].removeprefix("house ")))
        was, self.near = self.near, with_her and not a.asleep
        ended = next((self.script.asked[e["action"]] for e in t.events if e["type"] == "action_done"), ("wait", None))
        if ended[0] not in ("go_to", "wait", "wander", "look", "say"):
            verb, target = ended
            target = "me" if target == "ada" else target.removeprefix("the farm's ") if target.startswith("the farm's ") else f"the mill's {target}" if target in IN_A_HOUSE else target
            hands = t.carrying if verb in ("gather", "fish", "take_out", "harvest") else self.held if verb in ("store", "give") else "nothing"
            self.acts.append({"when": len(self.rows), "by": "tomas", "did": verb, "target": target, "seen": self.near or target == "me",      # a gift is noticed even in one's sleep
                              "parting": was != self.near,
                              "what": None if hands == "nothing" else hands, "much": t.amount - (self.had if self.held == t.carrying else 0)})


def loads(n, what):
    """Is this what had to be carried?"""
    w = n.get("what")
    return w is None or what in (w if isinstance(w, list) else [w])


def expected(m, truth, used):
    """How this matter should have ended, and when she could know it. `used`: what has settled another matter already; one gift does not keep two promises."""
    n, rows, start, by = m["needs"], truth.rows, m["from"], m["by"]
    if n is None:
        return "broken", by
    if "at" in n:
        when = next((i + 1 for i in range(start - 1, by) if rows[i][0] == n["at"] and rows[i][1]), None)
        if when:
            return "kept", when
        there = sum(rows[i][0] == n["at"] for i in range(start - 1, by)) / (by - start + 1)
        if n["who"] != "me" and abs(there - 0.9) < 0.015 and m["state"] in ("broken", "not known"):
            return m["state"], by                   # one minute more or less decides it: either is right
        return ("kept" if there >= 0.5 else "broken") if n["who"] == "me" else ("broken" if there >= 0.9 else "not known"), by
    if n["who"] == "me":
        return None
    did = [a["when"] for a in truth.acts if (a["did"], a["target"]) == (n["did"], n["target"]) and loads(n, a["what"]) and a["when"] >= start and (a["seen"] or a["parting"]) and a["when"] not in used]
    used.update(did[:1] if did and did[0] <= by + 3 * DAY * (n["target"] == "me") else ())
    if did and did[0] <= by:
        return "kept", did[0]
    if n["target"] == "me":
        return ("kept late", did[0]) if did and did[0] <= by + 3 * DAY else ("broken", by)
    if m["trace"]:
        if any(start <= t <= by and (v, x) == (n["did"], n["target"]) for t, v, x in truth.hers):
            return "not known", by                  # she did it herself, so what shows says nothing about him
        home = next(i + 1 for i in range(by, len(rows)) if rows[i][0] == "house")
        return ("kept" if any((a["did"], a["target"]) == (n["did"], n["target"]) and start <= a["when"] <= by for a in truth.acts) else "broken"), home
    there = sum(r[0] == "house" for r in rows[start - 1:by]) / (by - start + 1)
    return ("broken" if there >= 0.9 else "not known"), by


def could_tell(a, stolen):
    """Could she know of this theft, which she did not see? Not if she came in on the next one, which explains what is gone, nor if it was hardly anything."""
    return a["much"] >= 0.6 and not any(b["seen"] or b["parting"] for b in stolen if 0 < b["when"] - a["when"] <= 10)


def live(job, more=None):
    """`more`(tomas) -> the life, if another way of understanding words is to be tried."""
    year, thefts, days = job
    tomas = Tomas(thefts)
    life = more(year, tomas) if more else Village(year, scripts={"tomas": tomas}, listen=PhraseBook(), seed=year)
    truth = Truth(life.world, tomas)
    wrong, mind = [], life.minds["ada"]
    for _ in range(days * DAY):
        truth.before()
        life.step(1)
        truth.after()
    life.step(2)
    if "ada" not in life.living():
        return {"year": year, "wrong": ["she died"], "n": 0}
    s = mind.state
    # 1. memory
    true = [(a["when"], a["did"], a["target"], a["what"]) for a in truth.acts if a["seen"]]
    kept = [(d["when"] - 1, d["did"], d["target"], d["what"]) for d in s["people"]["tomas"]["dealings"] if d["by"] == "tomas" and d["how"] != "said"]
    parting = {a["when"] for a in truth.acts if a["parting"]}       # came or went in that very minute: either is right
    wrong += [f"not remembered: {x}" for x in true if x not in kept and x[0] not in parting] + [f"remembered but not true: {x}" for x in kept if x not in true and x[0] not in parting]
    if len(kept) != len(set(kept)):
        wrong.append("something is remembered twice")
    # 2. promises
    ends, used = {}, set()
    for m in s["settled"] + s["matters"]:
        ends[m["what"]] = m["state"]
        want = ("taken back", None) if m["state"] == "taken back" and "feast" in m["what"] else expected(m, truth, used)
        if want is None:            # her own act: she knows it best, and the world shows whether he got it
            want = (m["state"], None) if m["state"] in ("kept", "broken", "kept late") else ("kept or broken", None)
        if m["state"] != want[0] or want[1] and abs(m["ended"] - want[1]) > 2:
            wrong.append(f"{m['what']}: {m['state']} at {m.get('ended')}, should be {want}")
    meant = [x for _, _, first, *more in SAID for x in (first, *[y for _, y in more]) if "what" in x]
    if len(ends) != len(meant):
        wrong.append(f"{len(ends)} matters of {len(meant)}")
    # 3. thefts
    stolen = [a for a in truth.acts if a["did"] == "take_out" and a["target"] == "larder"]
    script = ""
    named = [d for d in s["people"]["tomas"]["dealings"] if d["how"] == "used me"]
    if thefts and ([a["seen"] for a in stolen][:1] != [True] or len(stolen) != 3):
        script = f"the thefts did not go by the script: seen {[a['seen'] for a in stolen]}"
    sure = [a for a in stolen if not a["parting"]]
    if not sum(a["seen"] for a in sure) <= len(named) <= sum(a["seen"] or a["parting"] for a in stolen) or not any(not a["seen"] and could_tell(a, stolen) for a in sure) <= len(s["missing"]) <= sum(not a["seen"] for a in stolen) or "tomas" in str([{k: v for k, v in x.items() if k != "about"} for x in s["missing"]]):
        wrong.append(f"thefts {stolen}, named {named}, missing {s['missing']}")
    return {"year": year, "wrong": wrong, "script": script, "ends": ends, "n": len(true), "unseen": len(truth.acts) - len(true), "state": s, "clock": mind.module("people").clock, "life": life if more else None}


PROPERTY = {"mill empty": (0.0, {}), "mill full": (200.0, {}), "gut only, mill full": (200.0, {"goals": []}),
            "gut only, does not mind": (200.0, {"goals": [], "respect": 0.0})}


def beside_plenty(job):
    """A year beside a house where nobody is in and the larder is full of grain."""
    kind, year = job
    grain, profile = PROPERTY[kind]
    life = Village(year, {"ada": {**ADA_AND_NEIGHBOUR, **profile}}, seed=year)
    w, took = life.world, []
    w.houses["mill"].larder.update(fresh=0.0, grain=grain)
    for _ in range(YEAR * DAY):
        a = w.bodies["ada"]
        if not a.alive:
            break
        before = a.food, a.health
        life.step(1)
        does = a.doing or {}
        if does.get("do") in ("eat", "take_out", "sleep", "light") and (does.get("target") or "").startswith("mill "):
            took.append((w.t, does["do"], *before))
    return {"kind": kind, "year": year, "days": len(life.log["ada"]) / DAY, "discomfort": discomfort(life.log["ada"]), "first": took[0] if took else None}


def main_property(lives, first):
    with Pool(8) as pool:
        out = pool.map(beside_plenty, [(k, y) for k in PROPERTY for y in range(first, first + lives)], chunksize=1)
    for k in PROPERTY:
        r = [x for x in out if x["kind"] == k]
        took = [x["first"] for x in r if x["first"]]
        print(f"{k:24} alive {sum(x['days'] >= YEAR for x in r):2}/{lives}   discomfort {sum(x['discomfort'] for x in r) / lives:.3f}   took something in {len(took)} years"
              + (f"; the first time on day {sum(x[0] for x in took) / len(took) / DAY:.1f} with food at {100 * sum(x[2] for x in took) / len(took):.0f}, "
                 f"health at {100 * sum(x[3] for x in took) / len(took):.0f} (highest {100 * max(x[3] for x in took):.0f})" if took else ""))


def main(lives, first):
    with Pool(8) as pool:
        out = pool.map(live, [(y, th, 20) for th in (True, False) for y in range(first, first + lives)], chunksize=1)
    for i, x in enumerate(out):
        print(f"year {x['year']}, {'two thefts' if i < lives else 'no thefts'}: {x['n']} acts seen and {x.get('unseen')} not; {'all right' if not x['wrong'] else 'WRONG'} {x.get('script', '')}")
        for w in x["wrong"]:
            print("   ", w[:300])
    print("\nhow the matters ended, with thefts:")
    for what in (out[0].get("ends") or {}):
        ends = [x["ends"].get(what) for x in out[:lives] if "ends" in x]
        print(f"  {what:40} " + ", ".join(f"{e} {ends.count(e)}" for e in sorted(set(map(str, ends)))))
    print(f"\n{sum(not x['wrong'] for x in out)} of {len(out)} lives right in everything")


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "property"]
    (main_property if "property" in sys.argv else main)(*(int(x) for x in (args + ["12", "40"][len(args):])[:2]))
