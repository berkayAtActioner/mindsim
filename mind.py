"""The mind: modules that read last tick's state and publish updates.

Modules never call each other. Each public field has exactly one owner, so a
module can be removed or swapped without touching the others.

Nothing here knows which world it is in. Needs and actions come from the
manifest the world sends at the start (see CONTRACT.md).
"""
import math
from collections import defaultdict
from types import MappingProxyType

WANDER = "explore"      # options that are not a known thing
IDLE = "stay"           # only for a mind with Curiosity, in a world where one can wait
PERSON = "person"       # the kind of a thing that is somebody; never remembered like a place


class Concern:
    """Something that matters to the actor: how it should be and what helps.

    A bodily need is a concern whose state the body reports. Any other concern
    comes from the actor's profile and is about a `state` of some `thing` in the
    world. The actor goes by what it last saw there, or at first by what it
    `believed`, so it can be wrong.

    `helps` lists the acts known to help, each with an optional condition on the
    senses and on the kinds of thing: {"verb": "store", "if": {"carrying": True},
    "on": ["larder"]}, or "unless" for what must not hold. For bodily needs the
    world's manifest says which acts help.
    """

    def __init__(self, name, range, best, weight, text="", vital=False, lines=(.25, .6),
                 thing=None, state=None, believed=None, helps=()):
        self.name, self.text, self.vital = name, text, vital
        self.range = range
        self.best, self.worst = best, max(best - range[0], range[1] - best)
        self.weight, self.lines, self.helps = weight, lines, helps
        self.thing, self.state = thing, state
        self.believed = best if believed is None else believed

    def deficit(self, value):
        """How far from its best, as a share of the worst case.

        A store can hold more than its range says. That is plenty, not a lack.
        """
        return abs(self.best - min(max(value, self.range[0]), self.range[1])) / self.worst

    def urge(self, deficit):
        """How strongly it draws. What matters little never pulls like hunger."""
        return min(1, self.weight) * deficit


