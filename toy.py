"""The adapter: puts the toy world in world.py behind the contract.

It limits the senses and carries out whole actions
(walk there, eat for ten minutes) one minute at a time.
"""
from dataclasses import asdict

from contract import VERSION
from world import DAY, LARDER, Body, Place, World

VERBS = {
    "go_to": {"text": "walk to a thing or a position"},
    "eat": {"text": "eat at a food place", "on": ["food"], "serves": ["food"], "minutes": 10},
    "sleep": {"text": "sleep in a bed", "on": ["bed"], "serves": ["rest", "warmth"],
              "minutes": 30},
    "look": {"text": "look at an object", "on": ["object"], "serves": [], "minutes": 5},
    "wait": {"text": "stand still", "minutes": 1},
}
# Only where there is a larder. It is open to view, so its kind tells if there is food in it.
LARDER_VERBS = {
    **VERBS, "eat": {**VERBS["eat"], "on": ["food", "stocked larder"]},
    "gather": {"text": "gather food to carry", "on": ["food"], "minutes": 20},
    "store": {"text": "put what you carry in the larder", "on": ["larder", "stocked larder"],
              "minutes": 5},
}
# This creature's own settings. They belong to the mind; the world never reads them.
TEMPERAMENT = {"coarse": {"warmth": [0.3]}}
# The same creature, except that it also cares about having food put by.
PROVIDER = {**TEMPERAMENT, "concerns": {"stored food": {
    "text": "food put by at home", "thing": "larder", "state": "stock", "range": [0, 1], "best": 1,
    "believed": 0, "weight": 0.5, "lines": [0.5],
    "helps": [{"verb": "store", "if": {"carrying": True}},
              {"verb": "gather", "if": {"carrying": False}}]}}}


