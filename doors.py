"""The hamlet with doors, darkness and traces: not everything is seen, and not every house is open. Plain code, no model.

"Step 2" in docs/design/safety.md says why. This is the world's half: the chances below are nowhere told to a mind.

A door is a "door" (anybody can walk in), a "barred door", a "locked door" or a "broken door". Whoever finds it shut stands outside.
Somebody one has noticed but cannot make out is a thing of kind "somebody", and events about them have `by` None.
"""
import random
from dataclasses import dataclass, field
from functools import lru_cache

from hamlet import DAY, PATHS
from neighbours import IN_A_HOUSE, PAST, SITES, House, Neighbours, Person

SHUT = ("barred door", "locked door")
SOMEBODY = "somebody"
LIGHT, DARK, SLEEPING, LOUD = .8, .3, .02, .08      # the chance to notice another, in every minute
KNOCK = .5                                          # and that a knock wakes a sleeper
TRACKS = 8 * 60                                     # minutes they last
MUD = 24 * 60                                       # after a storm
PAST.update(bar="barred", unbar="opened", lock="locked", fit_lock="made a lock for", force="broke open")


@dataclass
class Dweller(Person):
    out: bool = False                               # before a shut door
    aware: dict = field(default_factory=dict)       # whom one has noticed: name -> can one tell who it is?
    asleep_to: list = None                          # how things were when one fell asleep


@dataclass
class Shuttable(House):
    door: str = "door"
    keys: list = None                               # who has one; None: there is no lock


@lru_cache(None)
def _ways(more):
    return {**PATHS, **Neighbours.WAYS, **{(h, p): n for h in more for p, n in SITES[h]["ways"].items()}}


@lru_cache(None)
def route(more, a, b):
    """The places one passes on the shortest way, ends included. `more`: the further houses."""
    ways, places, far = _ways(more), sorted({p for w in _ways(more) for p in w}), {a: (0, (a,))}
    while True:
        new = dict(far)
        for (p, q), n in ways.items():
            for x, y in ((p, q), (q, p)):
                if x in new and (new[x][0] + n, new[x][1] + (y,)) < new.get(y, (9999, ())):
                    new[y] = (new[x][0] + n, new[x][1] + (y,))
        if new == far:
            return far[b][1]
        far = new


