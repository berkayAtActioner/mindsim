"""python test_reflection.py     (no network, no subscription use)"""
import re

from fake_planner import POOL, as_answer, claim, lesson, nightly
from diary import never_needed, tell_seasons
from hamlet import DAY
from lessons import Lessons
from models import FakeClaude, Models
from villager import GOALS, Life

PLENTY = [g if g["skill"] != "gather food" else {**g, "while": [{"thing": "larder", "state": "food", "below": 25}]}
          for g in GOALS]


def life(lessons=(), year=33, answer=None):
    """A life that reflects. Returns it with the questions asked at night and those about goals."""
    nights, plans, usual = [], [], nightly(list(lessons))
    def reply(r):
        (nights if "lessons" in r["schema"]["properties"] else plans).append(r["prompt"])
        return (answer or usual)(r)
    return Life(year, seed=year, plans=True, reflect=True, models=Models(
        cap=99, opus_cap=99, claude=FakeClaude(reply))), nights, plans


def reflection(x):
    return x.minds["ada"].module("reflection")


def refusal(raw, days=None):
    """Why a lesson is refused after 14 days, or None."""
    r, state = reflection(OLD), OLD.minds["ada"].state
    percept = OLD.minds["ada"].sense(OLD.world.observe()["ada"], [])
    have, all_days = list(state["lessons"].values()), state["diary"]
    try:
        r.check({**raw, "days": [13] if days is None else days}, [12, 13, 14], all_days, have, state["disproved"],
                r.words(all_days, state, percept))
    except ValueError as e:
        return str(e)


OLD, OLD_NIGHTS, OLD_PLANS = life()
OLD.run(14)


def test_the_diary_closes_a_day_at_midnight():
    days = OLD.minds["ada"].state["diary"]
    assert [d["day"] for d in days] == list(range(1, 15))
    for d in days:
        assert abs(sum(d["senses"]["season"].values()) - DAY) <= 1
        assert 0 <= d["lowest"]["food"] <= d["average"]["food"] <= 1
    assert "summer" not in days[11]["senses"]["season"] and "summer" in days[12]["senses"]["season"]


