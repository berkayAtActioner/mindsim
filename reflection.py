"""Nightly reflection: what the last days taught. Code picks the night, a model draws the lesson.

At midnight the diary closes a day. Code asks whether it is worth a thought (see `reasons`);
mostly it is not. If it is, one question goes to Sonnet, or to Opus after a close call. The
answer may hold up to two lessons, or none, which is a good answer. Code refuses a lesson
that cannot be counted, names no days, or is contradicted by the days it has. From then on
lessons.py counts, and plans are told (planning.py).

This never picks acts, sets goals or touches the gut. It files requests and calls no model
itself. The design is in docs/design/nightly-reflection.md.
"""
from diary import figures, tell_day, tell_seasons
from lessons import judge_day, tell_lesson
from mind import Module
from models import claude_request

SYSTEM = """It is night, and a person looks back on the last days of their life. You find what those \
days taught them about the place they live in, if anything. Someone else makes the plans: they will read \
your lessons for months and follow them closely, so a wrong or overstated lesson does harm.

Most nights teach nothing new. Then give no lessons; that is a good answer. Do not repeat what the \
person already knows. A lesson must be useful for a later plan, and rest on days you are shown.

A lesson has two parts:
- so: what the person makes of it, in one or two plain sentences, with numbers where they help. Say how \
much is enough, not only what is good.
- a claim that can be counted from now on: when all of `when` holds, `then` holds too. If it stops being \
true, the lesson is dropped. So choose a claim that would fail if the lesson were wrong, not one that is true \
by definition.

Each test has `about`, `what` and `values`:
- "sense": what is a sense, values are one or more of its values.
- "looks": what is a thing, values are ways it can look.
- "amount": what is an amount, values are like "below 8" or "above 3", or both.
- "day": what is a figure of a whole day, such as "larder food lost", values as for amounts. Needs go \
from 0 to 100. A lesson with a "day" test can otherwise use only "sense" and "amount", and `within` must be 0.
- "after": what is an act just completed, values empty. Only in `when`.
`within`: 0 if it holds at once, or the number of days in which it comes true. \
`claims`: "always" falls at the second failure; "mostly" allows exceptions.
`days`: the days that show it.

When a season has turned you also see an account of each store. Look there for two things. What was never needed: a store that stayed far from empty, while more was still being fetched for it, shows that less would have done, and the hours could have gone elsewhere. And what is missing: a store that ran out, or that nothing came into. But it shows only the days that were. A store still being built up for a later season is not too much, and an easy year does not show what a hard one takes. So advise a step lower, not the lowest that would just have done, and say what it rests on.

You may drop lessons the person has, by id, if these days speak against them; to reword one, drop it and \
give the new one. In `beyond` put what went wrong that no plan could help, such as the person \
undoing their own work without noticing; otherwise leave it empty. You know only what is written in the message."""


