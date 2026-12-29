"""The router: does this deserve thought, and from how strong a mind?

Most of life should pass without thinking. The router works in two stages:

1. Noticing (code). Cheap and generous: picks out moments that might matter.
2. Judging. Two separate questions: is it worth stopping to think, and would a
   mistake be grave? The first decides whether, the second decides who.

Judging is done either by Jev (ask="jev") or by hand-set rules (ask="code"). With ask="unease" neither: only what unease.py
noticed is thought about, in its words.
The rules are the baseline that Jev has to beat. Whatever the answer, the gut
keeps choosing actions meanwhile.
"""
from contract import CORE_EVENTS
from describe import describe
from mind import Module
from models import jev_request

QUESTIONS = {
    "think": {
        "type": "noul",
        "instructions": "A simulated creature runs on habit and instinct, which handle ordinary "
                        "life well. Is what it just noticed worth stopping to think about?",
        "criteria": {
            "true": "Instinct is likely to keep doing the wrong thing here: something no longer "
                    "works as it did, a need keeps falling although the creature acts on it, the "
                    "current plan does not fit, or nothing like this has happened before.",
            "false": "Instinct or the current plan already covers it: a need is a little low and "
                     "a known place serves it, a small surprise, or a passing discomfort."}},
    "grave": {
        "type": "noul",
        "instructions": "If the creature gets its next plan wrong, would that be grave?",
        "criteria": {
            "true": "It could die or be harmed for good, or earlier plans for this same problem "
                    "have already failed.",
            "false": "A mistake would cost some time or comfort and could be put right."}}}