def test_most_nights_pass_without_thought_but_a_season_does_not():
    nights = [h["minute"] // DAY for h in reflection(OLD).history]
    assert 12 in nights and len(nights) <= 4
    assert "the season has just turned to summer" in OLD_NIGHTS[-1].split("\n")[0]


def test_plans_wait_for_the_night_and_read_its_lessons():
    keeps = lesson("Food keeps me fed.", [claim("amount", "larder food", "above 0")],
                   claim("day", "food lowest", "above 10"))
    x, nights, plans = life([keeps])
    x.run(13)
    about_summer = next(p for p in plans if "the season is now summer" in p.split("\n")[0])
    assert "Food keeps me fed. (counted: when" in about_summer
    kept = x.minds["ada"].state["lessons"]
    assert len(kept) == 1 and kept["L1"]["held"] >= 3


def test_a_season_turn_brings_an_account_of_each_store():
    summer = OLD_NIGHTS[-1]
    assert "- spring, days 1 to 12:" in summer and "larder food: 6 at first" in summer
    assert "seed sack grain: 2 at first, 0 at the end, never below 0; nothing came in" in summer
    assert not any("The stores, season by season" in p for p in OLD_NIGHTS if "just turned" not in p.split("\n")[0])


def test_what_was_never_needed_counts_from_the_highest_point():
    def day(n, least, most, used=1.0):
        return {"day": n, "senses": {"season": {"summer" if n < 5 else "winter": DAY}}, "amounts": {"larder food": least},
                "first": {"larder food": most}, "least": {"larder food": least}, "most": {"larder food": most},
                "rose": {}, "used": {"larder food": used}, "lost": {}, "filling": {}}
    rising = [day(n, n, n + 1) for n in range(1, 6)]
    assert never_needed(rising, "larder food") is None              # still being built up
    falling = rising + [day(6, 5, 6), day(7, 4, 5), day(8, 3.5, 4)]
    assert never_needed(falling, "larder food") == (6, 5, 3.5)
    assert never_needed(falling, "gold") is None
    assert "never fell below 3.5" in tell_seasons(falling, ["season"])[-1]
    unused = [{**d, "used": {}} for d in falling]                   # kept, not drawn on, like seed
    assert not any("not needed" in line for line in tell_seasons(unused, ["season"]))


def test_work_is_counted_as_the_world_saw_it():
    x, _, _ = life()
    fishing = 0
    for _ in range(6 * DAY):
        now = x.world.bodies["ada"].doing or {}
        fishing += (now.get("do") == "fish") / 60
        x.step(1)
    told = sum(d["filling"].get("larder food", 0) for d in x.minds["ada"].state["diary"])
    assert fishing > 2 and 0.8 * fishing < told < 2 * fishing + 3   # with walks and putting away


def test_what_is_refused():
    fine = lesson("", [claim("amount", "larder food", "above 0")], claim("day", "food lowest", "above 10"))
    assert refusal(fine) is None
    assert "do not show it" in refusal({**fine, "then": claim("day", "food lowest", "above 99")})
    assert "rest on the days" in refusal(fine, days=[]) and "rest on the days" in refusal(fine, days=[3])
    assert "by definition" in refusal(lesson("", [claim("sense", "season", "spring")],
                                             claim("sense", "season", "spring", "summer")))
    assert "not something" in refusal({**fine, "then": claim("day", "gold lost", "above 1")})
    assert "is not like" in refusal({**fine, "then": claim("day", "food lowest", "plenty")})
    assert "cannot be" in refusal(lesson("", [], claim("sense", "sky", "purple")))
    assert "whole days" in refusal({**fine, "within": 3})
    assert "what follows" in refusal(lesson("", [], claim("after", "fish river")))
    early = OLD.minds["ada"].state["diary"]
    level = sorted(100 * d["lowest"]["food"] for d in early)[2] + 0.01     # it failed on three days
    good = [d["day"] for d in early if 100 * d["lowest"]["food"] > level and d["day"] >= 12]
    if good:
        assert "earlier days" in refusal(lesson("", [], claim("day", "food lowest", f"above {level}")), good[:1])


def test_a_mostly_lesson_may_miss_on_a_day_it_names():
    days = OLD.minds["ada"].state["diary"]
    a, b, c = sorted(100 * d["lowest"]["rest"] for d in days if d["day"] in (12, 13, 14))
    then = claim("day", "rest lowest", f"above {(a + b) / 2}")          # true on two of the three
    if a < b:
        assert "do not show it" in refusal(lesson("", [], then, "always"), [12, 13, 14])
        assert "do not show it" not in (refusal(lesson("", [], then, "mostly"), [12, 13, 14]) or "")
    never = lesson("", [claim("sense", "season", "winter")], then, "mostly")
    assert "do not show it" in refusal(never, [12, 13, 14])             # it says nothing about any of them


def test_what_was_disproved_does_not_come_back():
    never = [x for x in POOL if x["so"] == "Fishing never fails."]
    x, nights, _ = life(never)
    x.run(25)
    h = reflection(x).history
    assert sum(len(n["lessons"]) for n in h) == 1
    assert any("disproved that before" in t for n in h for t in n["refused"]) or \
        "the days disproved" in nights[-1]


def test_a_missed_expectation_and_waste_are_noticed():
    x, _, _ = life()
    x.run(10)
    assert any("you expected" in w for h in reflection(x).history for w in h["why"])
    r, state = reflection(x), dict(x.minds["ada"].state)
    day = {**state["diary"][-1], "day": 40, "loads": {"boards": [5, 4]}}
    percept = x.minds["ada"].sense(x.world.observe()["ada"], [])
    why = r.reasons([*state["diary"], day], state, percept)[0]
    assert any("4 of the" in w and "boards" in w for w in why)
    assert not any("boards" in w for w in r.reasons([*state["diary"], day], state, percept)[0])     # once


def test_a_full_list_loses_the_least_tested():
    w = Lessons([{"so": str(i), "when": [], "then": {}, "within": 0, "claims": "always", "held": i}
                 for i in range(1, 11)])
    w.add({"so": "new", "when": [], "then": {}, "within": 0, "claims": "always"})
    assert len(w.lessons) == 10 and w.gone["L1"]["why"] == "crowded out" and "L11" in w.lessons


def test_the_year_ends_with_opus_and_the_record_stands():
    def frugal(r):                                  # sets high goals; at the year's end aims a step lower
        if "lessons" not in r["schema"]["properties"]:
            return {**as_answer(PLENTY), "expect": []}
        spare = re.search(r"larder food was highest .* never fell below ([\d.]+)", r["prompt"])
        end = "turned to spring" in r["prompt"].split("\n")[0]
        return {"thought": "", "drop": [], "beyond": "", "lessons": [{**lesson(
            f"Lay in {float(spare[1]) / 2:.0f} food less.", [claim("amount", "larder food", "above 3")],
            claim("day", "food lowest", "above 10"), "mostly"), "days": [46, 47, 48]}] if end and spare else []}
    x, nights, _ = life(answer=frugal)
    x.run(48)
    before = len(x.log["ada"])
    x.last_night()
    last = reflection(x).history[-1]
    assert last["tier"] == "opus" and last["minute"] // DAY == 48 and len(x.log["ada"]) == before
    assert all(f"- {s}, days" in nights[-1] for s in ("spring", "summer", "autumn", "winter"))
    assert last["lessons"] and not last["refused"] and "food less" in last["lessons"][0]["so"]


def test_without_reflection_nothing_changes_and_a_snapshot_keeps_everything():
    x, _, _ = life(POOL)
    x.run(12).step(5)                               # the night's thought is under way
    twin = x.branch()
    x.step(DAY), twin.step(DAY)
    assert x.log == twin.log
    assert x.minds["ada"].state["lessons"] == twin.minds["ada"].state["lessons"] != {}
    asked = []
    plain = Life(33, seed=33, plans=True, models=Models(cap=9, opus_cap=9, claude=FakeClaude(
        lambda r: asked.append(r) or as_answer(GOALS))))
    plain.step(30)
    assert "expect" not in asked[0]["schema"]["properties"] and "expect" not in asked[0]["system"][-300:]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
