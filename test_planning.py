"""python test_planning.py     (no network, no subscription use)"""
import copy
import io
import json
import os
import tempfile
from contextlib import redirect_stdout

import villager
from describe import tell_test
from fake_planner import FELL, as_answer, in_words
from hamlet import DAY, Hamlet
from models import FakeClaude, Models
from planning import STRENGTHS, Planner, ahead, can_begin, tell_sparing
from villager import ADA, GOALS, SKILLS, Life


def life(answer, year=0, **more):
    """A life whose model answers with answer(request, number of the request)."""
    asked = []
    def reply(request):
        asked.append(request)
        return answer(request, len(asked))
    x = Life(year, seed=1, plans=True, models=Models(
        cap=99, opus_cap=99, claude=FakeClaude(reply), side_by_side=1), **more)
    return x, asked


def settle(x):
    """Wait for answers under way: the stand-in works on a thread of its own."""
    for call in list(x.calls.values()):
        call.result()


def planner(x):
    return x.minds["ada"].module("planning")


def same(goals):
    """Hand-written goals as they come back from a model: with a word for the strength."""
    return [{**g, "while": g.get("while", []), "strength": in_words(g["pull"]),
             "pull": STRENGTHS[in_words(g["pull"])]} for g in goals]


def test_goals_survive_the_trip_through_a_model():
    x, asked = life(lambda r, n: as_answer(GOALS))
    x.step(60)
    settle(x)
    assert len(asked) == 1 and planner(x).goals == same(GOALS)
    assert x.minds["ada"].module("goals").goals == same(GOALS)


def test_a_mind_without_goals_waits_for_the_answer():
    x, _ = life(lambda r, n: as_answer(GOALS))
    x.step(10)
    assert x.minds["ada"].module("goals").goals == []       # still thinking, gut in charge
    assert ADA["goals"] == GOALS                            # and the profile is not touched


def test_ordinary_days_pass_without_thought():
    x, asked = life(lambda r, n: as_answer(GOALS))
    x.run(6)
    settle(x)
    assert len(asked) == 1


def test_a_new_season_brings_a_new_look():
    x, asked = life(lambda r, n: as_answer(GOALS))
    x.run(12.1)
    settle(x)
    assert "the season is now summer" in asked[-1]["prompt"].split("\n")[0]
    assert "What you did since you last set goals:" in asked[-1]["prompt"]
    assert "sow field 1 times" in asked[-1]["prompt"]


def test_the_message_says_what_there_is_to_know():
    x, asked = life(lambda r, n: as_answer(GOALS))
    x.step(60)
    settle(x)
    text = asked[0]["prompt"]
    assert all(f"* {name}" in text for name in SKILLS) and all(l in text for l in villager.LORE)
    assert "hearth wood: 20" in text and "fell the old fruit tree (CANNOT BE UNDONE)" in text
    assert "Your plan until now" not in text
    json.dumps(asked[0]["schema"])


def test_nonsense_is_refused_and_told():
    bad = as_answer(GOALS[:1])
    for change in ({"skill": "fly"}, {"while_amounts": [{"what": "luck", "is": "below", "level": 1}]},
                   {"while_senses": [{"sense": "season", "one_of": ["storm season"]}]},
                   {"spare": [{"thing": "moon", "firmly": 1}]}, {"strength": "very"}):
        bad["goals"].append({**copy.deepcopy(bad["goals"][0]), "aim": f"bad {len(bad['goals'])}", **change})
    x, asked = life(lambda r, n: bad)
    x.step(60)
    assert len(planner(x).goals) == 1 and len(planner(x).refused) == 5
    x.run(12.1)
    settle(x)
    assert "could not be used" in asked[1]["prompt"] and "there is no skill \"fly\"" in asked[1]["prompt"]


def test_what_cannot_be_undone_goes_to_opus():
    for agrees in (True, False):
        x, asked = life(lambda r, n: as_answer(
            GOALS + [FELL] * ("sonnet" in r["model"] or agrees), f"answer {n}"))
        x.step(18)
        assert planner(x).waiting["tier"] == "opus" and planner(x).goals == []  # held back, all of it
        x.step(40)
        settle(x)
        assert "opus" in asked[1]["model"]
        assert "This is what you had in mind: answer 1" in asked[1]["prompt"]
        x.run(1)
        settle(x)
        assert x.world.felled == agrees and len(asked) == 2


def test_the_second_look_hears_the_same_story():
    x, asked = life(lambda r, n: as_answer(GOALS + [FELL] * (n == 2)))
    x.run(12.1)
    settle(x)
    a, b = (r["prompt"].split("\n") for r in asked[1:3])
    pick = lambda lines: [l for l in lines if l.startswith("What you did since")]
    assert pick(a) and pick(a)[0].split(", sleep")[0] == pick(b)[0].split(", sleep")[0]
    assert "- wood at once:" in asked[2]["prompt"].split("You were about to")[1]
    assert "- wood at once:" not in asked[2]["prompt"].split("You were about to")[0]


