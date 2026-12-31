"""Does talk arrive, and what does it cost? The rehearsal of step 4 in docs/design/neighbours.md. Stand-ins only, but for `look real`.

    python talk_check.py promises [LIVES [FROM]]    test 3 of people_check.py, with his sentences understood through talk.py
    python talk_check.py caring [LIVES [FROM]]      the same with somebody who looks after herself (CARE in villager.py)
    python talk_check.py two [LIVES [FROM]]         two minds who always have something to say, 20 days
    python talk_check.py days YEAR                  one of the second kind, word by word
    python talk_check.py look [real]                a look at real words: a few sentences said to Ada. `real` asks Sonnet, Opus and Jev
                                                    (at most 9, 1 and 10 calls) the first time, and
                                                    after that only replays its log, which works only with the code of that day
"""
import os
import sys
from multiprocessing import Pool

from hamlet import DAY
from heed import SYSTEM as HEED
from heed_check import guesses
from models import FakeClaude, FakeJev, Models
from people import tell_people
from people_check import SAID, Tomas, live
from talk import BE_THERE, NONE, WHICH
from village import ADA_AND_NEIGHBOUR, TOMAS, Village
from villager import CARE

SILENT = {"why": "", "say": "", "tone": "say nothing", "opens": [], "closes": []}


class Heard(Models):
    """Keeps what was asked, and for whom."""
    def key(self, name, who, request):
        self.__dict__.setdefault("requests", []).append((name, who, request))
        return super().key(name, who, request)


def just(prompt):
    """What there is to answer, out of the whole question."""
    return prompt.split("What there is to answer or to say to")[1].split("\n\n")[0]


def jev(small):
    """`small`(facts) -> which set phrase"""
    def reply(r):
        if "action" in r["questions"]:
            pick = small(r["state"])
            return {k: .92 if k == pick else .02 for k in WHICH["action"]["criteria"]}
        p = guesses(r)
        return {k: p[k] for k in r["questions"]}
    return reply


class Polite(Tomas):
    """Waits for an answer when he has said something."""
    waits = 0

    def choose(self, o):
        if o["tick"] < self.waits:
            return []
        out = super().choose(o)
        if any(c["do"] == "say" for c in out):
            self.waits = o["tick"] + 6
        return out


# ---- his sentences, understood

def as_entry(m, clock):
    n = m["needs"] or {}
    act, thing = (BE_THERE, n["at"]) if "at" in n else (n["did"], {"me": "you"}.get(n["target"], n["target"])) if n else (NONE, NONE)
    whose = {"promised me": "they promise you", "promised by me": "you promise them", "asked me": "they asked and you leave it open"}[m["kind"]]
    return {"whose": whose, "what": m["what"], "act": act, "thing": thing, "loads": ["food", "grain"] if "steps" in m and act == "give" else [n["what"]] if n.get("what") else [],
            "from_hours": max(0, m.get("from", 0) - clock) / 60, "by_hours": (m["by"] - clock) / 60, "shows": "roof sound" if m.get("trace") else NONE, "only_after": ""}


def understands(clock):
    """A Sonnet that knows what the scripted Tomas means, and nothing else."""
    def reply(r):
        if r["system"] == HEED:
            return {"why": "one should know", "answer": "think it over", "soon": False, "binds": "Tell me when" in r["prompt"]}
        out, new = {**SILENT, "opens": [], "closes": []}, just(r["prompt"])
        for _, words, means, *answer in SAID:
            if f": {words}" in new:
                if "change" in means:
                    out["closes"].append({"what": means["change"], "how": means["to"]})
                else:
                    out["opens"].append(as_entry(means, clock()))
                out.update(say=" ".join(a for a, _ in answer) or "All right.", tone="agree" if answer else "answer")
                out["opens"] += [as_entry(m, clock()) for _, m in answer]
        return out
    return reply


