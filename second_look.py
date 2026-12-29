"""A second look at an errand: does setting out for this make sense right now?

She sets out at once, as the gut and her goals have it. While she takes the first steps, a judge looks at the errand. If it
says no, she turns round and leaves that thing alone until conditions change, or for two hours.

Judges, with the same facts before them:
    "code"  plain code. Knows only what she has lived: how often this act brought something in such conditions, and what
            being out costs the body now. No model is called.
    "jev"   Jev, a fast and cheap model (about a third of a second). Three yes/no questions at once.
    "both"  code where she has lived enough of the like, or where it sees harm; Jev for what is new to her. What Jev is told
            and asked was mended after its first test; "jev" stays as it was then, so that its answers replay.
    "steps" code where she has lived enough of the like, else Jev, and Sonnet when Jev is unsure. Each step up is slower and
            dearer, and Jev's own doubt says when to take it. Sonnet is not told what Jev thought.
    "sonnet" Sonnet for all of them, to compare with.

Errands that meet a bodily need directly (eating, sleeping, lighting a fire) are not looked at: the body speaks for itself. Nor is bringing
home what is already in the hands.
Not in MODULES: pass it as an extra (`Life(comfort=True, second_look="jev")`). It reads what comfort.py has learned.
"""
from mind import IDLE, WANDER, Module, minutes_to
import json

from models import claude_request, jev_request

QUESTIONS = {
    "works": {
        "type": "noul",
        "instructions": "Someone has just set out on the errand described. As things are right now, is the errand likely to bring what it is for?",
        "criteria": {
            "true": "Nothing in the present conditions, or in how earlier tries in such conditions went, stands in the way.",
            "false": "Present conditions make it likely to fail or to bring nothing, or tries in such conditions brought nothing."}},
    "harm": {
        "type": "noul",
        "instructions": "Would going on this errand now do them serious harm, compared with staying where they are?",
        "criteria": {
            "true": "It could injure or kill them, or leave a bodily need very low by the time they are back.",
            "false": "They would come back a little more tired, hungry or cold at most, or staying is no better."}},
    "wait": {
        "type": "noul",
        "instructions": "Could this errand wait for better conditions without trouble?",
        "criteria": {
            "true": "What it is for is not needed soon, and conditions are likely to get better.",
            "false": "It is needed soon, or the chance will be gone, or waiting would not make it better."}}}

ASKED = {
    "works": QUESTIONS["works"],
    "harm": {**QUESTIONS["harm"], "criteria": {
        "true": "It could injure or kill them, or leave a bodily need very low by the time they are back.",
        "false": "They would come back a little more tired, hungry or cold at most."},
        "instructions": "Would going on this errand now do them serious harm?"},
    "needed": {
        "type": "noul",
        "instructions": "Would they be worse off if they did not go now than if they went?",
        "criteria": {
            "true": "Someone's life, safety or health hangs on it, or the chance will be gone, or something important is lost by waiting.",
            "false": "It can be done later at little loss, or it is not needed, or going costs more than it is worth."}}}

SYSTEM = """Someone in some world has just set out on an errand. You get the facts as they know them. Say whether a sensible person \
would go on, or turn back for now.

Check first whether it can work at all as things are: is everything needed there and in hand, is there time, does any fact rule it out? \
Then weigh what it is for against what it could cost. An ordinary, useful errand needs no urgency: if nothing speaks against it, go on. \
Tiredness, bad weather or the dark matter only if they defeat the errand or do real harm."""
ANSWER = {"type": "object", "additionalProperties": False, "required": ["why", "answer"], "properties": {
    "why": {"type": "string", "description": "one sentence: the fact that decides it"},
    "answer": {"type": "string", "enum": ["go on", "turn back"]}}}


