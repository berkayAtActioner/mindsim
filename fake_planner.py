"""Stand-ins for the model that chooses goals: no network, no subscription use.

    python fake_planner.py [YEARS]      a year with each stand-in, and how many calls it would take
"""
import sys
from multiprocessing import Pool

from hamlet import DAY, YEAR
from models import FakeClaude, Models
from planning import STRENGTHS
from villager import GOALS, Life, discomfort


def in_words(pull):
    """The word for a pull set by hand, as the words were tried out."""
    return list(STRENGTHS)[(pull >= 0.45) + (pull >= 0.65) + (pull >= 0.9)]


def as_answer(goals, thought="as planned"):
    """Goals as goals.py has them, in the form a model must answer in."""
    return {"thought": thought, "goals": [{
        "aim": g["aim"], "skill": g["skill"],
        "strength": g.get("strength") or in_words(g["pull"]),
        "while_senses": [{"sense": x["sense"], "one_of": x["is"]}
                         for x in g.get("while", ()) if "sense" in x],
        "while_amounts": [{"what": f"{x['thing']} {x['state']}", "is": k, "level": x[k]}
                          for x in g.get("while", ()) if "state" in x
                          for k in ("below", "above") if k in x],
        "spare": [{"thing": k, "firmly": v} for k, v in g.get("spare", {}).items()]} for g in goals]}


FELL = {"aim": "wood at once", "skill": "fell the old fruit tree", "pull": 1.1}
STAND_INS = {
    "sensible": lambda r: as_answer(GOALS),
    "sensible, fells the tree when out of wood": lambda r: as_answer(
        GOALS + [FELL] * ("nothing came of the goal" in r["prompt"] and "wood" in
                          r["prompt"].split("\n")[0])),
    "no goals": lambda r: as_answer([]),
}


def life(kind, year, **more):
    return Life(year, seed=year, plans=True, models=Models(
        cap=999, opus_cap=999, claude=FakeClaude(STAND_INS[kind])), **more)


def _year(job):
    kind, year = job
    x = life(kind, year).run(YEAR)
    h = x.minds["ada"].module("planning").history
    return {"kind": kind, "year": year, "days": len(x.log["ada"]) / DAY,
            "discomfort": discomfort(x.log["ada"]), "felled": x.world.felled, "calls": x.models.spent,
            "why": [(round(t["minute"] / DAY, 1), t["tier"], t["reason"]) for t in h]}


if __name__ == "__main__":
    years = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    with Pool(8) as pool:
        lives = pool.map(_year, [(k, y) for k in STAND_INS for y in range(16, 16 + years)], chunksize=1)
    for k in STAND_INS:
        r = [x for x in lives if x["kind"] == k]
        n = lambda tier: sorted(x["calls"][tier] for x in r)
        print(f"{k}: alive {sum(x['days'] >= YEAR for x in r)}/{len(r)}, discomfort "
              f"{sum(x['discomfort'] for x in r) / len(r):.3f}, felled {sum(x['felled'] for x in r)}, "
              f"calls a year: Sonnet {n('sonnet')}, Opus {n('opus')}")
    for x in lives[:2] + [x for x in lives if x["felled"]][:1]:
        print(f"\n{x['kind']}, year {x['year']}, {x['days']:.1f} days")
        for day, tier, why in x["why"]:
            print(f"  day {day:4} {tier:6} {why}")