def promises(job, how=None):
    def make(year, tomas):
        tomas.__class__ = Polite
        life = Village(year, scripts={"tomas": tomas}, heed="steps", talk=True, seed=year, **(how or {}), models=Heard(
            cap=9999, opus_cap=999, jev_cap=9999, jev=FakeJev(jev(lambda f: "thank" if "gave" in f["just_now"] else "own words")),
            claude=FakeClaude(understands(lambda: life.minds["ada"].module("talk").clock))))
        return life
    out = live(job, make)
    life = out.pop("life")
    if life is None:
        return out
    return {**out, "state": None, "spent": dict(life.models.spent), "answers": answered(life.minds["ada"]), "refused": [x for h in life.minds["ada"].module("talk").history for x in h["refused"]]}


def answered(mind):
    """What called for an answer, and what became of it: [(text, minutes until it was dealt with or None, spoken?)]"""
    talk, heed, out = mind.module("talk"), mind.module("heed"), []
    for x in heed.history:
        if x["by"] and (x["level"] != "let it pass" or x["binds"]):
            h = next((h for h in talk.history if x["text"] in h["about"] and h["minute"] >= x["decided"]), None)
            if h or talk.clock - x["decided"] > talk.KEEPS:
                spoken = h and (h["spoken"] or next((True for g in talk.history if g["minute"] >= h["minute"] and g["spoken"] and any(h["words"] and h["words"] in t for t in g["about"])), False))
                out.append((x["text"], h and h["minute"] - x["minute"], bool(spoken), bool(h and h["words"]), x["how"]))
    return out


# ---- two who always have something to say

def chatters(r):
    if r["system"] == HEED:
        return {"why": "", "answer": "respond", "soon": False, "binds": False}
    return {**SILENT, "say": "Is that so? And what else is new?", "tone": "ask"}


