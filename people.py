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
             "steps": a skill that keeps one's own word (optional),
             "after": the `what` of another matter with the same person (optional): this one counts only once that is done, and falls away if it is not}
    needs:  {"who": person or "me", "did": verb, "target": thing or "me" or person, "what": what was carried, or a list of what will do (optional)}
        or  {"who": person or "me", "at": thing}            to be there, in that time; one's own is kept by meeting `with`, or by waiting half the time
        or  {"who": person or "me", "look_at": thing}       to go and see how it is there; kept by having been there, and what it looked like is kept with it (`saw`)
        or  {"who": person or "me", "tell": thing or None, "with": person}      to tell them something, about a thing if one was named. Only words can end it
             "when": {"sense", "is": [value]} or None (only with `exact`): it begins when this is so, and was nothing to do before,
             "if": {"thing", "looks": [kind, ...], "not": bool} (optional): it counts only if the thing looks so (or not so) when one next sees it there, and falls away otherwise
    A test in `trace` may also say {"thing", "state", "more": 0.1}: since the words were said it rose so much between two looks.
Minutes are counted from the start of this mind's life.

Not in MODULES: pass them as extras.
"""
import re

from goals import Conditions
from mind import PERSON, Module, minutes_to

KINDS = ("promised me", "promised by me", "asked me", "asked by me", "taken by me")      # the last only with temptation.py


def uses_up(nature, verb):
    """Does this act use something up, or only add to it or care for it?"""
    how = nature.verbs.get(verb, {})
    return bool(how.get("serves") or how.get("takes") or how.get("forever") or how.get("spoils"))


def takers(rules, nature, held):
    """What the steps of a skill use up of others' things without leave (`held`: what one is held back from): {thing: [whose, [act]]}"""
    owner, out = {t: who for who, ts in nature.temperament.get("theirs", {}).items() for t in ts}, {}
    for verb, thing in (r["do"] for r in rules):
        if thing in owner and thing in held and uses_up(nature, verb) and verb not in out.setdefault(thing, [owner[thing], []])[1]:
            out[thing][1].append(verb)
    return out


def near(percept):
    """The things here. Not what one cannot go to, such as tracks or somebody one cannot make out."""
    ways = percept.get("paths")
    return sorted(n for n, x in percept["seen"].items() if x["minutes"] == 0 and x["kind"] != PERSON and (not ways or n in ways))


import agreed      # noqa: E402  (it needs uses_up)


