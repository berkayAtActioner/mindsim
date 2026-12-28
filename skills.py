"""Checking a skill that someone wrote, such as a model. Plain code; it calls no model.

A skill is a list of rules (goals.py). This says whether one can work at all, from two
sources only: what the contract tells of the world's acts, and what the actor has lived
through. So it holds for any world behind the contract. It does not say whether a skill is
a good idea; docs/design/new-skills.md explains who judges that.

    skill: {"name": text, "rules": [{"if": [test, ...], "do": [verb, thing]}, ...],
            "for": {"then": test, "within": days}}

`for` is what the skill promises, so that it can be counted later. Its test is one of those in
goals.py about a thing, a need or what is carried, or {"thing", "state", "rises": amount}.
"""
from describe import tell_test
from goals import Conditions
from mind import Module


class Moments(Conditions, Module):
    """Keeps how things stood every so often, to hold a new skill against. Decides nothing."""
    name = "moments"

    def __init__(self, gap=30, most=600):
        self.take_nothing_yet()
        self.gap, self.most = gap, most     # minutes between them, and how many are kept
        self.next, self.kept = 0, []
        self.brought = {}                   # "verb thing" -> {"times": n, what it changed: times}
        self.began = {}                     # action id -> how things stood when it was chosen
        self.was = {}

    def step(self, state, percept, rng):
        self.take_note(state, percept)
        self.learn(state, percept)
        if self.clock >= self.next:
            self.next = self.clock + self.gap
            things = {**state.get("known", {}), **percept["seen"]}
            self.kept = self.kept[1 - self.most:] + [{
                "clock": self.clock, "last": dict(self.last), "heard": dict(self.heard),
                "things": {k: {"kind": t["kind"], "state": dict(t.get("state", {}))} for k, t in things.items()},
                "near": [k for k, t in percept["seen"].items() if t.get("minutes") == 0],
                "senses": {k: v for k, v in percept["senses"].items() if isinstance(v, (str, bool))},
                "deficit": {k: percept["deficit"][k] for k in percept["body"]},
                "can": [[a["verb"], a["target"]] for a in percept["affordances"]]}]
        return {}


    def learn(self, state, percept):
        """What an act has been seen to change by the time it was done. Later effects are missed."""
        now = {("carrying",): percept["senses"].get("carrying"),
               **{("rises", k): v for k, v in percept["body"].items()}}
        for name, t in percept["seen"].items():
            now["looks", name] = t["kind"]
            now.update({("rises", f"{name} {k}"): v for k, v in t.get("state", {}).items()
                        if isinstance(v, (int, float)) and not isinstance(v, bool)})
        for c in state.get("commands", ()):
            if c.get("target") is not None:
                self.began[c["id"]] = f"{c['do']} {c['target']}", self.was
        for e in percept["events"]:
            if e["type"].startswith("action_") and e["type"] != "action_started" and e["action"] in self.began:
                act, was = self.began.pop(e["action"])
                if e["type"] != "action_done":
                    continue
                seen = self.brought.setdefault(act, {"times": 0})
                seen["times"] += 1
                for k, v in now.items():
                    if k in was and v != was[k] and v is not None:
                        what = " ".join(k if k[0] != "rises" else ("rises" if v > was[k] else "falls", k[1])) + (
                            "" if k[0] == "rises" else f" {v}")
                        seen[what] = seen.get(what, 0) + 1
        self.was = now


class Then(Conditions):
    """Judges tests as they stood at one moment."""

    def __init__(self, moment, nature):
        self.take_nothing_yet()
        self.clock, self.last, self.heard = moment["clock"], moment["last"], moment["heard"]
        self.things = moment["things"]
        self.percept = {"senses": moment["senses"], "deficit": moment["deficit"], "nature": nature,
                        "seen": {k: {"minutes": 0} for k in moment["near"]}}

    def true(self, test):
        return self.holds(test, self.things, self.percept)

    def rule(self, rules):
        """The rule that would be followed, by number, or None."""
        return next((i for i, r in enumerate(rules) if r["do"][1] in self.things
                     and all(self.true(t) for t in r["if"])), None)


