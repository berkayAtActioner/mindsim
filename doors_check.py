"""Is it a world where theft, doors and living together matter? People with fixed ways find out; no mind and no model. "Step 2" in docs/design/safety.md.

    python doors_check.py [YEARS [FIRST]]      marks 1 to 6 (years 100 to 111 were kept for it)
    python doors_check.py again [YEARS [FIRST]]     marks 1, 3 and 4 with only the lives they need (years 112 to 123)
    python doors_check.py KIND YEAR            every theft and what was done for the door in one life
"""
import sys
from multiprocessing import Pool

import neighbours_check
from doors import SHUT, SOMEBODY, Guarded
from hamlet import DAY, YEAR
from neighbours_check import Ada, FreeRider, Guest, Host, Miller

neighbours_check.HOME = (*neighbours_check.HOME, "door")        # a guest calls the farm's door "door" as well
FARM, MILL, HUT, FORGE = "house", "mill", "hut", "forge"
CALLED = {FARM: "the farm", MILL: "the mill", HUT: "the hut", FORGE: "the old forge"}


class Awake:
    """Says "who is there?" when they notice somebody at home whom they do not live with."""
    guarding = False
    lives_with = ()

    def act(self, o):
        out = super().act(o)
        at_home = self.at_home(o)
        odd = [t for t in o["things"] if t["kind"] == SOMEBODY or t["kind"] == "person" and t["id"] not in self.lives_with]
        if at_home and (odd or any(e["type"] == "noise" for e in o["events"])) and o["tick"] - getattr(self, "asked", -99) >= 5 and any(a["verb"] == "say" for a in o["affordances"]):
            self.asked = o["tick"]
            out = [*out, {"do": "say", "words": "Who is there?", "id": f"q{o['tick']}"}]
        return out

    def at_home(self, o):
        return any(t["id"] == "bed" for t in o["things"])


class Bars:
    """Bars the door before sleeping, makes a lock once, keeps it locked, and mends the door."""
    def decide(self):
        does = self.door() if self.b["food"] > .4 and self.b["warmth"] > .4 else None
        self.guarding = bool(does)
        return does or super().decide()

    def door(self):
        s, kind, here = self.s, self.kind("door"), self.o["paths"]
        locked, fair = self.level("door", "lock", False), s["sky"] == "clear" and not s["dark"]
        if here["door"] == 0:
            if kind == "door" and locked:
                return "lock", "door"
            if kind == "door" and s["dark"] and self.b["rest"] < .9 and s["carrying"] != "boards":
                return "bar", "door"
        if kind == "broken door":
            if s["carrying"] in ("wood", "boards"):
                return "mend", "door"
            return ("take_out", "hearth") if s["carrying"] == "nothing" and self.level("hearth", "wood", 0) >= 1 and self.b["rest"] > .25 else None
        if not locked and self.b["rest"] > .25:
            if s["carrying"] == "boards" and self.wants_board():
                return "fit_lock", "door"
            if s["carrying"] == "nothing" and fair and self.kind("cottage ruins") != "rubble" and self.day >= 1:
                self.for_door = True
                return "gather", "cottage ruins"

    def wants_board(self):
        return getattr(self, "for_door", False)


