"""Goals and skills: holding an aim for weeks, and knowing the steps. Plain code.

A skill is an ordered list of rules, each "if this holds, do that to this thing".
The first rule that holds is the next step, worked out afresh each time from how
things stand. So an interruption needs no special care, and a step that is no
longer needed is simply passed over. A skill with no rule that holds rests.

A goal names a skill, when it applies, and how strongly it pulls. It competes
with the gut and does not replace it: a hungry actor still goes to eat.

A step may name a person. Someone out of sight is looked for where people.py expects them. A word
one has given is a goal too, for as long as it is open (`word_given`).

    skill: [{"if": [test, ...], "do": [verb, thing]}, ...]
    goal:  {"aim": text, "skill": name, "while": [test, ...], "pull": 0 to 1,
            "spare": {thing: 0 to 1}}       what to leave alone, and how firmly (optional)

All tests in a list must hold. Things are judged by what the actor last saw:
    {"sense": "carrying", "is": ["wood"]}               a sense has one of these values
    {"thing": "field", "looks": ["ripe field"]}         it is one of these kinds
    {"thing": "hearth", "state": "wood", "below": 60}   or "above", or "is"
    {"at": "fallen wood"}                               it is within reach
    {"last": ["tend", "field"], "days": 2}              not done for so long, or ever
    {"heard": "leaves", "days": 4}                      an event of this type, so recently
    {"after": ["fish", "river"]}                        this act has just been completed
    {"need": "warmth", "below": 40}                     or "above"; from 0 to 100, higher is better
    {"left_to": "tomas", "what": "mend your roof"}      no longer up to somebody who promised it: that is over, or its time is past
"""
import copy

from mind import PERSON, Module, cost_of_dropping, felt, minutes_to, moved_goal, moved_steps


def skills_of(state, nature):
    """Every skill the actor has: those of its profile, and those it learned (learning.py)."""
    skills = state.get("skills") or nature.temperament.get("skills", {})
    return {k: from_elsewhere(rules, state, nature) for k, rules in skills.items()} if nature.resourceful else skills


def from_elsewhere(rules, state, nature):
    """The same skill, with a step for every other source of the same: what the same act takes from a thing of the same kind is as good.
    Steps that differ only in the source carry the same number (`or`). Not from one's own stores, and not from what is somebody else's."""
    t, known = nature.temperament, state.get("known", {})
    kept_out = {*t.get("mine", ()), *(x for xs in t.get("theirs", {}).values() for x in xs), *(c.thing for c in nature.beyond.values())}
    kinds = {n: {t.get("knows", {}).get(n), known.get(n, {}).get("kind"), *state.get("seen_as", {}).get(n, ())} for n in {*t.get("knows", {}), *known} - kept_out}
    had, out = {tuple(r["do"]) for r in rules}, []
    for i, r in enumerate(rules):
        verb, source = r["do"]
        wanted = wants(r, nature)
        others = sorted(n for n, ks in kinds.items() if wanted & ks and (verb, n) not in had) if wanted and source not in kept_out else ()
        out.append({**r, "or": i} if others else r)
        swap = lambda x, n: {**x, **{k: n for k in ("thing", "at") if x.get(k) == source}, **({"last": [n if y == source else y for y in x["last"]]} if "last" in x else {})}
        out += [{**r, "if": [swap(x, n) for x in r["if"]], "do": [verb, n], "or": i} for n in others]
    return out


def wants(rule, nature):
    """How the source of a step must look for the act to fill the hands there, if the step asks for that. Empty: it is no such step."""
    verb, source = rule["do"]
    how = nature.verbs.get(verb, {})
    takes = how.get("takes") if isinstance(how.get("takes"), dict) and not how.get("forever") else {}
    looks = {k for x in rule["if"] if x.get("thing") == source for k in x.get("looks", ())}
    return looks if looks and looks <= set(takes or ()) else set()


def halved(left, was):
    """Is there so much less than when it last came to mind that it is news?"""
    return left is not None and was is not None and was > 0 and left <= was / 2


