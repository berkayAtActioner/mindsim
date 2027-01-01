"""Does whoever wants grain out of a larder with fish in it get grain? No model is called. Marks V and W in docs/design/two-minds.md, "Saying what one wants out of a store".

    python which_check.py [try]     (half a minute) years 188 and 189; `try`: 1 and 11
"""
import random
import sys
from collections import Counter
from multiprocessing import Pool

import ordinary_check as O
from documents import SYSTEM as NIGHT
from hamlet import DAY
from heed import SYSTEM as HEED
from models import FakeJev
from past_check import ADA_AND_NEIGHBOUR, HOME, SILENT, Asked, Stage, just
from test_grain import Hungry
from villager import CARE


def life(year, load, which, seed):
    words = f"Could you spare me some {load} by tomorrow evening?"

    def answer(r):
        if r["system"].startswith(O.PLAN[:200]):
            return O.standing(r)
        if r["system"] == HEED:
            return {"why": "", "answer": "respond", "soon": False, "binds": words in r["prompt"], "claims": False, "lasting": False}
        if r["system"] == NIGHT:
            return {"thought": "", "old": [], "new": [], "tell": [], "no_place": ""}
        if words not in just(r.get("prompt", "")):
            return {**SILENT, "opens": []}
        return {**SILENT, "say": "Yes.", "tone": "agree", "opens": [{"whose": "you promise them", "what": "give some " + load, "act": "give", "thing": "tomas", "loads": [load], "begins": "now", "from_hours": 0, "by_hours": 34,
                                                                     "shows": "none of these", "only_after": "", "counts_on": False}]}

    def jev(r):
        p = {**O.P.jev({**r, "questions": {k: q for k, q in r["questions"].items() if k != "lasting"}}), **({"lasting": .05} if "lasting" in r["questions"] else {})}
        if "action" not in r["questions"] and words in r["state"]["just_now"]:
            p.update({k: .9 for k in ("answer", "binds") if k in p})
        return p
    return Stage(year, people={"ada": ADA_AND_NEIGHBOUR}, homes=dict(HOME), scripts={"tomas": Hungry("tomas", words)}, heed="steps", talk=True, plans=True, documents=True, finds_out=True, exact=True, invited=True, says_which=which,
                 seed=seed, **{**CARE, "resourceful": True}, models=Asked(cap=999, opus_cap=99, jev_cap=999, **{**O.fake(answer), "jev": FakeJev(jev)}))


def asked(job):
    """Three quiet days, then a neighbour asks. `fish`: is there fresh food in her larder besides the grain?"""
    year, seed, load, fish, which = job
    new, n, had = life(year, load, which, seed), Counter(), {}
    ada, house = new.world.bodies["ada"], new.world.houses["house"]
    new.rngs.update({w: random.Random(f"{seed}-{w}") for w in new.rngs})
    while new.tick < 5 * DAY:
        house.larder.update(fresh=3.0 if fish else 0.0, grain=9.0)
        new.step(1)
        now = ada.doing or {}
        if any(e["type"] == "action_done" for e in ada.events) and had.get("do") == "take_out":
            n[f"took out {ada.carrying}"] += 1
        had = dict(now)
    m = new.minds["ada"].module("matters")
    return {"load": load, "fish": fish, "which": which, "ended": next((x["state"] for x in [*m.over, *m.open] if x["what"].startswith("give some")), "never promised"), **n}


def main(args):
    if args not in ([], ["try"]):
        return print(__doc__)
    jobs = [(y, s, load, fish, which) for y in ((1, 11) if args else (188, 189)) for s in range(5) for load, fish in (("grain", True), ("food", False)) for which in (True, False)]
    with Pool(8) as pool:
        out = pool.map(asked, jobs, chunksize=1)
    kept = {}
    for load, fish in (("grain", True), ("food", False)):
        for which in (True, False):
            xs = [x for x in out if (x["load"], x["fish"], x["which"]) == (load, fish, which)]
            kept[load, which] = sum(x["ended"] == "kept" for x in xs)
            print(f"{load} promised, {'fish and grain' if fish else 'only grain'} there, {'with' if which else 'without'}: {dict(Counter(x['ended'] for x in xs))}; took out food {[x.get('took out food', 0) for x in xs]}, grain {[x.get('took out grain', 0) for x in xs]}")
    vain = sum(x.get("took out food", 0) for x in out if x["load"] == "grain" and x["which"])
    print(f"V {'holds' if kept['grain', True] >= 9 and kept['grain', False] <= 2 and not vain and kept['food', True] >= kept['food', False] else 'DOES NOT HOLD'}")


if __name__ == "__main__":
    main(sys.argv[1:])
