"""The day's account, closed at midnight. Plain code; it decides nothing.

Costs keeps running totals. This cuts them into days and adds what was fetched and what
became of it, how low each need fell, and what was noticed. Reflection reads it, and
lessons about whole days are counted against it.
"""
from contract import CORE_EVENTS
from costs import since
from mind import Module

DAY = 1440


class Diary(Module):
    """Needs Costs. Publishes the days so far, oldest first."""
    name = "diary"

    def __init__(self):
        self.clock, self.days = 0, []
        self.then = None                # the running totals when the day began
        self.amounts = {}               # "thing state" -> as last seen
        self.looks = {}                 # thing -> every way it has been seen to look
        self.held = None                # what the hands held a tick ago
        self.begin()

    def begin(self):
        self.low, self.loads, self.news = {}, {}, []
        self.senses = {}                # sense -> {value: minutes}

    def step(self, state, percept, rng):
        minutes = percept["nature"].tick_minutes
        self.clock += minutes
        for k, v in percept["body"].items():
            self.low[k] = min(v, self.low.get(k, v))
        for s, v in percept["senses"].items():
            if isinstance(v, (str, bool)):
                times = self.senses.setdefault(s, {})
                times[str(v)] = times.get(str(v), 0) + minutes
        for name, thing in percept["seen"].items():
            if thing["kind"] not in self.looks.get(name, ()):
                self.looks = {**self.looks, name: [*self.looks.get(name, ()), thing["kind"]]}
            for k, v in thing.get("state", {}).items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    self.amounts[f"{name} {k}"] = v
        for e in percept["events"]:
            if e["type"] not in CORE_EVENTS and e["text"] not in self.news:
                self.news.append(e["text"])
        self.follow(percept["senses"].get("carrying"))
        if self.clock % DAY < minutes and "costs" in state:
            self.close(state["costs"])
        return {"diary": self.days, "looks": self.looks}

    def follow(self, holds):
        """Loads fetched, and those dropped for something else."""
        if not isinstance(holds, str):
            return
        if holds != self.held and self.held is not None:
            if holds != "nothing":
                self.loads.setdefault(holds, [0, 0])[0] += 1
                if self.held != "nothing":
                    self.loads.setdefault(self.held, [0, 0])[1] += 1
        self.held = holds

    def close(self, costs):
        did = since(costs, self.then)
        minutes = sum(did["minutes"].values()) or 1
        acts = {}
        for each in did["acts"].values():
            for a, n in each.items():
                acts[a] = acts.get(a, 0) + n
        # A new list each time: others hold the old one until the next tick.
        self.days = [*self.days, {
            "day": len(self.days) + 1, "senses": self.senses, "amounts": dict(self.amounts),
            "lowest": self.low, "average": {k: v / minutes for k, v in did["body"].items()},
            "rose": did["rose"], "used": did["used"],
            "lost": {k: max(0.0, v - did["used"].get(k, 0)) for k, v in did["fell"].items()},
            "hours": {k: v / 60 for k, v in did["minutes"].items() if v >= 6},
            "acts": {k: n for k, n in acts.items() if n}, "loads": self.loads, "news": self.news}]
        self.then = costs
        self.begin()


FIGURES = ("lowest", "average", "rose", "used", "lost")


def figure(day, name):
    """One number from a day: "food lowest", "larder food lost". None if there is no such thing.

    Needs go from 0 to 100, as models are told them. Something that was never seen to rise or fall that day stands at 0.
    """
    what, _, which = name.rpartition(" ")
    if which not in FIGURES:
        return None
    if which in FIGURES[:2]:
        return 100 * day[which][what] if what in day[which] else None
    return day[which].get(what, 0.0 if what in day["amounts"] else None)


def figures(day):
    return [f"{k} {w}" for w in FIGURES[:2] for k in day[w]] + [
        f"{k} {w}" for k in day["amounts"] for w in FIGURES[2:]]


def tell_day(d, turning=()):
    """A day in one line."""
    def some(x, least=0.05):
        return ", ".join(f"{k} {v:.3g}" for k, v in x.items() if v >= least)
    parts = [f"day {d['day']}" + "".join(f", {max(d['senses'][s], key=d['senses'][s].get)}"
                                         for s in turning if s in d["senses"])]
    storm = d["senses"].get("sky", {})
    parts += [f"{k} for {m / 60:.0f} h" for k, m in storm.items() if k != "clear" and m >= 60]
    parts += ["needs, lowest/average: " + ", ".join(
        f"{k} {100 * v:.0f}/{100 * d['average'][k]:.0f}" for k, v in d["lowest"].items())]
    parts += [f"{w}: {some(d[w])}" for w in ("rose", "used", "lost") if some(d[w])]
    parts += ["at the end: " + ", ".join(f"{k} {v:.3g}" for k, v in d["amounts"].items())]
    parts += ["did: " + ", ".join(f"{a} {n}" for a, n in sorted(
        d["acts"].items(), key=lambda x: -x[1])[:7])] if d["acts"] else []
    gone = [f"{n} of {of} loads of {k}" for k, (of, n) in d["loads"].items() if n]
    parts += ["dropped for something else: " + ", ".join(gone)] if gone else []
    parts += ["noticed: " + ", ".join(d["news"])] if d["news"] else []
    return "; ".join(parts)