def tell_lack(x):
    """What one is at a loss for (`at_a_loss`), in words."""
    return (f"the {x['thing']} had {x['left']:.0f} {x['what']} when you last saw it" if isinstance(x["left"], (int, float)) else f"it is about the {x['thing']}") + (
        f", and there was nothing to be had when you were last at: {', '.join(x['bare'])}" if x["bare"] else ", and you do not know where to get more")


def with_skills(nature, skills):
    """The same nature as if these were the skills of the profile."""
    twin = copy.copy(nature)
    twin.temperament = {**nature.temperament, "skills": skills}
    return twin


def still_theirs(state, clock):
    """Promises made to one that have a term, and it is not past. Without a term one might wait for ever."""
    return [m for m in state.get("matters", ()) if m["kind"] == "promised me" and m["by"] is not None and clock <= m["by"] and not m.get("if") and not m.get("when")]


def takes_on(needs, nature):
    """The acts that somebody spares one by keeping a promise. To bring one something is to take on whatever lacks only that: wood for the hearth, boards for the roof."""
    if "did" not in needs:
        return []
    if needs["target"] != "me":
        return [[needs["did"], needs["target"]]]
    return [[h["verb"], c.thing] for c in nature.beyond.values() for h in c.helps if h.get("if", {}).get("carrying") in (needs.get("what") or ())]


def sees_to(skill, act, known, nature):
    """Is a skill for this act? Not if the act only puts away what one happens to hold: then no step of the skill fetches what the act needs."""
    fetched = set()
    for r in skill:
        verb, thing = r["do"]
        kinds = {known.get(thing, {}).get("kind"), nature.temperament.get("knows", {}).get(thing), *(k for x in r["if"] if x.get("thing") == thing for k in x.get("looks", ()))}
        fetched |= {load for kind, load in nature.verbs[verb].get("takes", {}).items() if kind in kinds}
    needs = [[v for x in r["if"] if x.get("sense") == "carrying" for v in x["is"]] for r in skill if r["do"] == act]
    return any(not loads or fetched & set(loads) for loads in needs)


class Conditions:
    """Judges the tests above, and keeps the times that some of them need."""

    def take_nothing_yet(self):
        self.clock = 0
        self.doing = {}             # action id -> "verb thing", until it ends
        self.last = {}              # "verb thing" -> when it was last done
        self.just = []              # "verb thing" done this very tick
        self.heard = {}             # event type -> when
        self.theirs = []            # what others have promised and still have time for

    def take_note(self, state, percept):
        self.clock += percept["nature"].tick_minutes
        self.theirs = still_theirs(state, self.clock)
        self.just = []
        for c in state.get("commands", ()):
            if c.get("target") is not None:
                self.doing[c["id"]] = f"{c['do']} {c['target']}"
        for e in percept["events"]:
            if not e["type"].startswith("action_"):
                self.heard[e["type"]] = self.clock
            elif e["type"] != "action_started":
                what = self.doing.pop(e["action"], None)
                if what and e["type"] == "action_done":
                    self.last[what] = self.clock
                    self.just.append(what)

    def holds(self, test, known, percept):
        if "sense" in test:
            return percept["senses"].get(test["sense"]) in test["is"]
        if "at" in test:
            return percept["seen"].get(test["at"], {}).get("minutes") == 0
        if "after" in test:
            return " ".join(test["after"]) in self.just
        if "last" in test:
            when = self.last.get(" ".join(test["last"]))
            return when is None or self.clock - when >= test["days"] * 1440
        if "heard" in test:
            when = self.heard.get(test["heard"])
            return when is not None and self.clock - when <= test["days"] * 1440
        if "left_to" in test:
            return not any((m["with"], m["what"]) == (test["left_to"], test["what"]) for m in self.theirs)
        if "need" in test:
            level = 100 * (1 - percept["deficit"][test["need"]])
            return level < test.get("below", 101) and level > test.get("above", -1)
        thing = known.get(test["thing"])
        if thing is None:
            return False
        if "looks" in test:
            return thing["kind"] in test["looks"]
        value = thing.get("state", {}).get(test["state"])
        if value is None:                               # never seen up close: go by the profile
            value = next((c.believed for c in percept["nature"].beyond.values()
                          if (c.thing, c.state) == (test["thing"], test["state"])), None)
        return value is not None and ("below" not in test or value < test["below"]) and (
            "above" not in test or value > test["above"]) and (
            "is" not in test or value in test["is"])


