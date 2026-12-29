"""Slow thinking: turns a moment that deserves thought into a plan.

The gut (reflexes, learned value, habit) chooses every action, also while the
actor is thinking. When the router says so, this module files a thought for
the tier the router chose. Some simulated minutes later the answer comes back
as a plan: leanings such as "when food is low, avoid the orchard". Each leaning adds
to the gut's bids in proportion to the need it names, until the plan runs out.

The module never calls a model itself. It returns the request as plain data,
and whoever runs the simulation gets it answered.
"""
from describe import ALWAYS, describe, shown
from memory import EpisodicMemory, Mood
from mind import WANDER, Module, options
from models import claude_request
from router import Router
from rules import Rules

SYSTEM = """You are the slow, deliberate thinking of a small creature. Its gut chooses every \
action by itself: each need draws it towards the kinds of thing known to serve that need, more \
strongly the lower the need is. You do not choose actions. You set leanings that push the gut \
towards or away from places.

A leaning has: when_low (the need that brings it up, or "always"), place, and lean from -1 \
(avoid) to 1 (seek). Its push grows as that need gets lower. About 1 doubles the gut's own pull \
towards a place; about -1 cancels it. "wander" means going somewhere at random, which is how \
unknown places are found. Your new plan replaces the old one entirely, so repeat any old leaning \
worth keeping. No leanings is a valid plan if the gut is doing well.

Needs run from 0 to 100, and 100 is best. The body keeps moving while you think, so your plan \
starts a little later than now. You see only what is written in the message. Use common sense \
about what a place is likely to be, but where its name and what happened there disagree, trust what \
happened."""

RULES = """

Your plan runs out, but you can also leave rules of thumb, which last. The creature will go by them \
at every choice from then on without thinking, so give one only for something that will come up \
again and that experience supports; often none is best. A rule has: when (up to two conditions on \
needs, each below or above a level; empty means always), place, lean (as above, but not growing \
with the need), and why. A rule can save strength as well as seek help, for example by keeping the \
creature from a place until a need is low enough, or by sending it to rest while it waits. Nobody \
else checks your rules: look at what happened since each was made, and take back any that does harm \
or no longer fits, by its id. Rules can pull against each other and against your plan."""


class Deliberator(Module):
    name = "deliberation"

    MINUTES = {"sonnet": 15, "opus": 30}      # a stronger mind takes longer

    def __init__(self, most=2):
        self.most = most            # new rules of thumb at a time
        self.clock = 0
        self.routed = 0             # the last route acted on
        self.waiting = None         # the thought under way
        self.count = 0
        self.plan, self.until = None, 0
        self.history = []           # {minute, reason, tier, plan (None if dropped)}

    def step(self, state, percept, rng):
        self.clock += percept["nature"].tick_minutes
        thoughts, route = [], state.get("route")
        lasting = {"new_rules": [], "dropped_rules": []} if "rules" in state else {}
        for a in percept["answers"]:
            if self.waiting and a["id"] == self.waiting["id"]:
                asked, fits = self.waiting, self.still_fits(percept)
                self.waiting = None
                self.history.append({k: asked[k] for k in ("minute", "reason", "tier")}
                                    | {"plan": a["answer"] if fits else None})
                if fits:
                    self.plan = a["answer"]
                    if lasting:
                        lasting = {"new_rules": self.plan.get("rules", [])[:self.most],
                                   "dropped_rules": self.plan.get("take_back", [])}
                    self.until = self.clock + int(60 * min(max(self.plan["hours"], 1), 48))
                elif not asked["again"]:        # ask once more, about how things are now
                    thoughts = [self.think(asked["reason"], asked["tier"], state, percept, True)]
        if route and route["n"] != self.routed and not self.waiting:
            self.routed = route["n"]
            thoughts = [self.think(route["reason"], route["tier"], state, percept)]
        if self.plan and self.clock >= self.until:
            self.plan = None
        return {**lasting, "thoughts": thoughts, "plan": self.plan, "plan_bids": self.bids(state, percept["nature"]),
                "routed": self.routed or None,
                "thinking_about": self.waiting and self.waiting["reason"]}

    def still_fits(self, percept):
        """An answer is stale if things have changed a lot since the question."""
        now, concerns = percept["deficit"], percept["nature"].concerns
        return all(concerns[k].urge(abs(now[k] - d)) <= 0.3
                   for k, d in self.waiting["deficit"].items())

    def think(self, reason, tier, state, percept, again=False):
        whens = list(percept["nature"].concerns) + [ALWAYS]
        schema = {
            "type": "object", "additionalProperties": False,
            "required": ["thought", "leanings", "hours"],
            "properties": {
                "thought": {"type": "string", "description": "one or two sentences"},
                "leanings": {"type": "array", "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["when_low", "place", "lean"],
                    "properties": {
                        "when_low": {"type": "string", "enum": whens},
                        "place": {"type": "string", "enum": [shown(o) for o in options(state)]},
                        "lean": {"type": "number", "description": "-1 to 1"}}}},
                "hours": {"type": "number", "description": "how long to keep this plan, 1 to 48"}}}
        system = SYSTEM
        if "rules" in state:
            system += RULES
            schema["required"] = schema["required"] + ["rules", "take_back"]
            schema["properties"].update(
                rules={"type": "array", "description": f"new rules, at most {self.most}", "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["when", "place", "lean", "why"],
                    "properties": {
                        "when": {"type": "array", "items": {
                            "type": "object", "additionalProperties": False,
                            "required": ["need", "is", "level"],
                            "properties": {
                                "need": {"type": "string", "enum": whens[:-1]},
                                "is": {"type": "string", "enum": ["below", "above"]},
                                "level": {"type": "number", "description": "0 to 100"}}}},
                        "place": {"type": "string", "enum": [shown(o) for o in options(state)]},
                        "lean": {"type": "number", "description": "-1 to 1"},
                        "why": {"type": "string", "description": "one short sentence"}}}},
                take_back={"type": "array", "items": {"type": "string"},
                           "description": "ids of rules to take back"})
        self.count += 1
        self.waiting = {"id": f"t{self.count}", "reason": reason, "tier": tier, "again": again,
                        "minute": self.clock, "deficit": percept["deficit"]}
        prompt = f"Why you stopped to think: {reason}.\n\n{describe(state, percept)}"
        return {"id": self.waiting["id"], "cost_ticks": percept["nature"].ticks(self.MINUTES[tier]),
                "model": tier,
                "request": claude_request(tier, system, prompt, schema)}

    def bids(self, state, nature):
        out, urges = {}, nature.urges(state["deficit"]) if self.plan else {}
        for x in self.plan["leanings"] if self.plan else ():
            strength = 0.5 if x["when_low"] == ALWAYS else urges[x["when_low"]]
            place = WANDER if x["place"] == "wander" else x["place"]
            out[place] = out.get(place, 0.0) + min(max(x["lean"], -1), 1) * strength
        return {k: min(max(v, -1.0), 1.0) for k, v in out.items()}


def slow_modules(ask="code", rules=False):
    """`ask`: who judges what deserves thought, "jev" or hand-set rules in "code"; "unease": only what unease.py noticed.
    `rules`: whether thinking can leave lasting rules of thumb."""
    return [Mood(), EpisodicMemory(), Router(ask), Deliberator(4 if ask == "unease" else 2)] + [Rules()] * rules