class Nature:
    """What this actor is like: the world's manifest plus its temperament.

    Temperament (all optional): "weights" says how much each need matters,
    "coarse" where the lines between fine, low and very low are drawn, and
    "concerns" what matters to it beyond its body (see Concern), "skills" and
    "goals" what it can do and is out to do (see goals.py), "knows" the
    things it knew before its life here starts (name -> kind), and "believes" what
    it had come to expect of them ([place, concern, times it helped, times not]).
    """

    def __init__(self, manifest, temperament=None):
        t = temperament or {}
        self.manifest, self.temperament = manifest, t
        self.body, self.verbs = manifest["body"], manifest["verbs"]
        self.vital = [k for k, b in self.body.items() if b.get("vital")]
        self.concerns = {k: Concern(
            k, b["range"], b["best"], text=b.get("text", ""), vital=k in self.vital,
            weight=t.get("weights", {}).get(k, 2.0 if k in self.vital else 1.0),
            lines=t.get("coarse", {}).get(k, (.25, .6))) for k, b in self.body.items()}
        self.beyond = {k: Concern(k, **c) for k, c in t.get("concerns", {}).items()}
        if set(self.beyond) & set(self.body):
            raise ValueError("a concern has the name of a bodily need")
        self.concerns.update(self.beyond)
        self.weight = {k: c.weight for k, c in self.concerns.items()}
        self.coarse = {k: c.lines for k, c in self.concerns.items() if not c.vital}
        # Minutes that pass in one tick. A whole number stays one, to keep records tidy.
        minutes = manifest["tick_seconds"] / 60
        self.tick_minutes = int(minutes) if minutes == int(minutes) else minutes
        self.area = manifest.get("area")
        self.can_wander = bool(self.area) or "wander" in self.verbs
        self.served = {n for v in self.verbs.values() for n in v.get("serves", ())} | {
            k for k, c in self.beyond.items() if any(h["verb"] in self.verbs for h in c.helps)}

        # What a kind of thing serves depends only on these senses, so it is worked out once.
        self.matter = sorted({s for c in self.beyond.values() for h in c.helps
                              for part in ("if", "unless") for s in h.get(part, ())})
        self.known_serves = {}
        self.used = {}              # kind -> what can be done with it
        self.fed = None

    def ticks(self, minutes):
        """How many ticks something of this length takes; at least one."""
        return max(1, math.ceil(minutes / self.tick_minutes - 1e-9))

    def deficits(self, body):
        """How far each bodily need is from its best, as a share of the worst case."""
        return {k: self.concerns[k].deficit(body[k]) for k in self.body}

    def other_deficits(self, seen, known):
        """The same for concerns beyond the body, from what is seen or remembered."""
        out = {}
        for k, c in self.beyond.items():
            thing = seen.get(c.thing) or known.get(c.thing) or {}
            out[k] = c.deficit(thing.get("state", {}).get(c.state, c.believed))
        return out

    def urges(self, deficit):
        return {k: self.concerns[k].urge(d) for k, d in deficit.items()}

    def discomfort(self, deficit):
        """Squared distance from the set points: big deficits hurt far more."""
        return sum(self.weight[k] * d ** 2 for k, d in deficit.items())

    def uses(self, kind):
        if kind not in self.used:           # asked some hundred times a minute, and the world's acts do not change
            self.used[kind] = [v for v, d in self.verbs.items() if kind in d.get("on", ())]
        return list(self.used[kind])

    def helped_by(self, verb, senses=None, kind=None):
        """Concerns this act helps right now. Without `senses`, only bodily needs."""
        body = list(self.verbs[verb].get("serves", ()))
        if senses is None:
            return body
        return body + [k for k, c in self.beyond.items() if any(
            h["verb"] == verb and (kind is None or kind in h.get("on", [kind])) and all(
            senses.get(s) == x for s, x in h.get("if", {}).items())
            and all(senses.get(s) not in x for s, x in h.get("unless", {}).items())
            for h in c.helps)]

    def serves(self, kind, senses=None):
        key = kind, senses is None or tuple(senses.get(s) for s in self.matter)
        if key not in self.known_serves:
            self.known_serves[key] = [n for v in self.uses(kind)
                                      for n in self.helped_by(v, senses, kind)]
        return self.known_serves[key]


    def drops(self, verb, kind, senses):
        """Would this act fill the hands with something else than what they hold?"""
        takes = self.verbs[verb].get("takes", {}).get(kind)
        return takes is not None and senses.get("carrying", takes) not in (takes, "nothing")

    def will_do(self, loads):
        """Everything that will do where one of these is wanted: grain, where it is food."""
        return sorted({*loads, *(x for x, of in self.manifest.get("counts_as", {}).items() if of in loads)})

    own_use = False     # what is in hand is worth what it can do for one's own things (older lives: for anybody's)

    exact = False       # promises begin when they are meant to, one's own work keeps them, and memories have an age (`exact` in village.py)
    says_which = False  # out of a store that holds several things one names what one wants (goals.py, talk.py)
    sees_through = False # what one has just said one does outweighs small needs, and one knows what kept one from it (`sees_through` in village.py)
    shares = False      # wood that went into a shared fire is no loss, and an evening together has a length (`shares` in village.py)
    by_state = False    # what it costs to be somewhere is remembered with the state the place was in, such as a fire that burned (comfort.py)
    speaks_up = False   # to know no way any more is a reason to think, and meeting somebody brings it to mind (`speaks_up` in village.py)
    resourceful = False # what gives the same is as good, and what was gone is looked at again (goals.py)
    invited = False     # by leave one may be beside what one may not use up, sparing it gives way to need, and "I'll go" makes one go (`invited` in village.py)
    by_way = False      # a need passes its urgency on to a store that would meet it once filled (older lives: it does not)

    def feeds(self):
        """Bodily need -> the concerns for a store of one's own that would meet it, once there is something in it: food put by, for hunger."""
        if self.fed is None:
            meets = lambda need, kind: any(need in self.helped_by(v) for v in self.uses(kind))
            kinds = {k: {x for h in c.helps for x in h.get("on", ()) if h.get("if", {}).get("carrying")} for k, c in self.beyond.items()}
            self.fed = {n: [k for k, on in kinds.items() if any(meets(n, x) for x in on) and not all(meets(n, x) for x in on)] for n in self.body}
        return self.fed

    def pulls(self, kind, urges, senses, lost=0.0):
        """How strongly each act on this kind of thing draws. `lost` is what dropping the load costs."""
        return {v: max([urges[n] for n in self.helped_by(v, senses, kind)], default=0.0)
                - (lost if self.drops(v, kind, senses) else 0.0) for v in self.uses(kind)}


def moved(nature, instead):
    """The same nature with other things in the place of some of one's own (`instead`: old -> new, see agreed.py): in what one cares about, knows how to do and is out to do.
    What belongs to whom stays as it is."""
    t = nature.temperament
    new = Nature(nature.manifest, {**t, **{k: v for k, v in {
        "concerns": {k: {**c, "thing": instead.get(c.get("thing"), c.get("thing"))} for k, c in t.get("concerns", {}).items()},
        "skills": {k: moved_steps(rules, instead) for k, rules in t.get("skills", {}).items()},
        "goals": [moved_goal(g, instead) for g in t.get("goals", ())]}.items() if k in t}})
    new.exact = nature.exact
    new.invited, new.resourceful, new.says_which = nature.invited, nature.resourceful, nature.says_which
    new.sees_through, new.shares, new.speaks_up = nature.sees_through, nature.shares, nature.speaks_up
    new.by_state = nature.by_state
    new.own_use = nature.own_use
    return new