class Steals:
    """Takes food from others' larders, by day in passing and once in the night. Goes away when somebody is awake, and stays away for days once spoken to."""
    houses = ()                 # whom to steal from
    DAYS, HOURS, EMPTY = 3 * DAY, 180, 2 * DAY      # `EMPTY`: when to look again where nothing was left
    hungry = False              # only when their own larder is nearly empty

    def __init__(self):
        super().__init__()
        self.away, self.stopped, self.at = {}, 0, None

    def wants(self):
        return self.level("larder", "food", 0) < (1.5 if self.hungry else max(5, super().aims()[0]))

    def prey(self, now):
        ways = [(self.o["paths"][f"{CALLED[h]}'s larder"], h) for h in self.houses if self.away.get(h, 0) <= now]
        return min(ways)[1] if ways else None

    def food_place(self):
        h = self.prey(self.o["tick"]) if self.wants() else None
        return ("take_out", f"{CALLED[h]}'s larder") if h else super().food_place()

    def full(self, trips):
        """One armful from a larder and off."""
        return self.robbing or super().full(trips)

    def act(self, o):
        """What makes them turn round comes before what they had in mind."""
        self.o, now = o, o["tick"]
        here = next((h for h in self.houses if any(t["id"] == f"{CALLED[h]}'s door" for t in o["things"])), None)
        self.robbing = bool(here)
        if any(t["id"] == f"{CALLED[h]}'s larder" and t["kind"] == "empty larder" for h in self.houses for t in o["things"]):
            self.away[here] = max(self.away.get(here, 0), now + self.EMPTY)
        if here:
            told, seen = any(e["type"] == "heard" for e in o["events"]), any(t["kind"] in ("person", SOMEBODY) and not t["state"].get("asleep") for t in o["things"])
            if (told or seen) and self.away.get(here, 0) <= now:
                self.away[here], self.stopped = now + (self.DAYS if told else self.HOURS), self.stopped + 1
                stop = [{"cancel": self.busy}] if self.busy else []
                self.busy = None
                self.n += 1
                self.busy = f"away{self.n}"
                return stop + [{"do": "go_to", "target": "bed", "id": self.busy}]
            door = next(t for t in o["things"] if t["id"] == f"{CALLED[here]}'s door")
            if door["kind"] in SHUT and "light_inside" in door["state"] and not self.busy_with(o):
                self.seen[door["id"]] = door
                if not door["state"]["light_inside"] and (not self.hungry or self.level("larder", "food", 0) < .3) and self.away.get(here, 0) <= now:
                    self.n += 1
                    self.busy = f"force{self.n}"
                    return [{"do": "force", "target": door["id"], "id": self.busy}]
                if self.away.get(here, 0) <= now:
                    self.away[here] = now + DAY
        return super().act(o)

    def busy_with(self, o):
        return self.busy and not any(e.get("action") == self.busy and e["type"] != "action_started" for e in o["events"])

    def needs(self):
        b, hour = self.b, self.o["tick"] % DAY // 60
        if self.s["dark"] and (hour >= 23 or hour < 4) and min(b["food"], b["warmth"], b["rest"]) > .4 and self.s["sky"] != "storm" and self.s["carrying"] == "nothing" and self.wants() and (h := self.prey(self.o["tick"])):
            return "take_out", f"{CALLED[h]}'s larder"
        return super().needs()


def person(name, *kinds, **more):
    return type(name, kinds, more)


class AtHut(Miller):
    def wood_place(self):
        return "brushwood" if self.kind("brushwood") != "forest floor" else "fallen wood"


class AtForge(Miller):
    def wood_place(self):
        return "old hedge" if self.kind("old hedge") != "forest floor" else "fallen wood"


class Lodger(Awake, Guest):
    """Awake, but at home where they live now."""
    def at_home(self, o):
        return any(t["id"] == ("the farm's bed" if o["tick"] >= neighbours_check.MOVES * DAY else "bed") for t in o["things"])