def vocabulary(moments, nature):
    """What a skill may speak of: what the actor has met, and what its own skills speak of."""
    senses, looks, amounts = {}, {}, set()
    for m in moments:
        for s, v in m["senses"].items():
            senses.setdefault(s, set()).add(v)
        for name, t in m["things"].items():
            looks.setdefault(name, set()).add(t["kind"])
            amounts |= {(name, k) for k in t["state"]}
    for rules in nature.temperament.get("skills", {}).values():
        for t in (t for r in rules for t in r["if"]):
            if "sense" in t:
                senses.setdefault(t["sense"], set()).update(t["is"])
            elif "looks" in t:
                looks.setdefault(t["thing"], set()).update(t["looks"])
    amounts |= {(c.thing, c.state) for c in nature.beyond.values()}
    return {"senses": senses, "looks": looks, "amounts": amounts}


# ---- the check

MOST_RULES, MOST_TESTS = 12, 8
MILD = ("it is not known whether", "not tried so far", "each time it was due")
FEW = 5             # moments needed before experience can speak against a skill


def check(skill, nature, past):
    """Raises ValueError with the reason if the skill cannot work. `past` is a Moments.

    Otherwise returns {"doubts", "worth", "notes"}, lists of sentences. Doubts are for whoever wrote
    the skill; `worth` are those worth asking again for, and the rest only say that something is new.
    Notes are for whoever plans with it.
    """
    moments = past.kept
    rules, words = skill["rules"], vocabulary(moments, nature)
    known = nature.temperament.get("skills", {})
    if not skill["name"].strip() or skill["name"] in known:
        raise ValueError("it needs a name of its own")
    if not 1 <= len(rules) <= MOST_RULES or any(len(r["if"]) > MOST_TESTS for r in rules):
        raise ValueError(f"a skill has 1 to {MOST_RULES} steps with at most {MOST_TESTS} conditions each")
    if rules in list(known.values()):
        raise ValueError("this is a skill already known")
    for n, r in enumerate(rules, 1):
        try:
            for t in r["if"]:
                check_test(t, words, nature)
            check_together(r["if"])
            check_act(r, words, nature, moments)
        except ValueError as e:
            raise ValueError(f"step {n}: {e}") from None
    for n, r in enumerate(rules):
        for m, before in enumerate(rules[:n]):
            if all(any(implies(t, b) for t in r["if"]) for b in before["if"]):
                raise ValueError(f"step {n + 1} can never be reached: step {m + 1} always comes first")
    check_loads(rules, words, nature)
    check_promise(skill["for"], words, nature)
    if all(any(implies(t, skill["for"]["then"]) for t in r["if"]) for r in rules):
        raise ValueError("what it promises is what it waits for, so it promises nothing")
    found = doubts(skill, past, nature)
    return {"notes": check_past(skill, moments, nature), "doubts": found, "worth": [
        x for x in found if not x.startswith(MILD)]}


def check_test(t, words, nature):
    if "sense" in t:
        if t["sense"] not in words["senses"] or not t["is"]:
            raise ValueError(f"nothing is known of \"{t['sense']}\"")     # a value not met yet is only noted
    elif "need" in t:
        if t["need"] not in nature.body:
            raise ValueError(f"there is no need \"{t['need']}\"")
        check_limits(t, 0, 100)
    elif "heard" in t:
        if t["days"] <= 0:                      # one never met so far is only noted
            raise ValueError("the days must be more than 0")
    elif "last" in t:
        verb, thing = t["last"]                 # whether it could be done is not asked here
        if "on" not in nature.verbs.get(verb, {}) or thing not in words["looks"]:
            raise ValueError(f"there is no such act as \"{verb} {thing}\"")
        if t["days"] <= 0:
            raise ValueError("the days must be more than 0")
    elif "after" in t:
        raise ValueError("a step cannot wait for the very moment an act ends")
    else:
        name = t.get("at") or t["thing"]
        if name not in words["looks"]:
            raise ValueError(f"there is no \"{name}\"")
        if "looks" in t:
            exist = {k for v in nature.verbs.values() for k in v.get("on", ())}      # the contract names them
            wrong = [k for k in t["looks"] if k not in words["looks"][name] and k not in exist]
            if wrong or not t["looks"]:
                raise ValueError(f"{name} never looked like {wrong[0] if wrong else 'nothing'}")
        elif "state" in t:
            if (name, t["state"]) not in words["amounts"]:
                raise ValueError(f"{name} has no \"{t['state']}\" that can be seen")
            if "is" not in t:
                check_limits(t)


