"""The mind: modules that read last tick's state and publish updates.

Modules never call each other. Each public field has exactly one owner, so a
module can be removed or swapped without touching the others.

Nothing here knows which world it is in. Needs and actions come from the
manifest the world sends at the start (see CONTRACT.md).
"""
import math
from collections import defaultdict
from types import MappingProxyType

WANDER = "explore"      # the one option that is not a known thing


class Nature:
    """What this creature is born with: the world's manifest plus its temperament.

    Temperament (all optional): "weights" says how much each need matters, and
    "coarse" where the lines between fine, low and very low are drawn.
    """

    def __init__(self, manifest, temperament=None):
        t = temperament or {}
        self.manifest, self.temperament = manifest, t
        self.body, self.verbs = manifest["body"], manifest["verbs"]
        self.vital = [k for k, b in self.body.items() if b.get("vital")]
        self.weight = {k: t.get("weights", {}).get(k, 2.0 if k in self.vital else 1.0)
                       for k in self.body}
        self.coarse = {k: t.get("coarse", {}).get(k, (.25, .6))
                       for k in self.body if k not in self.vital}
        # Minutes that pass in one tick. A whole number stays one, to keep records tidy.
        minutes = manifest["tick_seconds"] / 60
        self.tick_minutes = int(minutes) if minutes == int(minutes) else minutes
        self.area = manifest.get("area")
        self.can_wander = bool(self.area) or "wander" in self.verbs
        self.served = {n for v in self.verbs.values() for n in v.get("serves", ())}

    def ticks(self, minutes):
        """How many ticks something of this length takes; at least one."""
        return max(1, math.ceil(minutes / self.tick_minutes - 1e-9))

    def deficits(self, body):
        """How far each signal is from its best, as a share of the worst case."""
        out = {}
        for k, b in self.body.items():
            low, high = b["range"]
            out[k] = abs(b["best"] - body[k]) / max(b["best"] - low, high - b["best"])
        return out

    def discomfort(self, deficit):
        """Squared distance from the set points: big deficits hurt far more."""
        return sum(self.weight[k] * d ** 2 for k, d in deficit.items())

    def uses(self, kind):
        return [v for v, d in self.verbs.items() if kind in d.get("on", ())]

    def serves(self, kind):
        return [n for v in self.uses(kind) for n in self.verbs[v].get("serves", ())]


def minutes_to(thing, percept):
    """Distance to a remembered thing: from positions if the world has them."""
    if thing["pos"] is None or percept["pos"] is None:
        return thing["minutes"]
    return max(abs(a - b) for a, b in zip(thing["pos"], percept["pos"]))


class Module:
    name = "module"
    every = 1           # step on every nth tick

    def step(self, state, percept, rng):
        return {}


class Interoception(Module):
    """Feels the body. Publishes deficits, discomfort and reward."""
    name = "interoception"

    def step(self, state, percept, rng):
        deficit = percept["deficit"]
        now = percept["nature"].discomfort(deficit)
        return {
            "deficit": deficit,
            "discomfort": now,
            "reward": state.get("discomfort", now) - now,
            # Only being hurt is pain. A need that runs down by itself is not.
            "pain": float(any(e["type"] == "hurt" for e in percept["events"])),
        }


class PlaceMap(Module):
    """Remembers where things are once seen. A stand-in for stage 3 memory."""
    name = "place_map"

    def __init__(self):
        self.known = {}

    def step(self, state, percept, rng):
        nature = percept["nature"]
        for name, thing in percept["seen"].items():
            if nature.uses(thing["kind"]):          # only what it could use is an option
                self.known[name] = thing
        fresh = {"known": dict(self.known), "can_wander": nature.can_wander}
        d = state.get("deficit")
        if d is None:
            return {**fresh, "situation": None}
        levels = tuple(sum(d[k] >= line for line in lines)
                       for k, lines in nature.coarse.items())
        return {**fresh, "situation": levels + percept["setting"] + (percept["here"],)}


def options(state):
    return [WANDER] * state.get("can_wander", True) + sorted(state.get("known", {}))


