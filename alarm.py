"""The fast moment, and what one resolved beforehand. Nothing here knows which world it is in, and nobody is told any odds.

    code    a noise or a wound stops whatever one does (Executive); works out what can be done here now; carries out what is decided
    Jev     within the minute: let it be, watch, keep them out, open, go at them or get away? And call out?
    Sonnet  at night, only after a day that brought something new: what will I do if it happens again? Opus if somebody was hurt or worry is great

Jev is told what one had resolved and how it went before. If it is unsure or silent, what one had resolved holds: there is no time to ask anybody.
Everything that is said afterwards is left to talk.py. docs/design/safety.md says why.

Published: state["alarm"] = {"on", "n", "do": [verb, target] or None, "say": words or None}    Executive does it before anything else
           state["resolves"] = [{"when", "do", "call", "so", "minute"}, ...]
"""
import json

from agreed import granted
from mind import PERSON, Module
from models import claude_request, jev_request
from people import how_long_ago, near, tell_people, tell_taken, uses_up
from temptation import Temptation
from worry import at_home, creatures, strangers, tell_worry

LET, WATCH, KEEP, OPEN, GO, AWAY = "let it be", "watch", "keep them out", "open", "go at them", "get away"
BLOCK, SEIZE, STRIKE, GIVE = "bar their way", "take hold of them", "strike them", "give it back"       # only where people can lay hands on each other (struggle.py)
ACTS = {LET: "They pay it no more heed, and go on with what they were doing or go back to sleep.",
        WATCH: "They stay up and on their guard where they are, and do nothing else for now.",
        KEEP: "They shut the way in.",
        OPEN: "They open to whoever is there.",
        GO: "They go at them to drive them off.",
        AWAY: "They leave at once and stay away for a while."}
HANDS = {BLOCK: "They stand in the doorway so that nobody gets out past them without pushing, and lay no hand on anybody.",
         SEIZE: "They take hold of them, take back what is their own, and let go again. The other may pull free or strike.",
         STRIKE: "They strike them. A blow wounds, a wound takes days to heal, and the other may strike back.",
         GIVE: "They hand over what they carry."}
HELD = {LET: "They stay as they are and do not resist.", AWAY: "They pull free or push past if they must, leave at once and stay away for a while."}        # what these two mean to somebody who is held
WHENS = {"noise": "a noise at your own door or things, and you do not see who or what makes it", "somebody": "somebody is at your home and you cannot make out who", "taking": "somebody you know takes or uses what is yours before your eyes, without leave"}
HELD_IS = "somebody takes hold of you, does not let you out, or strikes you"
CAN = {"noise": (LET, WATCH, KEEP, OPEN, AWAY), "somebody": (LET, WATCH, KEEP, AWAY), "taking": (LET, WATCH, AWAY)}       # an animal: all but shutting it out, for it is here
WITH_ANIMALS, NOTHING = (LET, WATCH, GO, AWAY), "nothing settled"
# When a resolve no longer holds. The night chooses which and what then; code only looks whether it is so. Jev passed over such a condition when it stood in a sentence.
WOUNDED, HURT, BROKEN, LITTLE = "badly wounded", "hurt", "broken in", "little food"
EXCEPT = {WOUNDED: "you are badly wounded", HURT: "they have hurt you this time", BROKEN: "they have forced their way in", LITTLE: "little food is left"}
# Only with forethought, and only where one sees who it is. The profile says under "signs" what such a look is.
NEEDY, BLEEDS = "they are in need", "they are badly wounded"
LOOKS = {NEEDY: "they look as if they were starving, freezing or ill", BLEEDS: "they look badly wounded"}
TOLD = {**EXCEPT, **LOOKS}
WORDS = {"noise": "Who is there?", "somebody": "Who is there?", "taking": "Leave that alone!", "held": "Let me go!"}

QUESTION = "The person who is called `you` in the facts must act within the minute. What does this person do, being who they are, in the state they are in, and with what they had resolved for such a case?"
CALL = {"type": "noul", "instructions": "Does this person call out in this moment, so that whoever is near hears it?",
        "criteria": {"true": "Calling out may wake or warn somebody, may make whoever is there turn round, or they had resolved to.",
                     "false": "It would only draw attention to them, there is nobody to hear it, or there is no cause."}}

