"""Rules of thumb: what thinking leaves behind when its plan has expired.

A model writes a rule once, while it is thinking anyway. From then on plain
code applies it at every choice, for free.

Code does not judge rules, it only keeps the evidence for the model to judge
next time it thinks. A first version did judge them, by how the actor felt
three hours after each choice. It dropped rules that would have saved a life
(resting pays off over days) and kept deadly ones that were always followed
(nothing to compare with).
"""
from mind import WANDER, Module


class Rules(Module):
    """Keeps rules and leans on those that fit the moment.

    A rule: {"when": [{"need", "is": "below" or "above", "level": 0 to 100}],
    "place", "lean": -1 to 1, "why"}. It leans only while all of `when` holds.
    """
    name = "rules"

    def __init__(self, most=8, worse=0.1):
        self.most = most
        self.worse = worse          # loss of health since adoption that casts doubt on a rule
        self.clock, self.count, self.decision = 0, 0, 0
        self.rules = {}             # id -> rule, with since, start, followed, chances
        self.active = []            # ids that fit the moment
        self.log = []               # what was learned and dropped, for looking at later

    @staticmethod
    def fits(rule, deficit):
        level = {k: 100 * (1 - d) for k, d in deficit.items()}
        return all(level[c["need"]] < c["level"] if c["is"] == "below"
                   else level[c["need"]] > c["level"] for c in rule["when"])

    def note(self, what, id):
        self.log.append({"minute": self.clock, "what": what, "id": id, **self.rules[id]})

    def forget(self, id, why):
        self.note(why, id)
        del self.rules[id]

    def add(self, rule, deficit):
        rule = {**rule, "lean": min(max(rule["lean"], -1), 1),
                "place": WANDER if rule["place"] == "wander" else rule["place"]}
        gist = lambda r: (r["place"], r["lean"] > 0,
                          sorted((c["need"], c["is"]) for c in r["when"]))
        for id, old in list(self.rules.items()):
            if gist(old) == gist(rule):
                if all(old[k] == rule[k] for k in ("when", "lean")):
                    return                  # already known; keep its record
                self.forget(id, "replaced")
        self.count += 1
        self.rules[f"R{self.count}"] = {**rule, "since": self.clock, "start": dict(deficit),
                                        "followed": 0, "chances": 0}
        self.note("learned", f"R{self.count}")
        if len(self.rules) > self.most:
            self.forget(next(iter(self.rules)), "crowded out")      # the oldest

    def step(self, state, percept, rng):
        nature, d = percept["nature"], percept["deficit"]
        self.clock += nature.tick_minutes
        if state.get("decision", 0) != self.decision:
            self.decision = state["decision"]
            for r in (self.rules[i] for i in self.active):
                r["chances"] += 1
                r["followed"] += (state["intention"] == r["place"]) == (r["lean"] > 0)
        for id in state.get("dropped_rules", ()):
            if id in self.rules:
                self.forget(id, "taken back")
        for rule in state.get("new_rules", ()):
            self.add(rule, d)
        self.active = [i for i, r in self.rules.items() if self.fits(r, d)]
        bids = {}
        for r in (self.rules[i] for i in self.active):
            bids[r["place"]] = bids.get(r["place"], 0.0) + r["lean"]
        holding = lambda r: all(d[k] - r["start"][k] <= self.worse for k in nature.vital)
        return {"rules": {i: dict(r) for i, r in self.rules.items()}, "rules_clock": self.clock,
                "rules_now": list(self.active), "rule_bids": bids,
                # While health holds, a rule covers the moment: less to think about.
                "covered": any(holding(self.rules[i]) for i in self.active)}


def tell_rule(r):
    when = " and ".join(f"{c['need']} is {c['is']} {c['level']:g}" for c in r["when"])
    place = "wander" if r["place"] == WANDER else r["place"]
    return f"{'when ' + when if when else 'always'}, {place} {r['lean']:+g}"


def tell_record(r, clock, deficit):
    change = ", ".join(f"{k} {100 * (1 - r['start'][k]):.0f} to {100 * (1 - deficit[k]):.0f}"
                       for k in deficit)
    return (f"in force {(clock - r['since']) / 60:.0f} hours, went along with it "
            f"{r['followed']} of {r['chances']} times; since then {change}")