def check_limits(t, low=float("-inf"), high=float("inf")):
    if not {"below", "above"} & set(t):
        raise ValueError("a level is missing")
    if t.get("above", low) >= t.get("below", high + 1) or t.get("below", high) <= low or t.get("above", low) >= high:
        raise ValueError("no level can meet that")


def key(t):
    return tuple(str(t.get(k)) for k in ("sense", "need", "heard", "last", "at", "thing", "state")) + ("looks" in t,)


def span(t):
    return t.get("above", float("-inf")), t.get("below", float("inf"))


def check_together(tests):
    """Whether the conditions of one step can all hold at once."""
    for i, a in enumerate(tests):
        for b in tests[:i]:
            if key(a) != key(b):
                continue
            which = next((k for k in ("is", "looks") if k in a and k in b), None)
            apart = not set(a[which]) & set(b[which]) if which else \
                max(span(a)[0], span(b)[0]) >= min(span(a)[1], span(b)[1])
            if apart:
                raise ValueError("its conditions can never hold together")


def implies(a, b):
    """Whether test `b` holds whenever test `a` does. When in doubt, no."""
    if a == b:
        return True
    if key(a) != key(b):
        return False
    for k in ("is", "looks"):
        if k in a and k in b:
            return set(a[k]) <= set(b[k])
    if "last" in a:
        return a["days"] >= b["days"]
    if "heard" in a:
        return a["days"] <= b["days"]
    return not {"is", "looks"} & {*a, *b} and span(a)[0] >= span(b)[0] and span(a)[1] <= span(b)[1]


def kinds(rule, words):
    """Everything the thing acted on may look like when this step is taken."""
    thing = rule["do"][1]
    said = [set(t["looks"]) for t in rule["if"] if t.get("thing") == thing and "looks" in t]
    return set.intersection(*said) if said else set(words["looks"].get(thing, ()))


def unmet(rule, past):
    """Conditions of a step that have never been so, such as a season still to come."""
    return [t for t in rule["if"] if {"sense", "heard", "looks"} & set(t) and not any(p.true(t) for p in past)]


def check_act(rule, words, nature, moments=()):
    verb, thing = rule["do"]
    if "on" not in nature.verbs.get(verb, {}):
        raise ValueError(f"there is no act \"{verb}\" that is done to a thing")
    if thing not in words["looks"]:
        raise ValueError(f"there is no \"{thing}\"")
    if nature.verbs[verb].get("forever"):
        raise ValueError(f"\"{verb}\" cannot be undone, so no new skill may hold it")
    if not kinds(rule, words) & set(nature.verbs[verb]["on"]):
        if not any("looks" in t and t["thing"] == thing for t in rule["if"]) and unmet(
                rule, [Then(m, nature) for m in moments]):
            return                              # bushes seen bare in spring may bear in summer
        raise ValueError(f"\"{verb}\" cannot be done to {thing}" + (" as it looks then" if rule["if"] else ""))


def takes(rule, words, nature):
    """What this step may put in the hands."""
    put = nature.verbs[rule["do"][0]].get("takes", {})
    return {put[k] for k in kinds(rule, words) if k in put}


def holding(rule):
    """The loads this step asks for, or None if it does not say."""
    said = [set(t["is"]) for t in rule["if"] if t.get("sense") == "carrying"]
    return set.intersection(*said) if said else None


def check_loads(rules, words, nature):
    """What is fetched must be of use to a later step, and not go back where it came from."""
    for r in rules:
        for load in takes(r, words, nature):
            uses = [u for u in rules if load in (holding(u) or ()) and not takes(u, words, nature)]
            if not uses:
                raise ValueError(f"it fetches {load}, and no step says what to do with {load} in hand")
            if all(u["do"][1] == r["do"][1] for u in uses):
                raise ValueError(f"it goes in circles: {load} goes back to where it came from")