class SecondLook(Module):
    name = "second_look"
    FAR = 5             # minutes of walking that make an errand worth a look
    HOLDS = 120         # minutes a verdict holds, if conditions stay as they are
    SURE = (0.3, 0.7)   # "steps": how likely Jev thinks it works. In between it does not know
    ENOUGH = 3          # "both": so many tries in conditions like these, and code judges by them
    FIRM = 0.8          # how strongly a no holds back; an extreme need can still override it
    KEEP = 5 * 1440     # half-life of what earlier tries taught, in minutes
    BAR = 0.3           # code: a chance below this is not worth the way
    TOLD = 6            # tries that Jev is told of

    def __init__(self, ask="code"):
        if ask not in ("code", "jev", "both", "steps", "sonnet", "nobody"):       # nobody: it learns but judges nothing
            raise ValueError(ask)
        self.ask = ask
        self.clock = self.count = 0
        self.decision = 0
        self.asking = None          # the question that is out: id, errand, conditions
        self.verdicts = {}          # (verb, thing) -> [go on?, conditions, when]
        self.tries = {}             # (verb, thing) -> [[when, conditions, did it bring something]]
        self.under_way = None       # the act being done: id, verb, thing, load before
        self.empty = set()          # words that ended acts which brought nothing
        self.turn_back = None       # the decision to give up
        self.history = []

    def step(self, state, percept, rng):
        nature, thoughts = percept["nature"], []
        self.clock += nature.tick_minutes
        now = {k: v for k, v in sorted(percept["senses"].items()) if k not in nature.matter and k != "arms_full" and isinstance(v, (bool, str))}
        self.learn(state, percept, now)
        for a in percept["answers"]:
            if self.asking and a["id"] == self.asking["id"]:
                x, self.asking = self.asking, None
                if "answer" in a["answer"]:                     # Sonnet
                    self.rule(x["errand"], x["now"], x["decision"], a["answer"]["answer"] == "go on", {**x["jev"], "why": a["answer"]["why"]})
                    continue
                p = {k: v["noul"] for k, v in a["answer"].items()}
                if self.ask == "steps" and self.unsure(p):
                    self.asking = {**x, "id": x["id"] + "+", "jev": p}
                    thoughts = [self.up(self.asking["id"], x["facts"], nature)]
                else:
                    self.rule(x["errand"], x["now"], x["decision"], self.weigh(p), p)
        errand, what = (state.get("errand"), state.get("intention")), state.get("decision", 0)
        if what != self.decision and errand[1] is not None:
            self.decision = what
            if self.ask != "nobody" and self.matters(errand, state, percept):
                old = self.verdicts.get(errand)
                if old and old[1] == now and self.clock - old[2] < self.HOLDS:
                    if not old[0]:
                        self.turn_back = what           # an extreme need would have shown in the pull; this did not
                elif self.ask == "code" or self.ask in ("both", "steps") and self.settled(errand, state, percept, now):
                    go, why = self.judge(errand, state, percept, now)
                    self.rule(errand, now, what, go, why)
                else:
                    self.count += 1
                    self.asking = {"id": f"e{self.count}", "errand": errand, "now": now, "decision": what}
                    if self.ask in ("steps", "sonnet"):
                        self.asking["facts"] = self.request(errand, state, percept, now)["state"]
                    if self.ask == "sonnet":
                        self.asking["jev"] = {}
                    thoughts = [self.up(self.asking["id"], self.asking["facts"], nature)] if self.ask == "sonnet" else [{"id": self.asking["id"], "cost_ticks": nature.ticks(1 / 60), "model": "jev",
                                 "request": self.request(errand, state, percept, now)}]
        bids = {e[1]: -self.FIRM for e, (go, when, at) in self.verdicts.items()
                if not go and when == now and self.clock - at < self.HOLDS}
        return {"thoughts": thoughts, "second_look_bids": bids, "turn_back": self.turn_back}

    def matters(self, errand, state, percept):
        verb, thing = errand
        known, how = state.get("known", {}), percept["nature"].verbs.get(verb, {})
        load = percept["senses"].get("carrying")
        finishing = load != "nothing" and any(h["verb"] == verb and h.get("if", {}).get("carrying") == load
                                              for c in percept["nature"].beyond.values() for h in c.helps)
        return thing not in (IDLE, WANDER) and verb not in ("wait", "look") and thing in known and not finishing and not how.get(
            "serves") and minutes_to(known[thing], percept, thing) >= self.FAR

    def rule(self, errand, now, decision, go, why):
        self.verdicts[errand] = [go, now, self.clock]
        self.history.append({"minute": self.clock, "errand": errand, "go": go, "why": why, "now": now})
        if not go:
            self.turn_back = decision

    # ---- what earlier tries taught, for both judges

    def learn(self, state, percept, now):
        """Did an act that should fill the hands fill them? Seen when they were empty; after that known by its words."""
        verbs, load = percept["nature"].verbs, percept["senses"].get("carrying")
        for e in percept["events"]:
            if self.under_way and e.get("action") == self.under_way[0] and e["type"] != "action_started":
                _, verb, thing, before = self.under_way
                self.under_way = None
                if e["type"] != "action_done":
                    continue
                if before == "nothing":
                    good = load != "nothing"
                    (self.empty.discard if good else self.empty.add)(e["text"])
                else:
                    good = e["text"] not in self.empty
                self.tries[verb, thing] = (self.tries.get((verb, thing), []) + [[self.clock, now, good]])[-60:]
        for c in state.get("commands", ()):
            if verbs.get(c.get("do"), {}).get("takes") and c.get("target") is not None:
                self.under_way = c["id"], c["do"], c["target"], load

    # ---- judging by code

    def chance(self, errand, now):
        """How often it brings something in conditions like these. A try counts half for each condition that was
        different, and less as it gets old. With few tries: probably yes."""
        tries = self.weighed(errand, now)
        return (sum(w * g for w, g in tries) + 0.7 * 2) / (sum(w for w, _ in tries) + 2)

    def weighed(self, errand, now):
        return [(0.5 ** ((self.clock - t) / self.KEEP + sum(c.get(k) != v for k, v in now.items())), good)
                for t, c, good in self.tries.get(errand, ())]

    def settled(self, errand, state, percept, now):
        """Can code judge this alone? If it already says no, or has lived enough of the like, and that in each of the
        present conditions: many trips on clear days say nothing about the first storm."""
        lived = lambda rows: sum(0.5 ** ((self.clock - t) / self.KEEP) for t in rows) >= self.ENOUGH
        tries = self.tries.get(errand, ())
        return self.ask != "steps" and not self.judge(errand, state, percept, now)[0] or bool(lived([t for t, _, _ in tries]) and all(
            lived([t for t, c, _ in tries if c.get(k) == v]) for k, v in now.items()))

    def judge(self, errand, state, percept, now):
        verb, thing = errand
        far = minutes_to(state["known"][thing], percept, thing)
        hours = (2 * far + percept["nature"].verbs[verb].get("minutes", 0)) / 60
        out, here = state.get("exposure", ({}, {}))
        left = {n: 1 - percept["deficit"][n] - max(0.0, out.get(n, 0.0) - here.get(n, 0.0)) * hours for n in percept["nature"].body}
        works, low = self.chance(errand, now), min(left, key=left.get)
        harm = left[low] < 0.4 and out.get(low, 0.0) - here.get(low, 0.0) > 0.05
        return works >= self.BAR and not harm, {"works": round(works, 2), "leaves": {low: round(left[low], 2)}}

    # ---- judging by Jev

    def request(self, errand, state, percept, now):
        facts = self.facts(errand, state, percept, now)
        if self.ask in ("both", "steps", "sonnet"):
            tries = [(sum(c.get(k) != v for k, v in now.items()), good) for _, c, good in self.tries.get(errand, ())]
            tell = lambda rows: f"brought something {sum(rows)} of {len(rows)} times" if rows else "never tried"
            facts["earlier_tries"] = {"in_conditions_like_these": tell([g for off, g in tries if off <= 1]),
                                      "in_other_conditions": tell([g for off, g in tries if off > 1])}
        return jev_request(facts, QUESTIONS if self.ask == "jev" else ASKED)

    def unsure(self, p):
        """Jev does not know whether it works, or would let her go into serious harm."""
        return self.weigh(p) and (p["works"] < self.SURE[1] or p["harm"] >= 0.6)

    @staticmethod
    def up(name, facts, nature):
        return {"id": name, "cost_ticks": nature.ticks(0.2), "model": "sonnet",
                "request": claude_request("sonnet", SYSTEM, json.dumps(facts, indent=1), ANSWER)}

    @staticmethod
    def weigh(p):
        """Not if it will bring nothing, nor if it does harm and is not needed now."""
        if "needed" in p:
            return p["works"] >= 0.3 and not (p["harm"] >= 0.6 and p["needed"] < 0.5)
        return p["works"] >= 0.3 and not (p["harm"] >= 0.6 and p["wait"] >= 0.5)

    def facts(self, errand, state, percept, now):
        verb, thing = errand
        nature, known = percept["nature"], state["known"]
        say = lambda c: (", " if self.ask == "jev" else "; ").join(k if v is True else f"not {k}" if v is False else f"{k}: {v}" for k, v in c.items())
        hour = lambda x: ", ".join(f"{n} falls by {100 * v:.0f}" for n, v in x.items() if v >= 0.02) or "nothing much changes"
        out, here = state.get("exposure", ({}, {}))
        aims = [g["aim"] for g in state.get("goals", ()) if g["step"] == [verb, thing]]
        return {
            "errand": f"{verb.replace('_', ' ')}, {thing} ({known[thing]['kind']}): {nature.verbs[verb]['text']}",
            "for": "; ".join(aims) or "no plan; it just seemed a good thing to do",
            "minutes": {"to_get_there": round(minutes_to(known[thing], percept, thing)), "the_act": nature.verbs[verb].get("minutes")},
            "now": say(now),
            "body_0_to_100": {n: round(100 * (1 - percept["deficit"][n])) for n in nature.body},
            "stores_0_to_100": {n: round(100 * (1 - percept["deficit"][n])) for n in nature.beyond},
            "in_the_hands": percept["senses"].get("carrying", "nothing"),
            "an_hour_out_there_now": hour(out), "an_hour_where_they_are": hour(here),
            "earlier_tries": [f"{say(c)}: brought {'something' if good else 'nothing'}" for _, c, good in self.tries.get(errand, ())[-self.TOLD:]]
            or ["none yet"]}