def moved_tests(tests, instead):
    swap = lambda k, x: instead.get(x, x) if k in ("thing", "at") else [x[0], instead.get(x[1], x[1])] if k in ("last", "after") else x
    return [{k: swap(k, x) for k, x in test.items()} for test in tests]


def moved_steps(rules, instead):
    return [{**r, "if": moved_tests(r["if"], instead), "do": [r["do"][0], instead.get(r["do"][1], r["do"][1])]} for r in rules]


def moved_goal(g, instead):
    return {**g, **({"while": moved_tests(g["while"], instead)} if g.get("while") else {}), **({"spare": {instead.get(t, t): x for t, x in g["spare"].items()}} if g.get("spare") else {})}


def by_way_of(nature, state):
    """Bodily need -> the stores that must be filled first, where nothing known that one may use meets the need itself."""
    if not nature.by_way or not state.get("known"):
        return {}
    spared = {t for t, b in state.get("goal_bids", {}).items() if b < 0}        # seed grain could be eaten, but that is not what it is for
    free = [x["kind"] for t, x in state["known"].items() if t not in spared and (t not in state.get("restraint", ()) or t in state.get("let", ()) or t in state.get("beside", ()))]
    met = {n for kind in free for v in nature.uses(kind) for n in nature.helped_by(v)}
    met |= set(state.get("settling", ()))       # it is being decided, or was, to turn to somebody else's (temptation.py)
    return {n: ks for n, ks in nature.feeds().items() if ks and n not in met}


def felt(nature, state, deficit):
    """How strongly each concern draws, less what somebody else has taken on (`left`, see goals.py)."""
    left, urges = state.get("left") or {}, nature.urges(deficit)
    for n, stores in by_way_of(nature, state).items():
        for k in stores:
            urges[k] = max(urges[k], urges[n])
    return {k: u * (1 - left[k]) if k in left else u for k, u in urges.items()} if left else urges


def cost_of_dropping(known, urges, percept, wanted=0.0):
    """What the load is worth: the use it has now, and the minutes to fetch it again.

    Its use is the need it can serve, or how much a goal wants it (`wanted`).
    Minutes count as they do for walking. A load without a use for now, like a
    spare board under a sound roof, is worth nothing.
    """
    nature, load = percept["nature"], percept["senses"].get("carrying")
    if not isinstance(load, str) or load == "nothing":
        return 0.0
    if nature.own_use:          # boards are no use to one whose roof is sound, however worn the neighbour's is
        known_for = lambda c: {known[c.thing]["kind"]} if c.thing in known else set()
    else:
        everything = {t["kind"] for t in known.values()}
        known_for = lambda c: everything
    use = max([wanted] + [urges[k] for k, c in nature.beyond.items() for h in c.helps
                          if h.get("if", {}).get("carrying") == load and any(
                              kind in h.get("on", [kind]) for kind in known_for(c).intersection(
                                  nature.verbs[h["verb"]].get("on", ())))])
    if use <= 0:
        return 0.0
    again = [minutes_to(t, percept, name) + v.get("minutes", 0)
             for name, t in known.items() for v in nature.verbs.values()
             if v.get("takes", {}).get(t["kind"]) == load]
    return use + (0.01 * min(again) if again else 1.0)          # 1.0: there is no more to be had


def minutes_to(thing, percept, name=None):
    """Distance to a remembered thing: from paths or positions if the world has them."""
    if name in percept.get("paths", ()):
        return percept["paths"][name]
    if thing["pos"] is None or percept["pos"] is None:
        return thing["minutes"]
    return max(abs(a - b) for a, b in zip(thing["pos"], percept["pos"]))


class Module:
    name = "module"
    every = 1           # step on every nth tick

    def step(self, state, percept, rng):
        return {}


class Interoception(Module):
    """Feels how each concern is going. Publishes deficits, discomfort and reward."""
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
        if not self.known:
            self.known = {name: {"kind": kind, "minutes": 0, "pos": None}
                          for name, kind in nature.temperament.get("knows", {}).items()}
        self.known = {n: x for n, x in self.known.items() if x["kind"] != PERSON}      # people move
        if ways := percept.get("paths"):            # nor what moves and has no place, such as wolves
            self.known = {n: x for n, x in self.known.items() if n in ways or n in nature.temperament.get("knows", {})}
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
    return ([WANDER] * state.get("can_wander", True) + [IDLE] * state.get("can_idle", False)
            + sorted(n for n, x in state.get("known", {}).items() if x.get("kind") != PERSON or n in state.get("goal_acts", {})))


