"""What it costs to be somewhere: so that with nothing pressing, one does not idle where it does harm.

Plain code; no model is called. It knows nothing about storms or houses. It learns from the body how fast each need gets
worse, at each spot and under way, in each kind of condition (whatever the senses tell: sky, dark, season). Conditions not
met before are judged by the most similar ones. Then it takes that cost off the idle pulls only: strolling, staying put,
going to look at something out of curiosity. One who idles in a bad spot is drawn to a better one.

With `by_state` on the nature it also keeps what state a place was in: whether something there helped just by being near, such
as a burning fire. A house that was warm with the fire lit says nothing about the same house with the fire out.

Not in MODULES: pass it as an extra (`Life(comfort=True)`).
"""
from mind import IDLE, PERSON, WANDER, Module, minutes_to

UNDER_WAY = "under way"
STATE = "state of "


class Comfort(Module):
    name = "comfort"
    AHEAD = 60          # minutes looked ahead: an idle hour
    LEAST = 10          # minutes somewhere before one can tell
    MEMORY = 60         # minutes that count: how it is lately
    HARSH = 0.25        # what a meal or a sleep at home must cost besides before one thinks of asking for it here (talk.py)
    BAD = 0.03          # what an hour must cost before one leaves for a better spot

    def __init__(self, on=True):
        self.on = on            # off: it learns but does not act
        self.felt = {}          # (spot, conditions) -> {need: loss per minute}, minutes
        self.before = None      # (key, deficits) a tick ago
        self.spots = {}         # thing -> the spot it is at
        self.felt_by_state, self.before_by_state = {}, None        # the same, with the state the place was in, and without the people there
        self.at = {}            # thing -> all the things at its spot

    def conditions(self, percept):
        """What the senses tell, but for what the hands hold."""
        return tuple(sorted((k, v) for k, v in percept["senses"].items() if k not in percept["nature"].matter))

    def state_of(self, things, known, nature):
        """Which of these things help whoever is near, by how they looked when last seen. As a condition like any other."""
        helping = {*nature.manifest.get("beside", {}), *(v["into"]["shows"] for v in nature.verbs.values() if "into" in v)}
        return tuple((STATE + t, known[t]["kind"]) for t in sorted(things) if known.get(t, {}).get("kind") in helping)

    def cost(self, spot, now, exactly=False, felt=None, worst=False):
        each = self.costs(spot, now, exactly, felt, worst)
        return None if each is None else sum(each.values())

    def costs(self, spot, now, exactly=False, felt=None, worst=False):
        """How much worse an hour there makes each need, or None if there is nothing to go by. `exactly`: only from these
        very conditions. A place that was fine in fair weather is no shelter from a storm."""
        known = {c: x for (s, c), x in (self.felt if felt is None else felt).items() if s == spot and x[1] >= self.LEAST and (c == now or not exactly)}
        state = lambda c: {x for x in c if x[0].startswith(STATE)}
        known = {c: x for c, x in known.items() if state(c) == state(now)}         # a cold house is not judged by how it was with the fire lit
        if not known:
            return None
        alike = lambda c: len(set(c) & set(now))
        best = max(map(alike, known))
        rates = [x[0] for c, x in known.items() if alike(c) == best]
        if worst:               # of several times that are equally like now, the one that was hardest
            rates = [max(rates, key=lambda r: sum(max(0.0, x) for x in r.values()))]
        return {n: max(0.0, sum(r[n] for r in rates) / len(rates)) * self.AHEAD for n in rates[0]}

    def learn(self, felt, before, key, deficit, served, nature):
        """Writes down how much worse this minute made each need. Returns what to compare the next one with."""
        if before and before[0] == key:
            rates, minutes = felt.get(key, ({}, 0))
            minutes = min(minutes + nature.tick_minutes, self.MEMORY)
            share = nature.tick_minutes / minutes
            felt[key] = {n: rates.get(n, 0.0) if n in served else rates.get(n, 0.0) * (1 - share) + share * (
                deficit[n] - before[1][n]) / nature.tick_minutes for n in nature.body}, minutes
        return key, {n: deficit[n] for n in nature.body}

    def harsh(self, known, near, here, out, weather, percept, felt):
        """What of one's own one would use next, but at a price: a bed in a house gone cold, a storm away. thing -> the needs it meets, the price, and what there could make it better."""
        nature = percept["nature"]
        meets = lambda t: [n for v in nature.uses(known[t]["kind"]) for n in nature.verbs[v].get("serves", ()) if n in nature.body]
        prices = {t: self.dread(t, known, here, out, weather, percept, felt) for t in nature.temperament.get("mine", ()) if t in known and t not in near and meets(t)}
        return {t: {"needs": meets(t), "price": p, "beside": [x for x in self.at[t] if x != t and any("into" in nature.verbs[v] for v in nature.uses(known.get(x, {}).get("kind")))]} for t, p in prices.items() if p >= self.HARSH}

    def dread(self, t, known, here, out, weather, percept, felt):
        """What a meal or a sleep there would cost besides: being in such a place meanwhile, and the way."""
        nature = percept["nature"]
        length = max((nature.verbs[v].get("minutes", 0) for v in nature.uses(known[t]["kind"]) if nature.verbs[v].get("serves")), default=0)
        things = self.at.get(t, ())
        there = self.cost(" ".join(things), weather + self.state_of(things, known, nature), felt=felt, worst=True) if length and things else None
        if there is None or any(known.get(x, {}).get("state", {}).get(v["into"]["what"], 0) > 0 for x in things
                                for v in (nature.verbs[u] for u in nature.uses(known.get(x, {}).get("kind"))) if "into" in v):
            return 0.0              # nothing to go by, or one can make it a better place oneself
        worse = there - here
        return worse * min(2 * length, self.AHEAD) / self.AHEAD + out * minutes_to(known[t], percept, t) / self.AHEAD if worse >= self.BAD else 0.0

    def step(self, state, percept, rng):
        nature, weather = percept["nature"], self.conditions(percept)
        seen = percept["seen"]
        near = sorted(t for t, x in seen.items() if x["minutes"] == 0)
        fixed = [t for t in near if seen[t].get("kind") != PERSON]
        served = {n for v in [state.get("errand")] for n in nature.verbs.get(v, {}).get("serves", ())}
        old, new = (" ".join(near) or UNDER_WAY, weather), (" ".join(fixed) or UNDER_WAY, weather + self.state_of(fixed, seen, nature))
        # Both are always written down, so that the switch decides only which of them is read.
        self.before = self.learn(self.felt, self.before, old, percept["deficit"], served, nature)
        self.before_by_state = self.learn(self.felt_by_state, self.before_by_state, new, percept["deficit"], served, nature)
        for t in near:
            self.spots[t] = old[0]
        for t in fixed:
            self.at[t] = fixed
        spot, now = new if nature.by_state else old
        if not self.on:
            return {}

        felt = self.felt_by_state if nature.by_state else self.felt
        here, out = self.cost(spot, now, felt=felt) or 0.0, self.cost(UNDER_WAY, weather, felt=felt) or 0.0
        bids, acts = {WANDER: -out, IDLE: -here}, {}
        for t, x in state.get("curiosity_bids", {}).items():
            if t not in (WANDER, IDLE) and t not in near and x > 0:
                bids[t] = -min(x, out)
        if here >= self.BAD:
            known, best = state.get("known", {}), self.BAD
            for t in sorted(known):
                if t in near:
                    continue
                if nature.by_state:         # in the state in which it was last seen
                    there = self.cost(" ".join(self.at.get(t, ["?"])), weather + self.state_of(self.at.get(t, ()), known, nature), True, felt)
                else:
                    there = self.cost(self.spots.get(t), now, exactly=True)
                if there is not None:
                    far = minutes_to(known[t], percept, t)
                    gain = here - there - out * far / self.AHEAD        # the way there costs too
                    if gain >= best + 0.001:
                        # Worth the walk, so make up for the gut's dislike of distance.
                        best, bids, acts = gain, {**bids, **{x: 0.0 for x in acts}, t: gain + 0.25 + 0.01 * far}, {t: "wait"}
        harsh = self.harsh(state.get("known", {}), near, here, out, weather, percept, felt) if nature.by_state else {}
        for t, x in harsh.items():          # if the like of it is right here, and one may use it, one's own is only farther and colder
            if any(set(nature.uses(seen[y]["kind"])) & set(nature.uses(state["known"][t]["kind"])) and y in (state.get("agreed") or {}).get("may", {}) and y not in state.get("restraint", ()) for y in fixed):
                bids[t] = bids.get(t, 0.0) - x["price"]
        return {"comfort_bids": bids, "comfort_acts": acts,
                "exposure": (self.costs(UNDER_WAY, weather, felt=felt) or {}, self.costs(spot, now, felt=felt) or {}),
                **({"harsh": harsh, "comfort_at": fixed} if nature.by_state else {})}
