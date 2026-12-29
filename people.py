"""Knowing other people: who did what, whose things are whose, and what is still open between us.

Plain code; no model is called. Nothing here knows which world it is in. docs/design/neighbours.md says why.

    People      remembers each person: where they were last seen, what they did and said, what went each way.
                Notices when something of one's own has become less, and does not guess who it was.
    Restraint   holds the gut back from using up what belongs to others. Helping with it is free.
    Matters     what is unfinished between two people: it is kept, broken, taken back, or one cannot tell.

The profile says whose things are whose, and how much that and one's own word count:
    "mine": [thing, ...]    "theirs": {person: [thing, ...]}    "respect": 0 to 1    "word": 0 to 1

What words mean is not worked out here. Whoever understands them publishes, one batch at a time,
    state["understood"] = {"n": 1, "matters": [matter, ...], "changes": [{"with", "what", "to": outcome}, ...]}
    matter: {"with": person, "kind": one of KINDS, "what": text, "from": minute, "by": minute or None,
             "needs": what would settle it (or None), "trace": tests that show it later (optional, see goals.py),
             "steps": a skill that keeps one's own word (optional)}
    needs:  {"who": person or "me", "did": verb, "target": thing or "me" or person, "what": what was carried (optional)}
        or  {"who": person or "me", "at": thing}            to be there, in that time; one's own is kept by meeting `with`, or by waiting half the time
    A test in `trace` may also say {"thing", "state", "more": 0.1}: since the words were said it rose so much between two looks.
Minutes are counted from the start of this mind's life.

Not in MODULES: pass them as extras.
"""
from goals import Conditions
from mind import PERSON, Module, minutes_to

KINDS = ("promised me", "promised by me", "asked me", "asked by me")


def uses_up(nature, verb):
    """Does this act use something up, or only add to it or care for it?"""
    how = nature.verbs.get(verb, {})
    return bool(how.get("serves") or how.get("takes") or how.get("forever"))


def near(percept):
    return sorted(n for n, x in percept["seen"].items() if x["minutes"] == 0 and x["kind"] != PERSON)


class Hands:
    """What one was doing with what, until it ends."""

    def begin_hands(self):
        self.doing, self.held, self.speaking = {}, None, {}

    def ended(self, state, percept):
        """[(verb, thing, what was carried there or away)] for one's own acts that were completed just now."""
        for c in state.get("commands", ()):
            if c.get("target") is not None:
                self.doing[c["id"]] = [c["do"], c["target"]]
        for c in state.get("speech", ()):
            self.speaking[c["id"]] = [c.get("to"), c["words"]]
        out, said = [], []
        now = percept["senses"].get("carrying")
        for e in percept["events"]:
            if e["type"].startswith("action_") and e["type"] != "action_started":
                act, words = self.doing.pop(e["action"], None), self.speaking.pop(e["action"], None)
                if act and e["type"] == "action_done" and act[0] != "go_to":
                    takes = percept["nature"].verbs.get(act[0], {}).get("takes")
                    out.append((*act, now if takes else self.held))
                if words and e["type"] == "action_done":
                    said.append(words)
        self.held = now
        return out, said