def test_a_goal_that_gets_nowhere_is_noticed_and_then_goes_to_opus():
    x, asked = life(lambda r, n: as_answer([g for g in GOALS if g["skill"] == "fetch wood"][:1]))
    x.step(60)
    x.world.stock["fallen wood"], x.world.pile = -1000.0, 0.0
    x.run(4)
    settle(x)
    assert 'nothing came of the goal "have a few days of wood at home"' in asked[1]["prompt"]
    assert "Still short, and nothing done for it" in asked[1]["prompt"]
    x.run(6)
    settle(x)
    assert "again" in asked[2]["prompt"].split("\n")[0] and "opus" in asked[2]["model"]


def test_danger_goes_to_opus_at_once():
    x, asked = life(lambda r, n: as_answer(GOALS))
    x.step(120)
    x.world.bodies["ada"].health = 0.5
    x.step(5)
    settle(x)
    assert len(asked) == 2 and "opus" in asked[1]["model"] and "danger" in asked[1]["prompt"]


def test_every_condition_can_be_put_into_words():
    for rules in SKILLS.values():
        for r in rules:
            assert all(tell_test(x) for x in r["if"])
    assert [v for v, d in Hamlet().manifest()["verbs"].items() if d.get("forever")] == ["cut_down"]


def test_snapshots_and_replay_give_the_same_life():
    x, _ = life(lambda r, n: as_answer(GOALS))
    x.step(8)                                               # in the middle of the first thought
    twin = x.branch()
    assert twin.run(1).log == x.run(1).log and planner(twin).goals == planner(x).goals != []
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "log.jsonl")
        first = Life(2, seed=2, plans=True, models=Models(
            path, claude=FakeClaude(lambda r: as_answer(GOALS)))).run(1)
        again = Life(2, seed=2, plans=True, models=Models(path, live=False)).run(1)
        assert again.log == first.log and again.models.spent["sonnet"] == 0
        out = io.StringIO()
        with redirect_stdout(out):
            villager.plan([path, "--year", "2", "--days", "1", "--replay"])
        assert "taking stock" in out.getvalue() and "'sonnet': 0" in out.getvalue()


def test_a_lack_that_stays_is_raised_ever_more_rarely_whatever_it_is_called():
    x, asked = life(lambda r, n: as_answer([{**GOALS[3], "aim": f"wood, try {n}"}]))
    x.step(60)
    x.world.stock["fallen wood"], x.world.pile = -1000.0, 0.0
    x.run(35)
    settle(x)
    about = [r for r in asked if "nothing came of" in r["prompt"].split("\n")[0]]
    assert 3 <= len(about) <= 4 and sum("opus" in r["model"] for r in about) == 1


def test_plans_hear_what_sparing_a_thing_led_to():
    def cold(firmly):
        """Autumn storms, wood by the hearth, and a goal that spares it."""
        goals = GOALS + [{"aim": "save wood", "skill": "fetch wood", "pull": 0.35, "while": [], "spare": {"hearth": firmly}}]
        x, _ = life(lambda r, n: {**as_answer(goals), "expect": []}, year=99, reflect=True)
        x.world.pile = 100
        x.step(12 * DAY - 60)
        return planner(x)
    p = cold(0.8)
    told = tell_sparing(p.kept)
    assert p.kept["hearth"]["times"] > 0 and len(told) == 1
    assert "You spared the hearth" in told[0] and "warmth went down to" in told[0] and " wood there" in told[0]
    assert not tell_sparing({"hearth": {"times": 3, "low": {"warmth": 0.7}, "had": {}}})    # it cost little
    assert "hearth" not in cold(0.0).kept


def test_lessons_are_told_only_if_there_are_any():
    asked = []
    for ada in (ADA, {**ADA, "learned": ["Fish bite all winter."]}):
        x = Life(0, {"ada": ada}, plans=True, models=Models(cap=99, opus_cap=99, claude=FakeClaude(
            lambda r: asked.append(r["prompt"]) or {"thought": "", "goals": []})))
        x.step(20)                                   # past the time the answer falls due
    without, told = asked
    assert "earlier years" not in without and "- Fish bite all winter." in told
    assert told.replace("\n\nWhat you have learned yourself, in earlier years here:\n- Fish bite all winter.", "") == without


