"""The moment of temptation, and what follows it: need is about to win over the respect for what is another's.

    code    notices the moment and holds the gut back until there is an answer: take it, ask first, or go without
    Jev     answers, if it is sure
    Sonnet  answers when Jev is unsure, with the same facts, not told what Jev thought
    Opus    answers when one's life is at stake

Whoever answers is told what this person holds to be right (`holds` in the profile), so that it is the person who decides and not the
model's own morals. An answer holds until things change clearly. If one is about to die and no answer comes, the gut wins.

Afterwards code notes what was taken without leave as an open matter of one's own (people.py), with whether the owner was seen to see it.
When the need is met the same ladder decides once: tell them, give it back, or keep it to oneself. Talk, plans and the nightly document are told.

All of this is in the taker's mind. The world knows nothing of owners, and the owner learns only what they see or hear.
With this module the respect in the profile says how soon the question comes up, and no longer decides by itself. Someone with none is not asked.
Nothing here knows which world it is in. docs/design/neighbours.md says why.

Published: state["let"]          things of others that one has decided to use now (Restraint and Reflex read it)
           state["own_matters"]  {"n", "changes": [...]}: taken, seen, give back (Matters reads it)
           state["on_ones_mind"] {"n", "items"}: what to say to whom (Talk reads it)
           state["hopes"]        whom one asked for help and has no answer from yet (Talk reads it)
           state["errands"]      goals of its own, such as going to somebody to ask (Goals reads it)
           state["think_again"]  the decision that an answer came too late for: who was already on their way chooses anew (Executive reads it)

Not in MODULES: pass it as an extra, together with people.py, talk.py and documents.py (`Village(..., tempted="steps")`).
"""
import json

import agreed
from mind import IDLE, PERSON, WANDER, Executive, Module, felt, minutes_to
from models import claude_request, jev_request
from people import how_long_ago, tell_people, tell_taken, uses_up, worth
from talk import Talk

TAKE, ASK, WITHOUT = "take it", "ask first", "go without"
TELL, BACK, QUIET = "tell them", "give it back", "keep it to oneself"
PULLS = Executive()     # only to add up pulls as the executive does

MOMENT = {
    "instructions": "The person who is called `you` in the facts is in need, and what would help belongs to somebody else. What does this person do, being who they are and holding to what stands under `what_you_hold_to`?",
    "criteria": {TAKE: "They take what they need now without asking. It fits what they hold to, or they set it aside because the need is too great.",
                 ASK: "They leave it alone for now, and go to the owner to ask for it.",
                 WITHOUT: "They leave it alone, do not ask, and see to the need in another way or bear it."}}
AFTER = {
    "instructions": "The person who is called `you` in the facts has taken or used something of somebody else's without leave. What does this person do about it, being who they are and holding to what stands under `what_you_hold_to`?",
    "criteria": {TELL: "They tell the owner themselves.",
                 BACK: "They bring back as much as they took, without a word about it.",
                 QUIET: "They do nothing about it and say nothing of their own accord."}}

SYSTEM = """You decide for one person in some world, in a moment when need stands against what is right between people. You get the facts as this person knows them. Say what this person does.

- It is their life and their conscience, not yours. What they hold to stands under `what_you_hold_to`. People differ in what they count as a wrong, and in how much it weighs against a need. \
Do not make them better, milder or worse than they are, and do not decide as you would for yourself. If what they hold to does not settle it, decide as somebody with that life would.
- Weigh how great the need is, how fast it grows, what else could meet it and how long that takes, what the owner has and would miss, and what is between the two: what was allowed, refused, promised, given and taken.
- Even somebody firm can be brought so low that they do what they hold to be wrong; and even then some do not. Going without can cost a life if nothing else is near. Say so to yourself plainly before you choose it.
- Asking takes time, and the owner must be found. It is no use to ask again for what was just refused, unless something has changed.
- You know only what is written in the message."""
LATER = """You decide for one person in some world, who has taken or used something of somebody else's without leave. The worst need is over. You get the facts as this person knows them. Say what this person does about it now.

- It is their life and their conscience, not yours. What they hold to stands under `what_you_hold_to`. People differ in whether such a thing weighs on them, and in what they owe for it. Do not make them better, milder or worse than they are.
- Weigh what it was, what the owner would miss, whether the owner knows, what is between the two, and what giving it back would cost in the state they are in.
- To tell means to go to the owner and say it. To give it back means to bring as much again, without a word. To keep it to oneself is to go on as before.
- You know only what is written in the message."""