class People(Hands, Module):
    name = "people"
    SOON = 60           # minutes for which "where I last saw them" is the best guess
    AGAIN = 180         # after looking somewhere in vain, not there again for so long
    LATELY = 360        # who was seen in the hours before something went missing
    KEEP = 300          # how many words and sightings of each person are kept; what touched one's own is kept for good

    def __init__(self):
        self.clock = 0
        self.met = {}           # person -> {"seen": where and how last, "dealings": [...], "vain": {thing: when}}
        self.own = {}           # "thing state" -> [value, when last seen, share usually lost in an hour, most ever]
        self.spent = set()      # what an act of one's own elsewhere has used from
        self.missing = []       # what became less, and nobody was seen
        self.begin_hands()

    def person(self, name):
        return self.met.setdefault(name, {"seen": None, "dealings": [], "vain": {}})

    def note(self, who, **deal):
        p = self.person(who)
        p["dealings"].append({"when": self.clock, **deal})
        light = [d for d in p["dealings"] if d["how"] in ("said", "seen")]
        if len(light) > self.KEEP:
            p["dealings"].remove(light[0])

    def step(self, state, percept, rng):
        nature, profile = percept["nature"], percept["nature"].temperament
        self.clock += nature.tick_minutes
        mine, theirs = set(profile.get("mine", ())), {t: o for o, ts in profile.get("theirs", {}).items() for t in ts}
        here, dealt = near(percept), []

        def deal(who, by, verb, target, what, text):
            owner = "me" if target in ("me", *mine) else theirs.get(target) or (target if target in self.met else None)
            touches = owner == "me" if by != "me" else owner == who
            how = "seen" if not touches else ("used " if uses_up(nature, verb) else "helped ") + ("me" if by != "me" else "them")
            x = {"by": by, "did": verb, "target": target, "what": what, "how": how, "text": text}
            self.note(who, **x)
            dealt.append({"who": who, **x})

        for name, x in percept["seen"].items():
            if x["kind"] == PERSON:
                self.person(name).update(seen={"when": self.clock, "at": here, **x.get("state", {})}, vain={})
        for name, p in self.met.items():
            if name not in percept["seen"]:
                p["vain"] = {t: w for t, w in {**p["vain"], **dict.fromkeys(here, self.clock)}.items()
                             if self.clock - w < self.AGAIN}
        for e in percept["events"]:
            if e["type"] == "saw" and e.get("by"):
                target = "me" if e.get("target") == "you" else e.get("target")
                deal(e["by"], e["by"], e["did"], target, e.get("what"), e["text"])
            elif e["type"] == "heard" and e.get("by"):
                self.note(e["by"], by=e["by"], how="said", to=["me" if x == "you" else x for x in e["to"] or ()], text=e["words"])
        acts, said = self.ended(state, percept)
        for verb, thing, what in acts:
            who = theirs.get(thing) or (thing if thing in self.met else None)
            if who:
                deal(who, "me", verb, thing, what, f"you: {verb.replace('_', ' ')}, {thing}")
        for to, words in said:
            for who in to or [n for n, x in percept["seen"].items() if x["kind"] == PERSON]:
                self.note(who, by="me", how="said", to=[who], text=words)
        self.look_after(nature, percept, mine, here, acts, dealt)
        return {"people": self.met, "dealt": dealt, "missing": self.missing, "whereabouts": {
            n: self.where(n, profile, percept) for n in {*self.met, *profile.get("theirs", {})} if n not in percept["seen"]}}

    def where(self, name, profile, percept):
        """The thing to go to if one wants to find them, or None: no idea just now."""
        p, home = self.met.get(name) or {"seen": None, "vain": {}}, profile.get("theirs", {}).get(name, ())
        last, guesses = p["seen"], list(home[:1])
        if last and last["at"]:
            guesses.insert(0 if self.clock - last["when"] < self.SOON else 1, last["at"][0])
        return next((g for g in guesses if g not in p["vain"] and (g in percept.get("paths", {}) or g in percept["seen"])), None)

    def look_after(self, nature, percept, mine, here, acts, dealt):
        """Has something of one's own become less than it should be? Only what can be taken counts."""
        touched = {t for _, t, _ in acts} | {t for _, t in self.doing.values()} | {d["target"] for d in dealt}
        self.spent |= {t for v, _, _ in acts for t in nature.verbs[v].get("spends", ())}    # used up from afar: known when next seen
        self.spent |= {d["target"] for d in dealt if d["how"] == "used me"}                 # seen on the way out: that explains it
        for t in sorted(mine.intersection(here)):
            thing = percept["seen"][t]
            for k, v in thing.get("state", {}).items():
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    continue
                key = f"{t} {k}"
                was, when, usual, most = self.own.get(key, (v, self.clock, 0.0, v))
                hours, lost = (self.clock - when) / 60, was - v
                if self.takable(nature, t) and t not in touched | self.spent and lost > 0.05 * most + 3 * usual * hours * was:
                    self.missing.append({"when": self.clock, "thing": t, "what": k, "was": was, "is": v, "since": when, "about": sorted(
                        n for n, p in self.met.items() if p["seen"] and p["seen"]["when"] >= when - self.LATELY)})
                elif t not in touched and hours >= 1 and was > 0:
                    usual += 0.3 * (max(0.0, lost) / was / hours - usual)
                self.own[key] = [v, self.clock, usual, max(most, v)]
            self.spent.discard(t)

    @staticmethod
    def takable(nature, thing):
        """Can somebody carry it off or use it up? By every kind this thing has had, as far as is known."""
        kind = nature.temperament.get("knows", {}).get(thing)
        return any(uses_up(nature, v) for v in nature.uses(kind)) if kind else True


