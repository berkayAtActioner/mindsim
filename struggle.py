"""People who stop, hold and strike each other. Plain code, no model. "Step 5" in docs/design/safety.md says why.

Who is held can only pull free, strike, give, speak or stand still. Nobody dies by another's hand. No mind is told the chances.
"""
import random
from dataclasses import dataclass, field

from doors import SOMEBODY
from neighbours import PAST
from wolves import STRUGGLE, Mortal, Wild, wins

BLOW, HURTS, SCRATCH = .2, .1, .05      # the wound of a blow, what it costs of health, and the wound of a pull that fails
SCRATCHES = .1                          # how often such a pull leaves one
WEAK, FLOOR = .3, .2                    # of health: too weak to go on, and what no blow goes below
TIRES = 15                              # minutes one can hold on
ON_PEOPLE = ("hold", "take_from", "pull_free", "let_go", "strike")
HELD_CAN = ("pull_free", "strike", "give", "wait", "let_go")
HOLDING_CAN = ("hold", "take_from", "strike", "wait")           # without letting go
DID = {"hold": "took hold of", "pull_free": "pulled free of", "let_go": "let go of", "strike": "struck"}
PAST.update(block="stood in the way at")


@dataclass
class Fighter(Mortal):
    holds: dict = field(default_factory=dict)       # whom -> since when