def test_a_goal_can_be_left_only_to_a_promise_that_is_open():
    x, _ = life(lambda r, n: as_answer(GOALS))
    x.step(2)
    mind = x.minds["ada"]
    p, talks = mind.sense(x.world.observe()["ada"], []), Planner(talking=True)
    asked = lambda planner, **m: json.dumps(planner.think("a test", "sonnet", {**mind.state, "matters": [
        {"with": "tomas", "kind": "promised me", "what": "mend your roof", "state": "open", "said": 0, "by": 900, "needs": None, **m}] if m else []}, p)["request"])
    assert "tomas: mend your roof" in asked(talks, counts=True) and "leave_to" in asked(talks, counts=False)
    for request in (asked(talks), asked(talks, by=None), asked(talks, kind="promised by me"), asked(Planner(), counts=True), asked(Planner(talking=True, leaving=False), counts=True)):
        assert "leave_to" not in request
    raw = {**as_answer(GOALS)["goals"][0], "leave_to": "tomas: mend your roof"}
    over = {**mind.state, "matters": [], "settled": [{"with": "tomas", "what": "mend your roof"}]}          # it ended while one was thinking
    good = talks.check(raw, over, p)
    assert good["while"][-1] == {"left_to": "tomas", "what": "mend your roof"} and "no longer up to tomas" in tell_test(good["while"][-1])
    assert "left_to" not in str(talks.check({**raw, "leave_to": "nobody"}, over, p))
    try:
        talks.check({**raw, "leave_to": "tomas: bring a saw"}, over, p)
        raise SystemExit("a promise nobody made was accepted")
    except ValueError:
        pass


def test_a_plan_hears_what_it_will_be_like_when_the_time_of_a_promise_is_up():
    day = {"dark": (True, 1000, {"True": 540, "False": 900})}            # dark since minute 1000
    assert ahead(day, 1100)["dark"] == (True, 440, 900) and ahead(day, 1540)["dark"] == (False, 900, 540)
    assert ahead(day, 2400)["dark"] == (False, 40, 540) and ahead(day, 2440 + 1440)["dark"] == (True, 540, 900)
    assert ahead({"dark": (True, None, {})}, 1100) == ahead({"dark": (True, 1000, {"False": 900})}, 1100) == {}        # not seen to come and go yet

    x, _ = life(lambda r, n: as_answer(GOALS))
    x.step(2)
    mind = x.minds["ada"]
    p, talks = mind.sense(x.world.observe()["ada"], []), Planner(talking=True)
    promise = {"with": "tomas", "kind": "promised me", "what": "bring wood", "state": "open", "said": 0, "needs": None}
    lines = {by: (talks.tell_terms({"tomas: bring wood": {**promise, "by": by}}, {"comes_and_goes": day}, p, SKILLS) or [""])[-1] for by in (2400, 1700)}
    assert "less than an hour more" in lines[2400] and "While it is dark, these skills cannot be begun" in lines[2400]
    assert "While it is not dark" in lines[1700] and talks.tell_terms({}, {"comes_and_goes": day}, p, SKILLS) == []

    # what is said to be impossible in the dark has indeed no step then, and the rest does not lose its step by it
    goals, senses = mind.module("goals"), {**p["senses"], "carrying": "nothing", "arms_full": False}
    known = {**mind.state["known"], "fallen wood": {"kind": "firewood", "minutes": 20}}
    lost = lines[2400].split("begun: ")[1].rstrip(".").split(", ")
    assert "fetch wood" in lost and "fetch wood at any hour" not in lost
    for name, rules in SKILLS.items():
        by_day, by_night = (goals.next_step(rules, known, {**p, "senses": {**senses, "dark": dark}}) for dark in (False, True))
        assert by_night is None if name in lost else by_night or not by_day, name
        assert can_begin(rules, {**senses, "dark": True}) or by_night is None


def test_to_know_no_way_any_more_leads_to_thought_within_hours():
    from planning import Planner
    life_, _ = life(lambda r, n: {})
    m = life_.minds["ada"]
    p = {**m.sense(life_.world.observe()["ada"], []), "events": []}
    loss = {"aim": "wood at home", "lacks": "hearth wood", "thing": "hearth", "what": "wood", "left": 12, "bare": ["fallen wood"], "for": 60}
    def reasons(x, **how):
        a = Planner()
        a.clock, a.last, a.turning = 20000, 19000, None
        vars(a).update(how)
        a.notice({"goals": [], "at_a_loss": [x]}, p)
        return [k for k in a.reasons if k.startswith("loss")]
    assert reasons(loss) == [] and reasons({**loss, "for": 120}) == ["loss hearth wood"]
    thought = {"told": {"hearth wood": (1, 19000)}, "lost": {"hearth wood": 12}}
    assert reasons({**loss, "for": 900}, **thought) == [] and reasons({**loss, "for": 900, "left": 6}, **thought) == ["loss hearth wood"]      # half is gone


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