class Restraint(Module):
    """What belongs to others does not draw one, unless one's life is at stake. It gives way between two levels of the worst vital need."""
    name = "restraint"
    GIVES = (0.4, 0.8)

    def step(self, state, percept, rng):
        nature, profile = percept["nature"], percept["nature"].temperament
        worst, (low, high) = max((percept["deficit"][k] for k in nature.vital), default=0.0), self.GIVES
        firm = profile.get("respect", 1.0) * (1 - min(1.0, max(0.0, (worst - low) / (high - low))))
        return {"restraint": {t: firm for ts in profile.get("theirs", {}).values() for t in ts},
                "harmless": [v for v in nature.verbs if not uses_up(nature, v)]}


class Matters(Conditions, Module):
    """What is unfinished between two people. Each matter ends once: kept, kept late, broken, taken back, or not known."""
    name = "matters"
    LATE = 3 * 1440         # so long after the time it can still be made good
    THERE = 0.9             # one can say that nothing happened only after being there for this share of the time

    def __init__(self):
        self.take_nothing_yet()
        self.open, self.over, self.heard_of, self.count = [], [], 0, 0

    def step(self, state, percept, rng):
        self.take_note(state, percept)          # moves the clock
        new, events = state.get("understood") or {"n": 0}, []
        if new["n"] != self.heard_of:
            self.heard_of = new["n"]
            for m in new.get("matters", ()):
                self.count += 1
                self.open.append({"trace": None, "steps": None, **m, "id": f"m{self.count}", "state": "open",
                                  "rose": [], "then": {x["thing"]: dict(({**state.get("known", {}), **percept["seen"]}.get(x["thing"]) or {}).get("state", {})) for x in m.get("trace") or ()},
                                  "said": self.clock, "there": 0, "minutes": 0, "own": False})
            for c in new.get("changes", ()):
                for m in [m for m in self.open if (m["with"], m["what"]) == (c["with"], c["what"])][:1]:
                    self.settle(m, c["to"], events)
        for m in list(self.open):
            self.look(m, state, percept, events)
        for m in self.over:
            if m["state"] == "broken" and "did" in (m["needs"] or {}) and self.clock <= m["ended"] + self.LATE and self.met(m, state, percept):
                self.settle(m, "kept late", events)
        return {"matters": self.open, "settled": self.over, "own_events": events, "word_given": [
            {"aim": f"keep your word to {m['with']}: {m['what']}", "skill": m["id"], "steps": m["steps"], "pull": percept["nature"].temperament.get("word", 0.7)}
            for m in self.open if m["kind"] == "promised by me" and m["steps"] and m["state"] == "open" and self.clock >= m["from"] - self.way(m, percept)]}

    @staticmethod
    def way(m, percept):
        """Minutes to set out early: only for being somewhere at a time."""
        return percept.get("paths", {}).get((m["needs"] or {}).get("at"), 0) + 5 if "at" in (m["needs"] or {}) else 0

    def met(self, m, state, percept):
        """Has what settles it just happened before one's eyes?"""
        n = m["needs"]
        if not n or self.clock < m["from"]:
            return False
        if "at" in n:
            return n["at"] in near(percept) and (n["with"] if n["who"] == "me" else n["who"]) in percept["seen"]
        return any(d["by"] == n["who"] and d["did"] == n["did"] and d["target"] == n["target"] and n.get("what") in (None, d["what"])
                   for d in state.get("dealt", ()))

    def look(self, m, state, percept, events):
        n = m["needs"] or {}
        if self.met(m, state, percept):
            return self.settle(m, "kept", events)
        place = n.get("at") or n.get("target")
        if self.clock >= m["from"]:
            m["minutes"] += percept["nature"].tick_minutes
            m["there"] += percept["nature"].tick_minutes * (place in near(percept))
        for i, x in enumerate(m["trace"] or ()):            # how it was at the last look; a storm may undo it before the day is over
            now = percept["seen"].get(x["thing"], {}).get("state", {}).get(x["state"]) if "more" in x else None
            if now is not None:
                was = m["then"].setdefault(x["thing"], {}).get(x["state"], now)
                if now - was >= x["more"] and i not in m["rose"]:
                    m["rose"].append(i)
                m["then"][x["thing"]][x["state"]] = now
        m["own"] |= any(d == f"{n.get('did')} {place}" for d in self.just)      # then what shows proves nothing about them
        if m["by"] is None or self.clock <= m["by"]:
            return
        if "at" in n and n["who"] == "me":
            return self.settle(m, "kept" if m["there"] >= 0.5 * m["minutes"] else "broken", events)
        sure = n.get("who", "me") == "me" or place == "me" or m["there"] >= self.THERE * m["minutes"]
        shown = bool(m["rose"]) and not m["own"]        # what shows counts for more than not having seen it done
        if sure and not shown:
            return self.settle(m, "broken", events)
        if m["trace"] and not m["own"]:
            things = {x["thing"] for x in m["trace"]}
            if not things <= set(near(percept)):
                if m["state"] == "open":
                    m["state"] = "due"
                    events.append(self.event(m, "due", f"the time is up and you have not seen whether {m['with']} did it: {m['what']}"))
                return
            return self.settle(m, "kept" if all(i in m["rose"] if "more" in x else self.holds(x, percept["seen"], percept) for i, x in enumerate(m["trace"])) else "broken", events)
        self.settle(m, "not known", events)

    def event(self, m, how, text):
        return {"type": "matter", "id": m["id"], "with": m["with"], "kind": m["kind"], "how": how, "text": text}

    def settle(self, m, how, events):
        if m in self.open:
            self.open.remove(m)
            self.over.append(m)
        m["state"], m["ended"] = how, self.clock
        events.append(self.event(m, how, tell_matter(m)))


