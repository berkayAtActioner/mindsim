"""Does it matter? What others say and do is let pass, answered with a word, or thought over.

    code    lets pass (or answers as before) what the same person said or did three times with the same verdict
    Jev     four yes/no questions about one thing heard, seen or come to nothing; about a third of a second
    Sonnet  the same facts when Jev is unsure, not told what Jev thought

Each thing is judged by itself, so one sentence does not silence the next. What is to be thought over reaches the planner (planning.py).
What asks for an answer is only marked: nothing here speaks. Nothing here knows which world it is in. docs/design/neighbours.md says why.

Published for one tick each: state["heeded"] = [{"n", "minute", "level", "text", "by", "soon", "binds", "why", "who_judged"}, ...]
    level: one of LEVELS    soon: it cannot wait until tomorrow    binds: a promise, a request, a refusal or a taking back is in it

Not in MODULES: pass it as an extra, together with people.py (`Village(plans=True, heed="steps")`).
"""
import json

from mind import IDLE, PERSON, WANDER, Module
from models import claude_request, jev_request
from people import tell_matter, tell_people

LEVELS = ("let it pass", "respond", "think it over")
_ask = lambda text, yes, no: {"type": "noul", "instructions": text, "criteria": {"true": yes, "false": no}}
QUESTIONS = {
    "weigh": _ask("Someone has just heard, seen or found out what `just_now` says. Does it give them reason to stop and think over what they are going to do, or what to make of someone?",
                  "It may change their plans, or it touches something they own, need, promised or count on, or it shows someone in a new light.",
                  "It is ordinary, or no concern of theirs, or a word in reply settles it and everything goes on as before."),
    "answer": _ask("Would a considerate person in their place say or do some small thing right away because of it?",
                   "They were spoken to and an answer, a greeting or thanks is due, or a small helpful act is called for.",
                   "It was not meant for them, or it needs no answer, or everything has been said."),
    "soon": _ask("Would it be too late to see to it tomorrow?",
                 "Someone is in danger, or the chance or the harm comes within hours.",
                 "It can wait until tomorrow without loss, or there is nothing to see to."),
    "binds": _ask("Does it contain a promise, a request, a refusal, or the taking back of one of these?",
                  "Someone says they will do something, asks for something to be done, says no, or takes such words back.",
                  "It is news, small talk, a feeling, or something done and not said."),
}
SYSTEM = """Someone in some world has just heard, seen or found out something. You get the facts as they know them. Say what a sensible person in their place would do with it:

- "let it pass": nothing to say, to do or to think over. Most of what people around one say and do is like this: small talk between others, everyday work, things already settled.
- "respond": a word or a small act right now is due, such as a greeting, thanks, a short answer, a hand with something, and then all goes on as before.
- "think it over": it may change what they are going to do, or what they think of someone. A request that costs time, a warning, a broken promise, something of theirs taken, news that upsets a plan. \
Also when an answer is due but should be thought about first.

Look at what is between the two and at what they are out to do: the same words can be nothing from one person and much from another. A thing need not be said to them to matter to them."""
ANSWER = {"type": "object", "additionalProperties": False, "required": ["why", "answer", "soon", "binds"], "properties": {
    "why": {"type": "string", "description": "one sentence: the fact that decides it"},
    "answer": {"type": "string", "enum": list(LEVELS)},
    "soon": {"type": "boolean", "description": "true if tomorrow would be too late to see to it"},
    "binds": {"type": "boolean", "description": "true if it contains a promise, a request, a refusal, or the taking back of one"}}}


def level(p):
    return LEVELS[2] if p["weigh"] >= 0.5 else LEVELS[1] if p["answer"] >= 0.5 else LEVELS[0]


def unsure(p, low=0.3, high=0.7):
    """Would a little more or less have changed the verdict?"""
    return low < p["weigh"] < high or p["weigh"] <= low and low < p["answer"] < high


def by_rule(facts):
    """A plain rule, to compare with: what is said to one or done to one's things counts, the rest does not."""
    text, how = facts["just_now"], facts["how_they_know"]
    if how in ("said to them", "said to them and others"):
        return LEVELS[2] if "?" in text else LEVELS[1]
    return LEVELS[2] if how == "found out" or facts["it_touches"] else LEVELS[0]