class Reflex(Module):
    """STAGE 1. The gut's pulls: each concern draws towards the kinds of thing that help it.

    It knows what KIND of thing helps, never which particular one is better.
    """
    name = "reflex"

    def step(self, state, percept, rng):
        d = state.get("deficit")
        if d is None:
            return {}
        nature, senses = percept["nature"], percept["senses"]
        d = felt(nature, state, d)
        bids = {WANDER: 0.25}
        known = state.get("known", {})
        lost = cost_of_dropping(known, d, percept, state.get("load_wanted", 0.0))
        if state.get("spoken_for") and senses.get("carrying") == state["spoken_for"]:
            senses = {**senses, "carrying": "something for somebody"}       # not one's own to use or put away any more
        for name, thing in known.items():
            pull = max(0.0, *nature.pulls(thing["kind"], d, senses, lost).values())
            bids[name] = pull - 0.01 * minutes_to(thing, percept, name)
        served = {n for name, thing in known.items() if name not in state.get("restraint", ()) or name in state.get("let", ()) or name in state.get("beside", ()) for n in nature.serves(thing["kind"], senses)}
        ways = by_way_of(nature, state)
        served |= set(state.get("settling", ())) if nature.by_way else set()
        for need in d:
            if need in nature.served and need not in served and not served.intersection(ways.get(need, ())):    # go and find something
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
            for o in opts if a not in (WANDER, IDLE) else ():
                self.h[s, o] += self.rate * ((o == a) - self.h[s, o])
        s = state.get("situation")
        if s is None:
            return {}
        return {"habit_bids": {o: self.h[s, o] for o in opts}}


class Curiosity(Module):
    """Makes the pull to explore depend on whether exploring turns anything up.

    Reflex has a fixed pull to wander. This takes away what is not earned:
    each stroll that finds nothing new makes the next less appealing, and what
    wandering loses, staying put gains. Things not seen for days draw the actor
    back for a look. Someone who starts out knowing the place starts out with
    little urge to wander. Not in MODULES: pass it as an extra.
    """
    name = "curiosity"

    def __init__(self, pull=0.25, rate=0.2, half_life=5 * 1440):
        self.pull, self.rate, self.half_life = pull, rate, half_life
        self.clock = 0
        self.finds = None           # how often wandering turned up something new, 0 to 1
        self.last = {}              # thing -> when it was last seen
        self.fresh = False          # found something on this stroll

    def step(self, state, percept, rng):
        nature = percept["nature"]
        self.clock += nature.tick_minutes
        if self.finds is None:
            knows = nature.temperament.get("knows", {})
            self.finds = 0.1 if knows else 1.0
            self.last = dict.fromkeys(knows, self.clock)
        self.fresh |= any(n not in self.last for n in percept["seen"])
        for n in percept["seen"]:
            self.last[n] = self.clock
        done = state.get("episode")
        if done is not None:
            if done[1] == WANDER:
                self.finds += self.rate * (self.fresh - self.finds)
            self.fresh = False
        bids = {n: self.pull * (1 - 0.5 ** ((self.clock - self.last.get(n, self.clock))
                                            / self.half_life)) for n in state.get("known", {})}
        lost = self.pull * (1 - self.finds)
        return {"curiosity_bids": {**bids, WANDER: -lost, IDLE: lost}, "finds": self.finds,
                "can_idle": "wait" in nature.verbs}


class Caution(Module):
    """The brake. Learns which places cost health, and holds back from them.

    Other bids pull; this one only pushes away. It pushes as hard as health has
    fallen, so a healthy actor will still risk a little pain. Not in MODULES:
    pass it as an extra.
    """
    name = "caution"

    def __init__(self, learn=0.5, forget=0.1, least=0.001):
        self.learn, self.forget = learn, forget     # pain teaches fast and fades slowly
        self.least = least                          # smallest loss per minute that counts
        self.harm = {}                              # place -> how surely it hurts, 0 to 1
        self.before = None                          # (worst vital deficit, where) last tick
        self.usual = 0.0                            # loss per minute before getting there
        self.hurt = False                           # during this errand

    def step(self, state, percept, rng):
        nature = percept["nature"]
        worst = max((percept["deficit"][k] for k in nature.vital), default=0.0)
        if self.before is not None:
            loss = (worst - self.before[0]) / nature.tick_minutes
            place = state.get("intention")
            if place is not None and place == self.before[1] == percept["here"]:
                # Only loss beyond the usual is blamed on the place: a starving
                # actor loses health everywhere, also in bed.
                self.hurt |= loss - self.usual > self.least
            else:
                self.usual = loss
        self.before = (worst, percept["here"])
        done = state.get("episode")
        if done is not None and done[1] not in (WANDER, IDLE):
            old = self.harm.get(done[1], 0.0)
            self.harm[done[1]] = old + (self.learn * (1 - old) if self.hurt else -self.forget * old)
        if done is not None:
            self.hurt = False
        return {"caution_bids": {p: -h * worst for p, h in self.harm.items()}}