class Reflection(Module):
    """Needs Costs, Diary and Lessons."""
    name = "reflection"
    MINUTES = {"sonnet": 15, "opus": 30}
    MOST = 2                            # lessons a night

    def __init__(self, surprises=8, shown=12, waste=4, again=12):
        self.surprises = surprises      # nights a year beyond the turning points
        self.shown = shown              # days told at most
        self.waste, self.again = waste, again   # days looked at, and days until raised again
        self.clock, self.night = 0, 0
        self.waiting, self.count, self.version = None, 0, 0
        self.quiet = 0                  # when plans may go ahead again
        self.raised = {}                # load -> the day its waste was last raised
        self.judged = []                # expectations already looked at
        self.worst = {}                 # need -> lowest that was already raised
        self.told = 0                   # the last day already told
        self.extra = 0                  # surprises used
        self.new = {"n": 0, "add": [], "drop": []}
        self.history = []

    def step(self, state, percept, rng):
        self.clock += percept["nature"].tick_minutes
        thoughts, days = [], state.get("diary", ())
        for a in percept["answers"]:
            if self.waiting and a["id"] == self.waiting["id"]:
                self.answered(a["answer"], state, percept)
        if len(days) > self.night:
            self.night = len(days)
            why, turned, grave = self.reasons(days, state, percept)
            if why and not self.waiting and (turned or self.extra < self.surprises):
                self.extra += not turned
                thoughts = [self.think(why, "opus" if grave else "sonnet", days, state, percept, turned)]
        # Plans wait until the lessons have arrived where plans can read them.
        busy = bool(self.waiting) or self.clock < self.quiet
        return {"thoughts": thoughts, "new_lessons": self.new, "reflecting": busy}

    # ---- is this day worth a thought?

    def reasons(self, days, state, percept):
        """(texts, whether a season turned, whether it was a close call)"""
        nature, today, why, grave = percept["nature"], days[-1], [], False
        turning = [s for s in nature.temperament.get("turning_points", ())
                   if str(percept["senses"].get(s)) not in today["senses"].get(s, {})]
        why += [f"the {s} has just turned to {percept['senses'].get(s)}" for s in turning]
        if any(str(percept["senses"].get(s)) in days[0]["senses"].get(s, {}) for s in turning):
            grave = True                    # back where the story began: a whole year to look at
        for x in state.get("expected", ()):
            key = [x["what"], x["day"]]
            if x["day"] <= today["day"] and key not in self.judged:
                self.judged.append(key)
                value = today["amounts"].get(x["what"])
                if value is not None and not (value < x["level"] if x["is"] == "below" else value > x["level"]):
                    why.append(f"you expected {x['what']} to be {x['is']} {x['level']:g} by now, "
                               f"and it is {value:.3g}")
        recent = days[-self.waste:]
        for load in sorted({k for d in recent for k in d["loads"]}):
            got, lost = (sum(d["loads"].get(load, (0, 0))[i] for d in recent) for i in (0, 1))
            if lost >= 2 and 2 * lost >= got and today["day"] - self.raised.get(load, -99) >= self.again:
                self.raised[load] = today["day"]
                why.append(f"{lost} of the {got} loads of {load} you fetched in {len(recent)} days came to nothing")
        for k, v in today["lowest"].items():
            line = 0.6 if k in nature.vital else 0.2
            if v < line and v < self.worst.get(k, 1.0) - 0.1:
                self.worst[k] = v
                grave |= k in nature.vital
                why.append(f"{k} fell to {100 * v:.0f}, lower than ever before")
        return why, bool(turning), grave

    # ---- asking

    def think(self, why, tier, days, state, percept, turned=False):
        nature = percept["nature"]
        shown = [d for d in days if d["day"] > self.told][-self.shown:]
        shown = days[-self.waste:] if len(shown) < self.waste else shown    # some of it a second time
        turning = nature.temperament.get("turning_points", ())
        lines = ["Why tonight: " + "; ".join(why) + "."]
        for title, known in (("What you were told about life here", nature.temperament.get("lore")),
                             ("What you learned in earlier years", nature.temperament.get("learned"))):
            if known:
                lines += ["", title + ":"] + [f"- {x}" for x in known]
        lines += ["", "Your lessons so far:"] + ([
            f"- {i}: {tell_lesson(x)}" for i, x in state.get("lessons", {}).items()] or ["- none"])
        if state.get("disproved"):
            lines += ["", "What you once believed, and the days disproved:"] + [
                f"- {tell_lesson(x)}" for x in state["disproved"]]
        lines += ["", "What you were out to do lately:"] + ([
            f"- {g['aim']}" for g in state.get("goals", ())] or ["- nothing in particular"])
        lines += ["", "The days. Amounts are as you saw them; \"lost\" is what went without your using it. "
                      "Needs go from 0 to 100, higher is better:"] + [f"- {tell_day(d, turning)}" for d in shown]
        if turned:
            lines += ["", "The stores, season by season. What \"went otherwise\" spoiled, wore away or was used "
                          "elsewhere, such as seed that was sown. Work counts the walks:"] + tell_seasons(days, turning)
        words = self.words(days, state, percept)
        lines += ["", "What a claim can be about:"] + [
            f"- {about}: " + ("; ".join(f"{k} ({', '.join(v)})" if v and about != "after" else k for k, v in what.items()))
            for about, what in words.items()]
        self.count += 1
        self.told = days[-1]["day"]
        self.waiting = {"id": f"n{self.count}", "why": why, "tier": tier, "minute": self.clock,
                        "days": [d["day"] for d in shown]}
        return {"id": self.waiting["id"], "cost_ticks": nature.ticks(self.MINUTES[tier]), "model": tier,
                "request": claude_request(tier, SYSTEM, "\n".join(lines),
                                          self.schema(words, list(state.get("lessons", ()))))}

    def words(self, days, state, percept):
        """Everything a claim may speak of: what the actor has met so far."""
        senses, looks, acts = {}, {}, {}
        for d in days:
            for s, values in d["senses"].items():
                senses[s] = sorted({*senses.get(s, ()), *values})
        for s, v in percept["senses"].items():
            if isinstance(v, (str, bool)):
                senses[s] = sorted({*senses.get(s, ()), str(v)})
        nature = percept["nature"]
        for verb in nature.verbs:           # "fish river" -> ("fish", "river")
            start = verb.replace("_", " ") + " "
            acts.update({a: (verb, a[len(start):]) for d in days for a in d["acts"] if a.startswith(start)})
        for rules in nature.temperament.get("skills", {}).values():     # what its skills speak of, too
            for t in (t for r in rules for t in r["if"]):
                if "sense" in t:
                    senses[t["sense"]] = sorted({*senses.get(t["sense"], ()), *map(str, t["is"])})
                elif "looks" in t:
                    looks[t["thing"]] = sorted({*looks.get(t["thing"], ()), *t["looks"]})
        for thing, kinds in state.get("looks", {}).items():
            looks[thing] = sorted({*looks.get(thing, ()), *kinds})
        return {"sense": senses, "looks": looks, "amount": dict.fromkeys(days[-1]["amounts"], ()),
                "day": dict.fromkeys(figures(days[-1]), ()), "after": acts}

    @staticmethod
    def schema(words, ids):
        def thing(**fields):
            return {"type": "object", "additionalProperties": False,
                    "required": list(fields), "properties": fields}
        def many(x, text):
            return {"type": "array", "items": x, "description": text}
        text = {"type": "string"}
        test = thing(about={"type": "string", "enum": list(words)},
                     what={"type": "string", "enum": sorted({k for w in words.values() for k in w})},
                     values=many(text, "see above"))
        return thing(
            thought={"type": "string", "description": "one or two sentences: what these days showed"},
            lessons=many(thing(
                so=text, when=many(test, "all must hold"), then=test, within={"type": "number"},
                claims={"type": "string", "enum": ["always", "mostly"]},
                days=many({"type": "integer"}, "the days that show it")), "none, one or two"),
            drop=many({"type": "string", "enum": ids} if ids else text, "may be empty"),
            beyond={"type": "string", "description": "may be empty"})

    # ---- checking what comes back

    def answered(self, answer, state, percept):
        asked, self.waiting = self.waiting, None
        days, good, refused = state["diary"], [], []
        have = [x for i, x in state.get("lessons", {}).items() if i not in answer["drop"]]
        for raw in answer["lessons"]:
            try:
                if len(good) == self.MOST:
                    raise ValueError(f"more than {self.MOST} in one night")
                good.append(self.check(raw, asked["days"], days, have + good, state.get("disproved", ()),
                                       self.words(days, state, percept)))
            except ValueError as e:
                refused.append(f"\"{raw['so']}\": {e}")
        drop = [i for i in answer["drop"] if i in state.get("lessons", {})]
        self.version += 1
        self.new = {"n": self.version, "add": good, "drop": drop}
        self.quiet = self.clock + 3 * percept["nature"].tick_minutes
        self.history.append({"minute": asked["minute"], "why": asked["why"], "tier": asked["tier"],
                             "thought": answer["thought"], "lessons": good, "refused": refused,
                             "drop": drop, "beyond": answer["beyond"]})

    def check(self, raw, shown, days, have, disproved, words):
        """A lesson as lessons.py wants it, or a ValueError that says why not."""
        x = {"so": raw["so"], "when": [read(t, words) for t in raw["when"]], "then": read(raw["then"], words),
             "within": raw["within"], "claims": raw["claims"], "days": raw["days"]}
        if not x["days"] or set(x["days"]) - set(shown):
            raise ValueError("it does not rest on the days shown")
        if "after" in x["then"]:
            raise ValueError("an act cannot be what follows")
        if not 0 <= x["within"] <= 12:
            raise ValueError("it must show within 12 days")
        key = lambda t: [t.get(k) for k in ("sense", "thing", "state", "day")]
        if not x["within"] and key(x["then"]) in map(key, x["when"]):
            raise ValueError("it is true by definition")
        same = lambda old, *keys: all(old[k] == x[k] for k in ("when", "then", "within", *keys))
        if any(same(old) for old in have):
            raise ValueError("that is known already")
        if any(same(old, "claims") for old in disproved):       # "mostly" may follow a failed "always"
            raise ValueError("the days disproved that before")
        if any("day" in t for t in [*x["when"], x["then"]]):
            if x["within"] or any(not {"day", "sense", "state"} & set(t) for t in [*x["when"], x["then"]]):
                raise ValueError("a claim about whole days can use only senses and amounts, within 0 days")
            # A day it says nothing about does no harm. "Mostly" may miss on some of the others.
            named = [v for v in (judge_day(x, d) for d in days if d["day"] in x["days"]) if v is not None]
            if not named or (not all(named) if x["claims"] == "always" else 2 * sum(named) <= len(named)):
                raise ValueError("the days it names do not show it")
            past = [v for v in (judge_day(x, d) for d in days) if v is not None]
            bad = len(past) - sum(past)
            if bad >= 2 if x["claims"] == "always" else 2 * bad > len(past):
                raise ValueError(f"it failed on {bad} of {len(past)} earlier days")
        return x


def read(t, words):
    """One test from a model's answer, in the terms of goals.py and diary.py."""
    about, what, values = t["about"], t["what"], t["values"]
    if what not in words[about]:
        raise ValueError(f"\"{what}\" is not something of the kind \"{about}\"")
    if about == "after":
        return {"after": list(words[about][what])}
    if about in ("sense", "looks"):
        wrong = [v for v in values if v not in words[about][what]]
        if wrong or not values:
            raise ValueError(f"{what} cannot be {' or '.join(wrong) or 'nothing'}")
        if about == "looks":
            return {"thing": what, "looks": list(values)}
        return {"sense": what, "is": [{"True": True, "False": False}.get(v, v) for v in values]}
    limits = {}
    for v in values:
        side, _, level = v.strip().partition(" ")
        try:
            limits[{"below": "below", "above": "above"}[side]] = float(level)
        except (KeyError, ValueError):
            raise ValueError(f"\"{v}\" is not like \"below 8\" or \"above 3\"") from None
    if not limits:
        raise ValueError(f"no level for {what}")
    if about == "day":
        return {"day": what, **limits}
    thing, state = what.rsplit(" ", 1)
    return {"thing": thing, "state": state, **limits}
