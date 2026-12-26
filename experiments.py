"""Run every experiment and save results.json.  Usage: python experiments.py"""
import json
from collections import Counter
from multiprocessing import Pool

from sim import Sim
from toy import ALIAS
from world import DAY, World

SEEDS = 20
LESIONS = {
    "Everything on": (),
    "No habit": ("habit",),
    "No value learning": ("value",),
    "Reflexes only": ("value", "habit"),
    "No reflexes": ("reflex",),
    "Random choice": ("reflex", "value", "habit"),
}


def eaten(log):
    return Counter(r[7] for r in log if r[6] == "eat" and r[7])


def bush_share(log):
    c = eaten(log)
    n = c["thornbush"] + c["orchard"]
    return c["thornbush"] / n if n else None


def lesion(job):
    label, seed = job
    log = Sim(seed, LESIONS[label]).run(30).log["ada"]
    late = log[20 * DAY:]
    return {"label": label, "seed": seed, "days": len(log) / DAY,
            "discomfort": sum(r[5] for r in late) / len(late) if late else None,
            "bush_late": bush_share(late),
            "bush_daily": [bush_share(log[d * DAY:(d + 1) * DAY])
                           for d in range(len(log) // DAY)]}


def rhythm(job):
    cold, off, seed = job
    log = Sim(seed, off, World(cold_nights=cold)).run(30).log["ada"][10 * DAY:]
    slept, total, rested = [0] * 24, [0] * 24, 0
    for r in log:
        h = (r[0] % DAY) // 60
        total[h] += 1
        slept[h] += r[6] == "sleep"
        rested += r[6] == "sleep" and r[2] > .98
    return {"cold": cold, "habit": not off, "seed": seed,
            "sleep": [a / b if b else None for a, b in zip(slept, total)],
            "needless": rested / max(1, sum(slept))}


def cut_habit(sim):
    mind = sim.minds["ada"]
    mind.modules = [m for m in mind.modules if m.name != "habit"]
    mind.state.pop("habit_bids", None)


def swap_foods(sim):
    a, b = sim.world.place("orchard"), sim.world.place("thornbush")
    a.food, b.food, a.harm, b.harm = b.food, a.food, b.harm, a.harm


def empty_orchard(sim):
    sim.world.place("orchard").food = 0.0


def habit(job):
    """Fork one trained life: the two foods swap quality, habit kept or cut."""
    days, seed = job
    trained = Sim(seed).run(days)
    out = {"trained": days, "seed": seed}
    for name, change in (("same", None), ("swapped", swap_foods), ("empty", empty_orchard)):
        for keep in (True, False):
            s = trained.fork()
            if change:
                change(s)
            if not keep:
                cut_habit(s)
            start = len(s.log["ada"])
            log = s.run(14).log["ada"][start:]
            share = [bush_share(log[d * DAY:(d + 1) * DAY]) for d in range(14)]
            out[f"{name},{'kept' if keep else 'cut'}"] = {
                "orchard": [None if x is None else 1 - x for x in share],
                "days": len(log) / DAY}
    return out


def one_life(seed=2, days=30):
    s, values = Sim(seed), []
    learner = s.minds["ada"].module("value")
    for _ in range(days):
        s.run(1)
        # worth of each food when hungry and awake in daylight, away from places
        values.append([sum(learner.q[(f, r, 0, False, None), ALIAS[p]]
                           for f in (1, 2) for r in (0, 1)) / 4
                       for p in ("thornbush", "orchard")])
    return {"values": values, "log": [r[:8] for r in s.log["ada"][-3 * DAY:]]}


def main():
    with Pool() as pool:
        res = {
            "lesion": pool.map(lesion, [(l, s) for l in LESIONS for s in range(SEEDS)]),
            "rhythm": pool.map(rhythm, [(c, o, s) for c in (True, False)
                                         for o in ((), ("habit",)) for s in range(SEEDS)]),
            "habit": pool.map(habit, [(d, s) for d in (5, 25) for s in range(SEEDS)]),
        }
    res["life"] = one_life()
    with open("results.json", "w") as f:
        json.dump(res, f)


if __name__ == "__main__":
    main()
