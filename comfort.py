"""What it costs to be somewhere: so that with nothing pressing, one does not idle where it does harm.

Plain code; no model is called. It knows nothing about storms or houses. It learns from the body how fast each need gets
worse, at each spot and under way, in each kind of condition (whatever the senses tell: sky, dark, season). Conditions not
met before are judged by the most similar ones. Then it takes that cost off the idle pulls only: strolling, staying put,
going to look at something out of curiosity. One who idles in a bad spot is drawn to a better one.

Not in MODULES: pass it as an extra (`Life(comfort=True)`).
"""
from mind import IDLE, WANDER, Module, minutes_to

UNDER_WAY = "under way"


class Comfort(Module):
    name = "comfort"
    AHEAD = 60          # minutes looked ahead: an idle hour
    LEAST = 10          # minutes somewhere before one can tell
    MEMORY = 60         # minutes that count: how it is lately
    BAD = 0.03          # what an hour must cost before one leaves for a better spot

    def __init__(self, on=True):
        self.on = on            # off: it learns but does not act
        self.felt = {}          # (spot, conditions) -> {need: loss per minute}, minutes
        self.before = None      # (key, deficits) a tick ago
        self.spots = {}         # thing -> the spot it is at

    def conditions(self, percept):
        """What the senses tell, but for what the hands hold."""
        return tuple(sorted((k, v) for k, v in percept["senses"].items() if k not in percept["nature"].matter))

    def cost(self, spot, now, exactly=False):
        each = self.costs(spot, now, exactly)
        return None if each is None else sum(each.values())

    def costs(self, spot, now, exactly=False):
        """How much worse an hour there makes each need, or None if there is nothing to go by. `exactly`: only from these
        very conditions. A place that was fine in fair weather is no shelter from a storm."""
        known = {c: x for (s, c), x in self.felt.items() if s == spot and x[1] >= self.LEAST and (c == now or not exactly)}
        if not known:
            return None
        alike = lambda c: len(set(c) & set(now))
        best = max(map(alike, known))
        rates = [x[0] for c, x in known.items() if alike(c) == best]
        return {n: max(0.0, sum(r[n] for r in rates) / len(rates)) * self.AHEAD for n in rates[0]}

    def step(self, state, percept, rng):
        nature, now = percept["nature"], self.conditions(percept)
        near = sorted(t for t, x in percept["seen"].items() if x["minutes"] == 0)
        spot = " ".join(near) or UNDER_WAY
        for t in near:
            self.spots[t] = spot
        served = {n for v in [state.get("errand")] for n in nature.verbs.get(v, {}).get("serves", ())}
        if self.before and self.before[0] == (spot, now):
            rates, minutes = self.felt.get((spot, now), ({}, 0))
            minutes = min(minutes + nature.tick_minutes, self.MEMORY)
            share = nature.tick_minutes / minutes
            self.felt[spot, now] = {n: rates.get(n, 0.0) if n in served else rates.get(n, 0.0) * (1 - share) + share * (
                percept["deficit"][n] - self.before[1][n]) / nature.tick_minutes for n in nature.body}, minutes
        self.before = (spot, now), {n: percept["deficit"][n] for n in nature.body}
        if not self.on:
            return {}

        here, out = self.cost(spot, now) or 0.0, self.cost(UNDER_WAY, now) or 0.0
        bids, acts = {WANDER: -out, IDLE: -here}, {}
        for t, x in state.get("curiosity_bids", {}).items():
            if t not in (WANDER, IDLE) and t not in near and x > 0:
                bids[t] = -min(x, out)
        if here >= self.BAD:
            known, best = state.get("known", {}), self.BAD
            for t in sorted(known):
                there = self.cost(self.spots.get(t), now, exactly=True) if t not in near else None
                if there is not None:
                    far = minutes_to(known[t], percept, t)
                    gain = here - there - out * far / self.AHEAD        # the way there costs too
                    if gain >= best + 0.001:
                        # Worth the walk, so make up for the gut's dislike of distance.
                        best, bids, acts = gain, {**bids, **{x: 0.0 for x in acts}, t: gain + 0.25 + 0.01 * far}, {t: "wait"}
        return {"comfort_bids": bids, "comfort_acts": acts,
                "exposure": (self.costs(UNDER_WAY, now) or {}, self.costs(spot, now) or {})}
