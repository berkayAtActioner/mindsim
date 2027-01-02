"""Do goals that give way to needs, and keeping things going, make a better life? No model is called.

    python care_check.py [YEARS [FROM]]     her year with neither, each and both, with two sets of goals
    python care_check.py idle [YEARS [FROM]]    the same for idling only where it does no harm (comfort.py)
    python care_check.py days               the two days that the strong agent lived (yardstick.py), with neither, each and both
"""
import sys
from multiprocessing import Pool

from hamlet import DAY, YEAR
from villager import ADA, Life, discomfort
from upkeep import Upkeep
from comfort import Comfort
from enough import Enough
from yardstick import MOMENTS, Recalled, day, rest

YIELDS = (0.2, 0.6)         # chosen on years 0 to 7, checked on 32 to 43; (0.35, 0.75) helped half as much
IDLE_WAYS = {"goals give way": {"yields": YIELDS}, "and no idling in harm": {"yields": YIELDS, "comfort": True}}
WAYS = {"neither": {}, "goals give way": {"yields": YIELDS}, "keeps things going": {"upkeep": True},
        "both": {"yields": YIELDS, "upkeep": True}}


def one(job):
    how, whose, year = job
    recalled = whose == "a model's goals"
    life = Life(year, {"ada": {**ADA, "goals": []}} if recalled else None, seed=year, **how)
    if recalled:
        life.minds["ada"].modules.insert(0, Recalled())
    life.run(YEAR)
    w, log = life.world, life.log["ada"]
    return {"discomfort": discomfort(log), "winter": discomfort(log[36 * DAY:] or log[-1:]), "alive": bool(life.living()), "larder": sum(w.larder.values()), "wood": w.pile,
            "roof": w.roof, "seed": w.seed > 0.5, "low": sum(min(r[1:4]) < 0.3 for r in log) / len(log) * 24}


def table(ways, whose, years, pool):
    rows = pool.map(one, [(h, whose, y) for h in ways.values() for y in years], chunksize=1)
    print(f"\n{whose}, years {years[0]} to {years[-1]}\n{'':26} discomfort (change)      alive  seed  winter   hours a day with a need under 30   larder  wood  roof")
    base = rows[:len(years)]
    for i, name in enumerate(ways):
        r = rows[i * len(years):(i + 1) * len(years)]
        mean = lambda k: sum(x[k] for x in r) / len(r)
        d = [x["discomfort"] - b["discomfort"] for x, b in zip(r, base)]
        m = sum(d) / len(d)
        se = (sum((x - m) ** 2 for x in d) / max(1, len(d) - 1) / len(d)) ** 0.5
        print(f"{name:26} {mean('discomfort'):.3f} ({m:+.3f} ± {se:.3f})   {sum(x['alive'] for x in r):2}/{len(r)}  {sum(x['seed'] for x in r):2}"
              f"    {mean('winter'):.3f}    {mean('low'):5.2f}                              {mean('larder'):5.1f} {mean('wood'):5.1f}  {mean('roof'):.2f}")
    return rows


def watched(moment):
    """The same life as in yardstick.py up to that moment, but she has also taken in how it feels to be where."""
    year, begins, _ = MOMENTS[moment]
    life = Life(year, {"ada": {**ADA, "goals": []}}, seed=year)
    mind = life.minds["ada"]
    mind.modules.insert(0, Recalled())
    mind.modules.append(Comfort(on=False))
    return life.run(begins).snapshot()


def one_day(job):
    bundle, how, seed = job

    def gains(life):
        """She gets the abilities as the day begins."""
        mind = life.minds["ada"]
        mind.module("goals").yields, mind.module("goals").wholly = how.get("yields"), how.get("wholly", False)
        mind.module("comfort").on = how.get("comfort", False)
        mind.module("executive").turns_back, mind.nature.own_use, mind.nature.by_way, mind.nature.by_state = (how.get(k, False) for k in ("turns_back", "own_use", "by_way", "by_state"))        # forgotten until 2026-12-31: both columns of starving_check.py days were the same life
        if how.get("enough"):
            mind.modules.append(Enough())
        if how.get("upkeep"):
            mind.modules.insert(next(i for i, m in enumerate(mind.modules) if m.name == "executive"), Upkeep())
    life = day(bundle, "ada", seed, meet=gains)
    return {**life.day, **rest(life.snapshot(), seed, len(bundle["log"]["ada"]))}


def days(pool, ways=None, seeds=8):
    ways = ways or {"neither": {}, **IDLE_WAYS}
    for moment in ("storm", "spring"):
        bundle = pool.apply(watched, (moment,))
        rows = pool.map(one_day, [(bundle, h, s) for h in ways.values() for s in range(seeds)], chunksize=1)
        print(f"\n{moment:22} that day            to year's end   food/rest/warmth at worst")
        for i, name in enumerate(ways):
            r = rows[i * seeds:(i + 1) * seeds]
            mean = lambda k: sum(x[k] for x in r) / seeds
            se = (sum((x["day"] - mean("day")) ** 2 for x in r) / (seeds - 1) / seeds) ** 0.5
            print(f"{name:22} {mean('day'):.3f} (± {se:.3f})     {mean('after'):.3f}           "
                  + "/".join(f"{sum(x['lowest'][k] for x in r) / seeds:.0f}" for k in ("food", "rest", "warmth")))


if __name__ == "__main__":
    if sys.argv[1:] == ["days"]:
        with Pool(8) as pool:
            days(pool)
        sys.exit()
    ways = IDLE_WAYS if sys.argv[1:2] == ["idle"] else WAYS
    del sys.argv[1:1 + (ways is IDLE_WAYS)]
    n, first = [int(x) for x in sys.argv[1:]] + [16, 0][len(sys.argv) - 1:]
    with Pool(8) as pool:
        for whose in ("goals by hand", "a model's goals"):
            table(ways, whose, range(first, first + n), pool)
