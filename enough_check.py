"""Is it better to look after oneself (CARE in villager.py: goals give way sooner and wholly, and one eats and rests until it is enough)? No model is called. Marks at the end of docs/design/neighbours.md.

    python enough_check.py plans [2 | 3]    the real plans of chain_check.py lived on, with and without
    python enough_check.py years [YEARS [FROM]]     whole years alone, goals by hand and a model's
    python enough_check.py days             the two days that the strong agent lived (yardstick.py)
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

import care_check
import chain_check as C
from care_check import YIELDS, table
from enough import Enough
from villager import CARE

WAYS = {"as it was": {"yields": YIELDS, "comfort": True}, "looks after oneself": CARE}


def plans(pair, pool):
    pasts = C.PAIRS[pair]
    models = C.Asked(C.LOG.format(pair), live=False, cap=0, opus_cap=0, jev_cap=0)
    models.clients["jev"] = C.FakeJev(C.jev)
    dawn = C.mornings(C.lives(pasts), pasts, models)

    def one(job):
        who, p, n = job
        life = dawn[who, p].twin()
        life.models.run, life.models.got = f"{p} {n}", []
        return {"who": who, "past": p, "run": n, **C.morning(life, who)}, C.plain(life)
    with ThreadPoolExecutor(4) as threads:
        runs = list(threads.map(one, [(w, p, n) for w in C.WHO for p in pasts for n in range(C.RUNS)]))
    for name, how in WAYS.items():
        if how is CARE:                     # gained this morning: they lived the past without it
            for x, d in runs:
                mind = d["minds"][x["who"]]
                mind.module("goals").yields, mind.module("goals").wholly = how["yields"], how["wholly"]
                mind.modules.append(Enough())
        days = pool.map(C.day, [(d, x["who"], s, False) for x, d in runs for s in range(C.SEEDS)], chunksize=2)
        for i, (x, _) in enumerate(runs):
            mine = days[i * C.SEEDS:(i + 1) * C.SEEDS]
            limit = min(C.JOB["term"], x["promise"]["term"] or 99) if x["promise"] else C.JOB["term"]
            x["fetches"] = sum(y["done"] is not None and y["done"] <= limit for y in mine) >= 3
        m = C.judged(pair, [x for x, _ in runs])
        mean = lambda k: sum(y[k] for y in days) / len(days)
        print(f"{pasts}, {name:20} discomfort {mean('discomfort'):.3f}, lowest warmth {mean('warmth'):.2f}; trust {m['trust']:+d}, deed {m['deed']:+d} of 12, links {m['links']} of 24", flush=True)


if __name__ == "__main__":
    what, *more = sys.argv[1:] or [""]
    with Pool(8) as pool:
        if what == "plans":
            for pair in map(int, more or ("2", "3")):
                plans(pair, pool)
        elif what == "years":
            n, first = [int(x) for x in more] + [12, 44][len(more):]
            for whose in ("goals by hand", "a model's goals"):
                table(WAYS, whose, range(first, first + n), pool)
        elif what == "days":
            care_check.days(pool, WAYS)
        else:
            print(__doc__)
