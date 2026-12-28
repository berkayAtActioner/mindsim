"""Rehearsing how a skill is learned during a life. No model is called.

    python learning_check.py [YEARS [FROM]]   whole years, several minds side by side

The stand-in for the planner sets the usual goals for the skills there are, and takes up a new
skill in place of the missing one. The stand-in for the writer gives back what Opus really wrote for
that trouble in skill_trial.py. So this tests noticing, asking, checking and counting, not writing.
"""
import json
import sys
from multiprocessing import Pool

from fake_planner import as_answer
from hamlet import DAY, YEAR
from models import FakeClaude, Models
from villager import GOALS, SKILLS, Life, discomfort, without

HERE = __file__.rsplit("/", 1)[0] if "/" in __file__ else "."
MISSING = ("gather food", "keep the night")


def written(name, n=0):
    """What Opus wrote for a missing skill."""
    with open(f"{HERE}/lives/skills-62.jsonl") as f:
        rows = [r for r in map(json.loads, f) if r["who"].endswith(name)]
    return next(r for r in rows if r["n"] == n)["reply"]["structured_output"]


NOTHING = {"thought": "What she has will do.", "needed": False, "name": "", "steps": [], "promise": {
    "then": {"about": "need", "what": "food", "values": ["above 50"]}, "within_days": 1}}


def stand_in(missing, writer, wishes=True, asked=None):
    """`writer`(request) -> an answer. `asked` collects the requests that ask for a skill."""
    def reply(r):
        fields = r["schema"]["properties"]
        if "lessons" in fields:
            return {"thought": "", "lessons": [], "drop": [], "beyond": ""}
        if "steps" in fields:
            if asked is not None:
                asked.append(r["prompt"])
            return writer(r)
        have = fields["goals"]["items"]["properties"]["skill"]["enum"]
        new = next((s for s in have if s not in SKILLS), None)
        goals = [{**g, "skill": new} if g["skill"] == missing else g for g in GOALS if g["skill"] != missing or new]
        want = missing and not new and wishes
        return {**as_answer(goals), "expect": [], **({"wish": f"I do not know how to {missing}." if want else ""}
                                                     if "wish" in fields else {})}
    return reply


def writer(missing):
    return lambda r: {**written(missing), "needed": True} if missing else NOTHING


def life(year, missing=None, learn=False, wishes=True, write=None, asked=None):
    return Life(year, {"ada": without(missing)} if missing else None, seed=year, plans=True, reflect=True, learn=learn,
                models=Models(cap=999, opus_cap=999, claude=FakeClaude(
                    stand_in(missing, write or writer(missing), wishes, asked))))


def _year(job):
    missing, kind, year = job
    x = life(year, missing, learn=kind != "never learns", wishes=kind != "code notices")
    x.run(YEAR)
    m = x.minds["ada"].module("learning")
    log = x.log["ada"]
    return {"job": job, "days": len(log) / DAY, "discomfort": discomfort(log), "calls": x.models.spent,
            "asked": [(round(h["minute"] / DAY, 1), h["trouble"][0], h.get("kept")) for h in m.history] if m else [],
            "kept": {k: (v["held"], v["failed"]) for k, v in m.learned.items()} if m else {},
            "gone": {k: (v["held"], v["failed"]) for k, v in m.gone.items()} if m else {}}


if __name__ == "__main__":
    years = range(*((int(sys.argv[2]) if len(sys.argv) > 2 else 80) + k for k in (0, int(sys.argv[1]) if len(sys.argv) > 1 else 4)))
    kinds = [(None, "never learns"), (None, "may learn")] + [
        (m, k) for m in MISSING for k in ("never learns", "plans and code notice", "code notices")]
    # Repeated trouble gets the same answer here, which is refused as already known. Opus may do better.
    with Pool(7) as pool:
        got = pool.map(_year, [(m, k, y) for m, k in kinds for y in years], chunksize=1)
    for kind in kinds:
        r = [x for x in got if x["job"][:2] == kind]
        print(f"\n{'without ' + kind[0] if kind[0] else 'all skills'}, {kind[1]}: alive {sum(x['days'] >= YEAR for x in r)} "
              f"of {len(r)}, discomfort {sum(x['discomfort'] for x in r) / len(r):.3f}, calls "
              f"{[x['calls']['sonnet'] + x['calls']['opus'] for x in r]}")
        for x in r:
            if x["asked"]:
                print(f"  year {x['job'][2]}: " + "; ".join(f"day {d}: {t}" + (f" -> {k}" if k else "") for d, t, k in x["asked"])
                      + f"; record {x['kept']}" + (f", given up {x['gone']}" if x["gone"] else ""))