ENDS = {"kept": "it was done", "kept late": "it was done, but late", "taken back": "it was taken back", "answered": "it was answered",
        "not known": "you do not know whether it was done"}


def tell_matter(m, clock=None):
    who = {"promised me": f"{m['with']} promised you", "promised by me": f"you promised {m['with']}", "asked me": f"{m['with']} asked you",
           "asked by me": f"you asked {m['with']}"}[m["kind"]]
    if m["state"] in ("open", "due"):
        left = "" if m["by"] is None or clock is None else "; the time is up, and you have not seen whether it was done" if clock > m["by"] else f"; {(m['by'] - clock) / 60:.0f} hours left"
        return f"{who}: {m['what']}{left}"
    return f"{who}: {m['what']}: " + ENDS.get(m["state"], "it was not answered in time" if m["kind"].startswith("asked") else "it was not done")


def tell_people(state, clock, last=6):
    """What is known of each person, for whoever thinks. Facts only."""
    out = []
    ago = lambda t: "just now" if clock - t < 5 else f"{clock - t} minutes ago" if clock - t < 90 else f"{(clock - t) / 60:.0f} hours ago" if clock - t < 1440 else f"{(clock - t) / 1440:.1f} days ago"
    for name, p in sorted(state.get("people", {}).items()):
        s = p["seen"]
        out.append(f"{name}: " + (f"last seen {ago(s['when'])}, {'near ' + s['at'][0] if s['at'] else 'on the way'}, looking {s.get('looks', 'as usual')}" if s else "not seen here yet"))
        sums = {}
        for d in p["dealings"]:
            if d["how"] not in ("said", "seen"):
                sums[d["how"]] = sums.get(d["how"], 0) + 1
        words = {}
        for m in state.get("settled", ()):
            if m["with"] == name and m["kind"] == "promised me":
                words[m["state"]] = words.get(m["state"], 0) + 1
        say = {"helped me": "did something for you or gave you something", "used me": "took or used something of yours",
               "helped them": "you did something for them", "used them": "you took or used something of theirs"}
        out += [f"  {say[k]}: {n} times" for k, n in sums.items()]
        if words:
            out.append("  promises to you: " + ", ".join(f"{n} {k}" for k, n in words.items()))
        out += [f"  - {ago(d['when'])}: " + (f"{'you' if d['by'] == 'me' else d['by']} said: {d['text']}" if d["how"] == "said" else d["text"])
                for d in p["dealings"][-last:]]
    out += [f"open: {tell_matter(m, clock)}" for m in state.get("matters", ())]
    out += [f"missing: {ago(x['when'])} there was less {x['what']} in your {x['thing']} than you had left ({x['was']:g}, now {x['is']:g}); you did not see why"
            for x in state.get("missing", ())[-3:]]
    return out
