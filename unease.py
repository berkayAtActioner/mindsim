"""Noticing that something is going wrong, without a rule for each way it can.

Every few waking hours code writes a sheet of facts on how things have gone. Jev reads it and nearly always lets it pass. If
it does not, Sonnet reads the same sheet and says whether something is wrong, what, and what to do instead. That becomes a reason
to think again about the goals (planning.py). It picks no acts and sets no goals. Design and test: docs/design/unease.md.

Not in MODULES: pass it as an extra (`Life(plans=True, unease="steps")`).
"""
import json

from mind import IDLE, WANDER, Module
from models import claude_request, jev_request

_ask = lambda text, yes, no: {"type": "noul", "instructions": text, "criteria": {"true": yes, "false": no}}
QUESTIONS = {
    "wrong": _ask("Is something going wrong that calls for doing something other than they are doing?",
                  "What they do does not get them what they need, or they overlook something that matters, and it will not mend by itself.",
                  "Things go as they should, or what is bad will pass by itself or is already being seen to."),
    "fruitless": _ask("Do they keep putting effort into something that does not work?",
                      "The same thing was tried several times lately and nothing, or next to nothing, came of it.",
                      "What they do brings something, or it failed only once or twice."),
    "unused": _ask("Do they suffer from something while help for it is within reach and unused?",
                   "A need is low, or falling lower day by day, and something within reach would help, but they do not use it.",
                   "No need is low, or they are already using what helps, or nothing would help."),
    "worse": _ask("If they go on like this for a few days, will they be in serious trouble?",
                  "Going by how things have changed, a need or something they depend on will run out or do them harm.",
                  "Things are steady, or get better, or go up and down as usual.")}

SYSTEM = """You get a sheet of facts on how someone in some world has fared lately. Say whether something is going wrong that calls for \
doing something other than they are doing.

Look at the course of things, not at one number. Does what they do bring what it should? Is a need low, or lower day by day, though help is within reach? \
Does something they depend on run down with nothing done about it? Has something changed that they go on ignoring?

Most of the time nothing is wrong. One failure, a hungry hour before a meal, tiredness after work, a cold walk or a store that is used as it \
is meant to be are no trouble. Nor is what they have already noticed, unless a day or more has gone by and nothing was done about it."""
WORSE = """

This look is out of turn, because a need fell far since the last one. If something noticed before has only got worse, what was done about it does \
not work, and that is trouble, however short a time ago it was."""
ANSWER = {"type": "object", "additionalProperties": False, "required": ["why", "trouble", "what", "instead"], "properties": {
    "why": {"type": "string", "description": "one or two sentences: the facts that decide it"},
    "trouble": {"type": "boolean"},
    "what": {"type": "string", "description": "one sentence to them, as \"you ...\": what is going wrong. Empty if nothing is"},
    "instead": {"type": "string", "description": "one sentence: what to do about it, with what the sheet shows is there. Empty if nothing is wrong"}}}


