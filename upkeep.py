"""Keeping things going: learn how long what one does lasts, and do it again before it ends.

Plain code; no model is called. Nothing here is about fires. It works for any act that serves a need and changes how a
thing looks for a while: a lit hearth goes cold, a torch burns down.

    Upkeep()    a module. It learns from what it sees turn while within reach, and pulls when the end is near.

Not in MODULES: pass it as an extra (`Life(upkeep=True)`).
"""
from math import inf
from statistics import median

from mind import Module


class Upkeep(Module):
    name = "upkeep"
    EARLY = 45          # minutes before the expected end: longer than one stretch of sleep
    PULL = 0.5          # as strong as an important goal
    LACK = 0.1          # a need this far from its best while the thing is out shows that it matters
    AMPLE = 10          # what is left in the store must be enough for this many times, or one waits for the need
    MATTERS = 1440      # for how many minutes that is remembered

    def __init__(self):
        self.clock = 0
        self.doing = {}         # action id -> (verb, thing, how it looked before, its state before)
        self.looks = {}         # thing -> how it looks, for those within reach a tick ago
        self.had = {}           # thing -> its state then
        self.made = {}          # thing -> [verb, the look it gave, when, was it fresh]
        self.spans = {}         # (thing, look) -> how many minutes it lasted, the last five times
        self.ends = {}          # thing -> when it should end
        self.uses = {}          # thing -> (what in its state each time draws on, how much)
        self.missed = {}        # thing -> when a need last suffered because it was out

    def step(self, state, percept, rng):
        nature = percept["nature"]
        self.clock += nature.tick_minutes
        near = {t: x["kind"] for t, x in percept["seen"].items() if x["minutes"] == 0}
        for c in state.get("commands", ()):
            if c.get("target") is not None and nature.verbs.get(c.get("do"), {}).get("serves"):
                self.doing[c["id"]] = c["do"], c["target"], self.looks.get(c["target"], near.get(c["target"])), self.had.get(c["target"], {})
        mine = set()
        for e in percept["events"]:
            if e["type"].startswith("action_") and e["type"] != "action_started":
                verb, thing, was, had = self.doing.pop(e["action"], (None,) * 4)
                if verb and e["type"] == "action_done" and thing in near:
                    mine.add(thing)
                    self.did(verb, thing, was, near[thing])
                    self.used(thing, had, percept["seen"][thing].get("state", {}))
        for thing, kind in near.items():
            was = self.looks.get(thing, kind)
            if was != kind and thing not in mine:
                self.turned(thing, was)
        self.looks, self.had = near, {t: dict(percept["seen"][t].get("state", {})) for t in near}
        bids, acts = {}, {}
        can = {(a["verb"], a["target"]) for a in percept["affordances"]}
        under_way = {t for _, t, *_ in self.doing.values()}      # an act is chosen by what was wanted a tick ago
        for thing, (verb, look, _, _) in self.made.items():
            if thing not in near or thing in under_way:
                continue
            lack = max(percept["deficit"].get(n, 0.0) for n in nature.verbs[verb]["serves"])
            out = near[thing] != look
            if out and lack >= self.LACK:
                self.missed[thing] = self.clock
            if self.clock - self.missed.get(thing, -self.MATTERS) >= self.MATTERS or (verb, thing) not in can or not self.ample(
                    thing, percept["seen"][thing].get("state", {})):
                continue
            if lack >= self.LACK / 2 if out else self.clock >= self.ends.get(thing, inf) - self.EARLY:
                bids[thing], acts[thing] = self.PULL, verb
        return {"upkeep_bids": bids, "upkeep_acts": acts}

    def did(self, verb, thing, was, now):
        fresh = was != now
        if not fresh and self.made.get(thing, [None, None])[1] != now:
            return                              # it changed nothing that can be seen: nothing to keep up
        self.made[thing] = [verb, now, self.clock, fresh]
        if (thing, now) in self.spans:          # doing it again before the end adds to what is left
            left = 0 if fresh else max(0, self.ends.get(thing, 0) - self.clock)
            self.ends[thing] = self.clock + left + median(self.spans[thing, now])

    def used(self, thing, had, has):
        """What went down by doing it. Topping up takes less, so the most it ever took counts."""
        for k, v in had.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v - has.get(k, v) > self.uses.get(thing, (k, 0))[1]:
                self.uses[thing] = k, v - has[k]

    def ample(self, thing, has):
        if thing not in self.uses:
            return True
        store, each = self.uses[thing]
        return has.get(store, 0) >= self.AMPLE * each

    def turned(self, thing, was):
        """It ended by itself. Only a time that began afresh says how long one doing lasts."""
        made = self.made.get(thing)
        if made and made[1] == was and made[3]:
            self.spans[thing, was] = (self.spans.get((thing, was), []) + [self.clock - made[2]])[-5:]
        self.ends.pop(thing, None)