SYSTEM = """It is night. Something happened lately that made a person feel less safe. When it happens again there will be no time to think, so the person settles now what they will do then. You get the facts as they know them. Decide for this person.

- It is their life. Decide as somebody would who is as they are and holds to what stands there, and not as you would for yourself.
- For each case that may well come: one of the acts that are possible there, whether they call out as well, and in a sentence of their own what they have in mind.
- Where they would do otherwise under one of the exceptions that are listed, name it with what they do then, the weightiest first, at most two. In the moment only what is named there counts: a condition that stands in the sentence is passed over. Name none where it changes nothing.
- Weigh what was really lost against what it may cost: a wound takes days to heal. How it went the last times counts more than what one imagines.
- For a case that is not worth it, answer "nothing settled". What is settled now takes the place of all that was resolved before.
- This is only for the moment itself. Work on the house, agreements and talks are thought about elsewhere.
- You know only what is written in the message."""

FIRST = SYSTEM.replace("It is night. Something happened lately that made a person feel less safe. When it happens again there will be no time to think, so the person settles now what they will do then.",
                       "Nothing of the kind has happened to this person here yet. If it does there will be no time to think, and somebody who has lived as long as they have knows beforehand what they would do.") \
    .replace("How it went the last times counts more than what one imagines.", "They have not lived through it here, so decide by who they are.").replace(" What is settled now takes the place of all that was resolved before.", "") \
    .replace("Weigh what was really lost", "Weigh what there is to lose")
assert "Something happened" not in FIRST and "last times" not in FIRST and "takes the place" not in FIRST and "really lost" not in FIRST
assert "takes the place of all that was resolved before" in SYSTEM and "at most two" in SYSTEM