class Unease(Module):
    name = "unease"
    EVERY = 240             # minutes between looks
    REST = 720              # minutes of quiet after something was noticed; doubles for each one noticed in the 4 days before
    LATELY, BEFORE = 360, 1440
    AGO = (1440, 720, 360)  # a need is told as it was so many minutes ago
    LONG = 4 * 1440         # how far back it is remembered how each thing worked
    FALL, LOW, LOW_VITAL = 20, 30, 50   # a need this much lower than at the last look, and this low, ends the quiet
    MOST = 14               # lines on what is within reach

    def __init__(self, ask="steps"):
        if ask not in ("steps", "sonnet", "nobody"):
            raise ValueError(ask)
        self.ask = ask
        self.clock, self.next, self.count = 0, self.BEFORE, 0
        self.wait = self.EVERY
        self.waiting = None
        self.then = None            # the needs at the last look
        self.looked = 0             # when that was
        self.last = None            # the needs a tick ago
        self.running = None         # what the body is doing: [action id, "walking", "sleep", ...]
        self.hours = []             # [[from, {doing: [minutes, {need: change}]}]], in pieces of 6 hours
        self.strolls = []           # [[from, minutes spent looking about]], in the same pieces
        self.met = {}               # everything ever in sight -> [when first, was it looking about then]
        self.busy = {}              # what it was busy with -> [[from, minutes]], in pieces
        self.doing = {}             # action id -> [verb, thing, needs when it began]
        self.did = []               # [when, "verb, thing", what came of it]
        self.oldest = {}            # "verb, thing" -> the last try there ever was, as below
        self.worked = {}            # "verb, thing" -> [[when, minutes, did it bring anything, {need: change}]], of the last days
        self.body = []              # [when, {need: 0 to 100}], every half hour
        self.lows = []              # [{need: lowest}], one a day, today last
        self.stores = []            # [{"thing state": amount}], one a day, today's first value last
        self.lines = []             # the record as told at the last look, also for whoever thinks next
        self.noticed = []           # {minute, what, instead}
        self.history = []

    def step(self, state, percept, rng):
        nature, thoughts = percept["nature"], []
        self.take_down(state, percept)
        for a in percept["answers"]:
            if self.waiting and a["id"] == self.waiting["id"]:
                x, self.waiting = self.waiting, None
                if "trouble" in a["answer"]:
                    self.settle(x, a["answer"])
                elif self.wakes(p := {k: v["noul"] for k, v in a["answer"].items()}):
                    thoughts = [self.up({**x, "jev": p}, nature)]
                else:
                    self.wait = self.EVERY
                    self.history.append({"minute": x["minute"], "jev": p, "trouble": False})
        level = self.level(percept)
        worse = self.worse(level, nature) if self.clock < self.next else []
        if self.ask != "nobody" and (self.clock >= self.next or worse) and not self.waiting and not self.being_met(state, percept):
            self.next = max(self.next, self.clock + self.wait) if worse else self.clock + self.wait
            self.count += 1
            x = {"id": f"u{self.count}", "minute": self.clock, "sheet": self.sheet(state, percept)}
            if worse:
                x["sheet"]["why_look_now"] = f"since the last look, {(self.clock - self.looked) / 60:.0f} hours ago: {', '.join(worse)}"
                x["worse"] = True
            self.then, self.looked = level, self.clock
            if self.ask == "sonnet":
                thoughts = [self.up({**x, "jev": {}}, nature)]
            else:
                self.waiting = x
                thoughts = [{"id": x["id"], "cost_ticks": nature.ticks(1 / 60), "model": "jev",
                             "request": jev_request(x["sheet"], QUESTIONS)}]
        return {"thoughts": thoughts, "unease": self.noticed[-1] if self.noticed else None, "worked": self.lines}

    @staticmethod
    def wakes(p):
        """Is it worth a closer look?"""
        return p["wrong"] >= 0.3 or max(p["fruitless"], p["unused"], p["worse"]) >= 0.6

    def up(self, x, nature):
        self.waiting = {**x, "id": x["id"].rstrip("+") + "+"}
        return {"id": self.waiting["id"], "cost_ticks": nature.ticks(1), "model": "sonnet",
                "request": claude_request("sonnet", SYSTEM + WORSE * bool(x.get("worse")), json.dumps(x["sheet"], indent=1), ANSWER)}

    def settle(self, x, a):
        self.history.append({"minute": x["minute"], "jev": x["jev"], **a})
        if a["trouble"] and a["what"].strip():
            self.noticed = [*self.noticed, {"n": len(self.noticed) + 1, "minute": self.clock, "again": any(self.clock - x["minute"] < 4 * 1440 for x in self.noticed), "what": a["what"].strip(), "instead": a["instead"].strip()}]
            lately = sum(self.clock - x["minute"] < 4 * 1440 for x in self.noticed)
            self.wait, self.next = self.EVERY, self.clock + self.REST * 2 ** min(lately - 1, 3)
        else:
            self.wait = min(2 * self.wait, 1440)
            self.next = self.clock + self.wait

    def worse(self, level, nature):
        """Has a need fallen far since the last look, or does one stay at the bottom? Then no quiet holds."""
        if not self.then:
            return []
        out = []
        for n, v in level.items():
            fell = self.then[n] - v
            if fell >= self.FALL and v <= (self.LOW_VITAL if n in nature.vital else self.LOW):
                out.append(f"{n} fell from {self.then[n]:.0f} to {v:.0f}")
            elif v <= 2 and self.clock - self.looked >= self.EVERY:
                out.append(f"{n} is still at {v:.0f}")
        return out

    def being_met(self, state, percept):
        """Is it busy with what serves a need, and is that need rising? Then this can wait."""
        if not self.body:
            return False
        past = self.at(60)
        return any(100 * (1 - percept["deficit"][n]) > past[n] + 1 for verb, *_ in self.doing.values()
                   for n in percept["nature"].verbs.get(verb, {}).get("serves", ()))

    # ---- taking down what happens

    def take_down(self, state, percept):
        nature, ticks = percept["nature"], percept["nature"].tick_minutes
        self.clock += ticks
        level = self.level(percept)
        new_day = not self.lows or self.clock // 1440 > (self.clock - ticks) // 1440
        if new_day:
            self.lows = [*self.lows[-4:], dict(level)]
            self.stores = [*self.stores[-4:], self.amounts(state, percept)]
        self.lows[-1] = {n: min(v, self.lows[-1][n]) for n, v in level.items()}
        for k, v in self.amounts(state, percept).items():
            self.stores[-1].setdefault(k, v)
        last = self.last
        self.last = level
        if not self.body or self.clock - self.body[-1][0] >= 30:
            self.body = [*self.body, [self.clock, level]][-52:]
        for e in percept["events"]:
            if e["type"].startswith("action_") and e["type"] != "action_started" and e.get("action") in self.doing:
                verb, thing, began = self.doing.pop(e["action"])
                if verb not in ("go_to", "wait", "wander"):
                    self.judge(verb, thing, began, level, e, percept)
                    self.did.append([self.clock, name_of(verb, thing), self.outcome(verb, thing, began, level, e, state, percept)])
            elif not e["type"].startswith("action_") and e["type"] not in ("appeared", "vanished"):
                here = [n for n, x in percept["seen"].items() if x["minutes"] == 0]
                self.did.append([self.clock, "what happened", e["text"] + (f", at {here[0]}" if len(here) == 1 else "")])
        for c in (c for c in state.get("commands", ()) if "do" in c):
            self.doing[c["id"]] = [c["do"], c.get("target"), {**level, "at": self.clock}]
        self.weigh(state, percept, last, level)
        now = self.what(state)
        spans = self.busy.setdefault(now, [])
        if spans and spans[-1][0] // 30 == self.clock // 30:
            spans[-1][1] += ticks
        else:
            spans.append([self.clock, ticks])
        old = self.clock - self.LATELY - self.BEFORE
        if self.clock % 30 < ticks:
            self.lines = self.record() + self.efforts() + self.looking_about()
            self.did = [x for x in self.did if x[0] > old]
            self.hours = [x for x in self.hours if x[0] > self.clock - self.LONG]
            self.strolls = [x for x in self.strolls if x[0] > self.clock - self.LONG]
            self.oldest = {**self.oldest, **{k: v[-1] for k, v in self.worked.items()}}
            self.worked = {k: v for k, v in ((k, [x for x in v if x[0] > self.clock - self.LONG]) for k, v in self.worked.items()) if v}
            self.busy = {k: v for k, v in ((k, [s for s in v if s[0] > old]) for k, v in self.busy.items()) if v}

    def weigh(self, state, percept, last, level):
        """What this minute did to the body, set down under what the body was doing, and what came in sight for the first time."""
        ticks = percept["nature"].tick_minutes
        for e in percept["events"]:
            if e["type"] == "action_started":
                verb = self.doing.get(e.get("action"), [None])[0]
                self.running = [e["action"], {"go_to": "walking", "wander": "strolling", "wait": "waiting"}.get(verb, (verb or "").replace("_", " "))]
        piece = self.clock // 360 * 360
        if last:
            if not self.hours or self.hours[-1][0] != piece:
                self.hours = [*self.hours, [piece, {}]]
            empty = [n for n, v in last.items() if v <= 0.1]            # what a minute costs does not show there, but what emptiness costs does
            doing = f"any hour with {' and '.join(empty)} at 0" if empty else self.running[1] if self.running else "waiting"
            x = self.hours[-1][1].setdefault(doing, [0, dict.fromkeys(level, 0.0)])
            x[0] += ticks
            x[1] = {n: round(x[1].get(n, 0.0) + v - last[n], 4) for n, v in level.items()}
        ended = {e.get("action") for e in percept["events"] if e["type"].startswith("action_") and e["type"] != "action_started"}
        if self.running and self.running[0] in ended:
            self.running = None
        self.doing = {k: v for k, v in self.doing.items() if k not in ended}
        looking = state.get("intention") == WANDER
        if looking:
            if not self.strolls or self.strolls[-1][0] != piece:
                self.strolls = [*self.strolls, [piece, 0]]
            self.strolls[-1][1] += ticks
        for name in percept["seen"]:
            self.met.setdefault(name, [self.clock, looking])

    def efforts(self):
        """What an hour of each thing it does means for the body: walking and rest have their price too."""
        total = {}
        for _, piece in self.hours:
            for k, (minutes, change) in piece.items():
                x = total.setdefault(k, [0, {}])
                x[0] += minutes
                x[1] = {n: x[1].get(n, 0.0) + v for n, v in change.items()}
        out = []
        for k, (minutes, change) in sorted(total.items(), key=lambda x: -x[1][0]):
            does = [f"{n} {'up' if v > 0 else 'down'} {abs(v):.0f}" for n, v in ((n, 60 * v / minutes) for n, v in change.items()) if abs(v) >= 1]
            if minutes >= 60 and does:
                out.append(f"{k}: {minutes / 60:.0f} hours in the last 4 days; an hour of it meant {', '.join(does)}")
        return out[:8]

    def looking_about(self):
        """What it has cost in time to look for something new, and what that showed."""
        minutes = sum(m for _, m in self.strolls)
        if minutes < 60:
            return []
        new = [k for k, (t, _) in self.met.items() if t > max(self.clock - self.LONG, 1)]
        last = max((t for t, _ in self.met.values()), default=0)
        return [f"looking about for something new: {minutes / 60:.0f} hours in the last 4 days; " + (
            f"seen for the first time in those days: {', '.join(new[-8:])}" if new else "nothing came in sight that was not known before") + (
            f"; the last new thing came in sight {(self.clock - last) / 1440:.1f} days ago" if last > 1 else "")]

    @staticmethod
    def level(percept):
        return {n: 100 * (1 - percept["deficit"][n]) for n in percept["nature"].body}

    def what(self, state):
        """What it is busy with, the way there included."""
        thing, verb = state.get("intention"), state.get("errand")
        if thing in (WANDER, IDLE, None) or verb == "wait":
            return "strolling about" if thing == WANDER else "doing nothing in particular"
        if verb is None:                # worlds and minds without goals choose the thing, and the act on arrival
            verb = next((v for v, t, _ in self.doing.values() if t == thing and v != "go_to"), None)
        return name_of(verb, thing) if verb else f"going to {thing}"

    def outcome(self, verb, thing, began, level, event, state, percept):
        """The world's words, unless they say nothing, and what it did."""
        how, out = percept["nature"].verbs[verb], []
        if event["type"] == "action_interrupted":
            out.append("broken off")
        elif event["type"] != "action_done" or event["text"] not in ("you finished", "you arrived"):
            out.append(event["text"])
        for n in how.get("serves", ()):
            rose = level[n] - began[n]
            out.append(f"{n} " + ("full" if level[n] > 98 else f"up {rose:.0f}" if rose >= 0.5 else "no better"))
        if how.get("takes") and "carrying" in percept["senses"]:
            out.append(f"in the hands after: {percept['senses']['carrying']}")
        return ", ".join(out) or "done"

    def judge(self, verb, thing, began, level, event, percept):
        """Did it bring what such an act is for, and what else did it do to the body? Broken off with nothing says nothing."""
        how = percept["nature"].verbs[verb]
        if not how.get("serves") and not how.get("takes"):
            return
        good = any(level[n] - began[n] >= 0.5 or level[n] > 98 for n in how.get("serves", ())) or bool(
            how.get("takes")) and percept["senses"].get("carrying", "nothing") != "nothing"
        if good or event["type"] != "action_interrupted":
            self.worked.setdefault(name_of(verb, thing), []).append([self.clock, max(1, self.clock - began["at"]), good, {
                n: round(level[n] - began[n], 2) for n in level}])

    def record(self):
        """How each thing has worked lately, and since when it no longer does. Counts alone would hide a change."""
        out = []
        for what, tries in sorted(self.worked.items(), key=lambda x: -len(x[1])):
            good = [x for x in tries if x[2]]
            last = len(tries) - 1 - max((i for i, x in enumerate(tries) if x[2]), default=-1)
            line = f"{what}: brought something {len(good)} of {len(tries)} times"
            if last and good:
                line += f"; but nothing the last {last} times" * (last > 1) + f"; it last brought something {(self.clock - good[-1][0]) / 60:.0f} hours ago"
            minutes = sum(x[1] for x in good)
            does = {n: 10 * sum(x[3][n] for x in good) / minutes for n in good[0][3]} if good else {}
            does = [f"{n} {'up' if v > 0 else 'down'} {abs(v):.0f}" for n, v in does.items() if abs(v) >= 1]
            if does:
                line += f"; when it did, 10 minutes of it meant {', '.join(does)}"
            out.append(line)
        # What was tried longer ago is not untried. Without this an orchard that failed was "untried" after four days.
        out = out[:12]
        for what, x in sorted(self.oldest.items(), key=lambda x: -x[1][0])[:6]:
            if what not in self.worked:
                out.append(f"{what}: not done in the last 4 days; the last time, {(self.clock - x[0]) / 1440:.1f} days ago, it brought {'something' if x[2] else 'nothing'}")
        return out

    @staticmethod
    def amounts(state, percept):
        return {f"{name} {k}": round(v, 2) for name, thing in {**state.get("known", {}), **percept["seen"]}.items()
                for k, v in thing.get("state", {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool)}

    def at(self, ago):
        """The needs so many minutes ago, or as early as is known."""
        return next((v for t, v in reversed(self.body) if t <= self.clock - ago), self.body[0][1])

    # ---- the sheet

    def sheet(self, state, percept):
        nature, amounts = percept["nature"], self.amounts(state, percept)
        level = {n: 100 * (1 - percept["deficit"][n]) for n in nature.body}
        senses = {k: v for k, v in percept["senses"].items() if isinstance(v, (bool, str)) and k != "arms_full"}
        ago = [m for m in self.AGO if self.clock - self.body[0][0] >= m - 30]
        days = lambda rows, k: [r[k] for r in rows if k in r]
        within = []
        for name, thing in sorted({**state.get("known", {}), **percept["seen"]}.items(), key=lambda x: (x[1].get("minutes", 0), x[0])):
            uses = [f"{v.replace('_', ' ')} for {' and '.join(how['serves'])}" if how.get("serves") else f"{v.replace('_', ' ')} gives {how['takes'][thing['kind']]}"
                    for v, how in nature.verbs.items() if thing["kind"] in how.get("on", ()) and (how.get("serves") or thing["kind"] in how.get("takes", {}))]
            if uses:
                within.append(f"{name}" + (f" (looks: {thing['kind']})" if thing["kind"] != name else "") + "".join(
                    f", {k} {v:.3g}" for k, v in thing.get("state", {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool)) + f": {', '.join(uses)}")
        return {**compose(
            lately=self.window(0, self.LATELY), before=self.window(self.LATELY, self.LATELY + self.BEFORE),
            now="; ".join(k if v is True else f"not {k}" if v is False else f"{k}: {v}" for k, v in senses.items()),
            body={n: ([[m // 60, self.at(m)[n]] for m in ago], level[n], days(self.lows[-5:-1], n)) for n in nature.body},
            stores={k: (days(self.stores[-5:-1], k), v) for k, v in amounts.items()},
            within=within[:self.MOST],
            aims=[g["aim"] + (f" (nothing done for it in {g['idle'] / 1440:.0f} days)" if g.get("short") and g["idle"] >= 1440 else "")
                  for g in state.get("goals", ()) or ()],
            noticed=[f"{(self.clock - x['minute']) / 1440:.1f} days ago: {x['what']}" + (f" They were told: {x['instead']}" if x["instead"] else "") for x in self.noticed[-3:]]),
            "how_each_thing_has_worked_in_the_last_4_days": self.record() or ["nothing tried yet"],
            "what_an_hour_of_each_means_for_the_body": self.efforts() or ["not known yet"],
            "looking_about": self.looking_about() or ["hardly any in the last 4 days"]}

    def window(self, since, until):
        """[(what, minutes, [(what came of it, times)])], the longest first"""
        inside = lambda t: self.clock - until < t <= self.clock - since
        minutes = {k: sum(m for t, m in v if inside(t)) for k, v in self.busy.items()}
        rows = []
        for k in {*minutes, *(what for t, what, _ in self.did if inside(t))}:
            came = {}
            for t, what, out in self.did:
                if what == k and inside(t):
                    came[out] = came.get(out, 0) + 1
            if minutes.get(k, 0) >= 5 or came:
                rows.append((k, minutes.get(k, 0), sorted(came.items(), key=lambda x: (-x[1], x[0]))[:4]))
        return sorted(rows, key=lambda r: (-r[1], r[0]))[:10]


def name_of(verb, thing):
    return verb.replace("_", " ") + (f", {thing}" if thing else "")


def compose(lately, before, now, body, stores, within, aims, noticed):
    """The sheet as models read it. Also used for situations from other worlds (unease_check.py)."""
    def spell(rows):
        return [what + (f", {minutes:.0f} minutes" if minutes >= 1 else "") + (": " + "; ".join(f"{out}" + (f" ({n} times)" if n > 1 else "") for out, n in came) if came else "")
                for what, minutes, came in rows] or ["nothing"]
    return {
        "in_the_last_6_hours": spell(lately), "in_the_24_hours_before_that": spell(before), "now": now,
        "body_0_to_100": {n: ", ".join([f"{v:.0f} {h} hours ago" for h, v in past] + [f"{level:.0f} now"]) + (
            f"; lowest on the last days: {', '.join(f'{x:.0f}' for x in low)}" if low else "") for n, (past, level, low) in body.items()},
        "stores_and_other_amounts": {k: (f"on the last mornings {', '.join(f'{x:.3g}' for x in past)}; " if past else "") + f"{v:.3g} now" for k, (past, v) in stores.items()},
        "within_reach": within or ["nothing they know of"], "what_they_are_out_to_do": aims or ["no plans"],
        "noticed_before": noticed or ["nothing"]}
