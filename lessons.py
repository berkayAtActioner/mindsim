"""Lessons: what an actor thinks it has learned, and whether that keeps holding. Plain code.

A lesson has a part that can be counted and a part that cannot:

    {"when": [test, ...], "then": test, "within": days, "claims": "always" or "mostly", "so": text}

"When all of `when` holds, `then` holds too": at once if `within` is 0, or else at
some time in the next so many days. The tests are those of goals.py, and one more about a
whole day, counted against the diary (diary.py): {"day": "larder food lost", "above": 1}.
A lesson with such a test is judged once a day, at midnight. `so` is what the
actor makes of it, such as "fetch boards early". Code never judges that part, nor asks
how the actor felt: rules of thumb failed that way (README). It counts how often the
rest held, on occasions where the actor could see for itself, and drops a lesson that
fails. See docs/design/nightly-reflection.md.

This decides nothing and pulls at nothing. Plans are told the lessons and how each has fared.
"""
from describe import tell_test
from diary import figure
from goals import Conditions
from mind import Module


class Lessons(Conditions, Module):
    """Keeps lessons and counts how often each one held."""
    name = "lessons"
    DAY = 1440

    def __init__(self, lessons=(), twice=2, enough=8, most=10):
        self.take_nothing_yet()
        self.twice = twice              # failures that end an "always": one could be a mistake
        self.enough = enough            # occasions before a "mostly" can be dropped
        self.most = most
        self.count, self.version = 0, 0
        self.night = 0                  # days of the diary already counted
        self.lessons = {}               # id -> lesson, with held, failed, since
        self.open = {}                  # id -> what is being watched just now
        self.gone = {}                  # id -> lesson that failed, with when
        for x in lessons:
            self.add(x)

    def add(self, lesson):
        self.count += 1
        id = f"L{self.count}"
        # One brought along from an earlier life keeps its record.
        self.lessons[id] = {"held": 0, "failed": 0, **lesson, "since": self.clock}
        if len(self.lessons) > self.most:       # the least tested goes, and of those the oldest
            old = list(self.lessons)[:-1]
            self.forget(min(old, key=lambda i: self.lessons[i]["held"] + self.lessons[i]["failed"]),
                        "crowded out")
        return id

    def forget(self, id, why):
        self.gone[id] = {**self.lessons.pop(id), "until": self.clock, "why": why}
        self.open.pop(id, None)

    def step(self, state, percept, rng):
        self.take_note(state, percept)
        new = state.get("new_lessons")
        if new and new["n"] != self.version:
            self.version = new["n"]
            for id in new["drop"]:
                if id in self.lessons:
                    self.forget(id, "taken back")
            for x in new["add"]:
                self.add(x)
        days = state.get("diary", ())
        today, self.night = days[-1] if len(days) > self.night else None, len(days)
        known = {**state.get("known", {}), **percept["seen"]}
        for id, x in list(self.lessons.items()):
            if about_days(x):
                # Counts from the day that began on the night it was learned.
                verdict = judge_day(x, today) if today and self.clock - x["since"] >= self.DAY - 120 else None
            else:
                now = all(self.holds(t, known, percept) for t in x["when"])
                verdict = (self.watch if x["within"] else self.look)(id, x, now, known, percept)
            if verdict is not None:
                x["held" if verdict else "failed"] += 1
                if self.fails(x):
                    self.forget(id, "failed")
        return {"lessons": {i: dict(x) for i, x in self.lessons.items()},
                "disproved": [dict(x) for x in self.gone.values() if x["why"] == "failed"]}

    def fails(self, x):
        if x["claims"] == "always":
            return x["failed"] >= self.twice
        return x["held"] + x["failed"] >= self.enough and x["failed"] > x["held"]

    @staticmethod
    def sees(test, percept):
        """Whether the actor can tell just now. What it remembers of a thing is no evidence."""
        name = test.get("thing") or test.get("at")
        thing = percept["seen"].get(name, {})
        return name is None or thing.get("minutes") == 0 and (
            "state" not in test or test["state"] in thing.get("state", {}))

    def look(self, id, x, now, known, percept):
        """For lessons that hold at once. After an act, each time counts; otherwise each day does."""
        day, was = self.clock // self.DAY, self.open.get(id)
        found = self.holds(x["then"], known, percept) if now and self.sees(x["then"], percept) else None
        if any("after" in t for t in x["when"]):
            return found
        verdict = None
        if was and was["day"] != day:
            verdict = self.open.pop(id)["held"]
        if found is not None:                   # one failure spoils the day
            self.open[id] = {"day": day, "held": found and self.open.get(id, {"held": True})["held"]}
        return verdict

    def watch(self, id, x, now, known, percept):
        """For lessons that need time. The clock starts when `when` comes true."""
        o = self.open.setdefault(id, {"now": False, "from": None, "seen": None})
        if now and not o["now"] and o["from"] is None:
            o.update({"from": self.clock, "seen": None})
        o["now"] = now
        if o["from"] is None:
            return None
        if self.sees(x["then"], percept):
            if self.holds(x["then"], known, percept):
                o["from"] = None
                return True
            o["seen"] = self.clock
        length = x["within"] * self.DAY
        if self.clock - o["from"] < length:
            return None
        # Time is up. That counts only if it looked near the end: before that it was too soon to say.
        late = o["seen"] is not None and o["seen"] - o["from"] >= 0.75 * length
        o["from"] = None
        return False if late else None


def about_days(x):
    return any("day" in t for t in [*x["when"], x["then"]])


def judge_day(x, day):
    """Whether a lesson about days held on this one; None if it says nothing about it."""
    def holds(t):
        if "sense" in t:                        # so for at least an hour
            return any(day["senses"].get(t["sense"], {}).get(str(v), 0) >= 60 for v in t["is"])
        value = figure(day, t["day"]) if "day" in t else day["amounts"].get(f"{t['thing']} {t['state']}")
        if value is None:
            return None
        return ("below" not in t or value < t["below"]) and ("above" not in t or value > t["above"])
    return holds(x["then"]) if all(holds(t) for t in x["when"]) else None


def tell_lesson(x):
    when = " and ".join(tell_test(t) for t in x["when"]) or "at any time"
    soon = f", within {x['within']:g} days" if x["within"] else ""
    return f"{x['so']} (counted: when {when}, {x['claims']}{soon} {tell_test(x['then'])}; {tell_record(x)})"


def tell_record(x):
    """How a lesson has fared, in words for a model."""
    n = x["held"] + x["failed"]
    return "not tested yet" if not n else "held the one time it was tested" if n == x["held"] == 1 \
        else f"held {x['held']} of {n} times"
