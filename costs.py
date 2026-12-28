"""What things cost: where the hours went and what came of them. Plain code.

Every minute belongs to one purpose, settled when the errand is chosen and kept
until it ends, the walk included: a goal that wanted that very act, or else the
gut. If several did, it is the goal served last, which is likely finishing what it
began (putting away its fish), or else the strongest. Amounts are followed as the actor sees them, so what spoils
while it is away shows up as a loss when it is next seen.

Everything is added up over the whole life. Whoever wants to know about a
stretch of it keeps an old copy and asks `since` (see planning.py).
"""
from mind import IDLE, WANDER, Module


class Costs(Module):
    """Keeps the accounts. It decides nothing."""
    name = "costs"

    def __init__(self):
        self.minutes = {}           # purpose -> minutes
        self.wanted = {}            # aim -> minutes in which it had something to do
        self.acts = {}              # purpose -> {"verb thing": times completed}
        self.body = {}              # need -> its level summed over minutes
        self.low, self.needless = {}, {}    # need -> minutes below half; and of those, with help known
        self.rose, self.fell, self.used = {}, {}, {}    # "thing state" -> how much in all
        self.seen = {}              # "thing state" -> value last seen
        self.purpose, self.decision = None, None
        self.served = None          # the goal served last
        self.steps = {}             # aim -> step, a tick ago: what the last choice went by
        self.doing = {}             # action id -> (purpose, verb, thing), until it ends

    def why(self, state):
        thing, verb = state.get("intention"), state.get("errand")
        fits = [(pull, aim) for aim, (step, pull) in self.steps.items() if step == [verb, thing]]
        if fits:
            if self.served not in [aim for _, aim in fits]:
                self.served = max(fits)[1]
            return self.served
        return {WANDER: "gut: wandering", IDLE: "gut: staying put", None: "gut: nothing"}.get(
            thing, f"gut: {(verb or 'nothing').replace('_', ' ')}, {thing}")

    @staticmethod
    def at_hand(need, state, percept):
        """Whether it knows of something that would help, and that is not used up."""
        for name, thing in {**state.get("known", {}), **percept["seen"]}.items():
            amounts = [v for v in thing.get("state", {}).values()
                       if isinstance(v, (int, float)) and not isinstance(v, bool)]
            if need in percept["nature"].serves(thing["kind"]) and (not amounts or max(amounts) > 0):
                return True
        return False

    def step(self, state, percept, rng):
        minutes = percept["nature"].tick_minutes
        add = lambda d, k, x: d.__setitem__(k, d.get(k, 0) + x)
        if state.get("decision") != self.decision:
            self.decision, self.purpose = state.get("decision"), self.why(state)
        self.steps = {g["aim"]: (g["step"], g["pull"]) for g in state.get("goals", ()) if g["step"]}
        for aim in self.steps:
            add(self.wanted, aim, minutes)
        if self.purpose:
            add(self.minutes, self.purpose, minutes)
        for k, v in percept["body"].items():
            add(self.body, k, v * minutes)
            if v < 0.5:
                add(self.low, k, minutes)
                if self.at_hand(k, state, percept):
                    add(self.needless, k, minutes)

        for c in (c for c in state.get("commands", ()) if "do" in c):       # and not a "stop that"
            self.doing[c["id"]] = (self.purpose, c["do"], c.get("target"))
        touched = {thing for _, verb, thing in self.doing.values() if verb != "go_to"}
        for name, thing in percept["seen"].items():
            for k, v in thing.get("state", {}).items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    what = f"{name} {k}"
                    change, self.seen[what] = v - self.seen.get(what, v), v
                    if change:
                        add(self.rose if change > 0 else self.fell, what, abs(change))
                    if change < 0 and name in touched:
                        add(self.used, what, -change)
        for e in percept["events"]:
            if e["type"].startswith("action_") and e["type"] != "action_started":
                whose, verb, thing = self.doing.pop(e["action"], (None, "go_to", None))
                if e["type"] == "action_done" and verb != "go_to" and thing:
                    add(self.acts.setdefault(whose, {}), f"{verb.replace('_', ' ')} {thing}", 1)
        return {"purpose": self.purpose, "costs": {
            "minutes": dict(self.minutes), "wanted": dict(self.wanted), "body": dict(self.body),
            "low": dict(self.low), "needless": dict(self.needless),
            "rose": dict(self.rose), "fell": dict(self.fell), "used": dict(self.used),
            "acts": {k: dict(v) for k, v in self.acts.items()}}}


def since(now, then):
    """The accounts between two moments; `then` may be None, for all of life."""
    then = then or {}
    return {k: since(v, then.get(k)) if isinstance(v, dict) else v - then.get(k, 0)
            for k, v in now.items()}


def tell_hours(cost, aims):
    """One line for each purpose, the goals first, as hours a day.

    How long a goal had something to do shows whether it was idle or crowded out.
    """
    days = sum(cost["minutes"].values()) / 1440
    hours = {k: v / 60 / days for k, v in cost["minutes"].items()}
    wanted = {k: v / 60 / days for k, v in cost["wanted"].items()}
    active = [a for a in dict.fromkeys(aims) if hours.get(a, 0) + wanted.get(a, 0) >= 0.05]
    goals = sorted(active, key=lambda a: -hours.get(a, 0))
    gut = sorted([k for k in hours if k.startswith("gut: ") and hours[k] >= 0.1], key=lambda k: -hours[k])
    lines = []
    for k in goals + gut:
        did = sorted(((n, a) for a, n in cost["acts"].get(k, {}).items() if n > 0), reverse=True)[:5]
        lines.append(f"- {hours.get(k, 0):.1f} h: {k}" + (
            f"; had something to do in {max(wanted.get(k, 0), hours.get(k, 0)):.1f} h"
            if k in goals else "") + (
            "; " + ", ".join(f"{a} {n} times" for n, a in did) if did and k in goals else ""))
    rest = [a for a in dict.fromkeys(aims) if a not in active]
    return lines + (["- never had anything to do: " + "; ".join(rest)] if rest else [])


def tell_low(cost, minutes):
    """Which needs were often low, and whether that could have been helped."""
    share = lambda m: f"{100 * m / minutes:.0f}%"
    said = [f"{k} for {share(m)} of the time ({share(cost['needless'].get(k, 0))} with something "
            "known that would have helped)" for k, m in cost["low"].items() if m >= 0.01 * minutes]
    return ["Below 50 since then: " + ", ".join(said)] if said else []


def tell_change(what, cost):
    """How an amount came to change: "rose 40.1 and fell 38.6, 12 of it by your own use"."""
    up, down, used = (cost[k].get(what, 0) for k in ("rose", "fell", "used"))
    if max(up, down) < 0.05:
        return ""
    return f"; rose {up:.3g} and fell {down:.3g} in all" + (
        f", {used:.3g} of it by your own use" if used >= 0.05 else "")
