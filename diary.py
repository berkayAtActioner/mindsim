"""The day's account, closed at midnight. Plain code; it decides nothing.

Costs keeps running totals. This cuts them into days and adds what was fetched and what
became of it, how low each need fell, and what was noticed. Reflection reads it, and
lessons about whole days are counted against it. When a season turns it also gets an
account of each store: how low it fell, what filling it took, and what was never needed.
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
        self.doing = {}                 # action id -> [verb, thing], until it ends
        self.toil = {}                  # "verb thing" -> minutes on it that have brought nothing yet
        self.in_hand = 0                # minutes that went into what the hands hold
        self.sources = {}               # load -> errands that have been seen to bring it
        self.begin()

    def begin(self):
        self.low, self.loads, self.news = {}, {}, []
        self.senses = {}                # sense -> {value: minutes}
        self.least, self.most = {}, {}  # "thing state" -> as seen today
        self.first = {}
        self.hours = {}                 # "thing state" -> hours that went into filling it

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
                    what = f"{name} {k}"
                    self.first.setdefault(what, v)
                    self.least[what] = min(v, self.least.get(what, v))
                    self.most[what] = max(v, self.most.get(what, v))
                    if v > self.amounts.get(what, v):
                        self.filled(what, f"{state.get('errand')} {name}")
                    self.amounts[what] = v
        for e in percept["events"]:
            if e["type"] not in CORE_EVENTS and e["text"] not in self.news:
                self.news.append(e["text"])
        self.work(state, percept, minutes)
        self.follow(percept["senses"].get("carrying"))
        if self.clock % DAY < minutes and "costs" in state:
            self.close(state["costs"])
        return {"diary": self.days, "looks": self.looks}

    def work(self, state, percept, minutes):
        """Minutes stay with an errand until it brings something, and then with what it brought."""
        if state.get("errand") and any(thing == state.get("intention") for _, thing in self.doing.values()):
            key = f"{state['errand']} {state['intention']}"
            self.toil[key] = self.toil.get(key, 0) + minutes
        for c in (c for c in state.get("commands", ()) if "do" in c):       # and not a "stop that"
            self.doing[c["id"]] = [c["do"], c.get("target")]
        holds = percept["senses"].get("carrying")
        for e in percept["events"]:
            if e["type"].startswith("action_") and e["type"] != "action_started":
                verb, thing = self.doing.pop(e["action"], ("go_to", None))
                if e["type"] == "action_done" and verb != "go_to" and holds not in (None, "nothing"):
                    key, brings = f"{verb} {thing}", self.sources.get(holds, [])
                    if holds != self.held:
                        self.in_hand = 0        # what it held before was put down
                        if key not in brings:
                            brings = self.sources[holds] = [*brings, key]
                    if key in brings:           # and not a sleep with fish in hand
                        self.in_hand += self.toil.pop(key, 0)

    def filled(self, what, errand):
        """An amount rose. If the actor was just putting something there, its work went into this."""
        if errand in self.toil and self.in_hand:
            spent = self.in_hand + self.toil.pop(errand)
            self.hours[what] = self.hours.get(what, 0) + spent / 60
            self.in_hand = 0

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
            "acts": {k: n for k, n in acts.items() if n}, "loads": self.loads, "news": self.news,
            "first": self.first, "least": self.least, "most": self.most, "filling": self.hours}]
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


# ---- a season's account

def stretches(days, turning):
    """The days cut where one of the senses in `turning` changed: [(name, days)]."""
    out = []
    for d in days:
        name = ", ".join(max(d["senses"][s], key=d["senses"][s].get) for s in turning if s in d["senses"])
        if not out or out[-1][0] != name:
            out.append((name, []))
        out[-1][1].append(d)
    return out


def never_needed(days, what, settle=3):
    """(highest, its day, lowest since) for a store, or None if its highest point is too recent.

    Counted from the highest point on: before that a store is still being built up, and says
    nothing about how much of it will be needed.
    """
    seen = [d for d in days if what in d["most"]]
    if not seen:
        return None
    top = max(seen, key=lambda d: d["most"][what])
    after = [d["least"][what] for d in seen if d["day"] > top["day"]]
    if days[-1]["day"] - top["day"] < settle or not after:
        return None
    return top["most"][what], top["day"], min(after)


def tell_seasons(days, turning):
    """Lines: each store in each season, then what of it was never needed so far."""
    stores = sorted({w for d in days for w in d["amounts"]})
    lines, before = [], {}
    for name, some in stretches(days, turning):
        lines.append(f"- {name}, days {some[0]['day']} to {some[-1]['day']}:")
        total = lambda which, w: sum(d[which].get(w, 0) for d in some)
        for w in stores:
            low = [d["least"][w] for d in some if w in d["least"]]
            if not low:
                continue
            first = before.get(w, next(d["first"][w] for d in some if w in d["first"]))
            rose, hours = total("rose", w), total("filling", w)
            lines.append(
                f"  - {w}: {first:.3g} at first, {some[-1]['amounts'][w]:.3g} at the end, "
                f"never below {min(low):.3g}; "
                + (f"{rose:.3g} came in" if rose >= 0.05 else "nothing came in")
                + (f", for {hours:.0f} hours of work" if hours >= 0.5 else "")
                + f"; {total('used', w):.3g} used, {total('lost', w):.3g} went otherwise")
        before = some[-1]["amounts"]
    for w in stores:
        spare = never_needed(days, w)
        # Only of what it has drawn on since: a roof is not used up, and seed is kept for spring.
        if spare and spare[2] >= 0.05 and sum(d["used"].get(w, 0) for d in days[spare[1]:]) >= 0.05:
            lines.append(f"- {w} was highest on day {spare[1]}, at {spare[0]:.3g}. Since then it never fell "
                         f"below {spare[2]:.3g}: that much was not needed so far.")
    return lines