class Goals(Conditions, Module):
    """Works out the next step of each goal and pulls towards it."""
    name = "goals"
    wholly = False              # for lives saved before there was a choice
    vain = {}                   # "verb thing" -> when one stood before it and it could not be done
    wrong = {}                  # and "verb thing" -> when it brought something else than what it was done for
    RESTS = 360                 # minutes for which a word is left alone that could not be kept when one stood before the thing
    WORRIES = (0.4, 0.8)        # between these lacks of the worst vital need, the gut takes back what was left to others

    not_in_vain = False         # does it leave a gift where it is as long as nobody knows where to find whom it is for? (older lives took it out and put it back)
    said_to_go = {}             # thing -> when one last said that one goes there (only with `sees_through`)
    kept_from = {}              # aim -> {"why": {reason: minutes}, "said": [when one said so], "last", "now"}
    puts_away = False           # does it still put away what it holds of a thing that somebody else is to bring? (older lives did not)

    def __init__(self, yields=None, wholly=False):
        """`yields`: (from, to). A goal loses its pull as a bodily need goes from the one lack to the other, if
        something known can meet that need. None: goals pull the same however hungry one is.
        `wholly`: so does what makes up for the walk. If not, the farthest errands pull hardest on somebody hungry."""
        self.yields, self.wholly = yields, wholly
        self.could = {}             # "verb thing" -> could it be done, when last within reach?
        self.take_nothing_yet()
        self.looked, self.seen_as = {}, {}      # thing -> (when last seen, how it looked, minutes until it is worth another look), and every way it ever looked
        self.began = set()          # spared things one has turned to in want, until one is done there
        self.goals = None           # a list; from the profile at first
        self.version = 0            # of the list, when a model sets it (see planning.py)
        self.set_at = 0             # when the list was set
        self.since = {}             # (aim, skill) -> when that goal was taken up
        self.done = {}              # "verb thing" -> how often it was done
        self.lack = {}              # (aim, skill) -> since when it is short of something
        self.rose = {}              # "thing state" -> (value last seen, when it last went up)

    def next_step(self, skill, known, percept):
        """[verb, thing], or None if there is nothing to do."""
        return next((r["do"] for r in skill if r["do"][1] in known and all(
            self.holds(x, known, percept) for x in r["if"])), None) if not percept["nature"].resourceful else self.best_step(skill, known, percept)

    def best_step(self, skill, known, percept):
        """The first step that can be done. Among several sources of the same: the nearest that had some when last seen, and if none had, the nearest that is worth another look."""
        def can(r):
            """2: as far as one knows. 1: if what was gone is back."""
            wanted, hoped = wants(r, percept["nature"]), False
            for x in r["if"]:
                if not self.holds(x, known, percept):
                    if not ("looks" in x and wanted and x["thing"] == r["do"][1] and self.may_be_back(x["thing"], known, percept)):
                        return 0
                    hoped = True
            return 1 if hoped else 2
        can_be = [(r, c) for r in skill if r["do"][1] in known and (c := can(r))]
        if not can_be:
            return None
        first = can_be[0][0]
        same = [(r, c) for r, c in can_be if r is first or "or" in first and r.get("or") == first["or"]]
        return min(same, key=lambda x: (-x[1], minutes_to(known[x[0]["do"][1]], percept, x[0]["do"][1])))[0]["do"]

    AGAIN, SELDOM = 1440, 8 * 1440      # minutes until a source that had nothing is worth another look: at first, and at most

    def may_be_back(self, thing, known, percept):
        when, _, wait = self.looked.get(thing, (0, None, self.AGAIN))
        return thing not in percept["seen"] and (self.clock - when >= wait or self.said_to_go.get(thing, -1) > when)      # one has said that one goes there, and one's word ends the waiting

    at_loss = {}                # what is short -> since when one has known no way to get it (only with `speaks_up`)
    WEIGHS = 0.4                # only what one has set oneself as important weighs on one (STRENGTHS in planning.py): a roof to be mended "when there is time" does not
    HANDS = ("carrying", "arms_full")

    def at_a_loss(self, goals, rests, skills, known, percept):
        """Goals that are short of something, for which one knows no source, not even by day, in any weather and with empty hands. Not the same as not having got round to it.
        To put away what one holds first is a step but no way, and that there may be some again by now is a hope."""
        nature, out = percept["nature"], {}
        empty = {**percept, "senses": {**percept["senses"], "carrying": "nothing", "arms_full": False}}
        for g in goals:
            tests, skill = [x for x in g.get("while", ()) if "below" in x and "thing" in x], skills.get(g["skill"], ())
            if "steps" in g or g["pull"] < self.WEIGHS or not tests or not skill or not all(self.holds(x, known, percept) for x in g.get("while", ())) or any(sees_to(skill, act, known, nature) for act in rests):
                continue
            free = [{**r, "if": [x for x in r["if"] if "need" not in x and ("sense" not in x or x["sense"] in self.HANDS)]} for r in skill]
            if any(r["do"][1] in known and all(self.holds(x, known, empty) for x in r["if"]) for r in free):
                continue                                    # it is only dark, or raining
            x, lacks = tests[0], " and ".join(f"{x['thing']} {x['state']}" for x in tests)
            bare = sorted({r["do"][1] for r in free for t in r["if"] if "looks" in t and t["thing"] == r["do"][1] and r["do"][1] in known and not self.holds(t, known, empty)
                           and nature.verbs.get(r["do"][0], {}).get("takes")})
            out.setdefault(lacks, {"aim": g["aim"], "lacks": lacks, "thing": x["thing"], "what": x["state"], "left": known.get(x["thing"], {}).get("state", {}).get(x["state"]), "bare": bare})
        self.at_loss = {k: self.at_loss.get(k, self.clock) for k in out}
        return [{**x, "for": self.clock - self.at_loss[k]} for k, x in out.items()]

    FIRM = (0.3, 0.6)           # lacks between which what one has just said gives way to a need (`yields` is for all other goals)
    REMEMBERS = 1440            # minutes for which one knows what kept one from what one said

    def note_kept_from(self, goals, steps, gives, known, away, state, percept):
        """For each word given and each "I'm off to X": the minutes in which it was not being done, by what stood in the way. For whoever speaks or plans next."""
        was, minutes, here = state.get("intention"), percept["nature"].tick_minutes, [n for n, x in percept["seen"].items() if x["minutes"] == 0]
        for g, step, (give, need) in zip(goals, steps, gives):
            if not (g.get("going") or "steps" in g and g["aim"].startswith("keep your word")):
                continue
            key = g["aim"]
            if g.get("going") and g["steps"][0]["do"][1] in here:
                self.kept_from.pop(key, None)
                continue
            x = self.kept_from.setdefault(key, {"why": {}, "said": []})
            if g.get("going") and g["said"] not in x["said"]:
                x["said"] = [*x["said"], g["said"]]
            bare = [] if step else sorted({t["thing"] for r in g["steps"] for t in r["if"] if "looks" in t and t["thing"] == r["do"][1] and known.get(t["thing"], {}).get("kind") not in t["looks"] and t["thing"] in known})
            lost = [] if step else [n for n in away if away[n] is None and any(r["do"][1] == n for r in g["steps"])]
            why = f"your {need} was low and came first" if step and give > 0.5 else None if step and was == step[1] else f"something else drew you more: {was}" if step and was \
                else f"you did not know where to find {lost[0]}" if lost else f"there was nothing to be had when you last saw it: {' and '.join(bare)}" if bare else None if step else "there was nothing you could do for it just then"
            x["last"], x["now"] = self.clock, "need" if step and give > 0.5 else ""
            if why:
                x["why"] = {**x["why"], why: x["why"].get(why, 0) + minutes}
        self.kept_from = {k: x for k, x in self.kept_from.items() if self.clock - x.get("last", self.clock) <= self.REMEMBERS}
        return {k: dict(x) for k, x in self.kept_from.items()}

    def keep_looks(self, percept):
        """When each thing was last seen and how it looked. Whoever comes back and finds no change waits twice as long the next time."""
        for t, x in percept["seen"].items():
            when, kind, wait = self.looked.get(t, (self.clock, None, self.AGAIN))
            if kind is not None and kind != x["kind"]:
                wait = self.AGAIN
            elif self.clock - when >= wait:
                wait = min(2 * wait, self.SELDOM)
            self.looked[t] = (self.clock, x["kind"], wait)
            self.seen_as.setdefault(t, set()).add(x["kind"])

    def step(self, state, percept, rng):
        profile = percept["nature"].temperament
        skills = skills_of(state, percept["nature"])
        self.take_note(state, percept)
        if percept["nature"].resourceful:
            self.keep_looks(percept)
        for what in self.just:
            self.done = {**self.done, what: self.done.get(what, 0) + 1}
        if self.goals is None:
            self.goals = [dict(g) for g in profile.get("goals", ())]
        new = state.get("new_goals")
        if new and new["n"] != self.version:
            self.version, self.goals, self.set_at = new["n"], new["goals"], self.clock
        instead, own = (state.get("agreed") or {}).get("instead"), self.goals
        if instead:             # they may speak of things that others have taken the place of (agreed.py)
            own, skills = [moved_goal(g, instead) for g in own], {k: moved_steps(x, instead) for k, x in skills.items()}
        sees_through, off_to = percept["nature"].sees_through, {g["steps"][0]["do"][1] for g in state.get("going", ()) if "said" in g}
        if sees_through:
            self.said_to_go = {**self.said_to_go, **{g["steps"][0]["do"][1]: g["said"] for g in state.get("going", ())}}
        gives = []
        goals = state.get("word_given", []) + state.get("going", []) + state.get("errands", []) + state.get("cares", []) + own
        self.since = {(g["aim"], g["skill"]): self.since.get((g["aim"], g["skill"]), self.clock)
                      for g in goals}

        # What is within reach is known as it is now, the rest as last seen.
        known, now, bids, acts, loads = {**state.get("known", {}), **percept["seen"]}, [], {}, {}, {}
        away = {n: at for n, at in state.get("whereabouts", {}).items() if n not in percept["seen"]}
        known.update({n: {"kind": PERSON, "minutes": 0, "pos": None} for n in away})
        for name, thing in percept["seen"].items():
            for k, v in thing.get("state", {}).items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    was, when = self.rose.get(f"{name} {k}", (v, 0))
                    self.rose[f"{name} {k}"] = (v, self.clock if v > was else when)
        spare, steps, wanted, nature, spoken_for = {}, [], 0.0, percept["nature"], None
        left, rests = self.leave(known, percept, skills, state, own)
        empty = {**percept, "senses": {**percept["senses"], "carrying": "nothing", "arms_full": False}}
        plain, meant = percept, {**percept, "senses": {**percept["senses"], "carrying": "something for somebody"}}
        for g in goals:
            percept = meant if spoken_for and "steps" not in g else plain       # what is meant for somebody is not there for the rest
            step, skill = None, g.get("steps") or skills.get(g["skill"], ())      # it may have been given up
            if not ("steps" not in g and any(sees_to(skill, act, known, nature) for act in rests)) and all(self.holds(x, known, percept) for x in g.get("while", ())):
                for thing, firmly in g.get("spare", {}).items():
                    spare[thing] = max(firmly, spare.get(thing, 0.0))
                step = self.next_step(skill, known, percept)
                if step and step != self.next_step(skill, known, empty):
                    wanted = max(wanted, g["pull"])     # it has a use for what the hands hold
                    if "steps" in g:                    # a word given: it is meant for somebody
                        spoken_for = percept["senses"].get("carrying")
            if step and self.not_in_vain and "steps" in g and step[1] not in away and any(s["do"][1] in away and away[s["do"][1]] is None for s in g["steps"]):
                step = None                                 # nobody to take it to just now
            if step and step[1] in away:                    # first find them
                step = ["wait", away[step[1]]] if away[step[1]] in known else None
            if nature.exact and "steps" in g:
                step = self.not_again(step, g["steps"], percept)
            if nature.by_state and step and step[1] in state.get("harsh", {}):
                step = self.like_it_here(step, state, known, percept)
            steps.append(step)
        percept = plain
        if nature.invited:
            spare = self.in_want(spare, state, known, percept)
        lost = cost_of_dropping(known, felt(nature, {"left": left}, percept["deficit"]), percept, wanted)
        needy = self.needy(known, {*spare, *state.get("restraint", ())} - set(state.get("beside", ())) | set(spare), percept, state.get("beside", ())) if self.yields else {}
        may, stays = (state.get("agreed") or {}).get("may", {}), 0.0
        for g, step in zip(goals, steps):
            what = next((r["what"] for r in g.get("steps") or () if r["do"] == step and "what" in r), None)
            now.append({"aim": g["aim"], "step": step, "pull": g["pull"], **self.progress(g, profile, known, percept)})
            gives.append((0.0, None))
            if step:
                verb, thing = step
                # An aim makes the walk worth it: make up for the gut's dislike of distance.
                meets = self.good_for(known[thing].get("kind"), nature) if g.get("going") or g.get("stay") and (thing in may or thing in nature.temperament.get("mine", ())) \
                    else nature.manifest.get("beside", {}).get(known[thing].get("kind"), ()) if g.get("stay") else nature.verbs[verb].get("serves", ())      # whoever goes to get warm does not put it off because of the cold
                own_need = max((percept["deficit"].get(n, -1) for n in meets), default=-1) if g.get("going") else percept["deficit"].get(g.get("for"), -1)
                over = needy
                if sees_through and thing in off_to or g.get("stay"):      # an evening somewhere is not broken off for a little hunger, and one has just said so: small needs can wait
                    low, high = self.FIRM
                    over = {n: min(x, max(0.0, (percept["deficit"][n] - low) / (high - low))) for n, x in needy.items()}
                give, need = max(((x, n) for n, x in over.items() if n not in meets and not percept["deficit"][n] <= own_need), default=(0.0, None))       # an errand for a need gives way only to a greater one
                gives[-1] = give, need
                walk = 0.01 * minutes_to(known[thing], percept, thing)
                if g.get("quick") and not walk and nature.verbs[verb].get("minutes", 9) <= 1:
                    give = 0.0                          # one minute before going to bed, however tired (worry.py)
                pull = g["pull"] * (1 - give) + walk * (1 - give if self.wholly else 1)
                if nature.drops(verb, known[thing]["kind"], percept["senses"]):
                    pull -= lost
                if g.get("stay") and not walk:          # once there, one sleeps or eats there as one likes. It only keeps one from leaving
                    stays = max(stays, pull)
                    pull = self.SITS
                if pull > bids.get(thing, 0.0):
                    bids[thing], acts[thing], loads[thing] = pull, verb, what
        told = {"kept_from": self.note_kept_from(goals, steps, gives, known, away, state, percept)} if sees_through else {}
        if stays:
            at_hand = {n for n, x in percept["seen"].items() if x.get("minutes") == 0}
            bids = {**{t: b - stays for t, b in {**dict.fromkeys(known, 0.0), **bids}.items() if t not in at_hand}, **{t: b for t, b in bids.items() if t in at_hand}}
        for thing, firmly in spare.items():             # unless a goal needs it right now
            bids.setdefault(thing, -firmly)
        if nature.speaks_up:
            told["at_a_loss"] = self.at_a_loss(goals, rests, skills, known, percept)
        return {**({"seen_as": {t: sorted(ks) for t, ks in self.seen_as.items() if len(ks) > 1}} if nature.resourceful else {}), **told, "goals": now, "goal_list": self.goals, "goal_bids": bids, "goal_acts": acts, **({"goal_loads": {t: w for t, w in loads.items() if w}} if nature.says_which else {}), "done_so_far": self.done,
                "load_wanted": wanted, **({"left": left} if self.theirs else {"left": {}} if "left" in state else {}), **({"spoken_for": spoken_for} if "word_given" in state else {}), **({"in_vain": {**self.vain, **self.wrong}} if nature.exact else {})}

    def like_it_here(self, step, state, known, percept):
        """One's own bed is a hard way off (`harsh`, comfort.py), and here is one that one may use: then that will do."""
        verb, thing = step
        if not set(percept["nature"].verbs[verb].get("serves", ())) & set(state["harsh"][thing]["needs"]):
            return step
        here = [t for t in sorted((state.get("agreed") or {}).get("may", {})) if t not in state.get("restraint", ()) and percept["seen"].get(t, {}).get("minutes") == 0
                and verb in percept["nature"].uses(percept["seen"][t]["kind"])]
        return [verb, here[0]] if here else step

    def not_again(self, step, steps, percept):
        """What could not be done a moment ago cannot be done now either: nobody walks to a field all night with nothing to sow."""
        # To fetch grain and come away with fish, and to put it back and try again, is no better. What was fetched must fit the act that it is for.
        if not all(self.holds(x, {}, percept) for x in steps[0]["if"] if x.get("sense") == "carrying"):
            self.wrong = {**self.wrong, **{k: self.clock for k in (" ".join(s["do"]) for s in steps[1:]) if k in self.just}}
        if not step:
            return None
        key, (verb, thing) = " ".join(step), step
        if verb not in ("wait", "go_to") and percept["seen"].get(thing, {}).get("minutes") == 0:
            if any((a["verb"], a["target"]) == (verb, thing) for a in percept["affordances"]):
                self.vain.pop(key, None)
            elif key not in self.vain or self.clock - self.vain[key] >= self.RESTS:
                self.vain = {**self.vain, key: self.clock}
        return None if any(self.clock - x.get(key, -self.RESTS) < self.RESTS for x in (self.vain, self.wrong)) else step

    def leave(self, known, percept, skills, state, own=None):
        """What is left to others who have promised it: ({concern: how firmly}, the acts that goals from before the promise leave too).
        It is left if a goal says so, or if one counts on it, but not while a goal set since the promise has one do that very thing oneself. The worry comes back as one's life is at stake, as in people.py."""
        nature, (low, high), own = percept["nature"], self.WORRIES, self.goals if own is None else own
        firm = 1 - min(1.0, max(0.0, (max((percept["deficit"][k] for k in nature.vital), default=0.0) - low) / (high - low)))
        if not self.theirs or not firm:
            return {}, []
        named = {(x["left_to"], x["what"]) for g in own for x in g.get("while", ()) if "left_to" in x}
        # Somebody bringing more is no reason to stand about with what one holds: it still wants putting away. Not if it is meant for somebody.
        held = percept["senses"].get("carrying") if self.puts_away else None
        held = None if held == state.get("spoken_for") else held
        left, rests = {}, []
        for m in self.theirs:
            if not (m.get("counts") or (m["with"], m["what"]) in named):
                continue
            for act in takes_on(m["needs"] or {}, nature):
                if self.set_at >= m["said"] and any(sees_to(skills.get(g["skill"], ()), act, known, nature) and all(self.holds(x, known, percept) for x in g.get("while", ()))
                                                    for g in own if not any("left_to" in x for x in g.get("while", ()))):
                    continue
                mine = m["needs"]["target"] == "me" and held in nature.will_do(m["needs"].get("what") or ())       # they bring some, and I hold some
                left.update({k: firm for k, c in nature.beyond.items() if c.thing == act[1] and any(h["verb"] == act[0] for h in c.helps)
                             and not (mine and any(h["verb"] == act[0] and h.get("if", {}).get("carrying") == held for h in c.helps))})
                if m.get("counts") and self.set_at < m["said"]:
                    rests.append(act)
        return left, rests

    SITS = 0.2              # how much sitting where one promised to be draws, once one is there
    NEARLY = 0.1            # a lack this small is as good as none
    WANT = (0.4, 0.8)       # the same lack at which respect for what is another's gives way (people.py)

    @staticmethod
    def good_for(kind, nature):
        """The needs that a thing of this kind meets, by what one does with it or by being beside it."""
        return {n for v in nature.uses(kind) for n in nature.verbs[v].get("serves", ())} | set(nature.manifest.get("beside", {}).get(kind, ()))

    def in_want(self, spare, state, known, percept):
        """Sparing what one has leave to use gives way as one lacks what it is good for. A plan is days old when the cold comes."""
        nature, out, may = percept["nature"], dict(spare), (state.get("agreed") or {}).get("may", {})
        for t in set(spare) & set(may):
            good = self.good_for(known.get(t, {}).get("kind"), nature)
            worst, (low, high) = max((percept["deficit"][n] for n in good if n in percept["deficit"]), default=0.0), self.WANT
            at_it = percept["seen"].get(t, {}).get("minutes") == 0
            if worst > low and at_it:
                self.began.add(t)                       # and what one has begun one finishes: nobody gets up half warm
            elif not at_it or worst <= self.NEARLY:
                self.began.discard(t)
            out[t] *= 0.0 if t in self.began else 1 - min(1.0, max(0.0, (worst - low) / (high - low)))
        return {t: x for t, x in out.items() if x > 0}

    def needy(self, known, spare, percept, beside=()):
        """Bodily need -> how far goals give way to it, from 0 to 1. Only for needs that can be met now:
        someone hungry with an empty larder must go and fetch food, not wait beside it."""
        nature, out = percept["nature"], {}
        can = {(a["verb"], a["target"]) for a in percept["affordances"]}
        for verb, how in nature.verbs.items():
            for thing, x in known.items():
                if how.get("serves") and x["kind"] in how.get("on", ()):
                    if percept["seen"].get(thing, {}).get("minutes") == 0:
                        self.could[f"{verb} {thing}"] = (verb, thing) in can
                    if thing in spare or thing not in beside and not self.could.get(f"{verb} {thing}", True):
                        continue
                    for n in how["serves"]:
                        low, high = self.yields
                        out[n] = max(out.get(n, 0.0), min(1.0, max(0.0, (percept["deficit"][n] - low) / (high - low))))
        return out

    def progress(self, g, profile, known, percept):
        """Is something still short that this goal is for, and how long since that amount rose?

        Doing a step proves nothing: putting fish away is a step of mending the roof.
        """
        tests, key = g.get("while", ()), (g["aim"], g["skill"])
        short = any("below" in x for x in tests) and all(self.holds(x, known, percept) for x in tests)
        # Counts from when the lack began, not from work done before it.
        self.lack[key] = self.lack.get(key, self.clock) if short else self.clock
        rose = [self.rose[a][1] for x in tests if "below" in x
                for a in [f"{x['thing']} {x['state']}"] if a in self.rose]
        return {"short": short, "idle": self.clock - max([self.since[key], self.lack[key]] + rose),
                "lacks": " and ".join(f"{x['thing']} {x['state']}" for x in tests if "below" in x)}
