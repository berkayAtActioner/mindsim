"""Learning a skill during a life. Code notices the trouble, the strongest model writes, code checks and counts.

Trouble is one of three things: a plan said what it would do if it knew how; a need was low for days
and no skill sees to it (filling a store does not count while there is something in it); or a store the actor lives on ran out while the need it serves was low. Then
one question goes to the strongest model (skill_writer.py). "No new skill" is a good answer. If code
refuses the skill, or finds something worth a second look, it goes back once.

A skill that passes is known from then on: plans are told of it and may use it in a goal. This
module keeps its record: how often it was taken up, how often what it promises came true in
time, the hours it took and what it used up. Only one that never once worked is given up: three
days of bad fishing say little about a skill, and an actor that lost a good one that way starved. Whether
it is a good idea is not judged here; plans see the record and judge. The design is in docs/design/new-skills.md.

This picks no acts, sets no goals and calls no model itself.
"""
from describe import tell_test
from goals import Conditions, skills_of, with_skills
from mind import Module
from skill_writer import again, question, read
from skills import Moments, check, vocabulary


class Learning(Conditions, Module):
    """Needs Costs, Diary, Planner and Goals. Publishes every skill there is, and the record of the learned ones."""
    name = "learning"
    MINUTES = 30                        # a thought by the strongest model
    DAY = 1440
    LONG = 120                          # minutes a day that a need must be low to count, if there was a store of what
    #                                     serves it. Without this every late meal looked like a missing skill.

    def __init__(self, gap=6, same=12, low=0.5, tries=8):
        self.take_nothing_yet()
        self.past = Moments(most=1200)
        self.gap, self.same = gap, same     # days between questions, and until the same trouble is raised again
        self.low, self.tries = low, tries   # what counts as a low need; failures without one success before a skill is given up
        self.fruitless = 0                  # questions in a row that led to no skill: each doubles the wait
        self.night, self.asked, self.raised = 0, None, {}
        self.wished = 0                     # the last plan whose wish was looked at
        self.hours = {}                     # need -> [minutes it was low today, the day before, ...]
        self.waiting, self.count = None, 0
        self.learned, self.gone = {}, {}    # name -> {rules, for, because, notes, since, held, failed, minutes, used, acts}
        self.open = {}                      # name -> the try under way
        self.used = {}                      # what was used up in all, a tick ago
        self.history = []

    def step(self, state, percept, rng):
        self.take_note(state, percept)
        self.past.step(state, percept, rng)
        nature, thoughts = percept["nature"], []
        self.count_low(percept)
        for a in percept["answers"]:
            if self.waiting and a["id"] == self.waiting["id"]:
                thoughts = self.answered(a["answer"], state, percept)
        self.keep_record(state, percept)
        found = self.trouble(state, percept)
        if found and not self.waiting and self.may_ask():
            thoughts = [self.think(*found, state, percept)]
        own = nature.temperament.get("skills", {})
        return {"thoughts": thoughts, "skills": {**own, **{k: x["rules"] for k, x in self.learned.items()}},
                "learned": {k: dict(x) for k, x in self.learned.items()},
                "given_up": list(self.gone), "learning": bool(self.waiting)}

    def count_low(self, percept):
        ticks = percept["nature"].tick_minutes
        for k in percept["nature"].body:
            kept = self.hours.get(k) or [0]
            if self.clock // self.DAY > (self.clock - ticks) // self.DAY:
                kept = [0] + kept[:4]
            self.hours[k] = [kept[0] + ticks * (percept["deficit"][k] > 1 - self.low)] + kept[1:]

    def may_ask(self):
        return self.asked is None or self.clock - self.asked >= self.gap * 2 ** self.fruitless * self.DAY

    # ---- noticing

    def trouble(self, state, percept):
        """(key, [what is the matter]), or None. A trouble raised lately is passed over."""
        nature, days = percept["nature"], state.get("diary", ())
        fresh = lambda key: self.clock - self.raised.get(key, -1e9) >= self.same * self.DAY
        wish = state.get("wish")
        if wish and wish["n"] != self.wished and wish["text"].strip():
            if len(days) < 2 or self.waiting or not self.may_ask():
                return None     # it keeps: until there is some past to judge by, or a question is allowed again
            self.wished = wish["n"]
            return "wish", [f"when you last made plans you said: \"{wish['text'].strip()}\""] + self.figures(days, percept)
        if len(days) <= self.night:
            return None
        self.night = len(days)
        skills, recent, stores = skills_of(state, nature), days[-4:], self.stores(state, percept)
        for need in nature.body:
            often = sum(d["lowest"].get(need, 1) < self.low for d in recent)
            if often < 3 or need not in nature.served or not fresh(need):
                continue
            # With something in store all along, bringing more is not what is missing.
            full = [s for s, needs in stores.items() if need in needs and all(
                d["least"].get(s, 0) > 0.05 * max(x["most"].get(s, 0) for x in days) for d in recent)]
            if sum(self.hours[need][:5]) < self.LONG * len(recent):
                full = []
            if not self.seen_to(need, skills, state, nature, storing=not full):
                return need, [f"{need} fell below {100 * self.low:.0f} on {often} of the last {len(recent)} days"
                              + (f", though there was {' and '.join(full)} all along" if full else ""),
                              f"none of the skills sees to {need}" + (" itself, only to what is in store" if full and self.seen_to(
                                  need, skills, state, nature) else "")] + self.figures(days, percept)
        for store, needs in stores.items():
            drawn = sum(d["used"].get(store, 0) for d in days[-2:])
            low = [k for k in needs if min(d["lowest"].get(k, 1) for d in days[-2:]) < self.low]
            most = max(d["most"].get(store, 0) for d in days)
            if len(days) >= 3 and drawn and low and days[-1]["least"].get(store, most) <= 0.05 * most and fresh(store):
                return store, [f"{store} ran out, and {' and '.join(low)} fell below {100 * self.low:.0f}"] + self.figures(
                    days, percept)
        return None

    def figures(self, days, percept):
        """How the needs fared lately, and whether there is haste."""
        nature, recent = percept["nature"], days[-4:]
        out = [f"{k} was lowest at {100 * min(d['lowest'][k] for d in recent):.0f} in the last {len(recent)} days"
               for k in nature.body if recent and min(d["lowest"][k] for d in recent) < self.low]
        haste = any(percept["body"][k] < 0.3 * nature.body[k]["range"][1] for k in nature.body)
        return out + ["it is needed " + ("within a day" if haste else "within a few days")]

    @staticmethod
    def stores(state, percept):
        """"thing state" -> the needs that thing can serve when there is something in it."""
        nature, out = percept["nature"], {}
        for name, thing in {**state.get("known", {}), **percept["seen"]}.items():
            looks = {thing["kind"], *state.get("looks", {}).get(name, ())}
            needs = {k for look in looks for k in nature.serves(look)} & set(nature.body)
            for k, v in thing.get("state", {}).items():
                if needs and isinstance(v, (int, float)) and not isinstance(v, bool):
                    out[f"{name} {k}"] = sorted(needs)
        return out

    @staticmethod
    def seen_to(need, skills, state, nature, storing=True):
        """Whether a skill holds an act that serves this need, or (if `storing`) puts something where it is served."""
        for r in (r for rules in skills.values() for r in rules):
            verb, thing = r["do"]
            looks = {state.get("known", {}).get(thing, {}).get("kind"), *state.get("looks", {}).get(thing, ())} - {None}
            if need in nature.verbs[verb].get("serves", ()) or storing and verb == "store" and any(
                    need in nature.serves(k) for k in looks):
                return True
        return False

    # ---- asking

    def think(self, key, lines, state, percept):
        nature, skills = percept["nature"], skills_of(state, percept["nature"])
        self.asked = self.raised[key] = self.clock
        lines = lines + [f"you once learned to \"{k}\" and gave it up: {tell_record(x)}" for k, x in self.gone.items()]
        request = question(lines, [], state, percept, self.past, with_skills(nature, skills), state.get("diary", ()),
                           nature.temperament.get("turning_points", ()), in_life=True)
        return self.file(request, percept, {"key": key, "trouble": lines, "first": None})

    def file(self, request, percept, about):
        self.count += 1
        self.waiting = {"id": f"s{self.count}", "minute": self.clock, "request": request, **about}
        return {"id": self.waiting["id"], "cost_ticks": percept["nature"].ticks(self.MINUTES), "model": "opus",
                "request": request}

    # ---- checking what comes back

    def answered(self, answer, state, percept):
        asked, self.waiting = self.waiting, None
        nature = with_skills(percept["nature"], skills_of(state, percept["nature"]))
        told = {"minute": asked["minute"], "trouble": asked["trouble"], "thought": answer["thought"],
                "second": asked["first"] is not None, "name": answer["name"], "skill": None, "problems": []}
        self.history.append(told)
        self.fruitless += asked["first"] is None        # until it proves otherwise
        if not answer["needed"]:
            return []                           # also a second time: it may think better of it
        try:
            skill = read(answer, vocabulary(self.past.kept, nature))
            if any(skill["rules"] == x["rules"] for x in self.gone.values()) or skill["name"] in self.gone:
                raise ValueError("this was tried and given up before")
            found = check(skill, nature, self.past)
            told.update(skill=skill, problems=found["worth"], notes=found["notes"])
        except ValueError as e:
            told["problems"] = [f"refused: {e}"]
        if told["problems"] and asked["first"] is None:
            told["sent back"] = True
            return [self.file(again(asked["request"], answer, told["problems"]), percept, {
                "key": asked["key"], "trouble": asked["trouble"], "first": told})]
        use = told if told["skill"] else asked["first"]     # better a doubtful first try than a second that cannot work
        if use and use["skill"]:
            self.learned = {**self.learned, use["skill"]["name"]: {
                "rules": use["skill"]["rules"], "for": use["skill"]["for"], "because": asked["key"],
                "notes": use["notes"] + use["problems"], "since": self.clock, "held": 0, "failed": 0,
                "minutes": 0, "used": {}, "acts": 0}}
            told["kept"], self.fruitless = use["skill"]["name"], 0
        return []

    # ---- counting

    def keep_record(self, state, percept):
        known = {**state.get("known", {}), **percept["seen"]}
        aims = {g["aim"]: g["skill"] for g in state.get("goal_list", ())}
        total = state.get("costs", {}).get("used", {})
        busy = aims.get(state.get("purpose"))
        if busy in self.learned:
            x = self.learned[busy]
            x["minutes"] += percept["nature"].tick_minutes
            for k, v in total.items():
                if v > self.used.get(k, 0):
                    x["used"] = {**x["used"], k: x["used"].get(k, 0) + v - self.used.get(k, 0)}
            x["acts"] += len(self.just)
        self.used = total
        steps = {aims.get(g["aim"]) for g in state.get("goals", ()) if g["step"]}
        for name, x in list(self.learned.items()):
            then, o = x["for"]["then"], self.open.get(name)
            if o is None:
                level = self.level(then, state, percept)
                if name in steps and (level is not None if "rises" in then else not self.holds(then, known, percept)):
                    self.open[name] = {"from": self.clock, "level": level, "acts": x["acts"]}
                continue
            now = self.level(then, state, percept)
            if (now is not None and now - o["level"] >= then["rises"]) if "rises" in then else \
                    self.holds(then, known, percept):
                x["held"] += x["acts"] > o["acts"]      # if it did nothing for it, that was not its work
                del self.open[name]
            elif self.clock - o["from"] >= x["for"]["within"] * self.DAY:
                x["failed"] += x["acts"] > o["acts"]    # nor its fault, if it never got a turn
                del self.open[name]
                if x["failed"] >= self.tries and not x["held"]:
                    self.gone = {**self.gone, name: {**x, "until": self.clock}}
                    self.learned = {k: v for k, v in self.learned.items() if k != name}

    @staticmethod
    def level(then, state, percept):
        """What a rise is measured by. For a store all that ever came in, so that eating from it does not count against it."""
        if "rises" not in then:
            return None
        if "need" in then:
            return 100 * (1 - percept["deficit"][then["need"]])
        return state.get("costs", {}).get("rose", {}).get(f"{then['thing']} {then['state']}", 0)


def tell_record(x):
    """How a learned skill has fared, in words for a model."""
    n, then = x["held"] + x["failed"], x["for"]["then"]
    aim = (f"{then.get('need') or then['thing'] + ' ' + then['state']} rises by {then['rises']:g}"
           if "rises" in then else tell_test(then))
    text = f"meant to bring about, within {x['for']['within']:g} days, that {aim}; " + (
        f"that came true {x['held']} of {n} times" if n else "not tried yet")
    if x["minutes"] >= 30:
        used = ", ".join(f"{v:.3g} {k}" for k, v in x["used"].items() if v >= 0.05)
        text += f"; {x['minutes'] / 60:.0f} hours on it" + (f", in which you used {used}" if used else "")
    return text
