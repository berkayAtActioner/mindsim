"""Choosing goals: the one place where a model decides what an actor is out to do.

Code notices when goals deserve a new look (see `notice`), says who should look,
and checks the answer. The model sees the situation, the skills in words and how
its goals are doing, and answers with a whole new list of goals. From then on
goals.py carries them out for free.

Sonnet answers unless life is in danger, or the same goal got stuck again. If it
picks a skill with an act that the world says is for good, its whole answer is
held back and the question goes to Opus, whose answer stands. Until then the
old goals stay in force.

This module never calls a model itself; it files the request, like deliberation.py.
"""
from contract import CORE_EVENTS
from costs import since, tell_change, tell_hours, tell_low
from describe import describe, tell_skill, tell_test
from goals import halved, skills_of, still_theirs, tell_lack
from learning import tell_record
from lessons import tell_lesson
from mind import Module
from models import claude_request
from people import how_long_ago, takers, tell_been, tell_kept_from, tell_people
from alarm import tell_resolve
from worry import tell_worry

SYSTEM = """You decide what a person is out to do in the coming days and weeks. You do not choose \
their single acts. Their gut does that by itself: each need pulls them towards what serves it, with \
0 to 1, more the lower the need is. Goals pull alongside the gut, and code carries them out step by \
step until you are asked again, which may be many days from now. So set goals that will still be \
right then, using conditions for what should start or stop later.

A goal has:
- aim: what it is for, in a few words.
- skill: one of the skills listed. A skill is a list of steps; the first whose conditions hold is done.
- while_senses and while_amounts: when the goal applies. All must hold; none means always. Use an \
amount to say how much is enough, as in "larder food below 5". Amounts go by what was last seen.
- strength: how firmly it draws, in one of four words. "when there is time": only if nothing else \
calls. "steady": ordinary work that gives way to hunger and tiredness. "important": gives way only \
when they are strong. "urgent": comes before almost everything, eating and sleeping too, so keep it \
for real emergencies and make its conditions narrow. Most goals should be one of the first two.
- spare: things to leave alone while the goal applies, and how firmly, 0 to 1. This is how to keep \
the gut from using something up. Real need can still break through.

Only one thing gets done at a time, so many strong goals hinder each other: a day has 24 hours, sleep included. You are told where the hours went and what came of them. A goal that often had something to do but got few hours was crowded out by others. If many hours barely raise an amount, asking for more of it will not help; look at what is lost on the other side, and at what those hours could have done elsewhere. How the person feels along the way matters too: a need that is often \
low while what would help is at hand means that work is crowding it out, so use weaker words or fewer \
goals. The same skill may serve \
several goals with different conditions. Your list replaces the old one entirely: repeat what is \
worth keeping. Trust what happened over what should have happened. You know only what is written \
in the message."""

# Added when the actor reflects at night (reflection.py), which looks at what was misjudged.
EXPECT = """

Also give `expect`: up to three amounts that should be reached if your plan works, each with the number of \
days from now, 1 to 12. Pick those that would show you soonest that you misjudged something.

Sparing holds more firmly than it sounds: at 0.5 or above, even against a need that is nearly at its worst. If you are told that it left a need low while plenty was there, or a lesson says when the thing is needed, use a lower number, or give the goal that spares it conditions that leave those times out. Any goal that applies and spares it is enough to hold the person back. If little was there, sparing it may have been right."""

# Added when the actor can learn skills (learning.py).
WISH = """

Also give `wish`. If something matters and none of the skills can see to it, however the goals are set, say in one or two \
sentences what is missing and what the person would do if they knew how. Someone may then work out a new skill for it. That \
is rare and costly, so mostly leave it empty. A skill marked NEW was worked out this way: give it a goal if it is of use, and \
judge it by its record, by the hours it takes and by what it uses up."""

TELL = """

Also give `tell`: at most two things that the person should raise with somebody they know when the two next meet, such as asking for help, \
offering something, or saying what was not right. Say whom, and what about, with what is wanted. Leave it empty if there is nothing; it replaces what you said here last time."""