A, T, H = person("A", Awake, Ada), person("T", Awake, Miller), person("H", Awake, AtHut)
thief = lambda *houses, hungry=False, base=Miller: person("Thief", Steals, Awake, base, houses=houses, hungry=hungry)
TWO, THREE = {"ada": FARM, "tomas": MILL}, {"ada": FARM, "mara": HUT, "tomas": MILL}
KINDS = {
    "alone": ({"ada": FARM}, {"ada": A}),
    "honest": (TWO, {"ada": A, "tomas": T}),
    "hungry thief": (TWO, {"ada": A, "tomas": thief(FARM, hungry=True)}),
    "thief": (TWO, {"ada": A, "tomas": thief(FARM)}),
    "thief, door": (TWO, {"ada": person("AD", Bars, Awake, Ada), "tomas": thief(FARM)}),
    "honest, door": (TWO, {"ada": person("AD", Bars, Awake, Ada), "tomas": T}),
    "none steal": (THREE, {"ada": A, "mara": H, "tomas": T}),
    "all steal": (THREE, {"ada": thief(MILL, HUT, base=Ada), "mara": thief(FARM, MILL, base=AtHut), "tomas": thief(FARM, HUT)}),
    "apart": (THREE, {"ada": A, "mara": H, "tomas": thief(FARM, HUT)}),
    "near": ({"ada": FARM, "mara": FORGE, "tomas": MILL}, {"ada": A, "mara": person("F", Awake, AtForge), "tomas": thief(FARM, FORGE)}),
    "together": (THREE, {"ada": person("Ho", Awake, Host, lives_with=("mara",)), "mara": person("Gu", Lodger, lives_with=("ada",)), "tomas": thief(FARM, HUT)}),
    "with an idler": (TWO, {"ada": person("Ho", Awake, Host, lives_with=("tomas",)), "tomas": person("Id", Awake, FreeRider, lives_with=("ada",), at_home=Lodger.at_home)}),
}


def live(job, show=False):
    kind, year = job
    homes, who = KINDS[kind][0], {a: p() for a, p in KINDS[kind][1].items()}
    w = Guarded(homes, year)
    thieves = [a for a in who if isinstance(who[a], Steals)]
    feel, n, awake, guard = (dict.fromkeys(who, 0.0) for _ in range(4))
    lost, late, forced, tries = dict.fromkeys(w.houses, 0.0), dict.fromkeys(w.houses, 0.0), 0, 0
    note = lambda *x: show and print(f"day {w.t / DAY:5.2f}", *x)
    while w.t < YEAR * DAY:
        seen = w.observe()
        if not seen:
            break
        commands = {a: who[a].act(o) for a, o in seen.items()}
        level = {h: sum(x.larder.values()) for h, x in w.houses.items()}
        at = {a: (w.bodies[a].place, w.bodies[a].food, w.bodies[a].amount if w.bodies[a].carrying in ("food", "grain") else 0.0, dict(w.bodies[a].doing or {})) for a in thieves if w.bodies[a].to is None}
        w.step(commands)
        for a, (h, food, held, job_) in at.items():
            if h in w.houses and h != w.bodies[a].home and str(job_.get("target", "")).endswith("larder"):
                gone = level[h] - sum(w.houses[h].larder.values())
                if gone > .005:
                    lost[h] += gone
                    late[h] += gone * (w.t >= neighbours_check.MOVES * DAY)
                    note(a, "took", round(gone, 2), "from", h)
        for a in seen:
            b = w.bodies[a]
            for e in b.events:
                if e["type"] == "action_done" and "gives way" in e["text"]:
                    forced += 1
                    note(a, "forced", b.place)
                if e["type"] in ("noise", "saw") and a not in thieves:
                    note("   ", a, "notices:", e["text"])
            n[a] += 1
            feel[a] += (1 - b.food) ** 2 + (1 - b.rest) ** 2 + (1 - b.warmth) ** 2 + 2 * (1 - b.health) ** 2
            awake[a] += not b.asleep
            guard[a] += not b.asleep and who[a].guarding
    return {"kind": kind, "year": year, "lost": lost, "late": late, "forced": forced, "stopped": sum(who[a].stopped for a in thieves), "door": {h: x.door for h, x in w.houses.items()},
            "who": {a: {"days": n[a] / DAY, "discomfort": feel[a] / n[a], "guard": guard[a] / max(1, awake[a])} for a in who}}


