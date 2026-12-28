"""Stand-ins for the model that chooses goals: no network, no subscription use.

    python fake_planner.py [YEARS]      a year with each stand-in, and how many calls it would take
"""
import re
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


def claim(about, what, *values):
    return {"about": about, "what": what, "values": list(values)}


def lesson(so, when, then, claims="always", within=0):
    return {"so": so, "when": when, "then": then, "claims": claims, "within": within}


# What a model might write at night. The last four are false.
POOL = [
    lesson("Three to nine food at home keep me fed.", [claim("amount", "larder food", "above 3", "below 9")],
           claim("day", "food lowest", "above 30"), "mostly"),
    lesson("Much food at home rots.", [claim("amount", "larder food", "above 14")],
           claim("day", "larder food lost", "above 0.5"), "mostly"),
    lesson("A winter day burns less than 26 wood.", [claim("sense", "season", "winter")],
           claim("day", "hearth wood used", "below 26")),
    lesson("Clouds bring a storm.", [claim("sense", "sky", "clouds gathering")], claim("sense", "sky", "storm"),
           within=0.5),
    lesson("Storms come only in winter.", [claim("sense", "season", "spring", "summer", "autumn")],
           claim("sense", "sky", "clear", "clouds gathering")),
    lesson("Fishing never fails.", [claim("after", "fish river")], claim("sense", "carrying", "food")),
    lesson("The house is never cold.", [], claim("day", "warmth lowest", "above 90")),
    lesson("Food at home does not spoil.", [], claim("day", "larder food lost", "below 0.05")),
]


def nightly(lessons):
    """Answers at night with the next two of `lessons`, whatever happened; plans stay sensible."""
    def answer(r):
        if "lessons" not in r["schema"]["properties"]:
            return {**as_answer(GOALS), "expect": [
                {"what": "larder food", "is": "above", "level": 8, "in_days": 6},
                {"what": "hearth wood", "is": "above", "level": 60, "in_days": 8}]}
        last = int(re.findall(r"^- day (\d+)", r["prompt"], re.M)[-1])
        turn = last % len(lessons) if lessons else 0        # not always the same two
        new = [x for x in lessons[turn:] + lessons[:turn] if x["so"] not in r["prompt"]][:2]
        return {"thought": "as told", "lessons": [{**x, "days": [last]} for x in new], "drop": [], "beyond": ""}
    return answer


FELL = {"aim": "wood at once", "skill": "fell the old fruit tree", "pull": 1.1}
STAND_INS = {
    "sensible": lambda r: as_answer(GOALS),
    "sensible, fells the tree when out of wood": lambda r: as_answer(
        GOALS + [FELL] * ("nothing came of the goal" in r["prompt"] and "wood" in
                          r["prompt"].split("\n")[0])),
    "no goals": lambda r: as_answer([]),
}


NIGHTS = {"reflects, learns nothing": [], "reflects, writes true and false lessons": POOL}
STAND_INS.update({k: nightly(v) for k, v in NIGHTS.items()})


def life(kind, year, **more):
    return Life(year, seed=year, plans=True, reflect=kind in NIGHTS, models=Models(
        cap=999, opus_cap=999, claude=FakeClaude(STAND_INS[kind])), **more)


def _year(job):
    kind, year = job
    x = life(kind, year).run(YEAR)
    nights = []
    if kind in NIGHTS:
        x.last_night()
        nights = [{**n, "day": n["minute"] // DAY} for n in x.minds["ada"].module("reflection").history]
    kept = x.minds["ada"].module("lessons") if nights else None
    h = x.minds["ada"].module("planning").history
    return {"kind": kind, "year": year, "days": len(x.log["ada"]) / DAY,
            "discomfort": discomfort(x.log["ada"]), "felled": x.world.felled, "calls": x.models.spent,
            "nights": nights, "kept": [x["so"] for x in kept.lessons.values()] if kept else [],
            "gone": [(x["so"], x["why"]) for x in kept.gone.values()] if kept else [],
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
    for k in NIGHTS:
        r = [x for x in lives if x["kind"] == k]
        print(f"\n{k}: nights with a thought {sorted(len(x['nights']) for x in r)}, of these Opus "
              f"{sorted(sum(n['tier'] == 'opus' for n in x['nights']) for x in r)}")
        for so in [x["so"] for x in NIGHTS[k]]:
            add = sum(l["so"] == so for x in r for n in x["nights"] for l in n["lessons"])
            print(f"  {so:42} accepted {add:2}, refused "
                  f"{sum(so in t for x in r for n in x['nights'] for t in n['refused']):2}, dropped "
                  f"{sum(g[0] == so for x in r for g in x['gone']):2}, kept to the end {sum(so in x['kept'] for x in r)}")
        for n in r[0]["nights"]:
            print(f"  day {n['day']:2} {n['tier']:6} {'; '.join(n['why'])}")
    for x in lives[:2] + [x for x in lives if x["felled"]][:1]:
        print(f"\n{x['kind']}, year {x['year']}, {x['days']:.1f} days")
        for day, tier, why in x["why"]:
            print(f"  day {day:4} {tier:6} {why}")