# Added when somebody has promised something and still has time for it (goals.py).
LEAVE = """

Each goal also has `leave_to`: one of the promises that others have made to the person and still have time for, or "nobody". A goal that is left to somebody rests until that promise is kept, broken or taken back, or its time is past; only then does it apply, if its other conditions hold. The person's gut leaves the thing alone as long. With "nobody", the goal applies at once, whatever was promised. A condition such as "roof sound below 0.7" does not wait for anybody.

Where it says whether the person counts on a promise, that is what they made up their mind to when they heard it. Counting on it means \
arranging things as if it will be done. Not counting on it means arranging things as if it had not been said, and being glad if it comes after \
all; it can still be left to the other where waiting costs nothing. You are told what it will be like when the time is up: think of what could \
still be done then, and what it would cost if it had not come."""

# Added when a skill takes what is somebody else's, for a mind that weighs such things (temptation.py).
TAKES = """

Some of the skills use up what belongs to somebody else, without leave; it says so beside them. They are not forbidden. But nobody does it by oversight: with such a skill, set `takes_from_others` to "yes, knowingly", or the \
goal cannot be used. For all other goals it is "no". Look at who the person is and what they hold to: it is their conscience and not yours. What they take will be an open matter between them and the owner."""

# What the words mean to the gut. Models gave numbers at first, and gave them too high (README).
# Chosen on years 32 to 39, and on year 17 where weaker ones cost lives.
STRENGTHS = {"when there is time": 0.25, "steady": 0.35, "important": 0.45, "urgent": 1.0}