class Hands:
    """What one was doing with what, until it ends."""

    def begin_hands(self):
        self.doing, self.held, self.speaking = {}, None, {}

    def ended(self, state, percept):
        """[(verb, thing, what was carried there or away)] for one's own acts that were completed just now."""
        for c in state.get("commands", ()):
            if c.get("target") is not None:
                self.doing[c["id"]] = [c["do"], c["target"]]
        for c in [*state.get("speech", ()), *(c for c in state.get("commands", ()) if c.get("do") == "say")]:      # called out (alarm.py)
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

    LINGERS = None      # (least, most) minutes one waits at somebody's house with what one brings them, drawn anew each time, or two who bring each other something pass on the road for days (`waits` in village.py)

    finds_out = False   # does it also keep where one has been oneself? (`finds_out` in village.py)
    SINKS_IN = 3        # minutes
    found = []             # what there is more of than before, and one neither did it nor saw it done (only told with `sees_through`)
    more = []              # the same while it is not yet sure that one did not see who it was
    looked = {}            # thing -> what kind it was when one last saw it (only with `shares`)
    brought = {}           # thing -> when somebody was last seen putting something there
    BEEN = 2 * 1440     # for so long
    STROLL = 30         # minutes out of sight of a place, and nowhere else, that are still the same stay

    def __init__(self, lingers=None, finds_out=False):
        if lingers:
            self.LINGERS = lingers
        if finds_out:
            self.finds_out = True
        self.been = []          # [{"at", "from", "to", "was": {thing: kind}, "did": {"verb thing": times}}], one for each stay away from home
        self.at_door = {}       # person -> [since when one waits at their house, how long one will]
        self.clock = 0
        self.noted = 0
        self.met = {}           # person -> {"seen": where and how last, "dealings": [...], "vain": {thing: when}}
        self.own = {}           # "thing state" -> [value, when last seen, share usually lost in an hour, most ever]
        self.spent = set()      # what an act of one's own elsewhere has used from
        self.missing = []       # what became less or was broken, and nobody was seen
        self.signs = {}         # text -> when: what may tell who was at one's own things, or that somebody was
        self.begin_hands()

    def person(self, name):
        return self.met.setdefault(name, {"seen": None, "dealings": [], "vain": {}})

    def note(self, who, **deal):
        p = self.person(who)
        self.noted += 1
        p["dealings"].append({"id": f"d{self.noted}", "when": self.clock, **deal})
        light = [d for d in p["dealings"] if d["how"] in ("said", "seen")]
        if len(light) > self.KEEP:
            p["dealings"].remove(light[0])

    def step(self, state, percept, rng):
        nature, profile = percept["nature"], percept["nature"].temperament
        self.clock += nature.tick_minutes
        mine, theirs = set(profile.get("mine", ())), {t: o for o, ts in profile.get("theirs", {}).items() for t in ts}
        here, dealt, holds = near(percept), [], state.get("agreed") or {}
        may, lets = holds.get("may", {}), holds.get("lets", {})

        def deal(who, by, verb, target, what, text):
            owner = "me" if target in ("me", *mine) else theirs.get(target) or (target if target in self.met else None)
            touches = owner == "me" if by != "me" else owner == who
            how = "seen" if not touches else ("used " if uses_up(nature, verb) else "harmed " if nature.verbs.get(verb, {}).get("harms") else "helped ") + ("me" if by != "me" else "them")
            x = {"by": by, "did": verb, "target": target, "what": what, "how": how, "text": text}
            if how == "used me" and agreed.granted(lets, target, who, what) or how == "used them" and target in may and what not in may[target].get("keep", ()):
                x.update(leave=True, text=f"{text} (as agreed)")
            self.note(who, **x)
            dealt.append({"who": who, "id": f"d{self.noted}", **x})

        for name, x in percept["seen"].items():
            if x["kind"] == PERSON:
                self.person(name).update(seen={"when": self.clock, "at": here, **x.get("state", {})}, vain={})
        if self.LINGERS:
            self.wait_at_doors(state, percept, here, profile, rng)
        for name, p in self.met.items():
            if name not in percept["seen"]:
                p["vain"] = {t: w for t, w in {**p["vain"], **dict.fromkeys(() if self.waits_for(name) else here, self.clock)}.items()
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
        for h in state.get("heeded", ()):               # what somebody only says stays something they say (see heed.py)
            if h.get("claims") and h["by"] in self.met:
                for d in [d for d in self.met[h["by"]]["dealings"][-20:] if d["how"] == "said" and d["by"] == h["by"] and h["text"].endswith(d["text"])][-1:]:
                    d["claim"] = True
        for x in state.get("weighed", ()):              # and what one knew at that time (see talk.py)
            for d in [d for d in self.met.get(x["by"], {"dealings": ()})["dealings"][-20:] if d.get("claim") and x["text"].endswith(d["text"])][-1:]:
                d["beside"] = x["beside"]
        if self.finds_out:
            self.keep_track(percept, mine, here, acts, profile)
        self.read_signs(percept, mine, here)
        self.look_after(nature, percept, mine, here, acts, dealt, lets)
        own = [{"by": "me", "did": verb, "target": thing, "what": what} for verb, thing, what in acts if thing not in theirs and thing not in self.met]
        return {**({"own_acts": own} if nature.exact else {}), **({"found": self.found} if nature.sees_through else {}), **({"been": self.been} if self.finds_out else {}), "people": self.met, "dealt": dealt, "missing": self.missing, "whereabouts": {
            n: self.where(n, profile, percept) for n in {*self.met, *profile.get("theirs", {})} if n not in percept["seen"]}}

    def keep_track(self, percept, mine, here, acts, profile):
        """Where one has been, what one did there and what it looked like."""
        last = self.been[-1] if self.been else None
        for verb, thing, _ in acts:             # it ended where one still was a minute ago
            if last and (thing in last["was"] or thing in self.met):
                last["did"][f"{verb} {thing}"] = last["did"].get(f"{verb} {thing}", 0) + 1
        if here and not set(here) <= mine:
            at = next((f"{o}'s home" for o, ts in profile.get("theirs", {}).items() if ts and ts[0] in here), here[0])
            if not last or last["at"] != at or self.clock - last["to"] > self.STROLL:
                last = {"at": at, "from": self.clock, "did": {}}
                self.been.append(last)
            last.update(to=self.clock, was={t: percept["seen"][t]["kind"] for t in here})
        self.been = [x for x in self.been if self.clock - x["to"] < self.BEEN]

    def waits_for(self, name):
        since, long = self.at_door.get(name, (0, -1))
        return self.clock - since < long

    def wait_at_doors(self, state, percept, here, profile, rng):
        for name in self.met:
            home = profile.get("theirs", {}).get(name, ())
            brings = state.get("spoken_for") is not None and any(name == s["do"][1] for g in state.get("word_given", ()) for s in g["steps"])
            if name in percept["seen"] or not brings or not set(home) & set(here):
                self.at_door.pop(name, None)
            elif name not in self.at_door and self.clock - self.met[name]["vain"].get(home[0], -self.AGAIN) >= self.AGAIN:
                self.at_door[name] = [self.clock, rng.randint(*self.LINGERS)]

    def where(self, name, profile, percept):
        """The thing to go to if one wants to find them, or None: no idea just now."""
        p, home = self.met.get(name) or {"seen": None, "vain": {}}, profile.get("theirs", {}).get(name, ())
        if self.waits_for(name):
            return home[0]
        last, guesses = p["seen"], list(home[:1])
        if last and last["at"]:
            guesses.insert(0 if self.clock - last["when"] < self.SOON else 1, last["at"][0])
        return next((g for g in guesses if g not in p["vain"] and (g in percept.get("paths", {}) or g in percept["seen"])), None)

    def read_signs(self, percept, mine, here):
        """Noises, somebody one could not make out, tracks at one's own door. What they mean is not worked out here."""
        for e in percept["events"]:
            if e["type"] == "noise" and (e.get("thing") in mine or mine.intersection(here)) or e["type"] == "saw" and not e.get("by") and (e.get("target") == "you" or e.get("target") in mine):
                self.signs[e["text"]] = self.clock
        for x in percept["seen"].values():
            if x["kind"] == "tracks" and x["minutes"] == 0 and mine.intersection(here):
                s = x["state"]
                self.signs[f"there were tracks {'of ' + s['of'] + ' ' if 'of' in s else ''}near your {next(t for t in here if t in mine)}" + (f", leading to {s['lead_to']}" if "lead_to" in s else "")] = self.clock
        self.signs = {s: w for s, w in self.signs.items() if self.clock - w < 1440}

    def lose(self, since, **what):
        signs = [s for s, w in self.signs.items() if w >= since - self.LATELY]       # who slept saw it a minute ago, as far as they know
        self.missing.append({"when": self.clock, **what, "since": since, "about": self.near_since(since), **({"signs": signs} if signs else {})})

    def near_since(self, since):
        return sorted(n for n, p in self.met.items() if p["seen"] and p["seen"]["when"] >= since - self.LATELY)

    def used_there(self, nature, thing, kind, what, lost, since, may):
        """Did it most likely go into what one sees there, such as a fire that burns? Not if it burned before already and somebody was near who has no leave."""
        if not any(x and (x["what"], x["shows"]) == (what, kind) and lost <= x["at_most"] + 0.1 for v in nature.verbs.values() for x in [v.get("into")]):
            return False
        return bool(may) and set(self.near_since(since)) <= set(may) or self.looked.get(thing) not in (None, kind)

    def lose_into(self, since, was, now, thing, kind, what, may):
        """Several times in a day are one thing. It is no news then, if whoever was near may do it."""
        x = next((x for x in reversed(self.missing) if x.get("into") and x["thing"] == thing and self.clock - x["first"] < 1440 and x.get("may") == (may or None)), None)
        if x:
            x.update(when=self.clock, times=x["times"] + 1, much=round(x["much"] + was - now, 2), about=sorted({*x["about"], *self.near_since(since)}), **{"is": now})
        else:
            self.lose(since, thing=thing, what=what, was=was, **{"is": now}, first=self.clock, times=1, much=round(was - now, 2), into=kind, may=may or None)

    def look_after(self, nature, percept, mine, here, acts, dealt, lets):
        """Has something of one's own become less than it should be? Only what can be taken counts."""
        touched = {t for _, t, _ in acts} | {t for _, t in self.doing.values()} | {d["target"] for d in dealt}
        self.spent |= {t for v, _, _ in acts for t in nature.verbs[v].get("spends", ())}    # used up from afar: known when next seen
        self.spent |= {d["target"] for d in dealt if d["how"] == "used me"}                 # seen on the way out: that explains it
        ripe = [x for x in self.more if self.clock - x["at"] > self.SINKS_IN]        # by then one knows whether one saw somebody do it
        self.more = [x for x in self.more if x not in ripe]
        self.found = [x for x in ripe if abs(self.brought.get(x["thing"], -99) - x["at"]) > self.SINKS_IN]
        self.brought = {**self.brought, **{d["target"]: self.clock for d in dealt if d["how"] == "helped me"}}
        for t in sorted(mine.intersection(here)):
            thing = percept["seen"][t]
            ruins = {b for v in nature.verbs.values() for b in (v.get("spoils") or {}).values()}
            if ruins:
                was, when = self.own.get(f"{t} is", (thing["kind"], self.clock))
                if thing["kind"] in ruins and was not in ruins and t not in touched:
                    self.lose(when, thing=t, what="", text=f"your {t} is a {thing['kind']} now, and it was not when you last saw it")
                self.own[f"{t} is"] = [thing["kind"], self.clock]
            for k, v in thing.get("state", {}).items():
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    continue
                key = f"{t} {k}"
                was, when, usual, most = self.own.get(key, (v, self.clock, 0.0, v))
                hours, lost = (self.clock - when) / 60, was - v
                if self.takable(nature, t) and t not in touched | self.spent and lost > 0.05 * most + 3 * usual * hours * was:
                    ok = sorted(n for n in lets.get(t, ()) if agreed.granted(lets, t, n, k, v))
                    if nature.shares and self.used_there(nature, t, thing["kind"], k, lost, when, ok):
                        self.lose_into(when, was, v, t, thing["kind"], k, ok)
                    else:
                        self.lose(when, thing=t, what=k, was=was, **{"is": v}, **({"may": ok} if ok else {}))
                elif nature.sees_through and v > was + 0.3 and t not in touched:
                    self.more.append({"thing": t, "what": k, "more": round(v - was, 2), "since": when, "at": self.clock})
                elif t not in touched and hours >= 1 and was > 0:
                    usual += 0.3 * (max(0.0, lost) / was / hours - usual)
                self.own[key] = [v, self.clock, usual, max(most, v)]
            self.spent.discard(t)
            if nature.shares:
                self.looked = {**self.looked, t: thing["kind"]}

    @staticmethod
    def takable(nature, thing):
        """Can somebody carry it off or use it up? By every kind this thing has had, as far as is known."""
        kind = nature.temperament.get("knows", {}).get(thing)
        return any(uses_up(nature, v) for v in nature.uses(kind)) if kind else True


class Restraint(Module):
    """What belongs to others does not draw one, unless one's life is at stake. It gives way between two levels of the worst vital need.
    With temptation.py it does not give way by itself: it holds until one has made up one's mind, and what a plan takes knowingly is not held back."""
    name = "restraint"
    GIVES = (0.4, 0.8)
    HOLDS = 3.0         # stronger than any need

    def step(self, state, percept, rng):
        nature, profile = percept["nature"], percept["nature"].temperament
        worst, (low, high) = max((percept["deficit"][k] for k in nature.vital), default=0.0), self.GIVES
        firm = profile.get("respect", 1.0) * (1 - min(1.0, max(0.0, (worst - low) / (high - low))))
        free = {t for t in (state.get("agreed") or {}).get("may", ()) if agreed.allowed(t, state, nature, {**state.get("known", {}), **percept["seen"]})}
        theirs, let = [t for ts in profile.get("theirs", {}).values() for t in ts if t not in free], state.get("let")
        over, self.free = getattr(self, "free", set()) - free - set(let or ()), free      # leave that has just ended, or only what must stay is left. What one took for need is finished once begun
        meant = {} if let is None else {"meant": {t: how for g in state.get("goal_list") or () for t, how in g.get("knowing", {}).items()}}
        firm_of = lambda t: firm if let is None else 0.0 if t in let or not profile.get("respect", 1.0) else self.HOLDS
        return {**({"hands_off": sorted(over)} if "agreed" in state else {}), "restraint": {t: firm_of(t) for t in theirs}, **meant, **({"beside": [t for t in sorted({*theirs, *free}) if agreed.beside(t, state, nature, {**state.get("known", {}), **percept["seen"]})]} if nature.invited else {}),
                "harmless": [v for v in nature.verbs if not uses_up(nature, v)]}


class Matters(Conditions, Module):
    """What is unfinished between two people. Each matter ends once: kept, kept late, broken, taken back, or not known."""
    name = "matters"
    LATE = 3 * 1440         # so long after the time it can still be made good
    WAITS = 10              # minutes for what another matter hangs on to be opened: one's own words count only once heard
    own_read = 0            # the last batch of one's own doings (temptation.py)
    THERE = 0.9             # one can say that nothing happened only after being there for this share of the time

    finds_out = False       # can a promise be to look or to tell, and hang on how something looks? (`finds_out` in village.py)
    answers = False         # also keeps what was asked and what came of it, for whoever speaks or plans next (`recalls` in village.py)

    def __init__(self, answers=False, finds_out=False):
        if finds_out:
            self.finds_out = True
        if answers:
            self.answers = True
        self.take_nothing_yet()
        self.open, self.over, self.heard_of, self.count = [], [], 0, 0
        self.counted = []       # what was done just now and has settled something: one gift does not keep two promises

    def step(self, state, percept, rng):
        self.take_note(state, percept)          # moves the clock
        self.through = percept["nature"].sees_through
        new, events, self.counted = state.get("understood") or {"n": 0}, [], []
        if new["n"] != self.heard_of:
            self.heard_of = new["n"]
            for m in new.get("matters", ()):
                self.count += 1
                self.open.append({"trace": None, "steps": None, **({"when": None} if percept["nature"].exact else {}), **m, "id": f"m{self.count}", "state": "open",
                                  "rose": [], "then": {x["thing"]: dict(({**state.get("known", {}), **percept["seen"]}.get(x["thing"]) or {}).get("state", {})) for x in m.get("trace") or ()},
                                  "said": self.clock, "there": 0, "minutes": 0, "own": False})
            for c in new.get("changes", ()):
                for m in [m for m in self.open if (m["with"], m["what"]) == (c["with"], c["what"])][:1]:
                    self.keep_reply(m, c["to"], state, c.get("words"))
                    self.settle(m, "kept late" if c["to"] == "kept" and m["state"] == "due" else c["to"], events)
        if (mine := state.get("own_matters") or {"n": 0})["n"] != self.own_read:
            self.own_read = mine["n"]
            for c in mine["changes"]:
                self.own_doing(c)
        for m in [m for m in self.open if m["kind"] == "promised me"]:        # a yes to what one asked for: from now on it is a promise
            for q in [q for q in self.open if q["kind"] == "asked by me" and q["with"] == m["with"] and q["needs"] and self.alike(q["needs"], m["needs"])]:
                self.keep_reply(q, "answered", state, m.get("words"))
                self.settle(q, "answered", events)
        for m in self.open if percept["nature"].exact else ():
            if m["kind"] == "promised by me" and (x := max((w for s in m["steps"] or () for w in [state.get("in_vain", {}).get(" ".join(s["do"]))] if w), default=None)):
                m["vain"] = x
        for m in list(self.open):
            if not self.hangs(m, state, percept, events):
                self.look(m, state, percept, events)
        for m in [m for m in self.open if m["kind"] == "taken by me"]:          # from hand to hand, before it was ever put away
            for d in state.get("dealt", ()):
                if d["who"] == m["with"] and m["load"] and d["what"] in percept["nature"].will_do([m["load"]]) and (d["by"], d["did"]) in (("me", "give"), (d["who"], "take_from")):
                    self.settle(m, "given back" if d["by"] == "me" else "taken off you", events)
                    break
        for m in self.over:
            if m["state"] == "broken" and "did" in (m["needs"] or {}) and self.clock <= m["ended"] + self.LATE and self.met(m, state, percept):
                self.count_it(m, state, percept)
                self.settle(m, "kept late", events)
                for x in [x for x in self.over if x["state"] == "fell away" and x["with"] == m["with"] and x.get("hung") == m["what"]]:
                    self.over.remove(x)         # one owes it after all, but how is to be thought about again
                    self.open.append({**x, "state": "open", "steps": None, "from": self.clock, "by": None})
        return {**({"asked_before": [m for m in self.over if m["kind"].startswith("asked") and m["state"] in ("answered", "kept")]} if self.answers else {}), "matters": self.open, "settled": self.over, "own_events": events, "word_given": [
            {"aim": f"keep your word to {m['with']}: {m['what']}", "skill": m["id"], "steps": m["steps"], "pull": percept["nature"].temperament.get("word", 0.7), **({"stay": True} if (m["needs"] or {}).get("hours") else {})}
            for m in self.open if m["kind"] == "promised by me" and m["steps"] and m["state"] == "open" and not m.get("after") and not m.get("if") and not m.get("when") and self.clock >= m["from"] - self.way(m, percept) and self.time_to_tell(m)] + [
            {"aim": f"give back to {m['with']} what you took: {m['what']}", "skill": m["id"], "steps": m["steps"], "pull": percept["nature"].temperament.get("word", 0.7)}
            for m in self.open if m["kind"] == "taken by me" and m["steps"]]}

    SEEKS = 360             # minutes before its time is up that one goes to tell somebody something
    BESIDE = 15             # minutes with them that are enough to say it, or one does not want to

    def time_to_tell(self, m):
        """One seeks somebody out to tell them once one has found out what one wanted to, or when it gets late. After that it waits until one is there and can say it."""
        return "tell" not in (m["needs"] or {}) or m.get("beside", 0) < self.BESIDE and ("free" in m or self.clock >= m["by"] - self.SEEKS)

    def keep_reply(self, m, how, state, words=None):
        """The words with which a question was answered. The record of them is long gone by the time somebody wants to ask it again.
        `words`: those that were taken for the answer (talk.py). If nobody says, the last that were spoken."""
        if self.answers and how == "answered" and m["kind"].startswith("asked"):
            by = "me" if m["kind"] == "asked me" else m["with"]
            m["reply"] = words or next((d["text"] for d in reversed(state.get("people", {}).get(m["with"], {"dealings": ()})["dealings"]) if d["how"] == "said" and d["by"] == by and d["when"] >= m["said"] - 1), None)

    def own_doing(self, c):
        """What one took without leave stays open until one has told them or given it back. Taking again adds to it."""
        m = next((m for m in self.open if m["kind"] == "taken by me" and (m["with"], m["what"]) == (c["with"], c["what"])), None)
        if c["do"] == "give back":
            if m:
                m.update(steps=c["steps"], needs=c["needs"], **{"from": self.clock})
        elif m:
            m.update(times=m["times"] + 1, much=round(m["much"] + c["much"], 2), last=self.clock, seen=m["seen"] or c["seen"])
        else:
            self.count += 1
            self.open.append({"id": f"m{self.count}", "with": c["with"], "kind": "taken by me", "what": c["what"], "thing": c["thing"], "load": c["load"], "a_day": c.get("a_day"), "times": 1, "much": c["much"], "last": self.clock, "seen": c["seen"],
                              "needs": None, "trace": None, "steps": None, "state": "open", "rose": [], "then": {}, "from": self.clock, "by": None, "said": self.clock, "there": 0, "minutes": 0, "own": False})

    @staticmethod
    def same(a, b):
        return all((a or {}).get(k) == (b or {}).get(k) for k in ("who", "did", "target", "at", "look_at", "tell")) and not ("tell" in (a or {}) and a["tell"] is None)     # two things to be told need not be the same

    @staticmethod
    def goods(n):
        return {n["what"]} if isinstance(n.get("what"), str) else set(n.get("what") or ())

    def alike(self, a, b):
        """The same act, and not food where wood was asked for. (Without `answers`, as in older lives, goods are not looked at.)"""
        goods = self.goods
        return self.same(a, b) and not (self.answers and goods(a) and goods(b) and not goods(a) & goods(b))

    def hangs(self, m, state, percept, events):
        """Does this still wait for its time to come, for something else to be done first, or to turn out?"""
        if m.get("when"):
            if not self.holds(m["when"], {}, percept):
                return True
            m.update({"when": None, "from": max(m["from"], self.clock), "by": m["by"] and max(m["by"], self.clock + 1440)})
        if m.get("if"):
            return self.turns_out(m, state, percept, events)
        if not m.get("after"):
            return False
        if self.met(m, state, percept):         # done all the same
            return False
        them = [x for x in self.open + self.over if x is not m and x["with"] == m["with"] and x["what"] == m["after"] and x.get("ended", self.clock) >= m["said"]]
        if any(x in self.open for x in them) or not them and self.clock - m["said"] <= self.WAITS:
            return True
        if any(x["state"] in ("kept", "kept late") for x in them):
            span = m["by"] and min(m["by"] - m["said"], 1440)
            m.update({"after": None, "from": max(m["from"], self.clock), "by": m["by"] and max(m["by"], self.clock + span)})
            if self.finds_out:
                m.update(free=self.clock, **{k: v for x in them for k, v in x.items() if k == "saw"})
            return False
        if "tell" in (m["needs"] or {}) and any(x["state"] in ("not known", "broken", "they say so") for x in them):        # one can still say that one did not look
            m["after"] = None
            return False
        yes = [x for x in self.open if them and x["kind"] == "promised me" and x["with"] == m["with"] and x["needs"] and them[-1]["needs"] and self.alike(x["needs"], them[-1]["needs"])]
        if yes:                                 # they said yes to what one asked for, in words of their own
            m["after"] = yes[0]["what"]
            return True
        m["hung"] = m["after"]
        self.settle(m, "fell away", events)
        return True

    def turns_out(self, m, state, percept, events):
        """It hangs on how something looks. That is settled the next time one sees it there oneself, or by doing it all the same."""
        x = m["if"]
        if self.met(m, state, percept):
            return False
        if x["thing"] in near(percept):
            m["turned"] = (percept["seen"][x["thing"]]["kind"] in x["looks"]) != x["not"]
        if m.get("turned"):
            span = m["by"] and min(m["by"] - m["said"], 1440)
            m.update({"if": None, "from": max(m["from"], self.clock), "by": m["by"] and max(m["by"], self.clock + span), "free": self.clock})
            return bool(m.get("after"))
        if m.get("turned") is False:
            m["hung"] = tell_if(x)
            self.settle(m, "turned out otherwise", events)
        elif m["by"] is not None and self.clock > m["by"]:
            self.settle(m, "not known", events)
        return True

    @staticmethod
    def way(m, percept):
        """Minutes to set out early: only for being somewhere at a time."""
        return percept.get("paths", {}).get((m["needs"] or {}).get("at"), 0) + 5 if "at" in (m["needs"] or {}) else 0

    def met(self, m, state, percept):
        """Has what settles it just happened before one's eyes?"""
        n = m["needs"]
        if not n or self.clock < m["from"]:
            return False
        if "tell" in n:
            return False
        if "look_at" in n:
            return n["look_at"] in near(percept) and (n["who"] == "me" or n["who"] in percept["seen"])
        if "at" in n:
            return not n.get("hours") and n["at"] in near(percept) and (n["with"] if n["who"] == "me" else n["who"]) in percept["seen"]
        return self.doing_it(n, state) is not None or self.laid(m, state, percept) is not None

    def laid(self, m, state, percept):
        """The find that settles it: something was to be given to one, one was out or asleep, and there is more of it at home than before. As far as one can tell it was them."""
        n = m["needs"] or {}
        if not percept["nature"].sees_through or n.get("did") != "give" or n.get("target") != "me" or not n.get("what"):
            return None
        return next((i for i, f in enumerate(state.get("found", ())) if ("found", i) not in self.counted and f["what"] in self.goods(n)), None)

    @staticmethod
    def stores_for(m, state, percept):
        """One's own things in which what was promised would show."""
        mine, known, n = percept["nature"].temperament.get("mine", ()), {**state.get("known", {}), **percept["seen"]}, m["needs"] or {}
        return [t for t in mine for k in known.get(t, {}).get("state", {}) if k in Matters.goods(n)]

    def count_it(self, m, state, percept):
        if "did" in (m["needs"] or {}):
            i = self.doing_it(m["needs"], state)
            if i is None:
                self.counted.append(("found", self.laid(m, state, percept)))
                m["found"] = True
                return
            self.counted.append(i)
            m["deed"] = [*state.get("dealt", ()), *state.get("own_acts", ())][i].get("id")         # the promise and what kept it are one thing

    through = False     # is what is laid in somebody's store given to them? (`sees_through` in village.py)

    def doing_it(self, n, state):
        if self.through and n["did"] == "give" and n.get("what"):
            done = [*state.get("dealt", ()), *state.get("own_acts", ())]
            put = next((i for i, d in enumerate(done) if i not in self.counted and d["by"] == n["who"] and d.get("how") == ("helped me" if n["target"] == "me" else "helped them") and d.get("who") == (n["who"] if n["target"] == "me" else n["target"]) and d["what"] in self.goods(n)), None)
            if put is not None:
                return put
        return next((i for i, d in enumerate([*state.get("dealt", ()), *state.get("own_acts", ())]) if i not in self.counted and d["by"] == n["who"] and d["did"] == n["did"] and d["target"] == n["target"] and (n.get("what") is None or d["what"] in (n["what"] if isinstance(n["what"], list) else [n["what"]]))), None)

    ENOUGH, HARDLY = 0.75, 0.25         # of the time that was said: kept, and below the second not kept

    def stays(self, m, n, state, percept, events):
        """To be somewhere for some hours is not over on arrival. What one cannot see of it is not held against anybody. Returns whether that settles what is to be done with it now."""
        tick, mine = percept["nature"].tick_minutes, n["who"] == "me"
        here = n["at"] in near(percept)
        there = here and (mine or n["who"] in percept["seen"])
        if self.clock < m["from"] or not there and "came" not in m:
            return False
        m.setdefault("came", self.clock)
        long, act = 60 * n["hours"], state.get("errand")
        blind = not mine and here and not there and percept["nature"].verbs.get(act, {}).get("unaware") and state.get("intention") in near(percept)
        if blind or not mine and not here:      # asleep one sees nobody, and out neither
            m["dark"] = m.get("dark", 0) + tick
            return blind or self.clock <= m["came"] + long or self.judge_stay(m, long, events)
        if there:
            m["stayed"] = m.get("stayed", 0) + tick + m.pop("dark", 0)          # there before and there after: all the while
        elif "dark" in m:
            m["maybe"] = m.get("maybe", 0) + m.pop("dark")
        if m.get("stayed", 0) >= self.ENOUGH * long:
            self.settle(m, "kept", events)
        elif self.clock > m["came"] + long:
            self.judge_stay(m, long, events)
        return True

    def judge_stay(self, m, long, events):
        """Only what one has seen of it counts against them."""
        self.settle(m, "kept" if m["stayed"] + m.get("maybe", 0) + m.get("dark", 0) >= self.HARDLY * long else "broken", events)
        return True

    def look(self, m, state, percept, events):
        n = m["needs"] or {}
        if n.get("hours") and self.stays(m, n, state, percept, events):
            return
        if "tell" in n and n["who"] == "me" and self.clock >= m["from"] and (x := percept["seen"].get(m["with"])) and not x.get("state", {}).get("asleep"):
            m["beside"] = m.get("beside", 0) + percept["nature"].tick_minutes
        if self.met(m, state, percept):
            self.count_it(m, state, percept)
            if "look_at" in n and n["look_at"] in percept["seen"]:
                m["saw"] = f"{n['look_at']}: {percept['seen'][n['look_at']]['kind']}"
            return self.settle(m, "kept", events)
        place = n.get("at") or n.get("target") or n.get("look_at")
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
        if "tell" in n and m["kind"].startswith("promised") and self.clock <= m["by"] + self.LATE:         # better late than never, and it can only end by words
            if m["state"] == "open":
                m["state"] = "due"
                events.append(self.event(m, "due", tell_matter(m, self.clock)))
            return
        if not n and m["kind"].startswith("promised"):       # a promise nobody can see kept or broken
            return self.settle(m, "not known", events)
        if "at" in n and n["who"] == "me":
            return self.settle(m, "kept" if m["there"] >= 0.5 * m["minutes"] else "broken", events)
        if percept["nature"].sees_through and n.get("did") == "give" and n.get("target") == "me" and self.clock <= m["by"] + self.LATE and (at := self.stores_for(m, state, percept)) and not set(at) & set(near(percept)):
            if m["state"] == "open":            # one has not been home to look
                m["state"] = "due"
                events.append(self.event(m, "due", f"the time is up and you have not been home to see whether {m['with']} did it: {m['what']}"))
            return
        sure = n.get("who", "me") == "me" or place == "me" or "tell" in n or m["there"] >= self.THERE * m["minutes"]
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
        if m["kind"] == "taken by me":          # one's own doing is no news
            m["state"] = "given back" if how == "kept" else how
            return
        events.append(self.event(m, how, tell_matter(m)))


def tell_if(x):
    return f"{x['thing']} {'does not look' if x['not'] else 'looks'} like {' or '.join(x['looks'])} to whoever goes there"


def tell_when(x):
    """A moment one can sense: "season is spring", "it is dark"."""
    v = x["is"][0]
    return f"{x['sense']} is {v}" if isinstance(v, str) else f"it is {'' if v else 'not '}{x['sense']}"


def tell_begin(m, clock):
    """Only for those who take down when something begins (`exact`)."""
    if "when" not in m or clock is None:
        return ""
    if m["when"]:
        return f"; it begins when {tell_when(m['when'])}, and there is nothing to do for it before"
    if m["from"] - clock >= 60:
        return f"; it begins in {(m['from'] - clock) / 60:.0f} hours, and there is nothing to do for it before"
    return f"; you went to do it {how_long_ago(clock - m['vain'])}, and it could not be done then" if m.get("vain") else ""


def tell_been(state, clock):
    """Where one has been oneself, away from home, for whoever speaks or plans. Without it nobody can say what they have been doing."""
    places = {}
    for x in state.get("been", ()):
        p = places.setdefault(x["at"], {"times": 0, "did": {}})
        p.update(times=p["times"] + 1, last=x["to"], was=x["was"])
        for k, n in x["did"].items():
            p["did"][k] = p["did"].get(k, 0) + n
    if not places:
        return ["Away from home you have been nowhere in the last two days."] if "been" in state else []
    return ["Where you have been yourself in the last two days, away from home:"] + [
        f"- {at}: {'once' if p['times'] == 1 else str(p['times']) + ' times'}, last {how_long_ago(clock - p['last'])}; what you did there: {', '.join(k.replace('_', ' ') + (f' ({n} times)' if n > 1 else '') for k, n in p['did'].items()) or 'nothing but be there and look'}"
        + (f"; there was: {', '.join(t if t == k else f'{t} ({k})' for t, k in p['was'].items())}" if not at.endswith("'s home") else "")
        for at, p in sorted(places.items(), key=lambda x: -x[1]["last"])]


def tell_kept_from(state):
    """What has kept one from what one said one would do, for whoever speaks or plans. Only with `sees_through`."""
    out = []
    for aim, x in state.get("kept_from", {}).items():
        why = sorted(((n, w) for w, n in x["why"].items() if n >= 5), reverse=True)[:3]
        if why:
            out.append(f"- {aim}" + (f" (you have said so {len(x['said'])} times and not been there)" if len(x["said"]) > 1 else "") + ": " + "; ".join(f"for {f'{n / 60:.0f} hours' if n >= 90 else f'{n} minutes'} {w}" for n, w in why))
    return ["", "What has kept you in the last hours from what you said you would do:"] + out if out else []


ENDS = {"they say so": "they say that it was done", "turned out otherwise": "nothing came of it, since it turned out otherwise", "kept": "it was done", "kept late": "it was done, but late", "taken back": "it was taken back", "answered": "it was answered",
        "not known": "you do not know whether it was done", "fell away": "nothing came of it, because what it hung on was not done", "said anew": "you agreed on something more exact",
        "told": "you have told them", "taken off you": "they took it out of your hands again", "given back": "you have brought it back"}


def worth(much, a_day):
    """What an amount means to somebody who uses `a_day` of it. A bare number tells nobody how long it lasts."""
    if not a_day or much < 0.05:
        return ""
    return f"enough for {much / a_day:.0f} days" if much >= 1.5 * a_day else "about what you use in a day" if much >= .85 * a_day else f"about {100 * much / a_day:.0f}% of what you use in a day"


def tell_taken(m, clock=None):
    much = f", about {m['much']:.2g} in all" + (f", {w}" if (w := worth(m["much"], m.get("a_day"))) else "") if m["much"] >= 0.05 else ""
    return f"{m['what']}{much}{f', {m['times']} times' if m['times'] > 1 else ''}" + (f", the last time {how_long_ago(clock - m['last'])}" if clock is not None else "") \
        + (f"; {m['with']} was there and saw it" if m["seen"] else f"; as far as you know {m['with']} did not see it")


def tell_matter(m, clock=None):
    if m["kind"] == "taken by me":
        return f"you took from {m['with']} without leave: {tell_taken(m, clock)}: " + (ENDS[m["state"]] if m["state"] in ENDS else "you mean to bring it back" if m["steps"] else "you have neither told them nor given it back")
    who = {"promised me": f"{m['with']} promised you", "promised by me": f"you promised {m['with']}", "asked me": f"{m['with']} asked you",
           "asked by me": f"you asked {m['with']}"}[m["kind"]]
    if m["state"] in ("open", "due"):
        left = "" if m["by"] is None or clock is None else ("; the time is up, and it has not been told yet" if "tell" in (m["needs"] or {}) else "; the time is up, and you have not seen whether it was done") if clock > m["by"] else f"; {(m['by'] - clock) / 60:.0f} hours left"
        return f"{who}: {m['what']}{left}{tell_stay(m)}" + ("" if m.get("counts") is None else "; you count on it" if m["counts"] else "; you do not count on it") + (f"; only after this is done: {m['after']}" if m.get("after") else "") + (f"; only if {tell_if(m['if'])}" if m.get("if") else "") + tell_begin(m, clock)
    return f"{who}: {m['what']}: " + ENDS.get(m["state"], "it did not happen, and they had not said that they would" if m["kind"] == "asked by me" and m["needs"] else "it was not answered in time" if m["kind"].startswith("asked") else "it was not done") \
        + tell_stay(m) + ("; you did not see it done, but there was more of it at home than before, and not by you" if m.get("found") else "") + (f"; what you saw there: {m['saw'].split(': ', 1)[1]}" if m.get("saw") and "look_at" in (m["needs"] or {}) else "") + (", though you had counted on it" if m.get("counts") and m["state"] == "broken" else ", though you had not counted on it" if m.get("counts") is False and m["state"] in ("kept", "kept late") else "")


def tell_stay(m):
    """How long it was to be and how long it was, for a promise to be somewhere for some hours (`shares`)."""
    n = m.get("needs") or {}
    if not n.get("hours"):
        return ""
    who, been = ("you", "you have been") if n["who"] == "me" else (n["who"], f"{n['who']} has been")
    if m["state"] in ("open", "due"):
        return f"; for {n['hours']:g} hours, and {been} there for {m.get('stayed', 0)} minutes of it" if "came" in m else f"; for {n['hours']:g} hours"
    if "came" not in m or m.get("stayed", 0) >= Matters.ENOUGH * 60 * n["hours"]:
        return ""
    long, unseen = lambda x: f"{x} minutes" if x < 90 else f"about {x / 60:.0f} hours", m.get("maybe", 0) + m.get("dark", 0)
    return f"; {who} came and stayed for {'at least ' * (unseen >= 10)}{long(m.get('stayed', 0))} of the {n['hours']:g} hours" + (f"; for {long(unseen)} more you were asleep or out and cannot say" if unseen >= 10 else "")


def tell_loss(x):
    """Something of one's own has become less."""
    if x.get("into"):
        return f"{x['much']:g} {x['what']} from your {x['thing']} went into the {x['into']} there while you did not see it" + (f", {x['times']} times in a day" if x["times"] > 1 else "") + (f" ({' and '.join(x['about'])} was near)" if x["about"] else "")
    return f"there was less {x['what']} in your {x['thing']} than you had left"


def how_long_ago(minutes):
    return "just now" if minutes < 5 else f"{minutes} minutes ago" if minutes < 90 else f"{minutes / 60:.0f} hours ago" if minutes < 1440 else f"{minutes / 1440:.1f} days ago"


def tell_deal(d):
    return f"{'you' if d['by'] == 'me' else d['by']} said: {d['text']}" if d["how"] == "said" else d["text"]


# The sections of what one remembers of a person (see documents.py)
SECTIONS = {"who": "who they are", "think": "what you think of them", "like": "what they like, dislike and need", "stand": "how things stand between you",
            "moments": "moments that mattered", "open": "open between you"}


def tell_promises(state, name, clock):
    """How promises ended, by what was promised and in order. Counted by code, both ways."""
    out = []
    for kind, whose in (("promised me", f"{name} to you"), ("promised by me", f"you to {name}")):
        ends = {}
        for m in sorted(state.get("settled", ()), key=lambda m: m["ended"]):
            if m["with"] == name and m["kind"] == kind and m["state"] != "said anew":
                n = m["needs"] or {}
                what = f"{n['did'].replace('_', ' ')} {' or '.join([n['what']] if isinstance(n.get('what'), str) else n.get('what') or [n['target']])}" if "did" in n else f"be at {n['at']}" if "at" in n else f"go and look at {n['look_at']}" if "look_at" in n else "tell something" if "tell" in n else m["what"]
                ends.setdefault(what, []).append(m["state"])
        said = {what: sum(x in ("they say so", "turned out otherwise") for x in xs) for what, xs in ends.items()}        # these say nothing about anybody's word
        ends = {what: [x for x in xs if x not in ("they say so", "turned out otherwise")] for what, xs in ends.items()}
        out += [f"{whose}: {what}: {n} times they say it was done, or it turned out otherwise" for what, n in said.items() if n and not ends[what]]
        ends = {what: xs for what, xs in ends.items() if xs}
        out += [f"{whose}: {what}: {sum(x in ('kept', 'kept late') for x in xs)} of {len(xs)} kept" + (f" (in this order, the latest last: {', '.join(xs[-12:])})" if len(set(xs)) > 1 else "") for what, xs in ends.items()]
    return out


def tell_document(state, name, clock, sections, ids):
    doc, out = state["documents"].get(name, {"lines": {}}), []
    for s in sections or SECTIONS:
        rows = [(i, x) for i, x in doc["lines"].items() if x["section"] == s]
        out += [f"  {SECTIONS[s]}:"] * bool(rows) + [f"  - {f'[{i}] ' * ids}{x['so']} (since {how_long_ago(clock - x['since'])}{'; only you have said this' if x['own'] else ''}{''.join('; ' + y for y in agreed.tell_switches(x, name, clock))})" for i, x in rows]
    return out + [f"  promises, {x}" for x in tell_promises(state, name, clock)]


def tell_asked(state, name, clock, most=12):
    """What was asked between the two and is settled, the latest last. Asked twice, only what came of it last."""
    last = {}
    for m in state.get("asked_before", ()):
        if m["with"] == name:
            n = m["needs"] or {}
            key = m["kind"], *((n.get("did"), n.get("target"), n.get("at"), str(n.get("what"))) if n else (m["what"],))
            last.pop(key, None)
            last[key] = m
    out = []
    for m in list(last.values())[-most:]:
        me = m["kind"] == "asked by me"
        what = f"you asked {name}" if me else f"{name} asked you"
        end = "it was done" if m["state"] == "kept" else f"{name if me else 'you'} answered: \"{m['reply']}\"" if m.get("reply") else "it was answered"
        out.append(f"{what}, {how_long_ago(clock - m['said'])}: {m['what']}. {end[0].upper() + end[1:] if end.startswith('it') else end}")
    return out


def since_then(dealings, doc, last):
    """What is not in the document yet, and always the last few: one goes on from where one was."""
    new = [d for d in dealings if doc and d["when"] > doc["minute"]]
    return dealings[-(max(4, min(40, len(new))) if doc and doc["minute"] >= 0 else last):]


def names(name, text):
    return re.search(rf"\b{re.escape(name.lower())}\b", str(text).lower()) is not None


def told_of(state, name):
    """[(who said it, deal)] What others have told one about this person. It is their word."""
    return sorted(((o, d) for o, p in state.get("people", {}).items() if o != name for d in p["dealings"] if d["how"] == "said" and d["by"] == o and names(name, d["text"])), key=lambda x: x[1]["when"])


def tell_may(x):
    return f"; {' and '.join(x['may'])} may use it" if x.get("may") else ""


def tell_signs(x):
    return f"; about that time: {'; '.join(x['signs'][-4:])}" if x.get("signs") else ""


def tell_people(state, clock, last=6, sections=None, ids=False):
    """What is known of each person, for whoever thinks. Facts only, and what one made of them.
    Whoever keeps documents (documents.py) gets that one, or some `sections` of it, and then all that came after it."""
    out = []
    ago = lambda t: how_long_ago(clock - t)
    for name, p in sorted(state.get("people", {}).items()):
        s = p["seen"]
        out.append(f"{name}: " + (f"last seen {ago(s['when'])}, {'near ' + s['at'][0] if s['at'] else 'on the way'}, looking {s.get('looks', 'as usual')}" if s else "not seen here yet"))
        for x in state.get("impressions", {}).get(name, {"lines": ()})["lines"]:
            out.append(f"  what you make of {name}: {x['so']} (rests on {len(x['on'])} {'thing' if len(x['on']) == 1 else 'things'} between you" + (f", {len(x['against'])} against it" if x["against"] else "") + ")")
        sums = {}
        for d in p["dealings"]:
            if d["how"] not in ("said", "seen"):
                how = d["how"] + ", as agreed" * bool(d.get("leave"))
                sums[how] = sums.get(how, 0) + 1
        written = "documents" in state
        if written:
            out += tell_document(state, name, clock, sections, ids)
        ends = [m["state"] for m in sorted(state.get("settled", ()), key=lambda m: m["ended"]) if not written and m["with"] == name and m["kind"] == "promised me"]
        words = {k: ends.count(k) for k in dict.fromkeys(ends)}
        say = {"helped me": "did something for you or gave you something", "used me": "took or used something of yours",
               "helped them": "you did something for them", "used them": "you took or used something of theirs",
               "harmed me": "laid hands on you or stood in your way", "harmed them": "you laid hands on them or stood in their way"}
        out += [f"  {say[k.split(', ')[0]]}{', as agreed' * (', ' in k)}: {n} times" for k, n in sums.items()]
        if words:
            out.append("  promises to you: " + ", ".join(f"{n} {k}" for k, n in words.items())
                       + (f" (in this order, the latest last: {', '.join(ends[-12:])})" if len(words) > 1 and len(ends) > 2 else ""))
        asked = tell_asked(state, name, clock)
        out += ["  asked and settled, the latest last:"] * bool(asked) + [f"  - {x}" for x in asked]
        out += [f"  - {ago(d['when'])}: {tell_deal(d)}" + " (you have only their word for it)" * bool(d.get("claim"))
                for d in (p["dealings"][-last:] if not written else since_then(p["dealings"], state["documents"].get(name), last))]
    out += [f"open: {tell_matter(m, clock)}" for m in state.get("matters", ())]
    out += [f"used: {ago(x['when'])} {tell_loss(x)}{tell_may(x)}" if x.get("into") else f"missing: {ago(x['when'])} " + (f"you found that {x['text']}" if "text" in x else f"there was less {x['what']} in your {x['thing']} than you had left ({x['was']:g}, now {x['is']:g})") + "; you did not see why" + tell_may(x) + tell_signs(x)
            for x in state.get("missing", ())[-3:]]
    return out