def compose(just_now, how, touches, before, about, unfinished, doing, body, aims):
    """The facts as models read them. Also used for moments from other worlds (heed_check.py)."""
    return {"just_now": just_now, "how_they_know": how, "it_touches": touches or [],
            "in_the_minutes_before": before or ["nothing said or done"], "what_they_know_of_the_other": about or ["nothing yet"],
            "unfinished_between_them": unfinished or ["nothing"], "what_they_are_doing": doing,
            "body_0_to_100": body, "what_they_are_out_to_do": aims or ["no plans"]}


class Heed(Module):
    name = "heed"
    USUAL = 3           # so many equal verdicts in a row, and code gives the next one
    AT_ONCE = 4         # questions out at a time
    STALE = 30          # minutes after which what was not said to one is no longer worth a question
    BEFORE = 10         # minutes that count as "just before"
    LOOKS = 360         # minutes before the same look of the same person is looked at again

    def __init__(self, ask="steps"):
        if ask not in ("steps", "jev", "sonnet", "rule", "nobody"):       # nobody: takes down what it would ask
            raise ValueError(ask)
        self.ask = ask
        self.clock, self.count, self.missed = 0, 0, 0
        self.queue = []             # noticed, not asked yet
        self.asking = {}            # question id -> what it is about
        self.usual = {}             # what it was, from whom -> the last verdicts by a model
        self.recent = []            # [minute, text], what was said and done lately
        self.looks = {}             # person -> [how they looked, {look: when it was last looked at}]
        self.lost = 0               # how many losses were looked at
        self.known = set()          # persons met
        self.history = []

    def step(self, state, percept, rng):
        nature, thoughts, done = percept["nature"], [], []
        self.clock += nature.tick_minutes
        for a in percept["answers"]:
            x = self.asking.pop(a["id"], None)
            if x is None:
                continue
            if "answer" in a["answer"] and isinstance(a["answer"]["answer"], str):
                done.append(self.verdict(x, a["answer"]["answer"], a["answer"], "sonnet"))
                continue
            p = {k: v["noul"] for k, v in a["answer"].items()}
            if self.ask == "steps" and unsure(p):
                thoughts.append(self.up({**x, "jev": p}, nature))
            else:
                done.append(self.verdict({**x, "jev": p}, level(p), {"soon": p["soon"] >= 0.5, "binds": p["binds"] >= 0.5, "why": ""}, "jev"))
        for x in self.notice(state, percept):
            self.count += 1
            x = {**x, "n": self.count, "minute": self.clock}
            x["facts"] = self.facts(x, state, percept)
            habit = self.habit(x, state)
            if self.ask == "nobody":
                self.history.append(x)
            elif self.ask == "rule":
                done.append(self.verdict(x, by_rule(x["facts"]), {"soon": False, "binds": False, "why": ""}, "code"))
            elif habit:
                done.append(self.verdict(x, habit, {"soon": False, "binds": False, "why": "as always"}, "code"))
            else:
                self.queue.append(x)
        self.recent = [r for r in self.recent if self.clock - r[0] <= self.BEFORE]
        old = [x for x in self.queue if self.clock - x["minute"] > self.STALE and not x["to_me"]]
        self.missed += len(old)
        self.queue = sorted((x for x in self.queue if x not in old), key=lambda x: (not x["to_me"], x["n"]))
        while self.queue and len(self.asking) < self.AT_ONCE:
            x = self.queue.pop(0)
            if self.ask == "sonnet":
                thoughts.append(self.up({**x, "jev": {}}, nature))
            else:
                self.asking[f"h{x['n']}"] = x
                thoughts.append({"id": f"h{x['n']}", "cost_ticks": nature.ticks(1 / 60), "model": "jev", "request": jev_request(x["facts"], QUESTIONS)})
        return {"thoughts": thoughts, "heeded": done}

    def up(self, x, nature):
        self.asking[f"h{x['n']}+"] = x
        return {"id": f"h{x['n']}+", "cost_ticks": nature.ticks(0.2), "model": "sonnet",
                "request": claude_request("sonnet", SYSTEM, json.dumps(x["facts"], indent=1), ANSWER)}

    def verdict(self, x, what, more, who):
        if who != "code" and x["key"]:
            self.usual[x["key"]] = [*self.usual.get(x["key"], []), what][-self.USUAL:]
        out = {"n": x["n"], "minute": x["minute"], "level": what, "text": x["text"], "by": x["by"], "to_me": x["to_me"],
               "soon": bool(more["soon"]), "binds": bool(more["binds"]), "why": more["why"], "who_judged": who}
        self.history.append({**out, "decided": self.clock, "jev": x.get("jev"), "facts": x["facts"]})
        return out

    def habit(self, x, state):
        """What came of the same thing from the same person before. While something is unfinished between them, words may mean
        more than they did, and so may an act that has to do with it."""
        was = self.usual.get(x["key"], []) if x["key"] else []
        if len(was) < self.USUAL or len(set(was)) > 1 or was[0] == LEVELS[2]:
            return None
        for m in state.get("matters", ()):
            n = m["needs"] or {}
            if m["with"] in x["who"] and (not x["act"] or x["act"] == [n.get("did"), n.get("target")] or x["act"][1] in (n.get("at"), *[t["thing"] for t in m["trace"] or ()])):
                return None
        return was[0]

    # ---- what there is to judge

    def notice(self, state, percept):
        profile, out = percept["nature"].temperament, []
        mine = set(profile.get("mine", ()))
        def see(text, how, by=None, to_me=False, key=None, touches=(), who=None, act=None):
            out.append({"text": text, "how": how, "by": by, "to_me": to_me, "key": key, "touches": list(touches), "who": [by] if who is None and by else who or [], "act": act})
        said = [c["words"] for c in state.get("speech", ())]
        self.recent += [[self.clock, f"they said: {w}"] for w in said]
        for name, x in percept["seen"].items():
            if x["kind"] != PERSON:
                continue
            look, (was, when) = x.get("state", {}).get("looks"), self.looks.get(name, [None, {}])
            if name not in self.known and name not in state.get("people", {}):
                see(f"{name} is here, whom they have not met before" + (f", looking {look}" if look else ""), "seen", name)
            elif look and was and look != was and self.clock - when.get(look, -self.LOOKS) >= self.LOOKS:
                see(f"{name} looks {look} now, and looked {was} before", "seen", name, key=f"{name} looks {look}")
                when = {**when, look: self.clock}
            self.known.add(name)
            self.looks[name] = [look or was, when]
        for e in percept["events"]:
            if e["type"] == "heard":
                to = e["to"] or ()
                me = "you" in to
                see(e["text"], "said to them and others" if me and len(to) > 1 else "said to them" if me else "overheard", e.get("by"), me,
                    f"{e.get('by')} says {'to me' if me else 'to others'}: {e['words'].lower().strip()}")
            elif e["type"] == "saw":
                target = e.get("target")
                touches = ["themselves"] if target == "you" else [f"their {target}"] if target in mine else []
                see(e["text"], "seen", e.get("by"), target == "you", f"{e.get('by')} {e['did']} {target} {e.get('what')}", touches, act=[e["did"], "me" if target == "you" else target])
        for e in state.get("own_events", ()):
            just = [d for d in state.get("people", {}).get(e["with"], {}).get("dealings", ())[-5:] if d["how"] != "said" and d["when"] >= self.clock - 3]
            # What was just seen being done, or said, or done by oneself, is one thing and not two.
            if not (e["how"] == "kept" and (just or e["kind"] == "promised by me") or e["how"] in ("taken back", "answered")):
                see(e["text"], "found out", e["with"])
        lost = state.get("missing", ())
        new, self.lost = lost[self.lost:], len(lost)
        for x in new:
            see(f"there is less {x['what']} in your {x['thing']} than you had left ({x['was']:.3g}, now {x['is']:.3g}); you did not see why"
                + (f". Seen near in the hours before: {', '.join(x['about'])}" if x["about"] else ""), "found out", touches=[f"their {x['thing']}"], who=x["about"])
        return out

    def facts(self, x, state, percept):
        people = {n: p for n, p in state.get("people", {}).items() if n in x["who"]}
        matters = [tell_matter(m, self.clock) for m in state.get("matters", ()) if m["with"] in x["who"]]
        about = [line.strip(" -") for line in tell_people({"people": people, "settled": state.get("settled", ())}, self.clock, last=5)]
        before = [t for w, t in self.recent if self.clock - w <= self.BEFORE][-5:]
        self.recent.append([self.clock, x["text"]])
        thing, verb = state.get("intention"), state.get("errand")
        doing = "nothing in particular" if thing in (None, IDLE) else "strolling about" if thing == WANDER else f"{(verb or 'going to').replace('_', ' ')}, {thing}"
        return compose(x["text"], x["how"], x["touches"], before, about, matters, doing,
                       {n: round(100 * (1 - percept["deficit"][n])) for n in percept["nature"].body}, [g["aim"] for g in state.get("goals", ()) or ()])
