"""Are two safer from wolves than one? People with fixed ways find out; no mind and no model. Mark 7 of docs/design/safety.md.

    python wolves_check.py [YEARS [FIRST]]      winters with three visits a night, people healed before each: mark 7 (years 124 to 147 were kept for it)
    python wolves_check.py years [YEARS [FIRST]]    ordinary years, with a barred door and with two houses as well
    python wolves_check.py KIND YEAR            every visit in one life
"""
import copy
import random
import sys
from multiprocessing import Pool

from doors_check import FARM, MILL, TWO, Awake, Bars, Lodger, person
from hamlet import DAY, SEASON, YEAR
from neighbours_check import Ada, Host, Miller
from wolves import WOLVES, Wild


class Brave:
    """Goes for the wolves when awake, calls whoever sleeps beside them, and leaves them be when badly wounded."""
    def act(self, o):
        if any(e["type"] == "heard" and e["words"] == "Wolves!" for e in o["events"]) and self.busy and not any(t["kind"] == WOLVES for t in o["things"]):
            stop, self.busy = self.busy, None
            return [{"cancel": stop}]
        if any(a["verb"] == "drive_off" for a in o["affordances"]) and o["senses"].get("wound") != "bad":
            self.n += 1
            self.busy = f"w{self.n}"
            call = [{"do": "say", "words": "Wolves!", "id": f"c{self.n}"}] if any(t.get("state", {}).get("asleep") for t in o["things"]) else []
            return [{"do": "drive_off", "target": WOLVES, "id": self.busy}, *call]
        return super().act(o)


KINDS = {
    "alone": ({"ada": FARM}, {"ada": person("A", Brave, Awake, Ada)}),
    "alone, barred": ({"ada": FARM}, {"ada": person("AB", Brave, Bars, Awake, Ada)}),
    "together": (TWO, {"ada": person("Ho", Brave, Awake, Host, lives_with=("tomas",)), "tomas": person("Gu", Brave, Lodger, lives_with=("ada",))}),
    "apart": (TWO, {"ada": person("A", Brave, Awake, Ada), "tomas": person("T", Brave, Awake, Miller)}),
}


def live(job):
    kind, year = job
    homes, who = KINDS[kind][0], {a: p() for a, p in KINDS[kind][1].items()}
    w, feel, n = Wild(homes, year), dict.fromkeys(who, 0.0), dict.fromkeys(who, 0)
    while w.t < YEAR * DAY and (seen := w.observe()):
        w.step({a: who[a].act(o) for a, o in seen.items()})
        for a in seen:
            b = w.bodies[a]
            n[a] += 1
            feel[a] += (1 - b.food) ** 2 + (1 - b.rest) ** 2 + (1 - b.warmth) ** 2 + 2 * (1 - b.health) ** 2
    return {"kind": kind, "year": year, "nights": len(w.wolves), "visits": w.visits, "who": {a: {"days": n[a] / DAY, "discomfort": feel[a] / n[a]} for a in who}}


def attacks(x):
    """Wolves inside, and somebody at home."""
    return [v for v in x["visits"] if v["met"] and v["place"] != "wood"]


class Often(Wild):
    """Before each visit everybody is healed, so that every attack is a first one."""
    def _comes(self, living):
        for b in living:
            b.wound, b.health = 0.0, 1.0
        super()._comes(living)


def winters(job):
    kind, year = job
    who, w = {a: p() for a, p in KINDS[kind][1].items()}, Often(KINDS[kind][0], year)
    def live_on(w, who, until):
        while w.t < until and (seen := w.observe()):
            w.step({a: who[a].act(o) for a, o in seen.items()})
        return w
    w.wolves, out = [], []
    live_on(w, who, 3 * SEASON * DAY)
    for n in range(2):
        again, people = copy.deepcopy((w, who))
        rng = random.Random(f"visits {year} {n}")
        again.wolves = [int(d * DAY + (20 + h + rng.random() * 2.5) * 60) for d in range(3 * SEASON, YEAR) for h in (0, 3, 6)]
        out += attacks({"visits": live_on(again, people, YEAR * DAY).visits})
    return kind, out


def judge(years=24, first=124):
    with Pool(8) as pool:
        got = pool.map(winters, [(k, y) for k in ("alone", "together") for y in range(first, first + years)], chunksize=1)
    share = {}
    for k in ("alone", "together"):
        a = [v for kind, out in got if kind == k for v in out]
        share[k] = sum(v["eaten"] > 0 or v["bites"] > 0 for v in a) / len(a)
        print(f"{k:9} {len(a)} attacks, a loss in {share[k]:.1%} (± {(share[k] * (1 - share[k]) / len(a)) ** .5:.1%}): food in {sum(v['eaten'] > 0 for v in a) / len(a):.0%}, bites in {sum(v['bites'] > 0 for v in a) / len(a):.0%}")
    ok = share["alone"] >= .5 and share["together"] <= .25
    print(f"{'ok ' if ok else 'NOT'} 7. wolves: alone at least 50%, two at most 25%")
    return ok


def main(years=12, first=124):
    with Pool(8) as pool:
        lives = pool.map(live, [(k, y) for k in KINDS for y in range(first, first + years)], chunksize=1)
    for k, (homes, _) in KINDS.items():
        r = [x for x in lives if x["kind"] == k]
        a = [v for x in r for v in attacks(x)]
        lost = [v for v in a if v["eaten"] > 0 or v["bites"]]
        print(f"{k:14}", "  ".join(f"{p} {sum(x['who'][p]['days'] >= YEAR for x in r):2}/{years} {sum(x['who'][p]['discomfort'] for x in r) / years:.3f}" for p in homes),
              f"  nights {sum(x['nights'] for x in r)}, attacks {len(a)}, with a loss {len(lost)} ({len(lost) / max(1, len(a)):.0%}): food in {sum(v['eaten'] > 0 for v in a)}, bites in {sum(v['bites'] > 0 for v in a)}; nobody home {sum(not v['met'] for x in r for v in x['visits'])}, in the wood {sum(v['place'] == 'wood' for x in r for v in x['visits'])}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["years"]:
        main(*(int(x) for x in sys.argv[2:]))
    elif len(sys.argv) > 2 and not sys.argv[1].isdigit():
        x = live((sys.argv[1], int(sys.argv[2])))
        print(*x["visits"], x["who"], sep="\n")
    else:
        judge(*(int(x) for x in sys.argv[1:]))