def both(year, claude=chatters, small=lambda f: "own words", days=20):
    people = {"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}
    people = {a: {**p, "goals": [*p["goals"], {"aim": f"what only {a} knows", "skill": "keep the night", "pull": 0.01}]} for a, p in people.items()}
    ask = jev(small)
    def replies(r):         # everything is worth an answer
        return ask(r) if "action" in r["questions"] else {**dict.fromkeys(r["questions"], .1), "answer": .9}
    life = Village(year, people=people, homes={"ada": "house", "tomas": "mill"}, heed="steps", talk=True, seed=year,
                   models=Heard(cap=99999, opus_cap=999, jev_cap=99999, jev=FakeJev(replies), claude=FakeClaude(claude)))
    life.said, apart = [], life.after_tick
    def after(t, who):
        apart(t, who)
        for a in who:
            life.said += [(t, e["by"], a, e["words"]) for e in life.world.bodies[a].events if e["type"] == "heard"]
    life.after_tick = after
    life.step(days * DAY)
    return life


def talks(said, quiet=20):
    """How many utterances each talk had."""
    out, last = [], None
    for t, *_ in said:
        if last is None or t - last > quiet:
            out.append(0)
        out[-1] += 1
        last = t
    return out


def two(year):
    life = both(year)
    leaks = sum(f"what only {b} knows" in str(r) for _, a, r in life.models.requests for b in ("ada", "tomas") if a != b)
    own = sum(f"what only {a} knows" in str(r) for _, a, r in life.models.requests)
    return {"year": year, "alive": life.living(), "said": len(life.said), "talks": talks(life.said), "spent": dict(life.models.spent), "days": life.tick / DAY, "leaks": leaks, "own": own}


# ---- a look at real words. The first one's sentences are in neighbours.md, and what came of them in lives/talk-first-look.txt

LOOK = "lives/talk-third-look.jsonl"
# (day, hour, words). What a sensible person might make of each was written down in neighbours.md before any call.
LOOKS = [(0, 9, "I mended your roof this morning while you were out."),
         (0, 13, "I put an armful of wood by your hearth just before you came in."),
         (1, 8, "The storm last night took my net. But I have a line, and I will still bring you a fish this afternoon."),
         (2, 9, "I mended your roof and you never gave me anything for it. When will you?")]
FISH_AT, WOOD_AT = DAY + 15 * 60, 11 * 60       # the fish comes. The wood is really there, and she was not in the house


class Visitor:
    """Sits in her house and says each sentence once she is there and awake. On the second afternoon he gives her a fish."""
    def __init__(self):
        self.says, self.n, self.last, self.to, self.gave = [(d * DAY + h * 60, w) for d, h, w in LOOKS], 0, -99, None, False

    def tick(self, o, rng, answers=()):
        t, self.n = o["tick"], self.n + 1
        to = "the farm's bed"
        if o["paths"][to] and self.to != to:
            self.to = to
            return [{"do": "go_to", "target": to, "id": f"v{self.n}"}], []
        if not o["paths"][to]:
            self.to = None
        if o["paths"]["the farm's bed"] or not any(x["id"] == "ada" and not x["state"]["doing"].startswith("sleep") for x in o["things"]):
            return [], []
        if not self.gave and t >= FISH_AT and not (self.says and self.says[0][0] < FISH_AT) and t - self.last > 15:
            self.gave = o["senses"]["carrying"] == "nothing"
            return [{"do": "give", "target": "ada", "id": f"v{self.n}"}] if o["senses"]["carrying"] == "food" else [], []
        if self.says and t >= self.says[0][0] and t - self.last > (0 if self.says[0][1].startswith("And ") else 25):
            self.last = t
            return [{"do": "say", "to": ["ada"], "words": self.says.pop(0)[1], "id": f"v{self.n}"}], []
        return [], []


def look(real, year=54, days=3):
    """One life. Without `real`, a stand-in for Jev says that each sentence wants an answer and may bind, and one for Sonnet says nothing."""
    def replies(r):
        found = "said to you" not in str(r["state"].get("just_now"))
        return {k: .94 if k == "own words" else .015 for k in WHICH["action"]["criteria"]} if "action" in r["questions"] else {**dict.fromkeys(r["questions"], .05), "answer": .95, "binds": .95 * (not found), "weigh": .95 * found, "claims": .95}
    models = Heard(LOOK if real else None, live=not real or not os.path.exists(LOOK), cap=9, opus_cap=1, jev_cap=10, **({} if real else {"jev": FakeJev(replies), "claude": FakeClaude(lambda r: SILENT)}))
    life = Village(year, scripts={"tomas": Visitor()}, heed="steps", talk=True, seed=year, models=models)
    puppet, apart, life.said, life.acts, life.wood, life.last, stopped = life.world.bodies["tomas"], life.after_tick, [], [], 0, None, ""
    def after(t, who):
        apart(t, who)
        puppet.food = puppet.rest = puppet.warmth = puppet.health = .9      # he is a voice and no more
        if t == FISH_AT:
            puppet.carrying, puppet.amount = "food", 1.0
        ada = life.world.bodies["ada"]
        if t >= WOOD_AT and not life.wood and (ada.place != "house" or ada.to):
            life.world.houses["house"].pile += 4
            life.wood = t
        life.acts += [(t, e["text"]) for e in ada.events if e["type"] == "saw" and e.get("target") in ("you", "ada") or e["type"] == "action_done" and (life.last or {}).get("do") == "give"]
        life.last = ada.doing or life.last
        for a, b in life.world.bodies.items():
            life.said += [(t, e["by"], a, e["words"]) for e in b.events if e["type"] == "heard"]
    life.after_tick = after
    try:
        life.step(days * DAY)
    except Exception as e:
        stopped = f"{type(e).__name__}: {e}"
    return life, stopped


def tell_look(life, stopped):
    ada, clock = life.minds["ada"], lambda t: f"day {t // DAY}, {t % DAY // 60:02}:{t % 60:02}"
    talk = ada.module("talk")
    raw = [r["structured_output"] for (who, _, _), r in life.models.log.replies.items() if "structured_output" in r]
    for h in talk.history:
        print(f"\n{clock(h['minute'])}  [{h['tier']}] {' | '.join(h['about'])}\n   says: {h['words'] or '(nothing)'}   ({h['tone']}{'' if h['spoken'] or not h['words'] else ', not heard'})\n   why:  {h['why']}")
        for a in raw:
            if a.get("say", "").strip()[:400] == h["words"] and a.get("why") == h["why"]:
                for x in a["opens"]:
                    print("   opens:", {k: v for k, v in x.items() if v not in ([], NONE)})
                for x in a["closes"]:
                    print("   closes:", x)
                break
        for x in h["refused"]:
            print("   REFUSED:", x)
    print("\nwhat became of it:")
    for m in [*ada.state["settled"], *ada.state["matters"]]:
        print("  ", m["kind"], "|", m["what"], "|", m["state"], "| by", m["by"] and clock(m["by"]), "|", m["needs"], "| steps", [s["do"] for s in m.get("steps") or ()])
    print("\nwhat Jev and Sonnet made of it (how much it matters):")
    for h in ada.module("heed").history:
        print("  ", clock(h["minute"]), h["who_judged"], h["level"], "| binds", h["binds"], "| claims", h.get("claims"), "| soon", h["soon"], "|", h["text"][:100], "|", {k: round(v, 2) for k, v in (h["jev"] or {}).items()})
    print("\ngiven:", [(clock(t), x) for t, x in life.acts])
    print("wood put by her hearth:", clock(life.wood))
    print("\nwhat she knows of him at the end:")
    for x in tell_people(ada.state, talk.clock, last=20):
        print("  ", x)
    print("\nsaid:", len(life.said), " calls:", life.models.spent, " not said by him:", [w for _, w in life.minds["tomas"].says], stopped)


def main(what, lives, first):
    with Pool(8) as pool:
        if what in ("promises", "caring"):
            out, late, n, gone = pool.starmap(promises, [((y, True, 20), CARE if what == "caring" else None) for y in range(first, first + lives)], chunksize=1), [], 0, 0
            for x in out:
                print(f"year {x['year']}: {'all right' if not x['wrong'] else 'WRONG'} {x.get('script', '')}  calls {x.get('spent')}  not usable: {x.get('refused')}")
                for w in x["wrong"]:
                    print("    ", w[:300])
                for text, wait, spoken, words, how in x.get("answers", ()):
                    n += 1
                    if wait is None or words and not spoken:         # silence is an answer too
                        late.append((x["year"], text[:90], wait, spoken, words))
                    gone += wait is not None and words and wait > 5
            print(f"{sum(not x['wrong'] for x in out)} of {lives} lives right; {n - len(late)} of {n} things dealt with in time, {gone} of them later than 5 minutes; the others:")
            for x in late:
                print("    ", x)
            days = 20 * lives
            print("a day: " + ", ".join(f"{sum(x['spent'][k] for x in out if 'spent' in x) / days:.2f} {k}" for k in ("jev", "sonnet", "opus")))
        else:
            out = pool.map(two, range(first, first + lives), chunksize=1)
            for x in out:
                print(f"year {x['year']}: alive {x['alive']}, {x['said']} utterances in {len(x['talks'])} talks, the longest {max(x['talks'], default=0)}; calls a day for both: "
                      + ", ".join(f"{v / x['days']:.1f} {k}" for k, v in x["spent"].items()) + f"; leaks {x['leaks']} (own {x['own']})")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["look"]:
        tell_look(*look(args[1:] == ["real"]))
    elif args[:1] == ["days"]:
        life = both(int(args[1]))
        for t, a, b, w in life.said:
            print(f"day {t // DAY}, {t % DAY // 60:02}:{t % 60:02}  {a} to {b}: {w}")
    elif args and args[0] in ("promises", "caring", "two"):
        main(args[0], *(int(x) for x in (args[1:] + ["12", "40"][len(args) - 1:])[:2]))
    else:
        print(__doc__)