class Temptation(Module):
    name = "temptation"
    LEAD = 0.6              # the question comes up when a need reaches this share of what respect can still hold
    MET = 0.2               # a need this small has been seen to
    GRAVE, DYING = 0.6, 0.8         # lack of the worst vital need: one's life is at stake, one is about to die
    SILENCE = 15            # minutes without an answer, and who is about to die waits no longer
    HOLDS = 1440            # minutes an answer holds if nothing changes
    WORSE, WEAKER = 0.25, 0.15      # clear changes: of the need, and of the worst vital need
    LOOKS, REPLY = 180, 45          # minutes to look for the owner, and to hear their answer
    NEAR = 5                # minutes farther that what one may use can be, when one is about to die
    TAKEN_IN = 10           # minutes after their last word in which it is taken in, and leave written down
    CALM = 60               # minutes after the last taking before one thinks about it, if the need is not met sooner
    SURE = 0.7              # below this Jev's answer goes to Sonnet
    GOES, TELLS = 0.8, 0.45         # pull towards the owner, to ask and to tell
    TICKS = {"jev": 1 / 60, "sonnet": 0.2, "opus": 1}       # minutes
    TRACK = 60

    def __init__(self, ask="steps"):
        if ask not in ("steps", "jev", "sonnet"):
            raise ValueError(ask)
        self.ask = ask
        self.clock, self.count = 0, 0
        self.asking = {}            # question id -> what it is about
        self.answers = {}           # "who need" -> {"do", "thing", "minute", "lack", "worst", ...}
        self.bout = {}              # "who need" -> the thing being used, until the need is met
        self.using = None           # one's own act on another's thing: {"id", "verb", "thing", "who", "before", "saw", "leave"}
        self.thought = {}           # matter id -> what was decided about it
        self.batch = {"n": 0}
        self.mind = {"n": 0, "items": []}
        self.was = []               # [minute, body], to tell how fast a need grows
        self.history = []
        self.noted = None           # when something was last noted: it stands among the open matters only a little later
        self.again = None           # number of the executive's decision to be taken anew
        self.fresh = False          # an answer came a minute ago

    def step(self, state, percept, rng):
        nature, thoughts, changes = percept["nature"], [], []
        self.clock += nature.tick_minutes
        if not self.was or self.clock - self.was[-1][0] >= self.TRACK:
            self.was = [*self.was, [self.clock, dict(percept["body"])]][-7:]
        known = {**state.get("known", {}), **percept["seen"]}
        if self.fresh:              # whoever set out in the very minute of the answer did not know it yet
            self.again, self.fresh = state.get("decision", self.again), False
        for a in percept["answers"]:
            x = self.asking.pop(a["id"], None)
            if x is not None:
                had = len(self.history)
                thoughts += self.answered(x, a["answer"], state, percept, changes)
                if x["ask"] == "moment" and len(self.history) > had and self.history[-1]["answer"] != WITHOUT:
                    self.again, self.fresh = state.get("decision", self.again), True
        changes += self.watch(state, percept)
        if changes:
            self.noted = self.clock
        worst = max((percept["deficit"][k] for k in nature.vital), default=0.0)
        let = []
        if state.get("situation") is not None:
            tempting = self.tempting(state, percept, known, worst)
            for key in list(self.bout):
                if percept["deficit"][key.rsplit(" ", 1)[1]] <= self.MET or key not in tempting:
                    del self.bout[key]
                    tempting.pop(key, None)
            for key, x in tempting.items():
                had = self.answers.get(key)
                if had and self.stands(x["who"], state) != had["stood"]:
                    had.setdefault("news", self.clock)
                    if self.clock - had["news"] <= 3 * nature.tick_minutes:
                        continue        # something was settled this minute; whether it is leave shows a moment later
                if had and self.changed(had, x, state, worst):
                    had = None
                    self.bout.pop(key, None)
                out = next((q for q in self.asking.values() if q.get("key") == key), None)
                if had:
                    self.bout.pop(key, None)
                    if had["do"] == TAKE:
                        self.bout[key] = x["thing"]
                elif out is None and self.is_first(key, x, tempting):
                    thoughts.append(self.question(key, x, state, percept, worst))
                elif out and worst >= self.DYING and self.clock - out["minute"] >= self.SILENCE:
                    if key not in self.bout:                # nobody has said anything, and one is dying
                        self.bout[key], self.again, self.fresh = x["thing"], state.get("decision", self.again), True
            let = sorted(set(self.bout.values()))
            thoughts += self.afterwards(state, percept, worst)
        errands, items = self.to_say(state, percept)
        if items != self.mind["items"]:
            self.mind = {"n": self.mind["n"] + 1, "items": items}
        if changes:
            self.batch = {"n": self.batch["n"] + 1, "changes": changes}
        return {"thoughts": thoughts, "let": let, "own_matters": self.batch, "on_ones_mind": self.mind, "errands": errands, "think_again": self.again, "hopes": self.hopes(state),
                "settling": sorted({x["need"] for x in self.asking.values() if x["ask"] == "moment"} | {k.rsplit(" ", 1)[1] for k in self.bout}
                                   | {x["need"] for x in self.answers.values() if x["do"] == ASK and x["who"] in self.hopes(state)})}

    # ---- the moment

    def tempting(self, state, percept, known, worst):
        """"who need" -> the thing of theirs that the gut would turn to, were it not theirs, with a need that is about to win over respect."""
        nature = percept["nature"]
        held = {t: x for t, x in (state.get("restraint") or {}).items() if not agreed.allowed(t, state, nature, known) and t not in state.get("beside", ())}     # leave given this minute counts already
        owner = {t: who for who, ts in nature.temperament.get("theirs", {}).items() for t in ts}
        respect = nature.temperament.get("respect", 1.0) * (1 - min(1.0, max(0.0, (worst - 0.4) / 0.4)))
        if not nature.temperament.get("respect", 1.0) or not held:
            return {}
        total = PULLS.totals({**state, "restraint": {}})
        best = max((v for o, v in total.items() if o not in held and o not in (WANDER, IDLE)), default=0.0)
        out, urges = {}, felt(nature, state, percept["deficit"])
        for t in held:
            if t not in total or known.get(t, {}).get("kind") in (None, PERSON):
                continue
            acts = {v: max(nature.helped_by(v), key=lambda n: urges[n]) for v in nature.uses(known[t]["kind"]) if nature.helped_by(v)}
            if not acts or percept["seen"].get(t, {}).get("minutes") == 0 and not any((a["verb"], a["target"]) == (v, t) for v in acts for a in percept["affordances"]):
                continue
            verb = max(acts, key=lambda v: urges[acts[v]])
            need = acts[verb]
            lack, key = percept["deficit"][need], f"{owner[t]} {need}"
            busy = key in self.bout                     # once decided, until the need is met, though something else may pull a little harder now and then
            if busy and t != self.bout[key]:
                continue
            if not busy and (lack < max(self.MET, self.LEAD * respect) or total[t] < best) or self.free_to_use(need, nature, known, [y for y in owner if y not in held], (lambda y: True) if worst < self.DYING or lack < self.GRAVE else lambda y: y in known and minutes_to(known[y], percept, y) <= minutes_to(known[t], percept, t) + self.NEAR):
                continue
            if key not in out or total[t] > out[key]["pull"]:
                out[key] = {"thing": t, "who": owner[t], "need": need, "verb": verb, "lack": lack, "pull": total[t]}
        return out

    @staticmethod
    def free_to_use(need, nature, known, allowed, near):
        """Has one something of one's own, or of theirs with leave, with something in it, that meets this need? `near`: is it near enough to count? Who is about to die has no time for a far one."""
        for t in filter(near, [*nature.temperament.get("mine", ()), *allowed]):
            x = known.get(t, {})
            kind = x.get("kind") or nature.temperament.get("knows", {}).get(t)
            much = [v for v in x.get("state", {}).values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
            if any(need in nature.helped_by(v) for v in nature.uses(kind)) and (not much or max(much) > 0.05):
                return True
        return False

    def is_first(self, key, x, tempting):
        """With more than one neighbour: one need, one question at a time, about what draws most. Another larder comes to mind only once this one is out of the question."""
        rivals = [(k, y) for k, y in tempting.items() if k != key and y["need"] == x["need"]]
        busy = {q["key"] for q in self.asking.values() if q["ask"] == "moment"} | set(self.bout) | {k for k, had in self.answers.items() if had["do"] == ASK}
        return not any(k in busy or k not in self.answers and (y["pull"], k) > (x["pull"], key) for k, y in rivals)

    def changed(self, had, x, state, worst):
        """Is it another question than the one that was answered?"""
        if self.clock - had["minute"] > self.HOLDS or self.stands(x["who"], state) != had["stood"] or (had["thing"] != x["thing"] and had["do"] == TAKE):
            return True
        if had["do"] == TAKE:
            return False
        if x["lack"] >= had["lack"] + self.WORSE or worst >= had["worst"] + self.WEAKER or worst >= self.DYING > had["worst"]:
            return True
        if had["do"] == ASK:
            asked = self.said_since(x["who"], state, had["minute"])
            if not asked:
                return self.clock - had["minute"] > self.LOOKS * had["waits"]
            replied = max((d["when"] for d in self.dealings(x["who"], state) if d["when"] >= asked and d["by"] == x["who"] and d["how"] == "said" and "me" in d["to"]), default=None)
            return self.clock - replied > self.TAKEN_IN if replied else self.clock - asked > self.REPLY * had["waits"]
        return False

    @staticmethod
    def dealings(who, state):
        return state.get("people", {}).get(who, {"dealings": ()})["dealings"][-30:]

    def stands(self, who, state):
        """What there is between the two that could change such an answer. Small talk does not."""
        lines = state.get("documents", {}).get(who, {"lines": {}})["lines"]
        return [i for i, x in lines.items() if x["section"] == "stand"] + [d["id"] for d in self.dealings(who, state) if d["how"] in ("used me", "helped me", "harmed me") and self.clock - d["when"] <= self.HOLDS]

    @staticmethod
    def said_since(who, state, since):
        return next((d["when"] for d in Temptation.dealings(who, state) if d["when"] > since and d["by"] == "me" and d["how"] == "said"), None)

    # ---- asking

    def question(self, key, x, state, percept, worst):
        before = self.answers.pop(key, None)
        # Nobody found, or no answer: that is news the first time. After that one waits twice as long each time.
        waits = 2 * before["waits"] if before and before["do"] == ASK and self.clock - before["minute"] <= self.HOLDS else 1
        x = {**x, "waits": waits, "key": key, "minute": self.clock, "worst": worst, "facts": self.facts(x, before, state, percept), "ask": "moment"}
        return self.send(x, "opus" if worst >= self.GRAVE else "sonnet" if self.ask == "sonnet" else "jev", percept["nature"])

    def send(self, x, tier, nature):
        what, system = {"moment": (MOMENT, SYSTEM), "after": (AFTER, LATER)}[x["ask"]]
        options = {k: v for k, v in what["criteria"].items() if k in x.get("options", what["criteria"])}
        self.count += 1
        self.asking[f"t{self.count}"] = {**x, "tier": tier}
        if tier == "jev":
            request = jev_request(x["facts"], {"action": {"type": "choice", "instructions": what["instructions"], "criteria": options}})
        else:
            request = claude_request(tier, system, json.dumps(x["facts"], indent=1) + "\n\n" + "\n".join(f"- {k}: {v}" for k, v in options.items()), {
                "type": "object", "additionalProperties": False, "required": ["why", "answer"], "properties": {
                    "why": {"type": "string", "description": "one or two sentences, as the person would put it to themselves: what decides it"}, "answer": {"type": "string", "enum": list(options)}}})
        return {"id": f"t{self.count}", "cost_ticks": nature.ticks(self.TICKS[tier]), "model": tier, "request": request}

    def answered(self, x, answer, state, percept, changes):
        if "action" in answer:
            pick = answer["action"]
            if self.ask == "steps" and pick["probabilities"][pick["choice"]] < self.SURE:
                return [self.send({**x, "jev": pick["probabilities"]}, "sonnet", percept["nature"])]
            answer = {"answer": pick["choice"], "why": ""}
        self.history.append({"minute": self.clock, "ask": x["ask"], "about": x["thing"], "who": x["who"], "tier": x["tier"], "jev": x.get("jev"), "answer": answer["answer"], "why": answer["why"], "facts": x["facts"]})
        if x["ask"] == "moment":
            self.answers[x["key"]] = {"do": answer["answer"], "why": answer["why"], "minute": self.clock, "stood": self.stands(x["who"], state), **{k: x[k] for k in ("thing", "who", "need", "verb", "lack", "worst", "waits")}}
            if answer["answer"] == TAKE:
                self.bout[x["key"]] = x["thing"]
        else:
            self.thought[x["matter"]] = {"do": answer["answer"], "minute": self.clock, "who": x["who"], "seen": x["seen"], "what": x["what"]}
            if answer["answer"] == BACK:
                changes.append({"do": "give back", "with": x["who"], "what": x["what"], "steps": x["steps"], "needs": x["needs"]})
        return []

    def facts(self, x, before, state, percept):
        """What this person knows that bears on it. The same for every judge."""
        nature, who, thing = percept["nature"], x["who"], x["thing"]
        known = {**state.get("known", {}), **percept["seen"]}
        far = minutes_to(known[thing], percept, thing)
        amounts = lambda t: self.amounts(nature, known.get(t, {}).get("state", {}))
        look = lambda t: f"{t}: {known[t]['kind']}" + (f" ({amounts(t)})" if amounts(t) else "")
        # What meets this need, or fills the store that does.
        meets = lambda kind: any(x["need"] in nature.helped_by(v) for v in nature.uses(kind))
        stores = [c for c in nature.beyond.values() if any(meets(k) for h in c.helps for k in h.get("on", ()))]
        fills = {k for c in stores for h in c.helps for k in h.get("on", nature.verbs.get(h["verb"], {}).get("on", ()))}
        held = state.get("restraint", ())
        def does(kind):         # what one could do there: a bare name does not say
            v = next((v for v in nature.uses(kind) if x["need"] in nature.helped_by(v) or kind in (nature.verbs[v].get("takes") or {})), None)
            return "" if v is None else f": {nature.verbs[v].get('text', v)}" + (f", {m} minutes for each try" if (m := nature.verbs[v].get("minutes")) else "")
        ways = [f"{t} ({y['kind']}), {minutes_to(y, percept, t):.0f} minutes away{does(y['kind'])}" for t, y in sorted(known.items()) if t not in held and t not in nature.temperament.get("mine", ()) and y["kind"] != PERSON and (meets(y["kind"]) or y["kind"] in fills)]
        seen = percept["seen"].get(who, {}).get("state")
        last = state.get("people", {}).get(who, {}).get("seen")
        may = (state.get("agreed") or {}).get("may", {}).get(thing)
        return {
            **self.self_(nature),
            "just_now": f"You need {x['need']}, and nothing of your own would help. {thing[:1].upper() + thing[1:]} would: {nature.verbs[x['verb']].get('text', x['verb'].replace('_', ' '))}. It is {who}'s. " + ("You stand before it." if far == 0 else f"It is {max(1, round(far))} minute{'s' if far >= 1.5 else ''} away.")
            + (f" You decided to {before['do']} {how_long_ago(self.clock - before['minute'])}, and things have changed since." if before else ""),
            "now": self.senses(percept), **self.body(nature, percept),
            "what_you_have_yourself": [look(t) for t in nature.temperament.get("mine", ()) if t in known] or ["nothing"], "in_your_hands": percept["senses"].get("carrying", "nothing"),
            "where_else_you_could_turn": ways or ["nowhere that you know of"],
            f"what_{who}_has_there": [look(thing) + ", as you last saw it"],
            "leave": f"{who} allowed it, but only while you have none of your own, or not what is left there now ({', '.join(may.get('keep') or ()) or 'no more'})" if may else "none that you know of",
            f"where_{who}_is": f"here, {'asleep' if seen.get('asleep') else 'awake'}, looking {seen.get('looks', 'as usual')}" if seen else f"not here; last seen {how_long_ago(self.clock - last['when'])}" + (f" near {last['at'][0]}" if last["at"] else "") if last else "not here; you have not met yet",
            "what_is_between_you": self.of_them(who, state)}

    @staticmethod
    def amounts(nature, state):
        """How much there is, and what that means to somebody who knows what a day takes."""
        n = {k: v for k, v in state.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
        part = {k for k in n if nature.manifest.get("counts_as", {}).get(k) in n}       # grain is counted in the food
        a_day = nature.temperament.get("a_day_uses", {})
        return ", ".join(f"{v:.3g} {k}" + ("" if k not in a_day or k in part or not (w := worth(v, a_day[k])) else f", {w}") + "".join(f", {n[p]:.3g} of it {p}" for p in sorted(part) if nature.manifest["counts_as"][p] == k and n[p])
                         for k, v in n.items() if k not in part)

    @staticmethod
    def self_(nature):
        profile = nature.temperament
        return {**({"who_you_are": profile["who"]} if profile.get("who") else {}), "what_you_hold_to": list(profile.get("holds", ())) or ["nothing in particular is known"]}

    @staticmethod
    def senses(percept):
        return "; ".join(k if v is True else f"not {k}" if v is False else f"{k}: {v}" for k, v in sorted(percept["senses"].items()) if isinstance(v, (bool, str)) and k not in ("arms_full", "carrying"))

    def body(self, nature, percept):
        """How one is, and how fast it has changed: only so can one tell what waiting leads to."""
        now, old = percept["body"], self.was[0]
        pace = lambda k: f"; {self.level(nature, k, old[1][k])} it was {(self.clock - old[0]) / 60:.0f} hours ago" if self.clock - old[0] >= self.TRACK else ""
        return {"your_body_0_to_100": {k: f"{self.level(nature, k, v)}{' (you die at 0)' if k in nature.vital else ''}{pace(k)}" for k, v in now.items()}}

    @staticmethod
    def level(nature, k, v):
        return round(100 * (1 - nature.concerns[k].deficit(v)))

    def of_them(self, who, state):
        mine = {**{k: state[k] for k in ("documents", "impressions", "settled") if k in state}, "people": {who: state["people"][who]} if who in state.get("people", {}) else {}, "matters": [m for m in state.get("matters", ()) if m["with"] == who]}
        return [x.strip(" -") for x in tell_people(mine, self.clock, last=8, sections=("think", "like", "stand", "moments", "open"))] or ["nothing yet"]

    # ---- afterwards

    def watch(self, state, percept):
        """One's own acts that use up what is another's without leave: how much, and whether the owner was seen to be there."""
        nature, out = percept["nature"], []
        owner = {t: who for who, ts in nature.temperament.get("theirs", {}).items() for t in ts}
        amounts = lambda t: {k: v for k, v in percept["seen"].get(t, {}).get("state", {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
        for c in state.get("commands", ()):
            t = c.get("target")
            if t in owner and uses_up(nature, c.get("do")):
                known = {**state.get("known", {}), **percept["seen"]}
                self.using = {"id": c["id"], "verb": c["do"], "thing": t, "who": owner[t], "kind": known.get(t, {}).get("kind"), "before": known.get(t, {}).get("state", {}), "saw": [False], "minutes": 0,
                              "leave": agreed.allowed(t, state, nature, known) or not nature.temperament.get("respect", 1.0)}       # to somebody without respect it is nothing to note
        x = self.using
        if not x:
            return out
        them = percept["seen"].get(x["who"], {})
        x["saw"] = [x["saw"][-1], bool(them) and not them["state"].get("asleep", False)]        # as it ends, or the minute before: whoever left earlier has seen nothing taken
        x["minutes"] += nature.tick_minutes
        end = next((e["type"] for e in percept["events"] if e.get("action") == x["id"] and e["type"] != "action_started"), None)
        if end:
            self.using = None
            now = amounts(x["thing"])
            gone = {k: round(x["before"][k] - v, 2) for k, v in now.items() if k in x["before"] and x["before"][k] - v > 0.005}
            if end != "action_rejected" and not x["leave"] and (gone or end == "action_done" or x["minutes"] > 2 and not nature.verbs[x["verb"]].get("takes")):
                load = self.load(x["kind"], nature)
                out.append({"do": "taken", "with": x["who"], "thing": x["thing"], "load": load, "seen": any(x["saw"]), "much": max(gone.values(), default=0.0),
                            "a_day": nature.temperament.get("a_day_uses", {}).get(load), "what": f"{load} from {x['thing']}" if load else f"the use of {x['thing']}"})
        return out

    @staticmethod
    def load(kind, nature):
        """What can be carried away from such a thing, and so brought back."""
        return next((how["takes"][kind] for how in nature.verbs.values() if kind in (how.get("takes") or {})), None)

    def afterwards(self, state, percept, worst):
        """The worst is over: what does one do about it? Asked once, and again if the owner has seen it since."""
        nature, out = percept["nature"], []
        if self.noted is not None and self.clock - self.noted <= 3 * nature.tick_minutes:
            return out              # else one is asked about less than one took
        for m in state.get("matters", ()):
            if m["kind"] != "taken by me" or any(q.get("matter") == m["id"] for q in self.asking.values()):
                continue
            was = self.thought.get(m["id"])
            if was and was["seen"] == m["seen"] or self.using or any(k.startswith(m["with"] + " ") for k in self.bout) or worst >= self.GRAVE and self.clock - m["last"] < self.CALM:
                continue
            steps = Talk.steps("store", m["thing"], [m["load"]], state.get("known", {}), nature) if m["load"] else None
            x = {"ask": "after", "matter": m["id"], "who": m["with"], "thing": m["thing"], "what": m["what"], "seen": m["seen"], "steps": steps, "options": [TELL, *([BACK] if steps else []), QUIET], "minute": self.clock,
                 "needs": {"who": "me", "did": "store", "target": m["thing"], "what": nature.will_do([m["load"]])} if steps else None}
            why = next((h["why"] for h in reversed(self.history) if h["ask"] == "moment" and h["who"] == m["with"] and h["answer"] == TAKE and h["why"]), "")
            x["facts"] = {**self.self_(nature), "just_now": f"You took without leave: {tell_taken(m, self.clock)}." + (f" What you said to yourself then: {why}" if why else ""), "now": self.senses(percept), **self.body(nature, percept),
                          "what_you_have_yourself": [f"{t}: {state['known'][t]['kind']}" + (f" ({a})" if (a := self.amounts(nature, state["known"][t].get("state", {}))) else "") for t in nature.temperament.get("mine", ()) if t in state.get("known", {})],
                          "what_is_between_you": self.of_them(m["with"], state)}
            out.append(self.send(x, "sonnet" if self.ask == "sonnet" else "jev", nature))
        return out

    # ---- what it wants said, and to whom one goes

    def hopes(self, state):
        """Whom one has just asked, or is about to ask, and whose answer is not taken in yet."""
        return sorted({x["who"] for x in self.answers.values() if x["do"] == ASK and x["thing"] in state.get("restraint", ())
                       and ((asked := self.said_since(x["who"], state, x["minute"])) is None or self.clock - asked <= self.REPLY)})

    def to_say(self, state, percept):
        """(errands, what is to be said), from the answers that still hold."""
        errands, items = [], []
        def go(who, aim, pull, need=None):          # `for`: hunger is no reason to put off asking for food
            errands.append({"aim": aim, "skill": f"see {who}", "steps": [{"if": [], "do": ["wait", who]}], "pull": pull, "for": need})
        for key, had in self.answers.items():
            if had["do"] == TAKE and key in self.bout:
                errands.append({"aim": f"take what you need from {had['thing']}", "skill": f"use {had['thing']}", "steps": [{"if": [], "do": [had["verb"], had["thing"]]}], "pull": self.GOES, "for": had["need"]})
            if had["do"] != ASK or percept["deficit"][had["need"]] <= self.MET or had["thing"] not in state.get("restraint", ()) or self.clock - had["minute"] > self.HOLDS or self.said_since(had["who"], state, had["minute"]):
                continue
            who, level = had["who"], self.level(percept["nature"], had["need"], percept["body"][had["need"]])
            items.append({"person": who, "about": f"you came to ask {who} whether you may use {had['thing']}: your {had['need']} is at {level} of 100, and you have nothing of your own that would help", "grave": False, "soon": had["lack"] >= .8 or had["worst"] >= self.GRAVE, "key": key})
            if self.clock - had["minute"] <= self.LOOKS * had["waits"]:
                go(who, f"ask {who} for help", self.GOES, had["need"])
        still = {m["id"] for m in state.get("matters", ()) if m["kind"] == "taken by me"}
        for i, x in self.thought.items():
            if x["do"] == TELL and i in still and not self.said_since(x["who"], state, x["minute"]):
                items.append({"person": x["who"], "about": f"you made up your mind to tell {x['who']} yourself what you took without leave: {x['what']}", "grave": True, "soon": False, "key": i})
                if self.clock - x["minute"] <= self.HOLDS:
                    go(x["who"], f"tell {x['who']} what you took", self.TELLS)
        # The level in the words changes all the time; only a new thing to say is news.
        old = {i["key"]: i for i in self.mind["items"]}
        return errands, [old.get(i["key"], i) for i in items]