class Planner(Module):
    """Asks for goals when there is reason to, and hands them to the Goals module."""
    name = "planning"
    MINUTES = {"sonnet": 15, "opus": 30}
    MOST = 12                       # goals at a time
    DAY = 1440
    WORRIED, worried = 0.4, False   # once when worry passes this, and again only after it has gone
    SOON_OVER = 180                 # minutes: with less light than this left, say what cannot be begun in the dark
    HEARS_OUT = 60                  # minutes at most that a plan waits for a talk to end (only with `sees_through`)
    ANEW = 720                      # minutes at least before one thinks about it again because what is left has halved
    LOST = 120                      # minutes without any way to get what is short, before one thinks about it (only with `speaks_up`)
    lost = {}                       # what is short -> how much was left when it last led to a thought
    SOON = 60                       # minutes between thoughts when something said or done cannot wait

    def __init__(self, gap=1440, again=4 * 1440, stuck=2 * 1440, danger=0.4, expecting=False, learning=False, talking=False, leaving=None):
        self.leaving = talking if leaving is None else leaving      # goals can wait for what others have promised
        self.expecting = expecting      # say what a plan should bring, and wait for reflection
        self.learning = learning        # say which skill is missing, and hear of new ones
        self.wish = {"n": 0, "text": ""}
        self.talking = talking          # say what to raise with whom (see talk.py)
        self.to_raise = {"n": 0, "items": []}
        self.felt = 0                   # the last unease looked at
        self.heard_of = set()           # learned skills already looked at, and "gone ..." for those given up
        self.expected = []              # {what, is, level, day}
        self.noticed = None             # when the reasons now waiting first came up
        self.gap, self.again = gap, again       # minutes between thoughts, and for the same reason
        self.stuck, self.danger = stuck, danger
        self.clock, self.last = 0, None
        self.asked = {}             # reason key -> when it last led to a thought
        self.told = {}              # what stays lacking -> (times raised, when last)
        self.reasons = {}           # key -> text, waiting to be thought about
        self.turning = None         # senses whose change is a turning point, as last seen
        self.alarmed = False
        self.waiting = None         # the thought under way
        self.count, self.version = 0, 0
        self.goals = []
        self.refused = []           # what was wrong with the last answer
        self.words = {}             # sense -> values it is known to take
        self.then = None            # how things stood when goals were last asked for
        self.lowest = {}            # each need since then
        self.kept = {}              # thing -> what came of sparing it since then (see note_sparing)
        self.chosen = None          # the last choice looked at for that
        self.story = None           # (then, lowest, kept) as told in the question under way
        self.history = []           # {minute, reason, tier, thought, goals, refused}

    def step(self, state, percept, rng):
        self.clock += percept["nature"].tick_minutes
        for k, v in percept["body"].items():
            self.lowest[k] = min(v, self.lowest.get(k, v))
        if self.expecting:
            self.note_sparing(state, percept)
        thoughts = []
        for a in percept["answers"]:
            if self.waiting and a["id"] == self.waiting["id"]:
                thoughts = self.answered(a["answer"], state, percept)
        if state.get("known"):
            self.notice(state, percept)
            self.noticed = (self.noticed or self.clock) if self.reasons else None
            if self.reasons and not self.waiting and not self.held_up(state, percept) and (
                    self.last is None or self.clock - self.last >= self.gap
                    or "danger" in self.reasons
                    or any(k.startswith(("skill ", "unease ", "worry")) for k in self.reasons)
                    or self.clock - self.last >= self.SOON and any(k.startswith(("heed!", "loss ")) for k in self.reasons)):
                grave = "danger" in self.reasons or any(k.startswith("again") for k in self.reasons)
                thoughts = [self.think("; ".join(self.reasons.values()),
                                       "opus" if grave else "sonnet", state, percept)]
                self.asked.update(dict.fromkeys(self.reasons, self.clock))
                for k in self.reasons:
                    if k.startswith(("stuck ", "again ")):
                        self.told[k[6:]] = (self.told.get(k[6:], (0, 0))[0] + 1, self.clock)
                    elif k.startswith("loss "):
                        self.told[k[5:]] = (self.told.get(k[5:], (0, 0))[0] + 1, self.clock)
                        self.lost = {**self.lost, k[5:]: next((x["left"] for x in state.get("at_a_loss", ()) if x["lacks"] == k[5:]), None)}
                self.reasons = {}
        return {"thoughts": thoughts, **({"wish": self.wish} if self.learning else {}), **({"to_raise": self.to_raise} if self.talking else {}), **({"expected": self.expected} if self.expecting else {}), "new_goals": {"n": self.version, "goals": self.goals},
                "choosing_goals": self.waiting and self.waiting["reason"]}

    def note_sparing(self, state, percept):
        """Count the choices that would have fallen on a spared thing, and how low its needs were."""
        thing, choice = state.get("held_back"), state.get("decision")
        if choice == self.chosen:
            return
        self.chosen = choice
        if not thing or thing not in state["known"]:
            return
        nature = percept["nature"]
        x = self.kept.setdefault(thing, {"times": 0, "low": {}, "had": {}})
        x["times"] += 1
        for need in set(nature.serves(state["known"][thing]["kind"])) & set(percept["body"]):
            if percept["body"][need] < x["low"].get(need, 1.01):
                x["low"][need] = percept["body"][need]
                x["had"] = {k: v for k, v in state["known"][thing].get("state", {}).items()
                            if isinstance(v, (int, float)) and not isinstance(v, bool)}

    def held_up(self, state, percept):
        """What the night taught comes first, unless life is in danger."""
        if state.get("in_talk") and self.clock - self.noticed < self.HEARS_OUT and all(k.startswith("heed") for k in self.reasons):
            return True             # what was said in one talk is thought over once, at its end
        return self.expecting and "danger" not in self.reasons and (
            state.get("reflecting") or state.get("learning") or self.clock - self.noticed < 2 * percept["nature"].tick_minutes)

    # ---- when to think

    def notice(self, state, percept):
        """Reasons to look at the goals again. Everything else passes without thought."""
        nature, senses = percept["nature"], percept["senses"]
        def see(key, text):
            if self.clock - self.asked.get(key, -self.again) >= self.again:
                self.reasons.setdefault(key, text)
        if self.last is None and not self.waiting:
            see("start", "you are taking stock of the time ahead")
        now = {s: senses.get(s) for s in nature.temperament.get("turning_points", ())}
        for s, v in now.items():
            if self.turning and self.turning[s] != v:
                see(f"{s} {v}", f"the {s} is now {v}")
        self.turning = now
        for e in percept["events"]:
            if e["type"] in ("heard", "saw"):       # each by itself. Whether it matters is judged by heed.py, where there is one
                if "heeded" not in state:
                    see(f"event {e['text']}", e["text"])
            elif e["type"] not in CORE_EVENTS:
                see(f"event {e['type']}", e["text"])
        for h in state.get("heeded", ()):
            if h["level"] == "think it over":
                self.reasons[f"heed{'!' * h['soon']} {h['n']}"] = h["text"] + (f" ({h['why']})" if h["why"] else "")
        for name in [k for k in state.get("learned", {}) if k not in self.heard_of]:
            self.heard_of.add(name)
            self.reasons[f"skill {name}"] = f"you have worked out a new skill, \"{name}\""
        for name in [k for k in state.get("given_up", ()) if f"gone {k}" not in self.heard_of]:
            self.heard_of.add(f"gone {name}")
            self.reasons[f"skill {name}"] = f"\"{name}\" mostly did not bring what it was for, and you gave it up"
        if (x := state.get("unease")) and x["n"] > self.felt:           # see unease.py
            self.felt = x["n"]
            self.reasons[f"unease {x['n']}"] = f"you noticed: {x['what']} What might help: {x['instead']}"
        if (x := state.get("worry")) and x["level"] >= self.WORRIED and not self.worried:      # see worry.py
            self.worried = True
            self.reasons["worry"] = "you no longer feel safe: " + x["causes"][-1]["text"]
        elif x and x["level"] < self.WORRIED / 2:
            self.worried = False
        goals = state.get("goals", ())
        for lack in [k for k in self.told if not any(g.get("short") and g["lacks"] == k for g in goals)]:
            if self.clock - self.told[lack][1] >= 2 * self.again:
                del self.told[lack]             # long solved: start afresh if it comes back
        for g in goals:
            if g.get("short") and g["idle"] >= self.stuck:
                # By what is lacking, since models rename goals. Each time it is raised, the wait
                # until the next doubles: some lacks cannot be helped.
                times, when = self.told.get(g["lacks"], (0, -1e9))
                if self.clock - when >= self.stuck * 2 ** times and not any(
                        k.endswith(g["lacks"]) for k in self.reasons):
                    # The second time the last answer did not solve it: ask the stronger mind, once.
                    self.reasons[("again " if times == 1 else "stuck ") + g["lacks"]] = (
                        f"for {g['idle'] / self.DAY:.0f} days nothing came of the goal "
                        f"\"{g['aim']}\"" + (", again" if times else ""))
        for x in state.get("at_a_loss", ()):                # one has not merely not got round to it: there is no way left that one knows
            times, when = self.told.get(x["lacks"], (0, -1e9))
            if x["for"] >= self.LOST and not any(k.endswith(x["lacks"]) for k in self.reasons) and (self.clock - when >= self.stuck * 2 ** times or self.clock - when >= self.ANEW and halved(x["left"], self.lost.get(x["lacks"]))):
                self.reasons[f"loss {x['lacks']}"] = f"you know no sure way any more to come nearer to \"{x['aim']}\": {tell_lack(x)}"
        worst = max((percept["deficit"][k] for k in nature.vital), default=0.0)
        if worst >= self.danger and not self.alarmed:
            self.alarmed = True
            self.reasons["danger"] = "your life is in danger"
        elif worst < self.danger - 0.15:
            self.alarmed = False

    # ---- asking

    def amounts(self, state, percept):
        """What can be measured, as last seen: "larder food" -> 6."""
        nature = percept["nature"]
        out = {f"{c.thing} {c.state}": c.believed for c in nature.beyond.values()}
        for name, thing in sorted({**state["known"], **percept["seen"]}.items()):
            for k, v in thing.get("state", {}).items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    out[f"{name} {k}"] = v
        return out

    def learn_words(self, percept, skills):
        tests = [x for rules in skills.values()
                 for r in rules for x in r["if"] if "sense" in x]
        for sense, values in [(x["sense"], x["is"]) for x in tests] + [
                (s, [v]) for s, v in percept["senses"].items()]:
            new = [v for v in values if isinstance(v, str)]
            if new:
                self.words[sense] = sorted({*self.words.get(sense, ()), *new})

    @staticmethod
    def taking(state, skills, nature):
        """Skills that take what is another's: {skill: {thing: [whose, acts]}}. Only for a mind that weighs it."""
        return {k: x for k, rules in skills.items() if (x := takers(rules, nature, state.get("restraint", ())))} if "let" in state else {}

    def schema(self, amounts, known, skills, people=(), promises=(), taking=()):
        def thing(**fields):
            return {"type": "object", "additionalProperties": False,
                    "required": list(fields), "properties": fields}
        def many(x, text):
            return {"type": "array", "items": x, "description": text}
        text, number = {"type": "string"}, {"type": "number"}
        return thing(
            thought={"type": "string", "description": "two or three sentences: what matters now"},
            goals=many(thing(
                aim=text, skill={"type": "string", "enum": list(skills)},
                while_senses=many(thing(
                    sense={"type": "string", "enum": sorted(self.words)},
                    one_of=many({"type": "string", "enum": sorted(
                        {v for vs in self.words.values() for v in vs})}, "any of these")), "may be empty"),
                while_amounts=many(thing(
                    what={"type": "string", "enum": sorted(amounts)},
                    **{"is": {"type": "string", "enum": ["below", "above"]}}, level=number),
                    "may be empty"),
                strength={"type": "string", "enum": list(STRENGTHS)},
                spare=many(thing(thing={"type": "string", "enum": sorted(known)}, firmly=number),
                           "may be empty"),
                **({"takes_from_others": {"type": "string", "enum": ["no", "yes, knowingly"]}} if taking else {}),
                **({"leave_to": {"type": "string", "enum": ["nobody", *promises]}} if promises else {})), f"at most {self.MOST}"),
            **({"expect": many(thing(
                what={"type": "string", "enum": sorted(amounts)},
                **{"is": {"type": "string", "enum": ["below", "above"]}}, level=number, in_days=number),
                "at most three")} if self.expecting else {}),
            **({"wish": {"type": "string", "description": "mostly empty"}} if self.learning else {}),
            **({"tell": many(thing(person={"type": "string", "enum": sorted(people)}, about=text), "at most two, mostly none")} if self.talking and people else {}))

    def think(self, reason, tier, state, percept, proposal=None):
        nature, amounts = percept["nature"], self.amounts(state, percept)
        skills = skills_of(state, nature)
        self.learn_words(percept, skills)
        promises, taking = self.promises(state), self.taking(state, skills, nature)
        if proposal is None:        # the second look hears the same story as the first
            self.story = self.then, self.lowest, self.kept
        then, lowest, kept = self.story
        cost = since(state["costs"], then["costs"]) if then and "costs" in state else None
        minutes = cost and sum(cost["minutes"].values())
        if not minutes or minutes < self.DAY / 4:
            cost = None             # too soon to say
        done = state.get("done_so_far", {})
        lines = [f"Why you are asked: {reason}.",
                 f"Days since the story began: {self.clock / self.DAY:.1f}."]
        if then:
            lines[-1] += f" Days since you last set goals: {(self.clock - then['at']) / self.DAY:.1f}."
        if "let" in state:
            lines += [""] + [f"Who the person is: {nature.temperament['who']}"] * bool(nature.temperament.get("who")) + [f"What they hold to: {x}" for x in nature.temperament.get("holds", ())]
        if nature.temperament.get("lore"):
            lines += ["", "What you know about life here:"] + [
                f"- {x}" for x in nature.temperament["lore"]]
        if nature.temperament.get("learned"):
            lines += ["", "What you have learned yourself, in earlier years here:"] + [
                f"- {x}" for x in nature.temperament["learned"]]
        if state.get("lessons"):
            lines += ["", "What the days here have taught you, and how often it held since:"] + [
                f"- {tell_lesson(x)}" for x in state["lessons"].values()]
        if state.get("people"):
            lines += ["", "The people you know, and what is between you:"] + [f"- {x.strip(' -')}" for x in tell_people(state, self.clock, sections=("think", "stand", "open"))]
            lines += self.tell_terms(promises, state, percept, skills)
            lines += self.tell_leave(state, nature) if nature.invited else []
        if "worry" in state:
            lines += ["", *tell_worry(state["worry"], self.clock)] + [f"- {tell_resolve(r, self.clock)}" for r in state.get("resolves", ())]
        lines += [""] * ("been" in state) + tell_been(state, self.clock)
        lines += tell_kept_from(state)
        lines += ["", describe(state, percept, goals=False), "", "Amounts, as last seen:"]
        before = then["amounts"] if then else {}
        age = lambda k: f" (seen {how_long_ago(self.clock - t)})" if (t := state.get("looked", {}).get(k.rpartition(" ")[0])) is not None and self.clock - t >= 60 else ""
        lines += [f"- {k}: {v:g}{age(k)}" + (f" (was {before[k]:g}{tell_change(k, cost) if cost else ''})"
                                          if k in before and (before[k] != v or cost and
                                                              tell_change(k, cost)) else "")
                  for k, v in amounts.items()]
        if then:
            did = {k: n - then["done"].get(k, 0) for k, n in done.items()
                   if not k.startswith("go_to ")}
            lines += ["", "What you did since you last set goals: " + (", ".join(
                f"{k.replace('_', ' ')} {n} times" for k, n in did.items() if n) or "nothing"),
                "Lowest since then: " + ", ".join(
                    f"{k} {100 * v:.0f}" for k, v in lowest.items())]
            lines += tell_sparing(kept)
        if cost:
            lines += ["Average since then: " + ", ".join(
                f"{k} {100 * v / minutes:.0f}" for k, v in cost["body"].items())]
            lines += tell_low(cost, minutes)
            lines += [
                "", "Where the 24 hours of a day went since then, walking included, and what was done:"]
            lines += tell_hours(cost, [g["aim"] for g in self.goals])
        lines += ["", "Your goals until now, as you set them:"]
        now = {g["aim"]: self.standing(g) for g in state.get("goals", ())}
        lines += [f"- {tell_goal_whole(g)}. {now.get(g['aim'], '')}" for g in self.goals] or ["- none"]
        if self.refused:
            lines += ["", "Of your last answer this could not be used: " + "; ".join(self.refused)]
        lines += ["", "Your skills:"]
        for name, rules in skills.items():
            lines += [f"* {name}" + (" (CANNOT BE UNDONE)" if self.forever(name, nature, skills) else "")]
            if name in taking:
                lines[-1] += " (TAKES WITHOUT LEAVE WHAT IS SOMEBODY ELSE'S: " + "; ".join(f"{thing}, which is {who}'s" for thing, (who, _) in taking[name].items()) + ")"
            if name in state.get("learned", {}):
                x = state["learned"][name]
                lines[-1] += f" (NEW: {tell_record(x)})"
            lines += [f"  {i}. {x}" for i, x in enumerate(tell_skill(rules), 1)]
        if nature.resourceful:
            lines += ["", "Where a step needs something that was gone when you last saw the place, you look there again by yourself after about a day, and less often if nothing changes."]
        if proposal:
            lines += ["", "You were about to do something that cannot be undone. Weigh it once more; "
                          "it is fine to decide against it. Then give your whole list of goals. This "
                          "is what you had in mind: " + proposal["thought"]]
            lines += [f"- {tell_goal_whole(g)}" for g in proposal["goals"]]
        self.count += 1
        self.waiting = {"id": f"g{self.count}", "reason": reason, "tier": tier, "minute": self.clock}
        if proposal is None:
            self.last, self.lowest, self.kept = self.clock, {}, {}
            self.then = {"at": self.clock, "amounts": amounts, "done": dict(done),
                         "costs": state.get("costs")}
        return {"id": self.waiting["id"], "cost_ticks": nature.ticks(self.MINUTES[tier]),
                "model": tier, "request": claude_request(
                    tier, SYSTEM + EXPECT * self.expecting + WISH * self.learning + TELL * bool(self.talking and state.get("people")) + LEAVE * bool(promises) + TAKES * bool(taking), "\n".join(lines),
                    self.schema(amounts, state["known"], skills, state.get("people", ()), promises, taking))}

    def promises(self, state):
        """What a goal can be left to: "tomas: mend your roof" -> the promise."""
        return {f"{m['with']}: {m['what']}": m for m in still_theirs(state, self.clock)} if self.leaving else {}

    @staticmethod
    def tell_leave(state, nature):
        """What one has leave to use, and that sparing it in want means going without."""
        out = []
        for t, x in sorted((state.get("agreed") or {}).get("may", {}).items()):
            keep = " and ".join(f"all the {k}" if v is None else f"{v:g} {k}" for k, v in x["keep"].items())
            looks = state.get("known", {}).get(t, {}).get("kind")
            rest = {kind: ns for kind, ns in nature.manifest.get("beside", {}).items() if nature.uses(kind) == nature.uses(looks)}      # a cold hearth may burn when one gets there
            out.append(f"- {t}, {x['who']}'s" + ", when you have none of your own" * bool(x["when_short"]) + (f"; {keep} must stay" if keep else "")
                       + "".join(f". Just being beside it while it is a {kind} helps {' and '.join(ns)} and uses nothing up, so that is allowed even if only what must stay is left" for kind, ns in rest.items()))
        return out and ["", "What you have leave to use. Sparing it in a goal that applies when you have little of your own means going without it until the want is great:", *out]

    def tell_terms(self, promises, state, percept, skills):
        """What it will be like when the time of each promise is up, and what cannot be begun then."""
        out = []
        for label, m in promises.items():
            then = ahead(state.get("comes_and_goes", {}), m["by"])
            for sense, (value, left, next_for) in sorted(then.items()):
                can = lambda v: {n for n, rules in skills.items() if can_begin(rules, {**percept["senses"], sense: v})}
                name, hours = lambda v: sense if v else f"not {sense}", lambda x: "less than an hour" if x < 60 else f"about {x / 60:.0f} hours" if x >= 90 else "about an hour"
                counts = not value if left < self.SOON_OVER else value          # what one would have to do it in
                lost = sorted(can(not counts) - can(counts))
                out.append(f"- {label}: in {(m['by'] - self.clock) / 60:.0f} hours. It will be {name(value)} then, for {hours(left)} more, and after that {name(not value)} for {hours(next_for)}."
                           + (f" While it is {name(counts)}, these skills cannot be begun: {', '.join(lost)}." if lost else ""))
        return ["", "When the time of a promise is up:"] + out if out else []

    def standing(self, g):
        """How a goal is doing, in a few words."""
        if g["short"] and g["idle"] >= self.DAY:
            return f"Still short, and nothing done for it in {g['idle'] / self.DAY:.0f} days"
        return f"Next: {g['step'][0].replace('_', ' ')}, {g['step'][1]}" if g["step"] else \
            "Nothing to do for it now"

    # ---- checking what comes back

    @staticmethod
    def forever(skill, nature, skills=None):
        """Whether this skill holds an act that the world says cannot be undone."""
        return any(nature.verbs[r["do"][0]].get("forever")
                   for r in (skills or nature.temperament["skills"]).get(skill, ()))

    def check(self, raw, state, percept):
        """One goal from a model as goals.py wants it, or a ValueError that says why not."""
        skills, amounts = skills_of(state, percept["nature"]), self.amounts(state, percept)
        if raw["skill"] not in skills:
            raise ValueError(f"there is no skill \"{raw['skill']}\"")
        tests = []
        for x in raw["while_senses"]:
            wrong = [v for v in x["one_of"] if v not in self.words.get(x["sense"], ())]
            if wrong or not x["one_of"]:
                raise ValueError(f"{x['sense']} cannot be {' or '.join(wrong) or 'nothing'}")
            tests.append({"sense": x["sense"], "is": list(x["one_of"])})
        for x in raw["while_amounts"]:
            if x["what"] not in amounts:
                raise ValueError(f"\"{x['what']}\" cannot be measured")
            thing, what = x["what"].rsplit(" ", 1)
            tests.append({"thing": thing, "state": what, x["is"]: x["level"]})
        if raw.get("leave_to", "nobody") != "nobody":       # if it ended while one was thinking, there is nothing to wait for
            who, _, what = raw["leave_to"].partition(": ")
            if not any((m["with"], m["what"]) == (who, what) for m in [*state.get("matters", ()), *state.get("settled", ())]):
                raise ValueError(f"nobody promised \"{raw['leave_to']}\"")
            tests.append({"left_to": who, "what": what})
        if raw["strength"] not in STRENGTHS:
            raise ValueError(f"there is no strength \"{raw['strength']}\"")
        goal = {"aim": raw["aim"], "skill": raw["skill"], "while": tests,
                "strength": raw["strength"], "pull": STRENGTHS[raw["strength"]]}
        takes = self.taking(state, skills, percept["nature"]).get(raw["skill"])
        if takes:
            if raw.get("takes_from_others") != "yes, knowingly":
                raise ValueError(f"it takes without leave what is {' and '.join(sorted({w for w, _ in takes.values()}))}'s, and does not say that this is meant")
            goal["knowing"] = {thing: acts for thing, (_, acts) in takes.items()}
        spare = {x["thing"]: min(max(x["firmly"], 0.0), 1.0) for x in raw["spare"]}
        if set(spare) - set(state["known"]):
            raise ValueError("it spares something unknown")
        return {**goal, "spare": spare} if spare else goal

    def answered(self, answer, state, percept):
        asked, self.waiting = self.waiting, None
        good, self.refused = [], []
        for raw in answer["goals"][:self.MOST]:
            try:
                good.append(self.check(raw, state, percept))
            except ValueError as e:
                self.refused.append(f"\"{raw['aim']}\": {e}")
        if len(answer["goals"]) > self.MOST:
            self.refused.append(f"more than {self.MOST} goals")
        nature, held = percept["nature"], []
        if asked["tier"] != "opus":
            old = [g["skill"] for g in self.goals]      # already weighed by the stronger mind
            held = [g for g in good if self.forever(g["skill"], nature) and g["skill"] not in old]
        if not held:
            self.goals = good
            self.version += 1
            self.expect(answer.get("expect", ()), state, percept)
            if self.learning:
                self.wish = {"n": self.version, "text": answer["wish"]}
            if self.talking:
                self.to_raise = {"n": self.version, "items": [x for x in answer.get("tell", ())[:2] if x["person"] in state.get("people", {})]}
        self.history.append({"minute": asked["minute"], "reason": asked["reason"],
                             "tier": asked["tier"], "thought": answer["thought"],
                             "goals": good, "held": bool(held), "refused": self.refused})
        if not held:
            return []
        return [self.think(asked["reason"], "opus", state, percept,
                           {"thought": answer["thought"], "goals": good})]


    def expect(self, raw, state, percept):
        """Keep what a plan should bring. A newer word on the same amount replaces the older."""
        amounts, today = self.amounts(state, percept), int(self.clock // self.DAY)
        new = [{"what": x["what"], "is": x["is"], "level": x["level"],
                "day": today + max(1, min(12, round(x["in_days"])))} for x in raw[:3] if x["what"] in amounts]
        self.expected = new + [x for x in self.expected if x["day"] > today
                               and x["what"] not in [n["what"] for n in new]]


def ahead(comes_and_goes, when):
    """What comes and goes by itself, carried on to a later minute: sense -> (value then, minutes it will still last, minutes the opposite lasts after that)."""
    out = {}
    for sense, (value, start, lasted) in comes_and_goes.items():
        spans = {v: lasted.get(str(v)) for v in (True, False)}
        if start is None or not all(spans.values()):
            continue                                    # not seen to come and go yet
        while start + spans[value] <= when:
            start, value = start + spans[value], not value
        out[sense] = value, start + spans[value] - when, spans[not value]
    return out


def can_begin(rules, senses):
    """Has a skill a first step for empty hands, as far as the senses go?"""
    senses = {**senses, "carrying": "nothing", "arms_full": False}
    return any(all(senses.get(x["sense"]) in x["is"] for x in r["if"] if "sense" in x) for r in rules)


def tell_sparing(kept, low=0.5):
    """What it cost to spare things, where a need fell low meanwhile."""
    return [f"You spared the {thing}. {x['times']} times you would have turned to it otherwise, and "
            + " and ".join(f"{k} went down to {100 * v:.0f}" for k, v in sorted(x["low"].items()) if v < low)
            + (", while there was " + ", ".join(f"{v:.3g} {k}" for k, v in x["had"].items()) + " there" if x["had"] else "")
            + "." for thing, x in kept.items() if any(v < low for v in x["low"].values())]


def tell_goal_whole(g):
    when = " and ".join(tell_test(x) for x in g["while"]) or "always"
    spare = ", ".join(f"{k} ({v:g})" for k, v in g.get("spare", {}).items())
    return (f"{g['aim']}: {g['skill']}{' (you take knowingly what is not yours: ' + ', '.join(g['knowing']) + ')' if g.get('knowing') else ''}, {'' if when == 'always' else 'while '}{when}, "
            + (g.get("strength") or f"pull {g['pull']:g}") + (f", sparing {spare}" if spare else ""))
