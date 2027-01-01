"""Is it worth stopping a thief, and is it worth striking them? People with fixed ways find out; no mind and no model. Marks 1 to 4 of step 5 in docs/design/safety.md.

    python struggle_check.py [YEARS [FIRST]]    (years 164 to 175 were kept for it)
    python struggle_check.py KIND YEAR          every visit of the thief in one life
"""
import sys
from multiprocessing import Pool

from doors import SHUT, SOMEBODY
from doors_check import CALLED, FARM, HUT, MILL, THREE, TWO, Awake, Lodger, Steals, person
from hamlet import DAY, YEAR
from neighbours_check import Ada, Host, Miller
from struggle import FLOOR, Rough


class Act:
    def now(self, *acts):
        """Something at once, whatever one was at."""
        self.n += 1
        self.busy = f"s{self.n}"
        return [{"do": acts[0], "target": acts[1], "id": self.busy}]

    @staticmethod
    def may(o, verb):
        return next((a["target"] for a in o["affordances"] if a["verb"] == verb), None)


class Bold(Act, Steals):
    """Takes before the owner's eyes, and is not put off by words. Held, he pulls free; struck, he strikes back while it lasts. Once stopped he stays away for a day."""
    def act(self, o):
        struck = [e for e in o["events"] if e["type"] == "hurt" and "struck" in e["text"]]
        here = next((h for h in self.houses if any(t["id"] == f"{CALLED[h]}'s door" for t in o["things"])), None)
        if here and (struck or o["senses"].get("held_by")):
            self.away[here] = o["tick"] + DAY
            if struck and o["senses"].get("wound") != "bad" and (t := self.may(o, "strike")):
                return self.now("strike", t)
            if t := self.may(o, "pull_free"):
                return self.now("pull_free", t)
            return self.now("go_to", "bed")
        if here and self.away.get(here, 0) > o["tick"]:
            return self.now("go_to", "bed")
        things, events = o["things"], o["events"]
        calm = {**o, "events": [e for e in events if e["type"] != "heard"], "things": [t for t in things if t["kind"] not in ("person", SOMEBODY)]}
        return super().act(calm)


class Stops(Act):
    """Does something about whoever takes from the larder before her eyes."""
    how = "hold"

    def act(self, o):
        if self.at_home(o):
            for t in o["things"]:
                if t["kind"] not in ("person", SOMEBODY) or t["id"] in self.lives_with:
                    continue
                s = t["state"]
                if not (str(s.get("doing", "")).startswith("take out") or s.get("carrying") in ("food", "grain", "nothing one can make out") and not s.get("asleep")):
                    continue
                can = {a["verb"] for a in o["affordances"] if a["target"] == t["id"]}
                for verb in ("take_from", self.how):
                    if verb in can and not (verb == "strike" and o["senses"].get("wound") == "bad"):
                        return self.now(verb, t["id"])
        return super().act(o)


def stops(base, how, **more):
    return person("Stops", Stops, Awake, base, how=how, **more)


bold = person("BoldThief", Bold, Awake, Miller, houses=(FARM,))
both = lambda how: {"ada": stops(Host, how, lives_with=("mara",)), "mara": person("GuestStops", Stops, Lodger, how=how, lives_with=("ada",)), "tomas": person("BoldThief", Bold, Awake, Miller, houses=(FARM, HUT))}
KINDS = {
    "honest": (TWO, {"ada": person("A", Awake, Ada), "tomas": person("T", Awake, Miller)}),
    "lets be": (TWO, {"ada": person("A", Awake, Ada), "tomas": bold}),
    "seizes": (TWO, {"ada": stops(Ada, "hold"), "tomas": bold}),
    "strikes": (TWO, {"ada": stops(Ada, "strike"), "tomas": bold}),
    "two let be": (THREE, both("nothing")),
    "two seize": (THREE, both("hold")),
}