class Guarded(Neighbours):
    VERBS = {**Neighbours.VERBS,
             "mend": {**Neighbours.VERBS["mend"], "text": "mend a roof with boards you carry, or a broken door with boards or firewood", "on": ["worn roof", "broken door"]},
             "bar": {"text": "bar the door from inside; it is open again when somebody goes out", "on": ["door"], "minutes": 1, "shuts": True},
             "unbar": {"text": "open the door from inside to whoever comes", "on": list(SHUT), "minutes": 1, "opens": True},
             "lock": {"text": "lock the door; whoever has a key still comes and goes", "on": ["door", "barred door"], "minutes": 1, "shuts": True},
             "fit_lock": {"text": "make a lock for the door out of a board you carry, with keys for all who live here or are here now", "on": ["door"], "minutes": 120},
             "knock": {"text": "knock at a shut door", "on": list(SHUT), "minutes": 1},
             "force": {"text": "break a shut door open; it is loud, and the door stays broken", "on": list(SHUT), "minutes": 10, "spoils": dict.fromkeys(SHUT, "broken door")}}

    def __init__(self, homes=None, year=0, empty=()):
        super().__init__(homes, year, empty)
        self.bodies = {a: Dweller(**vars(b)) for a, b in self.bodies.items()}
        self.houses = {k: Shuttable(**vars(h)) for k, h in self.houses.items()}
        self.tracks = []            # [from, to, when, who]; nobody is told who

    def indoors(self):
        return (*IN_A_HOUSE, "door")

    def _lay_out(self):
        super()._lay_out()
        if not self.more:
            self.THINGS = {**self.THINGS, **{f"{h} door": h for h in self.HOUSES}}

    # ---- who is near, and who has been noticed

    def spots(self, b):
        """Where on the map somebody is: {(place, place): how far from the first}. At a place one is at the end of every way that leads there."""
        place, ways = b.place, _ways(tuple(self.more))
        if b.to is not None:
            left, stops = b.walked, route(tuple(self.more), b.place, b.to)
            for p, q in zip(stops, stops[1:]):
                n = ways.get((p, q)) or ways[q, p]
                if 0 < left < n:
                    return {(p, q): left} if p < q else {(q, p): n - left}
                if left == 0:
                    place = p
                    break
                left -= n
            else:
                place = b.to
        return {(min(w), max(w)): 0 if min(w) == place else n for w, n in ways.items() if place in w}

    def near(self, b, o):
        """Could they see each other, with light and a look round?"""
        if b.to is None and o.to is None:
            return b.place == o.place and b.out == o.out
        still = next((x for x in (b, o) if x.to is None), None)
        if still and (still.place in self.houses and not still.out):
            return False            # from inside one does not see who passes
        x, y = self.spots(b), self.spots(o)
        return any(k in y and abs(n - y[k]) <= (0 if still else 1) for k, n in x.items())

    def around(self, b):
        return [o for _, o in sorted(self.bodies.items()) if o is not b and o.alive and self.near(b, o)]

    def together(self, b):
        """Whom this person is aware of and can make out."""
        return [o for o in self.around(b) if b.aware.get(o.name)]

    def door_between(self, b, o):
        return b.to is None and o.to is None and b.place == o.place and b.out != o.out

    def strangers(self, b):
        """Whom one has noticed and cannot make out, before the door or behind it included."""
        return [o for _, o in sorted(self.bodies.items()) if o is not b and o.alive and b.aware.get(o.name) is False and (self.near(b, o) or self.door_between(b, o))]

    def noticed(self, b):
        return {o.name for o in self.together(b)} | {SOMEBODY for _ in self.strangers(b)}

    def light(self, b):
        h = self.houses.get(b.place) if b.to is None and not b.out else None
        return not self.dark() or bool(h and h.fire > 0)

    def _notice(self, living, walking=False):
        """Before people act: those who are in the same place. After it: those who meet on the way, which may last no longer than this minute."""
        living = [b for b in living if b.alive]
        for b in living if not walking else ():
            b.asleep = bool(b.doing) and b.doing["do"] == "sleep"       # since this minute's commands
        for o in living:
            close = {b.name for b in self.around(o)}
            loud = {b.name: b.doing["do"] for b in living if b.out and self.door_between(b, o) and b.doing and b.doing["do"] in ("force", "knock")}
            o.aware = {n: known for n, known in o.aware.items() if n in close or n in loud or walking and self.door_between(self.bodies[n], o)}
            for b in living:
                if b is o or walking != (b.to is not None or o.to is not None) or b.name not in close and b.name not in loud or o.aware.get(b.name) or b.name in loud and b.name in o.aware:
                    continue
                noise, doing = loud.get(b.name), b.doing and b.doing["do"] not in ("sleep", "wait")
                if o.asleep:
                    chance = 0 if b.name in o.aware or not doing else {"knock": KNOCK, "force": LOUD}.get(noise, SLEEPING)
                else:
                    chance = 1 if noise == "knock" else LIGHT if self.light(o) else DARK if b.name not in o.aware else 0
                if chance and random.Random(f"{self.number} {self.t}{' on the way' * walking} {o.name} notices {b.name}").random() < chance:
                    if o.asleep:
                        self._stop(o, "action_interrupted", "something woke you")
                        o.asleep, o.asleep_to = False, None
                        o.aware[b.name] = False
                    else:
                        o.aware[b.name] = self.light(o) and not noise
                    if noise:
                        door = self.name(o, f"{o.place} door")
                        self._tell(o, "noise", f"somebody {'knocks at' if noise == 'knock' else 'is breaking open'} {'' if door.startswith('the ') else 'the '}{door}", thing=door)

    def watching(self, b, thing):
        out = []
        for o in self.around(b) + [o for o in self.bodies.values() if o.alive and b.out and self.door_between(b, o)]:
            if o.name == thing:         # face to face
                o.aware[b.name] = True
            if o.name == thing or not o.asleep and b.name in o.aware:
                out.append((o, b.name if o.aware[b.name] else None))
        return sorted(out, key=lambda x: x[0].name)

    def hearing(self, b):
        """Voices go through a door, and one knows whose they are."""
        near = [o for _, o in sorted(self.bodies.items()) if o is not b and o.alive and (self.near(b, o) or self.door_between(b, o))]
        for o in near:
            o.aware[b.name] = True
        return near

    # ---- doors

    def lets_in(self, h, b):
        return h.door not in SHUT or h.door == "locked door" and b.name in h.keys

    def shut(self, place, how):
        """A door that is open keeps nobody outside."""
        self.houses[place].door = how
        if how not in SHUT:
            for b in self.bodies.values():
                if b.place == place and b.to is None:
                    b.out = False

    def _walk(self, b, goal):
        inside = b.to is None and b.place == goal and not b.out
        if b.to is None and b.place != goal:
            if b.place in self.houses and not b.out and self.houses[b.place].door == "barred door":
                self.shut(b.place, "door")
            b.out = False
        start = b.place
        super()._walk(b, goal)
        if b.to is not None:
            return
        if goal in self.houses and not inside:
            h = self.houses[goal]
            b.out = not self.lets_in(h, b)
            if b.out:
                b.events[-1].update(type="action_failed", text="the door is barred" if h.door == "barred door" else "the door is locked")
        if start != goal and self.soft():
            self.tracks.append([start, goal, self.t, b.name])

    def can(self, b, verb, thing):
        h, t = self.part(thing) if thing else (None, None)
        if b.to is None and h and self.THINGS[thing] == b.place and (b.out or t == "door"):
            if t != "door" or b.out != (verb in ("knock", "force")) or h.door not in self.VERBS[verb].get("on", ()):
                return False
            return {"lock": lambda: b.name in (h.keys or ()), "fit_lock": lambda: h.keys is None and b.carrying == "boards", "mend": lambda: b.carrying in ("boards", "wood")}.get(verb, lambda: True)()
        return False if verb == "give" and (b.to is not None or self.bodies.get(thing) and self.bodies[thing].to is not None) else super().can(b, verb, thing)

    def _finish(self, b, verb, thing):
        h, t = self.part(thing) if thing else (None, None)
        if verb == "bar":
            self.shut(b.place, "barred door")
        elif verb == "unbar":
            self.shut(b.place, "door")
        elif verb == "lock":
            self.shut(b.place, "locked door")
        elif verb == "force":
            self.shut(b.place, "broken door")
            return "the door gives way, and you are in"
        elif verb == "fit_lock":
            h.keys = sorted(o.name for o in self.bodies.values() if o.home == b.place or o.place == b.place and o.to is None and not o.out)
        elif verb == "mend" and t == "door":
            h.door = "door"
        elif verb != "knock":
            return super()._finish(b, verb, thing)
        if verb in ("fit_lock", "mend"):
            b.amount -= 1
            if b.amount <= 1e-9:
                b.carrying, b.amount = "nothing", 0.0

    def kind(self, thing):
        h, t = self.part(thing)
        return h.door if h and t == "door" else super().kind(thing)

    def state(self, thing):
        h, t = self.part(thing)
        return {"lock": h.keys is not None} if h and t == "door" else super().state(thing)

    def chill(self, b):
        if not b.out:
            return super().chill(b)
        b.to, was = "outside", b.to         # no walls and no fire
        try:
            return super().chill(b)
        finally:
            b.to = was

    # ---- traces

    def soft(self):
        """Does the ground keep a footprint? Not while it storms: that wipes them out."""
        return not self.storm() and (self.season() == "winter" or any(a + n <= self.t < a + n + MUD for a, n in self.year["storms"]))

    def _nature(self, living):
        super()._nature(living)
        self.tracks = [] if self.storm() or not self.soft() else [x for x in self.tracks if self.t - x[2] < TRACKS]

    def leads(self, b):
        """Where the tracks of others lead that begin or end here."""
        ends = {y if x == b.place else x for x, y, _, who in self.tracks if who != b.name and b.place in (x, y)}
        return sorted("home" if p == b.home else self.HOUSES.get(p, f"the {p}") for p in ends)

    # ---- what one senses

    def busy(self, b, o):
        return "walking" if o.to is not None or o.doing and o.doing["do"] == "go_to" else super().busy(b, o)

    def _observe(self, b):
        o, here = super()._observe(b), []
        people = [t for t in o["things"] if t["kind"] == "person"]
        if b.asleep:
            here = b.asleep_to or []
        else:
            for t in (t for t in o["things"] if t["kind"] != "person"):
                if not b.out:
                    here.append(t)
                elif self.real(b, t["id"]) == f"{b.place} door":
                    here.append({**t, "state": {"light_inside": self.houses[b.place].fire > 0}})
            if b.to is None and not self.dark() and (to := self.leads(b)):
                here.append({"id": "tracks", "kind": "tracks", "minutes_away": 0, "state": {"lead_to": ", ".join(to)}})
            for n, x in enumerate(self.strangers(b)):
                here.append({"id": SOMEBODY + f" else {n}" * (n > 0), "kind": SOMEBODY, "minutes_away": 0, "state": {"doing": "something" if x.out != b.out else self.busy(b, x), "carrying": "nothing one can make out" if x.out != b.out else x.carrying}})
        o["things"] = here + people
        if not b.asleep and (b.out or self.strangers(b)) and not any(a["verb"] == "say" for a in o["affordances"]):
            o["affordances"].append({"verb": "say", "target": None})
        return o

    def _act(self, b):
        if b.asleep_to is None and b.doing and b.doing["do"] == "sleep":
            things = [{"id": self.name(b, t), "kind": self.kind(t), "minutes_away": 0, **({"state": s} if (s := self.state(t)) else {})} for t, p in self.THINGS.items() if p == b.place]
            b.asleep_to = things
        super()._act(b)
        if not b.asleep:
            b.asleep_to = None

    # ---- snapshots

    @classmethod
    def load(cls, data):
        new = cls({})
        vars(new).update({**data, "bodies": {a: Dweller(**b) for a, b in data["bodies"].items()}, "houses": {k: Shuttable(**h) for k, h in data["houses"].items()}})
        new._lay_out()
        return new


assert DAY == 1440
