"""Can a model write back a skill that was taken away? Test 2 of docs/design/new-skills.md.

    python skill_trial.py show SKILL        the question; no call
    python skill_trial.py rehearse          the trial with the skills written by hand as answers; no call
    python skill_trial.py ask LOG           6 calls to the strongest model. USES THE SUBSCRIPTION
    python skill_trial.py ask LOG --replay  the same from the log

Ada lives year 62 with the goals models set there, but one skill holds no steps, so its goals
only spare what they spare. After some days she is asked about. Each answer then takes the
place of the missing skill in eight other years, under the same goals. Nobody corrects it.
A crude skill of one or two steps is measured beside them, to show how easy the test is.
"""
import sys
from multiprocessing import Pool

from costs import Costs, tell_low
from diary import Diary
from describe import tell_skill, tell_test
from hamlet import DAY, YEAR
from mind import Mind
from models import FakeClaude, Models
from skill_writer import as_answer, question, read
from skills import Moments, check, vocabulary
from villager import ADA, SKILLS, Life, discomfort

YEARS, GOALS_FROM = range(80, 88), "lives/plan-62-nights.jsonl"
# When she is asked, and what the needs and stores are that code would point to. What is said of them is counted.
MISSING = {"gather food": {"after": 9, "low": ["food"], "store": "larder food", "load": "food"},
           "keep the night": {"after": 46, "low": ["rest", "warmth"], "store": "hearth wood", "load": None}}
PROMISE = {"gather food": {"then": {"thing": "larder", "state": "food", "rises": 2}, "within": 2},
           "keep the night": {"then": {"need": "rest", "above": 70}, "within": 1}}

_do = lambda verb, thing, *tests: {"if": list(tests), "do": [verb, thing]}
CRUDE = {"gather food": [_do("store", "larder", {"sense": "carrying", "is": ["food"]}),
                         _do("fish", "river", {"sense": "dark", "is": [False]})],
         "keep the night": [_do("sleep", "bed", {"sense": "dark", "is": [True]})]}


def goals_of_62():
    """[(minute, goals)] as the models set them in that real life."""
    x = Life(62, seed=62, plans=True, reflect=True, models=Models(GOALS_FROM, live=False)).run(YEAR)
    return [(t["minute"] + (31 if t["tier"] == "opus" else 16), t["goals"])
            for t in x.minds["ada"].module("planning").history if not t["held"]]


def live(goals, year, skills, days=YEAR, extra=()):
    x = Life(year, {"ada": {**ADA, "goals": [], "skills": skills}}, seed=year)
    mind, left = x.minds["ada"], list(goals)
    mind.modules += extra
    while x.living() and x.tick < days * DAY:
        while left and x.tick >= left[0][0]:
            mind.module("goals").goals = left.pop(0)[1]
        x.step(1)
    return x


def ask_about(name, goals):
    """(request, nature without the skill, past, words)"""
    how, past = MISSING[name], Moments(most=2400)
    x = live(goals, 62, {**SKILLS, name: []}, how["after"], [Costs(), Diary(), past])
    mind = x.minds["ada"]
    nature = Mind(mind.nature.manifest, {**ADA, "skills": {k: v for k, v in SKILLS.items() if k != name}}).nature
    state, days = mind.state, mind.state["diary"]
    percept = mind.sense(x.world.observe()["ada"], [])
    trouble = [f"{need} fell below 50 on {sum(d['lowest'][need] < .5 for d in days)} of {len(days)} days, lowest "
               f"{100 * min(d['lowest'][need] for d in days):.0f}" for need in how["low"]]
    trouble += [x.replace("Below 50 since then", "below 50 until now") for x in tell_low(
        state["costs"], sum(state["costs"]["minutes"].values()))]
    out = next((d["day"] for d in days if d["least"].get(how["store"], 1) < 0.5), None)
    trouble += [f"{how['store']} ran out on day {out}"] if out else []
    trouble += [f"none of the skills brings home {how['load']} other than grain"] if how["load"] else [
        f"none of the skills holds an act that serves {need}" for need in how["low"]]
    trouble.append("So a skill is needed that sees to " + " and ".join(
        [how["store"]] if how["load"] else how["low"]) + ".")
    # The goals she has at that moment, without what they call themselves: that would give the answer away.
    now = [gs for when, gs in goals if when <= x.tick][-1]
    uses = [(" and ".join(tell_test(t) for t in g["while"]) or "at all times") + f" ({g['strength']})"
            for g in now if g["skill"] == name]
    request = question(trouble, uses, state, percept, past, nature, days, ADA["turning_points"])
    return request, nature, past, vocabulary(past.kept, nature)


