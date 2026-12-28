"""python test_lessons.py     (no network, no subscription use)"""
from types import SimpleNamespace

from lessons import Lessons, tell_record
from lessons_check import FALSE, TRUE
from villager import Life

HOUR = 60


class Days:
    """Feeds a watcher with made-up hours."""
    def __init__(self, *lessons):
        self.w, self.n = Lessons(lessons), 0

    def hour(self, at=None, looks=None, did=None, **senses):
        self.n += 1
        seen = {at: {"kind": looks, "minutes": 0}} if at else {}
        commands = [{"id": f"a{self.n}", "do": did[0], "target": did[1]}] if did else []
        events = [{"type": "action_done", "action": f"a{self.n}"}] if did else []
        self.w.step({"commands": commands}, {
            "nature": SimpleNamespace(tick_minutes=HOUR), "events": events, "seen": seen, "senses": senses}, None)
        return self

    def score(self, id="L1"):
        x = self.w.lessons.get(id) or self.w.gone[id]
        return x["held"], x["failed"]


AT_ONCE = {"when": [{"sense": "season", "is": ["autumn"]}],
           "then": {"thing": "ruins", "looks": ["rubble"]}, "within": 0, "claims": "always", "so": ""}
IN_TIME = {**AT_ONCE, "within": 2}


def test_only_what_it_sees_counts():
    d = Days(AT_ONCE)
    for _ in range(72):
        d.hour(season="autumn")                             # three days without going there
    assert d.score() == (0, 0)


def test_a_day_counts_once_and_one_failure_spoils_it():
    d = Days(AT_ONCE)
    for h in range(50):
        d.hour("ruins", "boards" if h == 30 else "rubble", season="autumn")
    assert d.score() == (1, 1)


def test_each_act_counts():
    d = Days({"when": [{"after": ["fish", "river"]}], "then": {"sense": "carrying", "is": ["food"]},
              "within": 0, "claims": "always", "so": ""})
    for got in ("food", "nothing", "food", "food"):
        d.hour(did=("fish", "river"), carrying=got).hour(carrying=got)
    assert d.score() == (3, 1)


def test_time_to_come_true():
    d = Days(IN_TIME)
    for h in range(40):
        d.hour("ruins", "rubble" if h > 30 else "boards", season="autumn")
    assert d.score() == (1, 0)
    d = Days(IN_TIME)
    for h in range(60):
        d.hour("ruins", "boards", season="autumn")
    assert d.score() == (0, 1)
    d = Days(IN_TIME)
    for h in range(60):                                     # looked early, never near the end
        d.hour("ruins" if h < 10 else None, "boards", season="autumn")
    assert d.score() == (0, 0)


def test_always_falls_after_two_failures():
    d = Days(AT_ONCE)
    for h in range(23 + 24 * 11):                           # ten good days do not save it
        d.hour("ruins", "boards" if h in (30, 200) else "rubble", season="autumn")
        assert ("L1" in d.w.lessons) == (h <= 214)          # judged when the second bad day is over
    assert d.w.gone["L1"]["failed"] == 2


def test_mostly_needs_more_to_fall():
    fish = {"when": [{"after": ["fish", "river"]}], "then": {"sense": "carrying", "is": ["food"]},
            "within": 0, "claims": "mostly", "so": ""}
    d = Days(fish)
    for _ in range(7):
        d.hour(did=("fish", "river"), carrying="nothing").hour(carrying="nothing")
    assert "L1" in d.w.lessons
    d.hour(did=("fish", "river"), carrying="nothing")
    assert not d.w.lessons and d.score() == (0, 8)


def test_telling_the_record():
    say = lambda h, f: tell_record({"held": h, "failed": f})
    assert say(0, 0) == "not tested yet" and "one time" in say(1, 0) and say(5, 1) == "held 5 of 6 times"


def test_watching_changes_nothing_and_survives_a_snapshot():
    plain, watched = Life(3, seed=2), Life(3, seed=2)
    watched.minds["ada"].modules.append(Lessons(TRUE + FALSE, most=99))
    assert plain.run(4).log == watched.run(4).log
    twin = watched.branch()
    watched.run(2), twin.run(2)
    a, b = (x.minds["ada"].module("lessons") for x in (watched, twin))
    assert a.lessons == b.lessons and a.gone == b.gone


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