class Beliefs(Module):
    """What the actor has come to expect: does this place help this concern?

    Each belief is two counts, times it helped and times it did not. Older
    evidence counts for less with every new visit and with time, so a run of
    failures overturns a long good history, and an old disappointment is
    checked again some day. Without evidence the actor trusts what it knows of
    that kind of place (`trust` is how much evidence that is worth).

    Not in MODULES: pass it as an extra.
    """
    name = "beliefs"

    PATIENCE = 15               # minutes a bodily need gets to show that something helped

    def __init__(self, trust=0.5, keep=0.7, half_life=1440, least=0.001, matters=0.1):
        self.trust, self.keep, self.half_life = trust, keep, half_life
        self.least = least          # smallest improvement that counts as help
        self.matters = matters      # a need that is nearly met proves nothing
        self.clock = 0
        self.evidence = {}          # (place, concern) -> [helped, did not, when]
        self.before = None          # (deficit, senses) last tick
        self.ended = None           # how an act ended last tick
        self.use = None             # what is being done: verb, place, its kind, deficit, senses
        self.open = {}              # (place, need) -> (deficit then, until when): too early to say

    def expect(self, place, concern):
        """How surely this place helps, from 0 to 1."""
        good, bad, when = self.evidence.get((place, concern), (0.0, 0.0, self.clock))
        fade = 0.5 ** ((self.clock - when) / self.half_life)
        return (good * fade + self.trust) / ((good + bad) * fade + self.trust)

    def learn(self, place, concern, helped):
        good, bad, when = self.evidence.get((place, concern), (0.0, 0.0, self.clock))
        keep = self.keep * 0.5 ** ((self.clock - when) / self.half_life)
        self.evidence[place, concern] = [good * keep + helped, bad * keep + (not helped), self.clock]

    def wait_and_see(self, percept):
        """A fire warms only after a while. Settle what was left open."""
        now = self.before[0]
        for (place, k), (was, until) in list(self.open.items()):
            helped = was - now[k] > self.least
            gone = percept["seen"].get(place, {}).get("minutes") != 0
            if helped or gone or self.clock >= until:
                self.learn(place, k, helped)
                del self.open[place, k]

    def judge(self, nature, done=False):
        """The errand is over: what does it say about the place?"""
        verb, place, kind, was, senses = self.use
        now, then = self.before
        for k in nature.helped_by(verb, senses, kind):
            if was[k] >= self.matters:
                # One step of several has done its part when the next one can begin.
                moved_on = k not in nature.helped_by(verb, then, kind)
                helped = was[k] - now[k] > self.least or moved_on
                if not helped and done and k in nature.body:
                    # Trying again meanwhile does not start the wait afresh.
                    self.open.setdefault((place, k), (was[k], self.clock + self.PATIENCE))
                else:
                    self.learn(place, k, helped)

    def step(self, state, percept, rng):
        nature, d = percept["nature"], percept["deficit"]
        if not self.clock:
            self.evidence = {(place, k): [good, bad, 0] for place, k, good, bad
                             in nature.temperament.get("believes", ())}
        self.clock += nature.tick_minutes
        if self.before is not None:
            self.wait_and_see(percept)
            if state.get("episode") is not None:
                if self.use:
                    self.judge(nature, self.ended == "action_done")
                self.use = None
            for c in state.get("commands", ()):
                thing = state["known"].get(c.get("target"), {"kind": PERSON})       # someone may be gone by now
                if c.get("do", "go_to") != "go_to" and thing["kind"] != PERSON:
                    self.use = (c["do"], c["target"],
                                thing["kind"], *self.before)
        self.before = (d, percept["senses"])
        # How the last act ended; the executive reports the episode one tick later.
        self.ended = next((e["type"] for e in percept["events"] if e["type"] in (
            "action_done", "action_rejected", "action_failed", "action_interrupted")), None)

        urges, found, trust, best = felt(nature, state, d), {}, {}, {}
        for place, thing in state.get("known", {}).items():
            needs = nature.serves(thing["kind"], percept["senses"])
            if needs:
                found[place] = {k: round(self.expect(place, k), 3) for k in needs}
                full = max(urges[k] for k in needs)
                trust[place] = max(urges[k] * found[place][k] for k in needs) / full if full else 1.0
                for k in needs:
                    best[k] = max(best.get(k, 0.0), found[place][k])
        # No place it trusts for a need? Then look for another.
        search = max((urges[k] * (1 - b) for k, b in best.items()), default=0.0)
        if nature.by_way:           # and only as far as looking about ever turns anything up
            search *= state.get("finds", 1.0)
        return {"beliefs": found, "trust": trust, "belief_bids": {WANDER: search}}