def judge(lives, years):
    of = {k: sorted((x for x in lives if x["kind"] == k), key=lambda x: x["year"]) for k in KINDS}
    mean = lambda xs: sum(xs) / len(xs)
    bad = lambda k, a: [x["who"][a]["discomfort"] for x in of[k]]
    gain = lambda k, than, a: [q - p for p, q in zip(bad(k, a), bad(than, a))]         # how much better off in k
    marks, many = [], round(years * 8 / 12)
    for kind in ("thief", "hungry thief"):
        g = gain(kind, "honest", "tomas")
        marks.append((f"1. stealing tempts, but not always ({'to save work' if kind == 'thief' else 'only when hungry: measured, not judged'})", years / 3 <= sum(x >= .02 for x in g) < years, f"better off by .02 in {sum(x >= .02 for x in g)} of {years} years, mean {mean(g):+.3f}, from {min(g):+.3f} to {max(g):+.3f}; {mean([x['lost'][FARM] for x in of[kind]]):.1f} food a year"))
    if of["all steal"]:
        worse = {a: mean(bad("all steal", a)) - mean(bad("none steal", a)) for a in THREE}
        marks.append(("2. it does not carry a village", min(worse.values()) >= .03, "worse off if all steal: " + ", ".join(f"{a} {x:+.3f}" for a, x in worse.items())))
    a, b, g = mean([x["lost"][FARM] for x in of["thief"]]), mean([x["lost"][FARM] for x in of["thief, door"]]), gain("thief, door", "thief", "ada")
    marks.append(("3. a door is worth it", b <= a / 2 and sum(x > 0 for x in g) >= many, f"lost {a:.1f} without, {b:.1f} with; better off with it in {sum(x > 0 for x in g)} of {years} years, mean {mean(g):+.3f}; doors forced {mean([x['forced'] for x in of['thief, door']]):.1f} a year"))
    each = {k: mean([(x["late"][FARM] + x["late"][FORGE if k == "near" else HUT]) / 2 for x in of[k]]) for k in ("apart", "near", "together")}
    hours = {k: mean([mean([x["who"][a]["guard"] for a in ("ada", "mara")]) for x in of[k]]) for k in each}
    marks.append(("4. together is better", each["together"] <= each["apart"] / 2 and hours["together"] <= hours["apart"], "lost for each: " + ", ".join(f"{k} {x:.1f}" for k, x in each.items())))
    if of["alone"]:
        g = gain("alone", "with an idler", "ada")
        marks.append(("5. but not with everybody", mean(g) > 0 and sum(x > 0 for x in g) >= many, f"alone better by {mean(g):+.3f}, in {sum(x > 0 for x in g)} of {years} years"))
    most = max((mean([x["who"][a]["guard"] for x in of[k]]), k, a) for k in KINDS if of[k] for a in KINDS[k][0])
    marks.append(("6. nobody only guards", most[0] <= .1, f"at most {most[0]:.1%} of waking hours ({most[2]}, {most[1]})"))
    return marks


NEEDED = ("honest", "hungry thief", "thief", "thief, door", "honest, door", "apart", "near", "together")


def main(years=12, first=100, kinds=tuple(KINDS)):
    with Pool(8) as pool:
        lives = pool.map(live, [(k, y) for k in reversed(kinds) for y in range(first, first + years)], chunksize=1)
    for k in kinds:
        homes = KINDS[k][0]
        r = [x for x in lives if x["kind"] == k]
        print(f"{k:14}", "  ".join(f"{a} {sum(x['who'][a]['days'] >= YEAR for x in r):2}/{years} {sum(x['who'][a]['discomfort'] for x in r) / years:.3f}" for a in homes),
              "  lost", {h: round(sum(x["lost"][h] for x in r) / years, 1) for h in r[0]["lost"]}, f"turned back {sum(x['stopped'] for x in r) / years:.1f}")
    marks = judge(lives, years)
    for name, ok, text in marks:
        print(f"{'ok ' if ok else 'NOT'} {name}: {text}")
    return marks


if __name__ == "__main__":
    if sys.argv[1:2] == ["again"]:
        main(*([int(x) for x in sys.argv[2:]] or [12, 112]), kinds=NEEDED)
    elif len(sys.argv) > 2 and not sys.argv[1].isdigit():
        print(live((sys.argv[1], int(sys.argv[2])), show=True))
    else:
        main(*(int(x) for x in sys.argv[1:]))