def check_promise(promise, words, nature):
    then = promise["then"]
    if not 0 < promise["within"] <= 12:
        raise ValueError("what it is for must show within 12 days")
    if "rises" in then:
        if (then.get("thing"), then.get("state")) not in words["amounts"] or then["rises"] <= 0:
            raise ValueError("what it is for cannot be measured")
    elif not ("need" in then or "thing" in then or then.get("sense") == "carrying"):
        raise ValueError("what it is for must be about a thing, a need or what is carried")
    else:
        check_test(then, words, nature)


def requirements(do, moments, nature):
    """What an act was never possible without, as tests: boards in hand, a pickaxe in the pack.

    Learned from times the actor stood by the thing and it looked right for the act. Without the
    condition it must have failed on two visits or more, since half an hour later tells little new.
    """
    verb, thing = do
    by = [(i, m) for i, m in enumerate(moments) if thing in m["near"]
          and m["things"][thing]["kind"] in nature.verbs[verb]["on"]]
    could, not_ = [m for _, m in by if do in m["can"]], [(i, m) for i, m in by if do not in m["can"]]
    if len(could) < FEW or len(not_) < FEW:
        return []
    tests = [{"sense": s, "is": sorted({m["senses"].get(s) for m in could}, key=str)} for s in could[0]["senses"]]
    tests += [{"thing": n, "state": k, "above": 0} for n, t in could[0]["things"].items()
              for k, v in t["state"].items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    fails = {n: {i for i, m in not_ if not Then(m, nature).true(t)} for n, t in enumerate(tests)
             if all(Then(m, nature).true(t) for m in could)}
    out = []
    while fails:
        # The one that explains most comes first. Others count only for what it leaves unexplained, or
        # chance would add some: wood was put away five times, and the sky was clear each time.
        n = max(fails, key=lambda k: len(fails[k]))
        without = sorted(fails.pop(n))
        visits = 1 + sum(b - a > 1 for a, b in zip(without, without[1:]))
        if len(without) < FEW:
            break
        if visits >= 2:
            out.append(tests[n])
            fails = {k: v - set(without) for k, v in fails.items()}
    return out


def check_past(skill, moments, nature):
    """What the actor has lived through says about it. Refuses little: the past is not all there is."""
    rules, notes = skill["rules"], []
    past = [Then(m, nature) for m in moments]
    if len(past) < FEW:
        return ["there is too little past to hold it against"]
    steps = [p.rule(rules) for p in past]
    for n, r in enumerate(rules):
        near = [r["do"] in m["can"] for m, s in zip(moments, steps) if s == n and r["do"][1] in m["near"]]
        if len(near) >= FEW and sum(near) < 0.2 * len(near):
            raise ValueError(f"step {n + 1}: standing there, it could be done {sum(near)} of {len(near)} times")
        would = [p for p, s in zip(past, steps) if s == n]
        for t in requirements(r["do"], moments, nature):
            try:
                check_together([*r["if"], t])
                missing = sum(not p.true(t) for p in would)
            except ValueError:
                missing = len(would) + 1
            if missing > len(would) or missing >= FEW and missing >= 0.2 * len(would) or 2 <= missing == len(would):
                raise ValueError(f"step {n + 1}: that was never possible unless {tell_test(t)}, "
                                 "and nothing sees to it")
    active = [p for p, s in zip(past, steps) if s is not None]
    if not active:
        # Fine if it waits for something not met yet, such as winter. Not if all of it has been there.
        new = [t for r in rules for t in r["if"] if not any(p.true(t) for p in past)]
        if not new:
            raise ValueError("its conditions were each met, but never together")
        return [f"it has never had a step to do so far; not met yet: {tell_test(new[0])}"]
    for n, r in enumerate(rules):
        new = unmet(r, past)
        notes += [f"step {n + 1} waits for something not met yet: {tell_test(new[0])}"] if new else []
    if len(active) >= 0.95 * len(past):
        notes.append("it always has something to do, so a goal must say when it is enough")
    return notes


def signs(test):
    """What an act would be seen to do if it helped this come true; None if that cannot be said."""
    if "need" in test or "state" in test:
        what = test.get("need") or f"{test['thing']} {test['state']}"
        return [f"rises {what}"] if {"rises", "above"} & set(test) else [f"falls {what}"] if "below" in test else None
    if "looks" in test:
        return [f"looks {test['thing']} {k}" for k in test["looks"]]
    if test.get("sense") == "carrying":
        return [f"carrying {v}" for v in test["is"]]
    return None


def doubts(skill, past, nature, tried=3):
    """Whether its acts have ever been seen to bring what it promises, and what its steps wait for.

    Never a reason to refuse: some effects take time, such as a tree from a sapling, and what a
    step waits for may come from elsewhere.
    """
    rules, out = skill["rules"], []

    def brings(test, some):
        """Whether any of these steps does; None if that is not known well enough."""
        looked = signs(test)
        if looked is None or test.get("need") and any(
                test["need"] in nature.verbs[r["do"][0]].get("serves", ()) for r in some):
            return True
        seen = [past.brought.get(" ".join(r["do"]), {"times": 0}) for r in some]
        if any(sign in x for x in seen for sign in looked):
            return True
        return False if all(x["times"] >= tried for x in seen) else None

    then = skill["for"]["then"]
    found = brings(then, rules)
    if not found:
        aim = f"{then['thing']} {then['state']} goes up" if "rises" in then else tell_test(then)
        out.append(f"none of its steps was ever seen to bring about what it is for ({aim})" if found is False else
                   f"it is not known whether its steps bring about what it is for ({aim})")
    for n, r in enumerate(rules):
        for t in r["if"]:
            if "state" in t and "above" in t and len(rules) > 1 and brings(t, rules[:n] + rules[n + 1:]) is False:
                out.append(f"step {n + 1} waits until {tell_test(t)}, and no other step was ever seen to raise that")
    held = [Then(m, nature) for m in past.kept]
    due = [p for p in held if p.rule(rules) is not None]
    if "rises" not in then and len(due) >= FEW and all(p.true(then) for p in due):
        # Fine for one that keeps something up, such as a full larder.
        out.append(f"each time it was due, what it is for was so already ({tell_test(then)})")
    never = {}
    for n, r in enumerate(rules, 1):
        for t in r["if"]:
            if ("state" in t or "need" in t) and held and not any(p.true(t) for p in held):
                never.setdefault(tell_test(t), []).append(str(n))
                break
    if never:
        out.append("not tried so far, since these were never so: " + "; ".join(
            f"{t} (step {', '.join(ns)})" for t, ns in never.items()))
    return out + never_looks_again(rules, past.kept, nature)


def never_looks_again(rules, moments, nature):
    """Steps that go to a thing only if it looks right, when nothing would show that it does again.

    A thing is remembered as it was last seen. An oak once seen as a sapling stays one in the mind.
    """
    looks, unseen = vocabulary(moments, nature)["looks"], {}
    going = [(n, r) for n, r in enumerate(rules, 1) if not any(t.get("at") == r["do"][1] for t in r["if"])]
    things = {r["do"][1] for _, r in going}
    for thing in dict.fromkeys(r["do"][1] for _, r in going):
        there = [(n, kinds(r, {"looks": looks})) for n, r in going if r["do"][1] == thing]
        right = set().union(*(k for _, k in there))
        wrong = looks.get(thing, set()) - right
        if wrong:
            unseen[thing] = [n for n, _ in there], right, wrong
    # Another step may lead to the same place, but not one that waits in the same way.
    seen = {t for t in unseen if any(shows(o, t, moments) for o in things - set(unseen))}
    return [f"step {', '.join(map(str, ns))} goes to {t} only if it looks like {' or '.join(sorted(right))}. "
            f"Things are remembered as they were last seen: after {t} was seen as {' or '.join(sorted(wrong))}, "
            "no step goes there to find out whether that has changed"
            for t, (ns, right, wrong) in unseen.items() if t not in seen]


def shows(other, thing, moments):
    """Whether going to one thing mostly lets the actor see the other: they are in one place."""
    by = [thing in m["near"] for m in moments if other in m["near"]]
    return len(by) >= FEW and sum(by) >= 0.9 * len(by)