def score(job):
    name, key, rules, year, goals = job
    r = live(goals, year, {**SKILLS, name: rules}).log["ada"]
    return name, key, year, len(r) / DAY, discomfort(r)


def trial(models, times=3):
    goals, skills, jobs = goals_of_62(), {}, []
    for name in MISSING:
        request, nature, past, words = ask_about(name, goals)
        keys = [models.key("opus", f"writer, {name}", request) for _ in range(times)]
        answers = [f.result() for f in [models.submit(k, "opus", request) for k in keys]]
        print(f"\n==== {name}")
        for i, a in enumerate(answers, 1):
            print(f"\n-- answer {i}: {a['name']}\n{a['thought']}")
            try:
                skill = read(a, words)
                print("\n".join(f"  {n}. {x}" for n, x in enumerate(tell_skill(skill["rules"]), 1)))
                print("  promise:", a["promise"])
                print("  code:", check(skill, nature, past))
                skills[name, i] = skill["rules"]
            except ValueError as e:
                print("  REFUSED:", e)
        for key, rules in [("whole", SKILLS[name]), ("missing", []), ("crude", CRUDE[name])] + [
                (i, skills[name, i]) for i in range(1, times + 1) if (name, i) in skills]:
            jobs += [(name, key, rules, y, goals) for y in YEARS]
    with Pool(7) as pool:
        got = pool.map(score, jobs, chunksize=1)
    for name in MISSING:
        by = {}
        for n, key, year, days, d in got:
            if n == name:
                by.setdefault(key, []).append((days >= YEAR, d))
        mean = {k: sum(d for _, d in v) / len(v) for k, v in by.items()}
        print(f"\n{name}")
        for k, v in by.items():
            gain = [m - d for (_, m), (_, d) in zip(by["missing"], v)]
            avg = sum(gain) / len(gain)
            err = (sum((g - avg) ** 2 for g in gain) / (len(gain) * (len(gain) - 1))) ** 0.5
            print(f"  {k!s:8} alive {sum(a for a, _ in v)} of {len(v)}, discomfort {mean[k]:.3f}, "
                  f"better by {avg:+.3f} ± {err:.3f}, won back {avg / (mean['missing'] - mean['whole']):4.0%}  "
                  + " ".join(f"{d:.3f}" for _, d in v))
    print("\nreal calls this run:", models.spent)


def by_hand(request):
    """The stand-in: the skill that was taken away, in the form of an answer."""
    name = "gather food" if "larder food" in request["prompt"].split("\n\n")[0] else "keep the night"
    return as_answer({"name": f"{name} again", "rules": SKILLS[name], "for": PROMISE[name]})


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["show"] and args[1:2] and args[1] in MISSING:
        print(ask_about(args[1], goals_of_62())[0]["prompt"])
    elif args == ["rehearse"]:
        trial(Models(claude=FakeClaude(by_hand)), times=1)
    elif args[:1] == ["ask"] and len(args) > 1:
        trial(Models(args[1], live="--replay" not in args, cap=0, opus_cap=6, jev_cap=0))
    else:
        sys.exit(__doc__)