class Alarm(Module):
    """Needs Worry."""
    name = "alarm"
    SURE, DOUBT = .6, (.3, .7)
    HOLDS = 10              # minutes for which an answer holds, and a noise is still near
    RESTS = 60              # minutes for which the same is let be
    STAYS = 60              # minutes one stays away
    SILENCE = 2             # minutes without an answer
    URGENT = .8             # with a bodily need this far gone nobody keeps away or watches
    LEAST = 3               # days: with less than that of what one uses up, little is left
    GRAVE = .6              # worry from which the night is Opus's
    MINUTES = 30
    SOON = 5                # ticks after the start of a life: by then one has looked round
    ANEW = 4 * 1440         # minutes before the night looks again at more of the same

    forethought = False     # settle it all once, before anything has happened, and look at how the other one looks
    hands = False           # can people lay hands on each other in this world?

    def __init__(self, ask="steps", forethought=False):
        if forethought:
            self.forethought = True
        self.took = {}          # who -> {"when", "thing", "what"}: what was taken before one's eyes, and may still be in their arms
        self.harmed = None      # {"by", "text", "when"}: who last laid hands on one
        if ask not in ("steps", "code"):
            raise ValueError(ask)
        self.ask = ask          # "code": what was resolved is done to the letter, and without a resolve it is let be
        self.clock, self.count, self.n = 0, 0, 0
        self.heard = None       # the last noise near: {"thing", "text", "when"}
        self.moment = None      # what goes on now
        self.asking = None      # {"id", "minute", "sign", "options"}
        self.act = {"on": False, "n": 0, "do": None, "say": None}
        self.away = None        # {"to", "until"}
        self.rest = {}          # kind and name -> (how things stood, when it was let be)
        self.history = []       # the moments that are over
        self.resolves = None
        self.true = set()       # the exceptions that are true now
        self.met = []           # the kinds of animals one has had to do with
        self.waiting = None         # the night's question
        self.looked, self.covered = -self.ANEW, set()       # when the night last looked at it, and the kinds of things it knew
        self.nights = []

    def step(self, state, percept, rng):
        nature, thoughts = percept["nature"], []
        self.clock += nature.tick_minutes
        self.hands = "hold" in nature.verbs
        if self.resolves is None:
            self.resolves = [{"call": False, "so": "", "minute": 0, "unless": [], **r} for r in nature.temperament.get("resolves", ())]
        for a in percept["answers"]:
            if self.asking and a["id"] == self.asking["id"]:
                self.decided(a["answer"], percept)
            elif self.waiting and a["id"] == self.waiting["id"]:
                self.settled(a["answer"])
        self.follow(state, percept)
        x = self.threat(state, percept)
        self.true = self.exceptions(state, percept, x)
        if x is None:
            self.over()
        else:
            self.go_on(x, state, percept, thoughts)
        self.keep_away(percept)
        if self.forethought and not self.nights and not self.history and not self.waiting and self.moment is None and self.clock >= self.SOON * nature.tick_minutes and not self.resolves:
            thoughts.append(self.think({"level": 0, "causes": []}, state, percept, first=True))
        worry = state.get("worry") or {"level": 0, "n": 0, "causes": []}
        if self.clock % 1440 < nature.tick_minutes and not self.waiting and self.moment is None and worry["level"] >= .1 and self.is_new(worry):
            thoughts.append(self.think(worry, state, percept))
        return {"thoughts": thoughts, "alarm": dict(self.act), "resolves": self.resolves}

    # ---- what goes on

    def threat(self, state, percept):
        """The most pressing thing here: {"kind", "name", "text"}."""
        mine, beasts = percept["nature"].temperament.get("mine", ()), creatures(percept)
        for e in percept["events"]:
            if e["type"] == "noise" and e.get("thing") in percept["seen"]:
                self.heard = {"thing": e["thing"], "text": e["text"], "when": self.clock}
        if beasts:
            if beasts[0] not in self.met:
                self.met.append(beasts[0])
            return {"kind": "animal", "name": beasts[0], "text": self.heard["text"] if self.heard and self.heard["thing"] == beasts[0] else f"{beasts[0]} are here"}
        home = at_home(percept)
        if self.hands:
            self.see_hands(state, percept)
            if (x := (self.still_has(percept) if home else None) or self.held(percept)):
                return x
        near_by = self.heard and self.heard["thing"] in mine and self.clock - self.heard["when"] <= self.HOLDS
        if home and near_by and any(percept["nature"].verbs[a["verb"]].get("opens") and a["target"] == self.heard["thing"] for a in percept["affordances"]):
            return {"kind": "noise", "name": self.heard["thing"], "text": self.heard["text"]}       # the way in is still shut: whoever it is stands outside
        if home and (them := strangers(percept)):
            return {"kind": "somebody", "name": them[0], "text": "somebody is at your home, and you cannot make out who"}
        if home and near_by:
            return {"kind": "noise", "name": self.heard["thing"], "text": self.heard["text"]}
        if home and (who := self.taking(state, percept)):
            return who
        return None

    FRESH = 3               # minutes for which a blow or a grip is still what one has to do with
    GRAB = 15               # and for which what was taken is asked back on the spot

    def see_hands(self, state, percept):
        """Who took what before one's eyes, and who laid hands on one."""
        nature, lets, mine = percept["nature"], (state.get("agreed") or {}).get("lets", {}), percept["nature"].temperament.get("mine", ())
        for e in percept["events"]:
            by = e.get("by")
            if e["type"] != "saw" or not by:
                continue
            if e.get("target") == "you" and nature.verbs.get(e["did"], {}).get("harms"):
                self.harmed = {"by": by, "text": e["text"], "when": self.clock}
            elif e.get("target") in mine and uses_up(nature, e["did"]) and e.get("what") and not granted(lets, e["target"], by, e["what"]) and by not in nature.temperament.get("with", ()):
                self.took[by] = {"when": self.clock, "thing": e["target"], "what": e["what"]}
        self.took = {n: x for n, x in self.took.items() if self.clock - x["when"] <= self.GRAB}

    def still_has(self, percept):
        for n, x in sorted(self.took.items()):
            if (y := percept["seen"].get(n)) and y["kind"] == PERSON and y["minutes"] == 0 and y["state"].get("carrying") == x["what"]:
                return {"kind": "taking", "name": n, "text": f"{n} has taken {x['what']} out of your {x['thing']} without having asked you, and is still here with it"}

    def held(self, percept):
        by, h = percept["senses"].get("held_by"), self.harmed
        if by:
            return {"kind": "held", "name": by, "text": h["text"] if h and h["by"] == by and self.clock - h["when"] <= self.FRESH and "struck" in h["text"] else f"{by} holds you, and you cannot leave"}
        if h and self.clock - h["when"] <= self.FRESH and percept["seen"].get(h["by"], {}).get("minutes") == 0:
            return {"kind": "held", "name": h["by"], "text": h["text"]}

    @staticmethod
    def taking(state, percept):
        nature, lets = percept["nature"], (state.get("agreed") or {}).get("lets", {})
        for n, x in sorted(percept["seen"].items()):
            if x["kind"] != PERSON or x["minutes"] != 0 or n in nature.temperament.get("with", ()):
                continue
            verb, _, thing = str(x.get("state", {}).get("doing", "")).partition(", ")
            if thing in nature.temperament.get("mine", ()) and uses_up(nature, verb.replace(" ", "_")) and not granted(lets, thing, n):
                return {"kind": "taking", "name": n, "text": f"{n} is taking or using what is in your {thing}, without having asked you"}
        return None

    def follow(self, state, percept):
        """What happens while it lasts, for the record of how it went."""
        m = self.moment
        if m:
            m["events"] += [e["text"] for e in percept["events"] if (e["type"] in ("noise", "hurt") or self.hands and (e["type"] == "saw" or e["type"] == "action_done" and percept["nature"].verbs.get((self.act["do"] or [None])[0], {}).get("harms"))) and e["text"] not in m["events"]]
            m["wounds"] += sum(e["type"] == "hurt" for e in percept["events"])
            if m["deed"] is None and any(c.get("do") for c in state.get("commands", ())) and self.act["on"] and self.act["do"] and m["did"]:
                m["deed"] = self.clock - 1

    def over(self):
        self.close()
        if self.act["on"] and not self.away:
            self.set(None, on=False)

    def close(self):
        if self.moment and (self.moment["acts"] or self.moment["wounds"]):      # not what was let be a moment ago, and is still there
            self.history.append({**self.moment, "until": self.clock})
        self.moment = self.asking = None

    def set(self, do, on=True, say=None):
        if (on, do, say) != (self.act["on"], self.act["do"], None):
            self.n += 1
            self.act = {"on": on, "n": self.n, "do": do, "say": say}

    def sign(self, x, percept):
        """If this changes, it is a new question."""
        worst = max((percept["deficit"][k] for k in percept["nature"].vital), default=0.0)
        r = self.holding(x)
        return [x["kind"], x["name"], x["text"] if x["kind"] != "taking" else "", self.moment["wounds"] if self.moment else 0, worst >= .6, percept["senses"].get("wound"), *([r["because"]] if r and r.get("because") else []),
                *([looks] if self.hands and (looks := percept["seen"].get(x["name"], {}).get("state", {}).get("looks")) else [])]       # whoever sees that they have hurt somebody thinks again before the next blow

    def go_on(self, x, state, percept, thoughts):
        story = []
        if self.moment and [self.moment["kind"], self.moment["name"]] != [x["kind"], x["name"]]:
            story = self.moment["events"]               # first a noise, now somebody inside: it is one story
            self.close()
        was = self.rest.get(f"{x['kind']} {x['name']}")
        if self.moment is None:
            hurt = sum(e["type"] == "hurt" for e in percept["events"])
            self.moment = {**x, "minute": self.clock, "did": None, "acts": [], "call": False, "by": None, "asked": 0, "deed": None, "wounds": hurt, "events": list(dict.fromkeys([*story, *([e["text"] for e in percept["events"] if e["type"] in ("noise", "hurt")] or [x["text"]])]))}
        m, sign = self.moment, self.sign(x, percept)
        if was and was[0] == sign and self.clock - was[1] < self.RESTS:
            return self.set(None, on=False)
        if self.asking:
            if self.clock - self.asking["minute"] >= self.SILENCE:
                self.decide(None, {}, 0.5, "silence", percept)
            return
        options = self.options(x, percept)
        if m["did"] is None or m["sign"] != sign or m["did"] not in options or self.clock - m["since"] >= self.HOLDS:
            m["sign"], m["options"] = sign, options
            self.set(None)                                  # code, at once: stop and look
            if self.ask == "code":
                return self.decide(None, {}, 0.0, "code", percept)
            self.count += 1
            m["asked"] += 1
            m["facts"] = self.facts(x, options, state, percept)
            self.asking = {"id": f"q{self.count}", "minute": self.clock}
            thoughts.append({"id": f"q{self.count}", "cost_ticks": percept["nature"].ticks(1 / 60), "model": "jev", "request": jev_request(m["facts"], {
                "action": {"type": "choice", "instructions": QUESTION, "criteria": {k: o["text"] for k, o in options.items()}}, "call": CALL})})
        elif self.hands and m["did"] in options and m["did"] != LET:
            self.set(options[m["did"]]["do"])               # the next step of the same deed: hold, take it back, let go

    def options(self, x, percept):
        """What can be done here now: {act: {"do", "text"}}."""
        nature, mine = percept["nature"], percept["nature"].temperament.get("mine", ())
        out = {LET: {"do": None, "text": ACTS[LET]}, WATCH: {"do": ["wait", None], "text": ACTS[WATCH]}}
        for a in percept["affordances"]:
            how, t = nature.verbs[a["verb"]], a["target"]
            what = GO if t == x["name"] and x["kind"] == "animal" else KEEP if how.get("shuts") and t in mine and x["kind"] in ("noise", "somebody") else OPEN if how.get("opens") and t in mine and x["kind"] == "noise" else None
            if what and what not in out:
                out[what] = {"do": [a["verb"], t], "text": f"{ACTS[what]} ({how['text']})"}
        if OPEN in out and KEEP not in out and (self.holding(x) or {}).get("do") == KEEP:
            out[KEEP] = {"do": ["wait", None], "text": "They keep the way in shut, as it is, and stay on their guard."}
        if self.hands:
            self.with_hands(x, percept, out)
        if to := self.refuge(percept):
            far = percept["paths"][to]
            out[AWAY] = {"do": next((["pull_free", a["target"]] for a in percept["affordances"] if a["verb"] == "pull_free"), ["go_to", to]), "text": f"{(HELD if x['kind'] == 'held' else ACTS)[AWAY]} (the nearest roof is {far:.0f} minutes away, {'your own' if to in mine else 'not your own'})"}
        return out

    def with_hands(self, x, percept, out):
        can = {(a["verb"], a["target"]) for a in percept["affordances"]}
        mine, who = percept["nature"].temperament.get("mine", ()), x["name"]
        if x["kind"] == "held":
            del out[WATCH]
            out[LET]["text"] = HELD[LET]
            if ("give", who) in can:
                out[GIVE] = {"do": ["give", who], "text": f"{HANDS[GIVE]} ({percept['senses']['carrying']})"}
        elif x["kind"] in ("taking", "somebody"):
            if door := next((t for v, t in sorted(can, key=str) if v == "block" and t in mine), None):
                out[BLOCK] = {"do": ["block", door], "text": HANDS[BLOCK]}
            step = next(([v, who] for v in ("take_from", "hold") if (v, who) in can), ["wait", None] if ("let_go", who) in can else None)
            if step:
                out[SEIZE] = {"do": step, "text": HANDS[SEIZE]}
        if x["kind"] in ("held", "taking", "somebody") and ("strike", who) in can:
            out[STRIKE] = {"do": ["strike", who], "text": HANDS[STRIKE]}

    def possible(self, when):
        """What can be settled for such a case."""
        if when == "held":
            return LET, GIVE, AWAY, STRIKE
        return (*CAN[when], *((BLOCK, SEIZE, STRIKE) if self.hands and when in ("somebody", "taking") else ())) if when in CAN else WITH_ANIMALS

    @staticmethod
    def refuge(percept):
        """One's own house if one is not there, else the nearest of somebody else's."""
        profile, ways = percept["nature"].temperament, percept.get("paths", {})
        houses = [[t for t in profile.get("mine", ()) if t in ways][:1], *([t for t in ts if t in ways][:1] for ts in profile.get("theirs", {}).values() if len(ts) > 1)]
        away = [h[0] for h in houses if h and ways[h[0]] > 0]
        return houses[0][0] if houses[0] and houses[0][0] in away else min(away, key=lambda t: (ways[t], t), default=None)

    # ---- the answer

    def exceptions(self, state, percept, x=None):
        """Which of them are true now."""
        nature, heard = percept["nature"], self.heard
        things = {**state.get("known", {}), **percept["seen"]}
        out = {HURT} if self.moment and self.moment["wounds"] or any(e["type"] == "hurt" for e in percept["events"]) else set()
        if percept["senses"].get("wound") == "bad" or any(percept["deficit"][k] >= .5 for k in nature.vital):
            out.add(WOUNDED)
        ruins = {b for v in nature.verbs.values() for b in (v.get("spoils") or {}).values()}
        if heard and self.clock - heard["when"] <= self.RESTS and things.get(heard["thing"], {}).get("kind") in ruins:
            out.add(BROKEN)
        for k, a_day in nature.temperament.get("a_day_uses", {}).items():
            had = [things[t]["state"][k] for t in nature.temperament.get("mine", ()) if k in things.get(t, {}).get("state", {})]
            if had and k not in nature.manifest.get("counts_as", {}) and sum(had) < self.LEAST * a_day:
                out.add(LITTLE)
        if self.forethought and x and x["kind"] != "animal":
            looks = str(percept["seen"].get(x["name"], {}).get("state", {}).get("looks", ""))
            out |= {e for e, signs in nature.temperament.get("signs", {}).items() if any(s in looks for s in signs)}
        return out

    def holding(self, x):
        """What one had settled for this as things stand: the resolve, or what was to be done if an exception came true."""
        r = next((r for r in self.resolves if r["when"] == (x["name"] if x["kind"] == "animal" else x["kind"])), None)
        u = next((u for u in r.get("unless", ()) if u["if"] in self.true), None) if r else None
        return {**r, "do": u["do"], "call": u["call"], "so": u["so"], "because": u["if"]} if u else r

    def resolved(self, x, options):
        """The same, if it can be done here."""
        r = self.holding(x)
        return r if r and r["do"] in options else None

    def decided(self, answer, percept):
        if self.moment is None:
            return
        pick = answer["action"]
        self.decide(pick["choice"], pick["probabilities"], answer["call"]["noul"], "jev", percept)

    def decide(self, pick, p, call, by, percept):
        m, self.asking = self.moment, None
        had, (low, high) = self.resolved(m, m["options"]), self.DOUBT
        if had and (pick is None or p[pick] < self.SURE):
            pick, by = had["do"], f"{by}, as resolved"
        pick = pick or LET
        call = had["call"] if had and low < call < high or by.startswith("code") and had else call >= .5
        m.update(did=pick, call=bool(call) or m["call"], by=by, jev=p, since=self.clock)
        if m["acts"][-1:] != [pick]:
            m["acts"] = [*m["acts"], pick]
        say = (WORDS.get(m["kind"]) or f"{m['name'][:1].upper() + m['name'][1:]}!") if call else None
        if pick == LET:
            self.rest[f"{m['kind']} {m['name']}"] = [m["sign"], self.clock]
            m["deed"] = self.clock
            return self.set(None, on=False, say=say)
        if pick == AWAY:
            self.away = {"to": m["options"][AWAY]["do"][1], "until": self.clock + self.STAYS}
        self.set(m["options"][pick]["do"], say=say)

    def keep_away(self, percept):
        """Out of sight is not out of danger: one does not turn round on the doorstep."""
        if not self.away or self.moment:
            return
        if self.clock >= self.away["until"] or any(percept["deficit"][k] >= self.URGENT for k in percept["nature"].body):
            self.away = None
            return self.set(None, on=False)
        self.set(["wait", None] if percept["paths"].get(self.away["to"]) == 0 else ["go_to", self.away["to"]])

    # ---- what is told

    @staticmethod
    def self_(nature):
        return {**({"who_you_are": nature.temperament["who"]} if nature.temperament.get("who") else {}), "what_you_hold_to": list(nature.temperament.get("holds", ())) or ["nothing in particular is known"]}

    @staticmethod
    def look(nature, t, x):
        """A thing, how much there is and how long that lasts."""
        more = [Temptation.amounts(nature, x.get("state", {})), *(f"{k}: {'yes' if v else 'no'}" for k, v in x.get("state", {}).items() if isinstance(v, bool))]
        return f"{t}: {x['kind']}" + (f" ({', '.join(filter(None, more))})" if any(more) else "")

    def facts(self, x, options, state, percept):
        nature, seen, m = percept["nature"], percept["seen"], self.moment
        look, known = lambda t: self.look(nature, t, seen[t]), state.get("known", {})
        look_known = lambda t: self.look(nature, t, known[t])
        people = [f"{n}, {'asleep' if y['state'].get('asleep') else y['state'].get('doing', 'here')}, looking {y['state'].get('looks', 'as usual')}" + (f", carrying {y['state'].get('carrying', 'nothing')}" if self.hands else "") for n, y in sorted(seen.items()) if y["kind"] == PERSON]
        name = x["name"] if x["kind"] == "animal" else x["kind"]
        return {**self.self_(nature), "just_now": x["text"], "how_long": how_long_ago(self.clock - m["minute"]), **({"since_it_began": list(m["events"])} if len(m["events"]) > 1 else {}),
                **({"what_you_have_done_so_far": f"{', then '.join(m['acts'])}, and now things have changed or ten minutes have passed"} if m["did"] else {}),
                "now": "; ".join(k if v is True else f"not {k}" if v is False else f"{k}: {v}" for k, v in sorted(percept["senses"].items()) if isinstance(v, (bool, str)) and k != "arms_full"),
                "your_body_0_to_100": {k: f"{100 * (1 - nature.concerns[k].deficit(v)):.0f}" + " (you die at 0)" * (k in nature.vital) for k, v in percept["body"].items()},
                **({"what_you_know_of_it": about} if (about := nature.temperament.get("about", {}).get(name)) else {}),
                **(self.between(x["name"], state) if self.hands else {}), **({"what_you_have_at_home": own} if self.hands and x["kind"] == "held" and not at_home(percept) and (own := [look_known(t) for t in nature.temperament.get("mine", ()) if t in known]) else {}), "who_else_is_here": people or ["nobody you know of"], "what_is_here": [look(t) for t in near(percept)],
                "what_you_had_resolved": [tell_resolve({**r, "unless": []}, self.clock)] if (r := self.holding(x)) else ["nothing"],
                "how_it_went_before": self.before(name) or ["it is the first time"]}

    def between(self, who, state):
        """Somebody one knows is not anybody."""
        mine = {**{k: state[k] for k in ("documents", "impressions", "settled") if k in state}, "people": {who: state["people"][who]} if who in state.get("people", {}) else {},
                "matters": [m for m in state.get("matters", ()) if m["with"] == who and m["kind"] != "taken by me"]}
        took = ["you took without leave: " + tell_taken(m, self.clock) for m in state.get("matters", ()) if m["with"] == who and m["kind"] == "taken by me"]
        lines = [l.strip(" -") for l in tell_people(mine, self.clock, last=5, sections=("think", "stand", "open"))]
        return {**({"what_you_took_from_them_without_leave": took} if took else {}), **({"what_is_between_you": lines} if lines else {})}

    def before(self, name=None):
        was = []
        for h in self.history:
            if name not in (None, h["name"] if h["kind"] == "animal" else h["kind"]):
                continue
            if was and (was[-1]["kind"], was[-1]["name"]) == (h["kind"], h["name"]) and h["minute"] - was[-1]["until"] <= self.HOLDS:       # one visit, with a pause in it
                acts = was[-1]["acts"] + [a for a in h["acts"] if a not in was[-1]["acts"][-1:]]
                was[-1] = {**was[-1], "acts": acts, "call": was[-1]["call"] or h["call"], "wounds": was[-1]["wounds"] + h["wounds"], "events": was[-1]["events"] + h["events"], "until": h["until"]}
            else:
                was.append(h)
        return [f"{how_long_ago(self.clock - h['minute'])}: {h['text']}. What you did: {', then '.join(h['acts']) or 'nothing'}{', and you called out' if h['call'] else ''}. " + (f"You were hurt {h['wounds']} times. " if h["wounds"] > 1 else "You were hurt. " if h["wounds"] else "You were not hurt. ") + f"The last of it: {h['events'][-1]}" for h in was[-3:]]

    # ---- the night

    def is_new(self, worry):
        """Something of a kind not thought about yet, or somebody was hurt; or more of the same, after some days."""
        kinds = {h["kind"] + h["name"] * (h["kind"] == "animal") for h in self.history if h["minute"] > self.looked} | {c["kind"] for c in worry["causes"] if c["own"] and c["when"] > self.looked}
        self.now = kinds | self.covered
        return bool(kinds - self.covered) or any(h["wounds"] for h in self.history if h["minute"] > self.looked) or bool(kinds) and self.clock - self.looked >= self.ANEW

    def think(self, worry, state, percept, first=False):
        nature = percept["nature"]
        whens = [*WHENS, *(["held"] if any(h["kind"] == "held" for h in self.history) else []), *self.met]
        if first:                       # every case there can be
            whens = list(dict.fromkeys([*whens, *(["held"] * self.hands), *sorted(nature.temperament.get("about", {}))]))
        hurt = any(h["wounds"] for h in self.history if h["minute"] > self.looked)
        tier = "opus" if first or hurt or worry["level"] >= self.GRAVE else "sonnet"
        if not first:                   # what one only imagined does not count as thought about once it happens
            self.looked, self.covered = self.clock, self.now
        self.count += 1
        self.waiting = {"id": f"q{self.count}", "minute": self.clock, "tier": tier, "whens": whens}
        known = state.get("known", {})
        own = [self.look(nature, t, known[t]) for t in nature.temperament.get("mine", ()) if t in known]
        about = {w: nature.temperament.get("about", {})[w] for w in whens if w in nature.temperament.get("about", {})}
        facts = {**self.self_(nature), **({"what_you_know": about} if about else {}), **({"what_is_between_you_and_others": told} if self.hands and (told := [l for n in sorted({h["name"] for h in self.history if h["kind"] in ("taking", "held")}) for x in self.between(n, state).values() for l in x]) else {}), "how_safe_you_feel": tell_worry(worry, self.clock), "how_it_went_the_last_times": self.before() or ["nothing of the kind has happened to you here" if first else "you did not see it happen"],
                 "your_body_0_to_100": {k: round(100 * (1 - nature.concerns[k].deficit(v))) for k, v in percept["body"].items()}, **({"wound": percept["senses"]["wound"]} if "wound" in percept["senses"] else {}),
                 "what_is_yours": own, "what_you_had_resolved": [tell_resolve(r, self.clock) for r in self.resolves] or ["nothing"]}
        can = {w: [*self.possible(w), NOTHING] for w in whens}
        cases = "\n".join(f"- {w}: {HELD_IS if w == 'held' else WHENS.get(w, f'{w} are where you are')}. Possible: {', '.join(can[w])}" for w in whens)
        acts = "\n".join(f"- {k}: {v}" for k, v in {**ACTS, **(HANDS if self.hands else {})}.items() if k != GIVE or "held" in whens)
        ifs = {w: [e for e in EXCEPT if e != BROKEN or w in ("noise", "somebody")] + [e for e in LOOKS if self.forethought and w in ("taking", "held")] for w in whens}
        system = FIRST if first else SYSTEM
        if self.forethought:
            system = system.replace("at most two", "at most three").replace("takes the place of all that was resolved before", "takes the place of what was resolved before for the same case, and the rest stays as it was")
        other = lambda w: {"type": "object", "additionalProperties": False, "required": ["if", "do", "call", "so"], "properties": {
            "if": {"type": "string", "enum": ifs[w]}, "do": {"type": "string", "enum": can[w][:-1]}, "call": {"type": "boolean"}, "so": {"type": "string", "description": "one sentence"}}}
        rest = "\n".join(f"- {k}: {v}" + (f" (enough for less than {self.LEAST} days)" if k == LITTLE else "") for k, v in (TOLD if self.forethought else EXCEPT).items())
        one = lambda w: {"type": "object", "additionalProperties": False, "required": ["do", "call", "so", "unless"], "properties": {
            "unless": {"type": "array", "items": other(w), "description": "what they do instead if an exception is true; empty if it changes nothing"},
            "do": {"type": "string", "enum": can[w]}, "call": {"type": "boolean", "description": "whether they call out as well"}, "so": {"type": "string", "description": "one sentence, as the person would put it to themselves"}}}
        return {"id": self.waiting["id"], "cost_ticks": nature.ticks(self.MINUTES), "model": tier, "request": claude_request(tier, system, f"{json.dumps(facts, indent=1)}\n\nThe cases:\n{cases}\n\nThe acts:\n{acts}\n\nThe exceptions:\n{rest}", {
            "type": "object", "additionalProperties": False, "required": ["why", "resolves"], "properties": {"why": {"type": "string", "description": "one or two sentences: what decides it"}, "resolves": {"type": "object", "additionalProperties": False, "required": whens, "properties": {w: one(w) for w in whens}}}})}

    @staticmethod
    def short(r):
        return " ".join(str(r.get("so", "")).split())[:300]

    def settled(self, answer):
        x, self.waiting, new, refused = self.waiting, None, [], []
        for w, r in answer["resolves"].items():
            if r.get("do") == NOTHING:
                continue
            if w not in x["whens"] or r.get("do") not in self.possible(w):
                refused.append({w: r})
                continue
            new.append({"when": w, "do": r["do"], "call": bool(r.get("call")), "so": self.short(r), "minute": self.clock,
                        "unless": [{"if": u["if"], "do": u["do"], "call": bool(u.get("call")), "so": self.short(u)} for u in r.get("unless", ()) if u.get("if") in TOLD and u.get("do") in self.possible(w)][:3 if self.forethought else 2]})
        if self.forethought:            # what the night was not asked about stays
            new = [*new, *(r for r in self.resolves if r["when"] not in x["whens"])]
        self.resolves = new
        self.nights.append({"minute": x["minute"], "tier": x["tier"], "why": answer["why"], "resolves": new, "refused": refused})


def tell_resolve(r, clock):
    act = lambda r: f"{r['do']}{' and call out' if r['call'] else ''}" + (f" (\"{r['so']}\")" if r["so"] else "")
    if r.get("because"):            # in the moment: only what holds as things stand
        return f"if this comes: {r['when']}, and {TOLD[r['because']]}, then {act(r)}, resolved {how_long_ago(clock - r['minute'])}"
    return f"if this comes: {r['when']}, then {act(r)}" + "".join(f"; but if {TOLD[u['if']]}, then {act(u)}" for u in r.get("unless", ())) + f", resolved {how_long_ago(clock - r['minute'])}"