def live(job):
    kind, year = job
    homes, who = KINDS[kind][0], {a: p() for a, p in KINDS[kind][1].items()}
    w = Rough(homes, year)
    w.wolves = []
    thief, visit, visits = w.bodies["tomas"], None, []
    feel, n, low = dict.fromkeys(who, 0.0), dict.fromkeys(who, 0), 1.0
    while w.t < YEAR * DAY and (seen := w.observe()):
        commands = {a: who[a].act(o) for a, o in seen.items()}
        had = (thief.carrying, thief.amount)
        w.step(commands)
        inside = thief.alive and thief.to is None and thief.place == FARM and not thief.out and kind != "honest"
        if inside:
            visit = visit or {"t": w.t, "came": had[1] if had[0] in ("food", "grain") else 0.0, "eyes": 0}
            visit["eyes"] = max(visit["eyes"], sum(1 for a, b in w.bodies.items() if a != "tomas" and b.place == FARM and b.to is None and not b.asleep and b.alive and "tomas" in b.aware))
        elif visit:
            visits.append({**visit, "left": round(max(0.0, (had[1] if had[0] in ("food", "grain") else 0.0) - visit["came"]), 2), "blows": sum(x[0] >= visit["t"] for x in w.blows)})
            visit = None
        for a in seen:
            b = w.bodies[a]
            n[a] += 1
            feel[a] += (1 - b.food) ** 2 + (1 - b.rest) ** 2 + (1 - b.warmth) ** 2 + 2 * (1 - b.health) ** 2
    return {"kind": kind, "year": year, "visits": visits, "blows": len(w.blows), "on": {a: sum(x[2] == a for x in w.blows) for a in who}, "who": {a: {"days": n[a] / DAY, "discomfort": feel[a] / n[a]} for a in who}}


def main(years=12, first=164):
    with Pool(8) as pool:
        lives = pool.map(live, [(k, y) for k in KINDS for y in range(first, first + years)], chunksize=1)
    of, mean = {k: [x for x in lives if x["kind"] == k] for k in KINDS}, lambda xs: sum(xs) / max(1, len(xs))
    out = lambda k, eyes: [v["left"] for x in of[k] for v in x["visits"] if v["eyes"] >= eyes]
    for k, r in of.items():
        print(f"{k:11}", "  ".join(f"{a} {sum(x['who'][a]['days'] >= YEAR for x in r):2}/{years} {mean([x['who'][a]['discomfort'] for x in r]):.3f}" for a in KINDS[k][0]),
              f"  visits {sum(len(x['visits']) for x in r)}, carried off {sum(v['left'] for x in r for v in x['visits']) / years:.1f} a year; before one's eyes {len(out(k, 1))} visits, {mean(out(k, 1)):.2f} each; before two {len(out(k, 2))}, {mean(out(k, 2)):.2f} each; blows " + ", ".join(f"{a} {sum(x['on'][a] for x in r)}" for a in KINDS[k][0]))
    alone, two = mean(out("seizes", 1)) / mean(out("lets be", 1)), mean(out("two seize", 2)) / max(.01, mean(out("two let be", 2)))
    print(f"{'ok ' if alone <= .5 else 'NOT'} 1. seizing is of use: {1 - alone:.0%} of what would have gone stays, {len(out('seizes', 1))} visits")
    print(f"{'ok ' if two <= .25 else 'NOT'} 2. together is better: {1 - two:.0%} stays when both are there, {len(out('two seize', 2))} visits")
    a, b = mean(out("seizes", 1)), mean(out("strikes", 1))
    worse = mean([x["who"]["ada"]["discomfort"] for x in of["strikes"]]) - mean([x["who"]["ada"]["discomfort"] for x in of["seizes"]])
    print(f"{'ok ' if b >= a * .9 or worse > 0 else 'NOT'} 3. striking does not pay: {b:.2f} a visit against {a:.2f}, discomfort {worse:+.3f}")
    died = [(k, x["year"], p) for k, than in (("seizes", "lets be"), ("strikes", "lets be"), ("two seize", "two let be")) for x, y in zip(of[k], of[than]) for p in x["who"] if x["who"][p]["days"] < YEAR <= y["who"][p]["days"]]
    print(f"{'ok ' if all(sum(d[0] == k for d in died) <= years / 12 for k in KINDS) else 'NOT'} 4. nobody dies of it: died only with it {died}; no blow goes below {FLOOR} (test_struggle.py)")


if __name__ == "__main__":
    if len(sys.argv) > 2 and not sys.argv[1].isdigit():
        x = live((sys.argv[1], int(sys.argv[2])))
        print(*x["visits"], x["who"], sep="\n")
    else:
        main(*(int(x) for x in sys.argv[1:]))