class Router(Module):
    name = "router"
    COVERED = 3                 # how much rarer thinking is while a rule of thumb covers it
    JEV_MINUTES = 1 / 60        # a snap judgement: about a second

    def __init__(self, ask="code", repeat=120, bar=0.5, weariness=0.4, grave=0.6,
                 danger=0.75, vital_danger=0.4, gap=240, urgent_gap=60):
        if ask not in ("code", "jev", "unease"):
            raise ValueError(ask)
        self.ask = ask
        # Jev: how sure it must be. The bar is raised just after thinking and
        # comes down again, halving every hour: thinking has a cost.
        self.bar, self.weariness, self.grave = bar, weariness, grave
        self.repeat = repeat                # minutes before the same thing is noticed again
        # Rules: deficits that count as danger, and minutes between thoughts.
        self.danger, self.vital_danger = danger, vital_danger
        self.gap, self.urgent_gap = gap, urgent_gap
        self.clock, self.last = 0, None     # last = when it last chose to think
        self.decision, self.due = 0, False
        self.alarmed = set()
        self.levels = {}                    # need -> how low it was when last looked at
        self.seen = {}                      # thing noticed -> when
        self.noticed = []                   # collected and not yet judged
        self.asking = None                  # the question put to Jev: id, noticed
        self.count, self.route = 0, None
        self.felt = 0                       # the last unease looked at
        self.history = []                   # every judgement, for looking at later

    def step(self, state, percept, rng):
        self.clock += percept["nature"].tick_minutes
        thoughts = []
        for a in percept["answers"]:
            if self.asking and a["id"] == self.asking["id"]:
                self.judge(a["answer"])
        # One matter at a time: wait until the last verdict has been acted on.
        n = self.route["n"] if self.route else None
        busy = self.asking or state.get("thinking_about") or state.get("routed", n) != n
        if state.get("deficit") is not None:
            if self.ask == "jev":
                self.notice(state, percept)
                if self.noticed and self.due and not busy:
                    thoughts = [self.question(state, percept)]
            elif self.ask == "unease":
                x, danger = state.get("unease"), self.danger_now(state, percept["nature"]) if self.due and not busy else None
                if danger:              # whatever else is asked, or quiet
                    # Grave too if something was noticed lately: then what was thought about it did not keep her from this.
                    grave = x and x["minute"] > self.clock - 4 * 1440 or any(state["deficit"][k] >= self.vital_danger for k in percept["nature"].vital)
                    self.send(danger, "opus" if grave else "sonnet")
                elif x and x["n"] > self.felt and not busy and (self.last is None or self.clock - self.last >= self.urgent_gap):
                    self.felt = x["n"]
                    nature = percept["nature"]
                    # Grave: life is running out, or what was thought about it lately did not end it.
                    grave = x["again"] or any(state["deficit"][k] >= self.vital_danger for k in nature.vital)
                    self.send(f"you noticed: {x['what']} What might help: {x['instead']}", "opus" if grave else "sonnet")
            elif self.due and not busy:
                self.rules(state, percept["nature"])
        self.due = state.get("decision", 0) != self.decision    # memory needs one tick more
        self.decision = state.get("decision", 0)
        return {"thoughts": thoughts, "route": self.route}

    def send(self, reason, tier, **more):
        """Record a judgement; with a tier, the deliberator will pick it up."""
        self.history.append({"minute": self.clock, "reason": reason, "tier": tier, **more})
        if tier:
            self.last = self.clock
            self.count += 1
            self.route = {"n": self.count, "reason": reason, "tier": tier}

    # ---- judging by Jev

    def notice(self, state, percept):
        """Collect whatever might matter. Better too much than too little."""
        nature = percept["nature"]
        d = nature.urges(state["deficit"])
        def see(key, text):
            if self.clock - self.seen.get(key, -self.repeat) >= self.repeat:
                self.seen[key] = self.clock
                self.noticed.append(text)
        for e in percept["events"]:
            if e["type"] not in CORE_EVENTS or e["type"] in ("heard", "saw"):
                see(f"event {e['text']}", e["text"])
            elif e["type"] in ("action_failed", "action_rejected"):
                see(e["type"], f"an action did not work: {e['text']}")
            elif e["type"] == "hurt":
                see(f"hurt {percept['here']}", "something hurt you"
                    + (f" at {percept['here']}" if percept["here"] else ""))
        for k, v in d.items():
            level = sum(v >= x for x in ((.2, .4, .6) if k in nature.vital else (.4, .6, .8)))
            if level > self.levels.get(k, 0):
                see(f"low {k} {level}", f"{k} has fallen to {100 * (1 - state['deficit'][k]):.0f}")
            self.levels[k] = level
        if not self.due:
            return
        error = state.get("prediction_error", 0.0)
        if abs(error) >= 0.03:
            see(f"surprise {error > 0}", "the last errand went much %s than expected"
                % ("better" if error > 0 else "worse"))
        for e in state.get("recent", [])[-1:]:
            for need in nature.serves(e["kind"]):
                if 1 - e["before"][need] >= 0.3 and e["change"][need] <= 0:
                    see(f"useless {e['place']} {need}",
                        f"{e['place']} should have helped {need} but did not")
        worst = max(d.values())
        if worst >= 0.4 and state.get("familiarity", 1.0) < 0.5:
            see("unfamiliar", "nothing you remember is much like this")
        if worst >= 0.4 and state.get("doubt", 0.0) > 0.9:
            see("unsure", "two urges are almost equally strong")

    def question(self, state, percept):
        self.count += 1
        self.asking = {"id": f"r{self.count}", "noticed": self.noticed}
        since = None if self.last is None else round((self.clock - self.last) / 60, 1)
        about = {"just_noticed": self.noticed, "hours_since_it_last_stopped_to_think": since,
                 "what_the_creature_knows": describe(state, percept)}
        self.noticed = []
        return {"id": self.asking["id"], "cost_ticks": percept["nature"].ticks(self.JEV_MINUTES),
                "model": "jev",
                "request": jev_request(about, QUESTIONS)}

    def judge(self, answers):
        asked, self.asking = self.asking, None
        think, grave = answers["think"]["noul"], answers["grave"]["noul"]
        bar = self.bar
        if self.last is not None:
            bar += self.weariness * 0.5 ** ((self.clock - self.last) / 60)
        tier = None if think < bar else "opus" if grave >= self.grave else "sonnet"
        self.send("; ".join(asked["noticed"]), tier, think=think, grave=grave, bar=round(bar, 3))

    # ---- judging by rules

    def limit(self, need, nature):
        return self.vital_danger if need in nature.vital else self.danger

    def rules(self, state, nature):
        reason = self.reason_to_think(state, nature)
        if reason:
            # Grave: life itself is running out, or thinking about this trouble did
            # not end it. Surprises do not count: they recur in any ordinary life.
            vital = any(state["deficit"][k] >= self.vital_danger for k in nature.vital)
            again = not reason.startswith("surprised") and any(h["reason"] == reason and self.clock - h["minute"] <= 720
                        for h in self.history[-3:])
            self.send(reason, "opus" if vital or again else "sonnet")

    def reason_to_think(self, state, nature):
        danger = self.danger_now(state, nature)
        if danger:
            return danger
        d = nature.urges(state["deficit"])
        since = self.clock - self.last if self.last is not None else float("inf")
        slower = self.COVERED if state.get("covered") else 1
        if since < self.gap * slower:
            return None
        worst = max(d, key=d.get)
        recent = state.get("recent", [])[-3:]
        if (d[worst] >= 0.5 and len(recent) == 3
                and all(e["change"][worst] <= 0 for e in recent)):
            return f"stuck: {worst} is low and the last three errands did not help"
        if abs(state.get("prediction_error", 0.0)) >= 0.06:
            return "surprised: the last errand turned out very different from expected"
        if d[worst] >= 0.4 and state.get("familiarity", 1.0) < 0.5:
            return "unfamiliar: nothing remembered is much like this"
        if d[worst] >= 0.5 and state.get("doubt", 0.0) > 0.9:
            return "unsure: two urges are almost equally strong"
        return None

    def danger_now(self, state, nature):
        """A need newly very low, if thinking about it is due."""
        d = nature.urges(state["deficit"])
        self.alarmed = {k for k in self.alarmed if d[k] > self.limit(k, nature) - 0.15}
        since = self.clock - self.last if self.last is not None else float("inf")
        slower = self.COVERED if state.get("covered") else 1
        danger = {k for k in d if d[k] >= self.limit(k, nature)} - self.alarmed
        if danger and since >= self.urgent_gap * slower:
            self.alarmed |= danger
            return "danger: %s very low" % " and ".join(sorted(danger))
        return None