class Reflex(Module):
    """STAGE 1. Innate pulls: each need draws towards the kinds of thing that serve it.

    It knows what KIND of thing helps, never which particular one is better.
    """
    name = "reflex"

    def step(self, state, percept, rng):
        d = state.get("deficit")
        if d is None:
            return {}
        nature = percept["nature"]
        bids = {WANDER: 0.25}
        known = state.get("known", {})
        for name, thing in known.items():
            pull = max([d[n] for n in nature.serves(thing["kind"])], default=0.0)
            bids[name] = pull - 0.01 * minutes_to(thing, percept)
        served = {n for thing in known.values() for n in nature.serves(thing["kind"])}
        for need in d:
            if need in nature.served and need not in served:    # go and find something
                bids[WANDER] = max(bids[WANDER], d[need])
        if state["pain"] > 0 and percept["here"] in bids:
            bids[percept["here"]] -= 0.3          # flinch away from what hurts
        return {"reflex_bids": bids}


class ValueLearner(Module):
    """STAGE 2. Learns from prediction error what each choice is worth.

    Reward is the reduction in discomfort, so value comes from the body.
    `gamma` is how much a reward keeps of its worth per minute of waiting.
    """
    name = "value"

    def __init__(self, rate=0.15, gamma=0.998):
        self.rate, self.gamma = rate, gamma
        self.q = defaultdict(float)
        self.last_error = 0.0

    def step(self, state, percept, rng):
        opts = options(state)
        done = state.get("episode")
        if done is not None:
            s, a, rewards, s2 = done
            g, gamma = 0.0, self.gamma ** percept["nature"].tick_minutes
            for r in reversed(rewards):
                g = r + gamma * g
            future = max((self.q[s2, o] for o in opts), default=0.0)
            self.last_error = (g + gamma ** len(rewards) * future
                               - self.q[s, a])
            self.q[s, a] += self.rate * self.last_error
        s = state.get("situation")
        if s is None:
            return {}
        return {"value_bids": {o: self.q[s, o] for o in opts},
                "prediction_error": self.last_error}


class Habit(Module):
    """STAGE 2. Repetition alone strengthens a response. It never sees reward.

    Wandering is excluded: its target is random, so no response is repeated.
    """
    name = "habit"

    def __init__(self, rate=0.03):
        self.rate = rate
        self.h = defaultdict(float)

    def step(self, state, percept, rng):
        opts = options(state)
        done = state.get("episode")
        if done is not None:
            s, a, _, _ = done
            for o in opts if a != WANDER else ():
                self.h[s, o] += self.rate * ((o == a) - self.h[s, o])
        s = state.get("situation")
        if s is None:
            return {}
        return {"habit_bids": {o: self.h[s, o] for o in opts}}