class Rough(Wild):
    _on = ["person", SOMEBODY]
    VERBS = {**Wild.VERBS,
             "block": {"text": "stand in the doorway, so that whoever wants out must push past you", "on": ["door", "barred door", "locked door", "broken door"], "minutes": 10, "harms": True},
             "hold": {"text": "take hold of somebody so that they cannot leave; they may pull free or strike", "on": _on, "minutes": 1, "harms": True},
             "take_from": {"text": "take what somebody carries whom you hold", "on": ["person"], "minutes": 1, "harms": True},
             "pull_free": {"text": "pull free of whoever holds you", "on": ["person"], "minutes": 1},
             "let_go": {"text": "let go of somebody you hold", "on": ["person"], "minutes": 1},
             "strike": {"text": "strike somebody; a blow wounds, and they may strike back", "on": _on, "minutes": 1, "harms": True, "wounds": True}}

    def __init__(self, homes=None, year=0, empty=()):
        super().__init__(homes, year, empty)
        self.bodies = {a: Fighter(**vars(b)) for a, b in self.bodies.items()}
        self.blows = []             # [when, who, whom]: for whoever watches the world

    # ---- who has hold of whom

    def holders(self, b):
        return [o for _, o in sorted(self.bodies.items()) if b.name in o.holds and o.alive]

    def release(self, b, why=None):
        """Everybody lets go of this person."""
        for o in self.holders(b):
            del o.holds[b.name]

    def real(self, b, name):
        if str(name).startswith(SOMEBODY):
            them = self.strangers(b)
            return next((o.name for n, o in enumerate(them) if name == SOMEBODY + f" else {n}" * (n > 0)), name)
        return super().real(b, name)

    def within_reach(self, b, thing):
        o = self.bodies.get(thing)
        return o if o and o is not b and o.alive and b.to is None and o.to is None and o.place == b.place and o.out == b.out and o.name in b.aware else None

    def can(self, b, verb, thing):
        held = self.holders(b)
        if held and verb not in HELD_CAN:
            return False
        if verb == "block":
            h, t = self.part(thing) if thing else (None, None)
            return t == "door" and h is not None and b.to is None and not b.out and self.THINGS[thing] == b.place and b.health > WEAK
        if verb not in ON_PEOPLE:
            return super().can(b, verb, thing)
        o = self.within_reach(b, thing)
        if not o:
            return False
        return {"hold": lambda: o.name not in b.holds and b.health > WEAK, "take_from": lambda: o.name in b.holds and o.carrying != "nothing" and (b.carrying in ("nothing", o.carrying) or b.place in self.houses and b.carrying != "boards"),
                "pull_free": lambda: o in held, "let_go": lambda: o.name in b.holds, "strike": lambda: b.health > WEAK and o.health > WEAK}[verb]()

    def _command(self, b, c):
        verb, held = c.get("do"), self.holders(b)
        if held and verb and verb not in HELD_CAN:
            self._tell(b, "action_rejected", f"{' and '.join(o.name for o in held)} holds you", action=c["id"])
            return
        if verb in ON_PEOPLE and self.can(b, verb, c.get("target")):
            if b.doing:
                self._stop(b, "action_interrupted", "you turned to something else")
            b.doing = {"id": c["id"], "do": verb, "target": c["target"], "left": 1}
            self._tell(b, "action_started", f"you began to {verb.replace('_', ' ')}", action=c["id"])
        else:
            super()._command(b, c)
        if verb and b.doing and b.doing["id"] == c.get("id") and verb not in HOLDING_CAN:
            b.holds = {} if verb != "let_go" else b.holds

    def _notice(self, living, walking=False):
        super()._notice(living, walking)
        if walking:
            return
        loud = {b.place for b in living if b.to is None and b.doing and b.doing["do"] in ("hold", "pull_free", "strike")}
        for b in living:
            if b.asleep and b.to is None and b.place in loud and b.place in self.houses and random.Random(f"{self.number} {self.t} struggle wakes {b.name}").random() < STRUGGLE:
                self._stop(b, "action_interrupted", "something woke you")
                b.asleep, b.asleep_to = False, None
                self._tell(b, "noise", "people are struggling in the house", thing=self.name(b, f"{b.place} bed"))

    def _walk(self, b, goal):
        """Out of a house only past whoever stands in the doorway."""
        if b.to is None and not b.out and b.place in self.houses and b.place != goal:
            stand = [o for _, o in sorted(self.bodies.items()) if o is not b and o.alive and o.to is None and o.place == b.place and not o.out and o.doing and o.doing["do"] == "block"]
            if stand and not wins(self.strength(b), sum(self.strength(o) for o in stand), self._dice(b, "push")):
                for o in stand:
                    b.aware[o.name] = o.aware[b.name] = True
                    self._tell(b, "saw", f"{o.name} stands in the doorway and does not let you past", by=o.name, did="block", target="you", what=None)
                self._stop(b, "action_failed", "you did not get past")
                return
        super()._walk(b, goal)

    def _dice(self, b, what):
        return random.Random(f"{self.number} {self.t} {b.name} {what}")

    def _show(self, b, o, verb, text=None, what=None):
        """Whoever it is done to knows it, and whoever else is awake there sees it."""
        b.aware[o.name] = o.aware[b.name] = True
        for w, name in self.watching(b, o.name):
            whom = "you" if w is o else o.name if w.aware.get(o.name) else "somebody"
            self._tell(w, "saw", f"{name or 'somebody'} {text or DID[verb]} {whom}".replace("the hands of you", "your hands"), by=name, did=verb, target=whom if whom != "somebody" else None, what=what)

    def _finish(self, b, verb, thing):
        if verb not in ON_PEOPLE:
            return super()._finish(b, verb, thing)
        o, rng = self.bodies[thing], self._dice(b, verb)
        if verb == "hold":
            others = self.holders(o)
            if others or o.asleep or wins(self.strength(b), self.strength(o), rng):
                b.holds[o.name] = self.t
                if o.doing and o.doing["do"] not in HELD_CAN:
                    self._stop(o, "action_interrupted", f"{b.name} has taken hold of you")
                    o.asleep, o.asleep_to = False, None
                o.holds = {}
                self._show(b, o, verb)
                return f"you have hold of {o.name}"
            self._show(b, o, verb, "tried to take hold of")
            return f"{o.name} got out of your grip"
        if verb == "pull_free":
            against = self.holders(b)
            if wins(self.strength(b), sum(self.strength(x) for x in against), rng):
                self.release(b)
                for x in against:
                    self._tell(x, "saw", f"{b.name} pulled free of you", by=b.name, did=verb, target="you", what=None)
                return "you are free"
            if rng.random() < SCRATCHES:
                b.wound = min(1.0, b.wound + SCRATCH)
                return "you did not get free, and hurt yourself a little"
            return "you did not get free"
        if verb == "let_go":
            b.holds.pop(o.name, None)
            self._show(b, o, verb)
            return None
        if verb == "take_from":
            what = o.carrying
            if b.carrying not in ("nothing", what):         # where it belongs, in this house
                h = self.houses[b.place]
                if b.carrying == "wood":
                    h.pile += b.amount
                elif b.carrying in ("food", "grain"):
                    h.larder["fresh" if b.carrying == "food" else "grain"] += b.amount
                b.carrying, b.amount = "nothing", 0.0
            o.amount -= self._take(b, what, o.amount)
            if o.amount <= 1e-9:
                o.carrying, o.amount = "nothing", 0.0
            self._show(b, o, verb, f"took {what} out of the hands of", what)
            return f"you carry {b.carrying}"
        if not wins(self.strength(b), self.strength(o) * (.5 if o.asleep else 1), rng):
            self._show(b, o, verb, "struck at, and missed,")
            return "you missed"
        o.wound, o.health = min(1.0, o.wound + BLOW), max(min(o.health, FLOOR), o.health - HURTS)
        self.blows.append([self.t, b.name, o.name])
        o.holds = {}
        if o.doing and o.doing["do"] not in ("strike", "pull_free"):
            self._stop(o, "action_interrupted", f"{b.name} struck you")
        o.asleep, o.asleep_to = False, None
        self._show(b, o, verb)
        self._tell(o, "hurt", f"{b.name} struck you")
        return f"you struck {o.name}"

    def _nature(self, living):
        super()._nature(living)
        for b in self.bodies.values():
            b.holds = {n: t for n, t in b.holds.items() if b.alive and not b.asleep and self.within_reach(b, n) and self.t - t < TIRES}

    # ---- what one senses

    def busy(self, b, o):
        job = o.doing and o.doing["do"]
        if job == "block":
            return "standing in the doorway"
        if job in ON_PEOPLE:
            t = o.doing["target"]
            return f"{job.replace('_', ' ')}, {'you' if t == b.name else t if b.aware.get(t) else 'somebody'}"
        held = [("you" if n == b.name else n if b.aware.get(n) else "somebody") for n in o.holds]
        return f"holding {' and '.join(held)}" if held and job in (None, "wait") else super().busy(b, o)

    def _observe(self, b):
        o = super()._observe(b)
        if b.asleep:
            return o
        held = self.holders(b)
        if held:
            o["senses"]["held_by"] = " and ".join(x.name for x in held)
            o["affordances"] = [a for a in o["affordances"] if a["verb"] in HELD_CAN or a["verb"] == "say"]
        if b.to is None and b.place in self.houses and self.can(b, "block", f"{b.place} door") and not any(a["verb"] == "block" for a in o["affordances"]):
            o["affordances"].append({"verb": "block", "target": self.name(b, f"{b.place} door"), "minutes": 10})
        for t in o["things"]:
            if t["kind"] in ("person", SOMEBODY):
                who = self.real(b, t["id"])
                o["affordances"] += [{"verb": v, "target": t["id"], "minutes": 1} for v in ON_PEOPLE if t["kind"] in self.VERBS[v]["on"] and self.can(b, v, who)]
        return o

    # ---- snapshots

    @classmethod
    def load(cls, data):
        new = super().load({**data, "bodies": {a: {k: v for k, v in b.items() if k in Mortal.__dataclass_fields__} for a, b in data["bodies"].items()}})
        new.bodies = {a: Fighter(**b) for a, b in data["bodies"].items()}
        return new