class Executive(Module):
    """Holds one intention at a time and turns it into actions.

    An errand is: go to the thing, then use it. The world carries out each
    action and reports how it ended.
    """
    name = "executive"
    GAIN = {"reflex_bids": 1.0, "value_bids": 4.0, "habit_bids": 0.5,
            "plan_bids": 1.0, "caution_bids": 1.0, "belief_bids": 1.0, "rule_bids": 1.0,
            "curiosity_bids": 1.0, "goal_bids": 1.0, "upkeep_bids": 1.0,
            "comfort_bids": 1.0, "second_look_bids": 1.0, "enough_bids": 1.0}
    WORTH = 0.1             # a need this nearly met is no reason to act (if it can stay put)
    URGENT = 0.8            # a bodily need this far gone breaks into an errand (with goals only)
    turns_back = False      # called while setting out: does it go back, or only stop? (older lives only stopped)
    what = None             # what it wants out of a store that holds several things, if that matters
    FARTHER = 25            # minutes one walks to the new place rather than use the old one (agreed.py). In real need the old one will do
    GUT = ("reflex_bids", "value_bids", "habit_bids")   # what a lack of trust weakens

    def __init__(self, temperature=0.08):
        self.temperature = temperature
        self.current = None      # (option, situation when chosen)
        self.rewards = []
        self.verb = None         # what to do on arrival
        self.using = False       # arrived, and doing it
        self.action = None       # id of the action the world is carrying out
        self.actions = 0
        self.decisions = 0
        self.sensed = None       # the senses a tick ago
        self.doubt = 0.0         # 1 when the two best options are equally likely
        self.left = None         # where it was when it last set out
        self.held_back = None    # what it would have turned to, had a goal not spared it

    def totals(self, state):
        """How strongly each option pulls, all things together."""
        out = {}
        for o in options(state):
            pull = {f: g * state.get(f, {}).get(o, 0.0) for f, g in self.GAIN.items()}
            out[o] = sum(pull.values())
            trust = state.get("trust", {}).get(o, 1.0)
            if trust < 1:
                out[o] -= (1 - trust) * max(0.0, sum(pull[f] for f in self.GUT))
        for o in (state.get("agreed") or {}).get("instead", ()):        # something has taken its place, and one goes that much farther for it
            if o in out and state.get("goal_bids", {}).get(o, 0.0) <= 0:
                out[o] -= 0.01 * self.FARTHER
        for o, firm in state.get("restraint", {}).items():      # see people.py
            if o in out:
                out[o] = state["goal_bids"][o] if self.helps_with(o, state) else out[o] - max(0.0, state.get("goal_bids", {}).get(o, 0.0)) if o in state.get("beside", ()) else out[o] - firm
        return out

    @staticmethod
    def helps_with(o, state):
        """Does a goal want something done with it that takes nothing from its owner, or that one means to take knowingly (temptation.py)?"""
        act = state.get("goal_acts", {}).get(o)
        return state.get("goal_bids", {}).get(o, 0.0) > 0 and (act in state.get("harmless", ()) or act in state.get("meant", {}).get(o, ()))

    def choose(self, state, rng):
        opts, total = options(state), self.totals(state)
        top = max(total.values())
        w = [math.exp((total[o] - top) / self.temperature) for o in opts]
        best = sorted(w, reverse=True)
        self.doubt = best[1] / best[0] if len(best) > 1 else 0.0
        self.decisions += 1
        spared = {o: total[o] - b * self.GAIN["goal_bids"] for o, b in state.get("goal_bids", {}).items()
                  if b < 0 and o in total}
        most = max(spared, key=spared.get, default=None)
        self.held_back = most if most and total[most] < top < spared[most] else None
        return rng.choices(opts, w)[0]

    def step(self, state, percept, rng):
        nature = percept["nature"]
        if nature.by_state and state.get("comfort_at") != sorted(t for t, x in percept["seen"].items() if x["minutes"] == 0 and x.get("kind") != PERSON):
            # That was felt a minute ago and somewhere else: who steps in from the storm does not turn round because it was bad outside.
            state = {**state, "comfort_bids": {t: b for t, b in state.get("comfort_bids", {}).items() if t == WANDER}, "comfort_acts": {}}
        episode, commands = None, []
        changed, self.sensed = percept["senses"] != self.sensed, percept["senses"]
        if self.current is not None and not self.using and state.get("turn_back") == self.decisions:
            self.current = None                 # on second thoughts (see second_look.py)
            return {"commands": [{"cancel": self.action}], "intention": None, "episode": None}
        if self.current is not None and (not self.using or self.current[0] in (WANDER, IDLE)) and state.get("think_again") == self.decisions:
            self.current = None                 # what one had wondered about is decided, and one was already going elsewhere (temptation.py)
            return {"commands": [{"cancel": self.action}], "intention": None, "episode": None}
        if self.current is not None and self.using and self.current[0] in state.get("hands_off", ()) and self.current[0] in state.get("restraint", ()):
            self.current = None                 # one may no longer: only what must stay is left (agreed.py)
            return {"commands": [{"cancel": self.action}], "intention": None, "episode": None}
        if "alarm" in state and (held := self.alarmed(state, percept)) is not None:
            return {"commands": held, "intention": None, "episode": None}
        voices = [e["by"] for e in percept["events"] if e["type"] == "heard" and "you" in (e["to"] or ())] if "stay" in state else []
        if self.current is not None and any(v not in percept["seen"] for v in voices):
            self.current = None                 # someone speaks to one, and one does not see them: half asleep, or just setting out
            if self.turns_back and not self.using and self.left in state.get("known", {}) and self.left not in percept["seen"]:
                self.current, self.rewards, self.verb = (self.left, state["situation"]), [], "wait"     # back to them, or the answer does not reach them
                return {"commands": self.command("go_to", target=self.left), "intention": self.left, "episode": None}
            return {"commands": [{"cancel": self.action}], "intention": None, "episode": None}
        if self.current is not None:
            self.rewards.append(state.get("reward", 0.0))
            ended = next((e["type"] for e in percept["events"]
                          if e.get("action") == self.action
                          and e["type"] != "action_started"), None)
            if ended == "action_done" and not self.using:
                commands = self.use(percept)
                if not commands and self.verb == "wait" and state.get("errands"):      # it came to speak with somebody: not off again the same minute
                    self.using, commands = True, self.attempt(percept)
                over = not commands                 # nothing to do here after all
            else:
                over = ended or self.using and state.get("pain", 0) > 0 or self.urgent(
                    state, percept)
            if over:
                episode = (self.current[1], self.current[0],
                           self.rewards, state["situation"])
                self.current = None
                if "goals" in state and changed:
                    # Goals were worked out a tick ago. If the act changed what it senses, such as
                    # what it holds, take that in first, or it drops what it has just fetched.
                    return {"commands": [], "intention": None, "episode": episode}
        if self.current is None and not commands:
            if state.get("stay") or voices or state.get("situation") is None or not options(state):       # `stay`: in the middle of a talk (talk.py)
                return {"commands": [], "intention": None, "episode": episode}
            state = self.up_to_date(state, percept)
            commands = self.begin(self.choose(state, rng), state, percept, rng)
        return {"commands": commands, "episode": episode,
                "intention": self.current[0], "decision": self.decisions,
                "doubt": self.doubt, **({"errand": self.verb, "held_back": self.held_back}
                                         if "goals" in state else {})}

    fast = None         # (number of the alarm, id of the act under way, was it said?), see alarm.py

    def alarmed(self, state, percept):
        """A noise or a wound stops whatever one does, and what is decided in such a moment comes before everything else. None: nothing of the kind."""
        x, out = state["alarm"], []
        if x["say"] and (self.fast or [None])[0] != x["n"] and any(a["verb"] == "say" for a in percept["affordances"]):
            self.actions += 1
            out = [{"do": "say", "words": x["say"], "id": f"a{self.actions}"}]
        ended = {e["action"] for e in percept["events"] if e["type"].startswith("action_") and e["type"] != "action_started"}
        if not x["on"] and not any(e["type"] in ("noise", "hurt") for e in percept["events"]):
            self.fast = (x["n"], None) if x["say"] else None
            return out or None
        if self.current is not None:
            out += [{"cancel": self.action}] if self.action not in ended else []
            self.current = None
        new = (self.fast or [None])[0] != x["n"]
        act = None if new else self.fast[1]
        if act in ended and x["do"] and percept["nature"].verbs.get(x["do"][0], {}).get("wounds"):      # nor a second blow before one has seen what the first has done
            self.fast = (x["n"], None)
            return out
        hurt = any(e["type"] == "hurt" for e in percept["events"])         # not once more before one has taken that in
        if x["on"] and x["do"] and not hurt and (act is None or act in ended):
            verb, target = x["do"]
            if verb in ("go_to", "wait") and (verb == "wait" or target in percept.get("paths", {})) or any((a["verb"], a["target"]) == (verb, target) for a in percept["affordances"]):
                out += self.command(verb, **({"target": target} if target else {}))
                act = self.action
        self.fast = (x["n"], act)
        return out

    def up_to_date(self, state, percept):
        """Goals speak of a tick ago. Drop steps within reach that are over or cannot be done now."""
        can = {(a["verb"], a["target"]) for a in percept["affordances"]}
        over = [o for o, verb in state.get("goal_acts", {}).items()
                if percept["seen"].get(o, {}).get("minutes") == 0 and (verb, o) not in can and verb != "wait"]
        if not over:
            return state
        return {**state, **{f: {o: x for o, x in state[f].items() if o not in over}
                            for f in ("goal_bids", "goal_acts")}}

    def urgent(self, state, percept):
        """Goals can mean long work, so a need that turns urgent meanwhile breaks in."""
        if "goals" not in state:
            return False
        return any(state["deficit"][k] >= self.URGENT > self.at_start.get(k, 0)
                   for k in percept["nature"].body)

    def begin(self, choice, state, percept, rng):
        nature = percept["nature"]
        if "goals" in state:
            self.at_start = dict(state["deficit"])
        self.left = next((t for t, x in percept["seen"].items() if x["minutes"] == 0 and x["kind"] != PERSON), self.left)
        self.current, self.rewards, self.using = (choice, state["situation"]), [], False
        if choice == IDLE:
            self.verb = "wait"
        elif choice != WANDER:
            thing, d = state["known"][choice], felt(nature, state, state["deficit"])
            pull = nature.pulls(thing["kind"], d, percept["senses"], cost_of_dropping(
                state["known"], d, percept, state.get("load_wanted", 0.0)))
            if minutes_to(thing, percept, choice) == 0:     # within reach: only what can be done now
                can = {a["verb"] for a in percept["affordances"] if a["target"] == choice}
                pull = {v: p for v, p in pull.items() if v in can and p > 0} or pull
            self.verb = max(pull, key=pull.get)
            if state.get("can_idle") and pull[self.verb] < self.WORTH:
                pull = {**pull, "look": 0.0, "wait": 0.0}
                self.verb = "look" if "look" in nature.uses(thing["kind"]) else "wait"
            if state.get("goal_bids", {}).get(choice, 0.0) >= pull[self.verb]:
                self.verb = state.get("goal_acts", {}).get(choice, self.verb)
            if state.get("upkeep_bids", {}).get(choice, 0.0) > max(pull.get(self.verb, 0.0), state.get("goal_bids", {}).get(choice, 0.0)):
                self.verb = state["upkeep_acts"][choice]
            if choice in state.get("comfort_acts", {}) and state["comfort_bids"][choice] > max(
                    pull.get(self.verb, 0.0), state.get("goal_bids", {}).get(choice, 0.0)):
                self.verb = state["comfort_acts"][choice]       # just to be there
            if choice in state.get("restraint", ()) and self.helps_with(choice, state):
                self.verb = state["goal_acts"][choice]
            elif choice in state.get("beside", ()) and (choice in state.get("restraint", ()) or set(nature.verbs.get(self.verb, {}).get("serves", ())) & set(nature.manifest["beside"].get(thing["kind"], ()))):
                self.verb = "wait"                  # to be there, and no more: nobody feeds another's fire that burns already
            self.what = state.get("goal_loads", {}).get(choice) if self.verb == state.get("goal_acts", {}).get(choice) else None
            if minutes_to(thing, percept, choice) > 0:
                return self.command("go_to", target=choice)
        elif nature.area:
            spot = [rng.randrange(n) for n in nature.area]
            self.verb = "wait"
            if tuple(spot) != percept["pos"]:
                return self.command("go_to", position=spot)
        else:                                       # the world knows how to wander
            self.verb = "wander"
        return self.use(percept) or self.attempt(percept)

    def attempt(self, percept):
        """It wants what cannot be done here now. Trying shows that, and beliefs learn from it."""
        target = self.current[0]
        if target in (WANDER, IDLE) or self.verb == "wait":
            return self.command(self.verb)
        return self.command(self.verb, target=target, **({"what": self.what} if self.what else {}))

    def use(self, percept):
        """Do what the errand was for, if the world allows it here."""
        target = None if self.current[0] in (WANDER, IDLE) else self.current[0]
        if not any(a["verb"] == self.verb and a["target"] == target
                   for a in percept["affordances"]):
            return []
        self.using = True
        return self.command(self.verb, target=target, **({"what": self.what} if self.what and target else {}))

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

    swapped = None      # (what is in place of what, the nature that goes with it); worked out again when needed

    def nature_now(self):
        """What is agreed may have put other things in the place of one's own."""
        instead = (self.state.get("agreed") or {}).get("instead")
        if not instead:
            return self.nature
        if self.swapped is None or self.swapped[0] != instead:
            self.swapped = dict(instead), moved(self.nature, instead)
        return self.swapped[1]

    def sense(self, observation, answers):
        """The observation as the modules see it."""
        nature = self.nature_now()
        senses = observation["senses"]
        spot, aim = senses.get("position"), self.state.get("intention")
        seen = {t["id"]: {"kind": t["kind"], "minutes": t["minutes_away"],
                          "pos": tuple(t["position"]) if "position" in t else None,
                          **({"state": t["state"]} if "state" in t else {})}
                for t in observation["things"]}
        return {
            "nature": nature, "body": observation["body"],
            "deficit": {**nature.deficits(observation["body"]),
                        **nature.other_deficits(seen, self.state.get("known", {}))},
            "senses": senses, "pos": tuple(spot) if spot is not None else None,
            # Yes/no and named senses describe a situation; numbers do not.
            "setting": tuple(v for _, v in sorted(senses.items()) if isinstance(v, (bool, str))),
            "seen": seen,
            # Where several things are in reach, the one it is busy with.
            "here": aim if aim in seen and not seen[aim]["minutes"] else next(
                (n for n, t in seen.items() if not t["minutes"]), None),
            **({"paths": observation["paths"]} if "paths" in observation else {}),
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
        return merged["commands"] + merged.get("speech", []), thoughts        # speech is a second channel