class Executive(Module):
    """Holds one intention at a time and turns it into actions.

    An errand is: go to the thing, then use it. The world carries out each
    action and reports how it ended.
    """
    name = "executive"
    GAIN = {"reflex_bids": 1.0, "value_bids": 4.0, "habit_bids": 0.5,
            "plan_bids": 1.0}

    def __init__(self, temperature=0.08):
        self.temperature = temperature
        self.current = None      # (option, situation when chosen)
        self.rewards = []
        self.verb = None         # what to do on arrival
        self.using = False       # arrived, and doing it
        self.action = None       # id of the action the world is carrying out
        self.actions = 0
        self.decisions = 0
        self.doubt = 0.0         # 1 when the two best options are equally likely

    def choose(self, state, rng):
        opts = options(state)
        total = {o: sum(g * state.get(f, {}).get(o, 0.0)
                        for f, g in self.GAIN.items()) for o in opts}
        top = max(total.values())
        w = [math.exp((total[o] - top) / self.temperature) for o in opts]
        best = sorted(w, reverse=True)
        self.doubt = best[1] / best[0] if len(best) > 1 else 0.0
        self.decisions += 1
        return rng.choices(opts, w)[0]

    def step(self, state, percept, rng):
        episode, commands = None, []
        if self.current is not None:
            self.rewards.append(state.get("reward", 0.0))
            ended = next((e["type"] for e in percept["events"]
                          if e.get("action") == self.action
                          and e["type"] != "action_started"), None)
            if ended == "action_done" and not self.using:
                commands = self.use(percept)
                over = not commands                 # nothing to do here after all
            else:
                over = ended or self.using and state.get("pain", 0) > 0
            if over:
                episode = (self.current[1], self.current[0],
                           self.rewards, state["situation"])
                self.current = None
        if self.current is None and not commands:
            if state.get("situation") is None or not options(state):
                return {"commands": [], "intention": None, "episode": episode}
            commands = self.begin(self.choose(state, rng), state, percept, rng)
        return {"commands": commands, "episode": episode,
                "intention": self.current[0], "decision": self.decisions,
                "doubt": self.doubt}

    def begin(self, choice, state, percept, rng):
        nature = percept["nature"]
        self.current, self.rewards, self.using = (choice, state["situation"]), [], False
        if choice != WANDER:
            thing, d = state["known"][choice], state["deficit"]
            self.verb = max(nature.uses(thing["kind"]), key=lambda v: max(
                [d[n] for n in nature.verbs[v].get("serves", ())], default=0.0))
            if minutes_to(thing, percept) > 0:
                return self.command("go_to", target=choice)
        elif nature.area:
            spot = [rng.randrange(n) for n in nature.area]
            self.verb = "wait"
            if tuple(spot) != percept["pos"]:
                return self.command("go_to", position=spot)
        else:                                       # the world knows how to wander
            self.verb = "wander"
        return self.use(percept) or self.command(self.verb)

    def use(self, percept):
        """Do what the errand was for, if the world allows it here."""
        target = None if self.current[0] == WANDER else self.current[0]
        if not any(a["verb"] == self.verb and a["target"] == target
                   for a in percept["affordances"]):
            return []
        self.using = True
        return self.command(self.verb, target=target)

    def command(self, verb, **more):
        self.actions += 1
        self.action = f"a{self.actions}"
        return [{"do": verb, "id": self.action, **more}]


MODULES = (Interoception, PlaceMap, Reflex, ValueLearner, Habit, Executive)
ESSENTIAL = {"interoception", "place_map", "executive"}


class Mind:
    def __init__(self, manifest, temperament=None, off=(), extra=()):
        """`extra`: module instances beyond the standard ones."""
        unknown = set(off) - {m.name for m in MODULES} - {m.name for m in extra}
        if unknown:
            raise ValueError(f"unknown modules: {unknown}")
        if set(off) & ESSENTIAL:
            raise ValueError("cannot switch off: %s" % sorted(set(off) & ESSENTIAL))
        self.nature = Nature(manifest, temperament)
        self.modules = [m() for m in MODULES if m.name not in off]
        self.modules += [m for m in extra if m.name not in off]
        self.state = {}

    def module(self, name):
        return next((m for m in self.modules if m.name == name), None)

    def sense(self, observation, answers):
        """The observation as the modules see it."""
        senses = observation["senses"]
        spot = senses.get("position")
        seen = {t["id"]: {"kind": t["kind"], "minutes": t["minutes_away"],
                          "pos": tuple(t["position"]) if "position" in t else None}
                for t in observation["things"]}
        return {
            "nature": self.nature, "body": observation["body"],
            "deficit": self.nature.deficits(observation["body"]),
            "senses": senses, "pos": tuple(spot) if spot is not None else None,
            # Yes/no and named senses describe a situation; numbers do not.
            "setting": tuple(v for _, v in sorted(senses.items()) if isinstance(v, (bool, str))),
            "seen": seen, "here": next((n for n, t in seen.items() if not t["minutes"]), None),
            "affordances": observation["affordances"], "events": observation["events"],
            "answers": answers}

    def tick(self, observation, rng, answers=()):
        """Returns (commands for the world, thoughts to be answered later)."""
        percept, t = self.sense(observation, answers), observation["tick"]
        frozen = MappingProxyType(self.state)
        merged, owner, thoughts = dict(self.state), {}, []
        for m in self.modules:
            if t % m.every:
                continue
            fresh = m.step(frozen, percept, rng)
            thoughts += fresh.pop("thoughts", ())       # any module may ask for one
            for k, v in fresh.items():
                if k in owner:
                    raise RuntimeError(f"{k} written by {owner[k]} and {m.name}")
                owner[k] = m.name
                merged[k] = v
        self.state = merged
        return merged["commands"], thoughts