class ToyWorld:
    def __init__(self, actors=("ada",), physics=None):
        self.physics = physics or World()
        self.bodies = {a: Body() for a in actors}
        self.doing = {a: None for a in actors}      # the action being carried out
        self.events = {a: [] for a in actors}       # to deliver with the next observation
        self.did = {a: "wait" for a in actors}      # what the body did last minute
        self.in_view = {a: [] for a in actors}

    @property
    def tick(self):
        return self.physics.t

    def place(self, name):
        """For experiments."""
        return self.physics.place(name)

    @property
    def has_larder(self):
        return any(p.kind == "larder" for p in self.physics.places)

    @property
    def verbs(self):
        return LARDER_VERBS if self.has_larder else VERBS

    @staticmethod
    def looks(place):
        """The kind of thing a place appears to be."""
        return "stocked larder" if place.stock > 0.05 else place.kind

    # ---- the contract

    def manifest(self):
        need = lambda text, **more: {"range": [0, 1], "best": 1, "text": text, **more}
        return {
            "contract": VERSION, "tick_seconds": 86400 // DAY,
            "supports": {"step": True, "snapshot": True, "realtime": False},
            "body": {"food": need("how well fed"), "rest": need("how rested"),
                     "warmth": need("how warm"), "health": need("death at 0", vital=True)},
            "verbs": self.verbs,
            "area": [self.physics.size, self.physics.size]}

    def observe(self):
        """What each living actor senses now. Changes nothing."""
        return {a: self._observe(a) for a, b in self.bodies.items() if b.alive}

    def _observe(self, a):
        body = self.bodies[a]
        x, y = body.pos
        things, can = [], [{"verb": "go_to", "target": "any"}, {"verb": "wait", "target": None}]
        senses = {"dark": self.physics.is_night(), "position": [x, y]}
        if self.has_larder:
            senses["carrying"] = body.load > 0
        for name, (_, pos) in self.physics.percept(body)["seen"].items():
            place = self.physics.place(name)
            kind = self.looks(place)
            away = max(abs(pos[0] - x), abs(pos[1] - y))
            things.append({"id": name, "kind": kind, "minutes_away": away,
                           "position": list(pos)})
            if place.kind == "larder":
                things[-1]["state"] = {"stock": place.stock / LARDER}
            if away == 0:
                can += [{"verb": v, "target": name, "minutes": self.verbs[v]["minutes"]}
                        for v in self.verbs if kind in self.verbs[v].get("on", ())
                        and (v != "store" or body.load > 0)]
        return {"tick": self.physics.t, "body": body.needs(),
                "senses": senses,
                "things": things, "affordances": can, "events": list(self.events[a])}

    def step(self, commands):
        """Advance one tick. `commands` maps each actor to a list of commands."""
        living = [a for a, b in self.bodies.items() if b.alive]
        before = {a: self.bodies[a].health for a in living}
        for a in living:
            self.events[a] = []
            for c in commands.get(a, ()):
                self._command(a, c)
        moves = {a: self._minute(a) for a in living}
        self.did = {**self.did, **{a: moves[a][0] for a in living}}
        self.physics.step(self.bodies, moves)
        for a in living:
            self._after(a, before[a])

    # ---- carrying out actions

    def _tell(self, a, type, text, **more):
        self.events[a].append({"type": type, "text": text, **more})

    def _stop(self, a, ending, text):
        self._tell(a, ending, text, action=self.doing[a]["id"])
        self.doing[a] = None

    def _command(self, a, c):
        if "cancel" in c:
            if self.doing[a] and self.doing[a]["id"] == c["cancel"]:
                self._stop(a, "action_interrupted", "you stopped")
            return
        body, verb, job = self.bodies[a], c.get("do"), {"id": c["id"], "do": c.get("do")}
        ok = verb in self.verbs
        if ok and verb == "go_to":
            if c.get("position") is not None:
                goal = tuple(c["position"])
                ok = len(goal) == 2 and all(isinstance(v, int) and 0 <= v < self.physics.size
                                            for v in goal)
            else:
                ok = c.get("target") in {p.name for p in self.physics.places}
                goal = self.physics.place(c["target"]).pos if ok else None
            job["goal"] = goal
        elif ok:
            here = self.physics.place_at(body.pos)
            ok = verb == "wait" or (here is not None and self.looks(here) in self.verbs[verb]["on"]
                                    and c.get("target") == here.name
                                    and (verb != "store" or body.load > 0))
            job["left"] = self.verbs[verb]["minutes"]
        if not ok:
            self._tell(a, "action_rejected", "you cannot do that here", action=c["id"])
            return
        if self.doing[a]:
            self._stop(a, "action_interrupted", "you turned to something else")
        self.doing[a] = job
        self._tell(a, "action_started", f"you began to {verb.replace('_', ' ')}", action=c["id"])

    def _minute(self, a):
        """This minute's share of the current action, in world.py's terms."""
        job, pos = self.doing[a], self.bodies[a].pos
        if job is None or job["do"] == "go_to" and job["goal"] == pos:
            return ("wait",)
        if job["do"] == "go_to":
            sign = lambda v: (v > 0) - (v < 0)
            return ("move", (sign(job["goal"][0] - pos[0]), sign(job["goal"][1] - pos[1])))
        job["left"] -= 1
        return (job["do"],)

    def _after(self, a, health_before):
        body, job = self.bodies[a], self.doing[a]
        if job and job["do"] == "go_to" and body.pos == job["goal"]:
            self._stop(a, "action_done", "you arrived")
        elif job and job.get("left") == 0:
            self._stop(a, "action_done", "you finished")
        if body.health < health_before:
            self._tell(a, "hurt", "something hurt you")
        now = list(self.physics.percept(body)["seen"])
        for type, new, old in (("appeared", now, self.in_view[a]),
                               ("vanished", self.in_view[a], now)):
            for thing in new:
                if thing not in old:
                    self._tell(a, type, f"{thing} {'came into' if new is now else 'left'} view",
                               thing=thing)
        self.in_view[a] = now

    # ---- snapshots: tuples come back as lists, so load() restores them

    def save(self):
        return {"physics": asdict(self.physics),
                "bodies": {a: asdict(b) for a, b in self.bodies.items()},
                "doing": self.doing, "events": self.events, "did": self.did,
                "in_view": self.in_view}

    @classmethod
    def load(cls, data):
        spot = lambda d: {**d, "pos": tuple(d["pos"])}
        p = data["physics"]
        new = cls((), World(**{**p, "places": [Place(**spot(x)) for x in p["places"]]}))
        new.bodies = {a: Body(**spot(b)) for a, b in data["bodies"].items()}
        new.doing = {a: {**j, "goal": tuple(j["goal"])} if j and "goal" in j else j
                     for a, j in data["doing"].items()}
        new.events, new.did, new.in_view = data["events"], data["did"], data["in_view"]
        return new
