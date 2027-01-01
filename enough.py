"""Once begun, until it is enough: whoever has sat down to eat finishes the meal.

Plain code; no model is called, and it knows no world. The gut pulls as hard as a need is large. So eating and working take
turns at the lack where both pull alike, and one goes about half hungry beside a full larder. Here a bodily need goes on
pulling, at the place where one has begun to meet it, as hard as when one began, until it is nearly met or one leaves.
It adds nothing to the wish to begin, and whatever pulls harder still breaks in.

It holds only for acts that themselves do the body good: feeding a fire does not warm, the fire does. Nor does it hold for
what a goal spares or what is another's: there one takes no more than the need asks for.

Not in MODULES: pass it as an extra (`Life(enough=True)`).
"""
from mind import Module


class Enough(Module):
    name = "enough"
    NEARLY = 0.1        # a need this nearly met is met

    def __init__(self):
        self.doing = None       # {verb, thing, begun: {need: lack}, before: {need: gain a tick before}, ticks}
        self.last = None        # the lacks a tick ago
        self.gain = {}          # need -> what the last tick did for it

    def step(self, state, percept, rng):
        nature, lack = percept["nature"], {n: percept["deficit"][n] for n in percept["nature"].body}
        for c in state.get("commands", ()):
            verb, thing = c.get("do"), c.get("target")
            serves = [n for n in nature.verbs.get(verb, {}).get("serves", ()) if n in lack]
            sits = verb == "wait" and state.get("intention") in state.get("beside", ())
            if sits:            # by somebody's fire: it warms from the minute one comes in, before one sits down
                thing = state["intention"]
                serves = [n for n in nature.manifest["beside"].get(state["known"].get(thing, {}).get("kind"), ()) if n in lack]
            if not serves or thing is None:
                self.doing = None
            elif not self.doing or (self.doing["verb"], self.doing["thing"]) != (verb, thing):
                was = self.last or lack
                self.doing = {"verb": verb, "thing": thing, "begun": {n: was[n] for n in serves}, "before": {n: 0.0 if sits else self.gain.get(n, 0.0) for n in serves}, "ticks": 0}
        if self.last:
            self.gain = {n: self.last[n] - lack[n] for n in lack}
        self.last, bids, x = lack, {}, self.doing
        if x and percept["seen"].get(x["thing"], {}).get("minutes") != 0:
            x = self.doing = None
        if x:
            x["ticks"] += 1
            # Is it the act that helps? Then the need falls faster than it did before.
            left = [x["begun"][n] - lack[n] for n in x["begun"] if lack[n] > self.NEARLY and (x["begun"][n] - lack[n]) / x["ticks"] > x["before"][n] + 1e-6]
            if left and (x["thing"] not in state.get("restraint", ()) or x["thing"] in state.get("beside", ())) and state.get("goal_bids", {}).get(x["thing"], 0.0) >= 0:
                bids[x["thing"]] = max(left)
        return {"enough_bids": bids}
