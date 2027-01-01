"""From what is agreed to what is done: two switches that a line under "how things stand" (documents.py) can carry.

    leave      one may use these things of somebody else's, or they these of one's own: nothing holds one back from them, and it is no theft
    instead    this thing from now on in place of that one: what one worries about, aims at and does with the old one goes to the new one

Plain code; no model is called. Whoever writes the line sets them: leave by whoever speaks or by the night, `instead` only by the strongest model.
They hold as long as the line stands. Code does not know what an agreement is about and never judges whether it is a good idea.
It only checks that the things exist, that they belong to whoever gives leave, and that the other really said something about it.
Nothing here knows which world it is in. docs/design/memory.md says why.

    line: {..., "leave": [{"whose": "theirs" or "mine", "things": [thing], "when_short": bool, "until": minute (optional), "keep": {what: at least, or None for all of it} (optional)}], "instead": [{"old": thing, "new": thing}], "cannot": text}
        `when_short`: only while one has nothing of one's own that would do.   `cannot`: what of the agreement neither switch can carry out
        `until`: then it is over by itself.   `keep`: what must be left there, by the names of the amounts one sees in the thing
    published by documents.py: state["agreed"] = {"may": {thing: {"who", "when_short", "keep"}}, "lets": {thing: {person: keep}}, "instead": {old: new}}
"""
from people import uses_up

HOW = """
- `may_use`, `lets_use` and `instead` are for lines under `stand` only, and only for what holds now. This person's habits cannot read. Without these they go on as before, however clear the line is.
  `may_use`: things of the other's that this person may use from now on without asking, because the other said so. `lets_use`: things of this person's own that the other may use, because this person said so. \
`when_short`: true if it was allowed only for when one has none left of one's own. `for_days`: how many days from now it holds, if an end was named; 0 if none was. `leave_there`: what must not be taken or must stay, if that was said: `at_least` so much of it, or -1 for all of it. Both lists are empty if nothing was allowed; "maybe" and "we will see" allow nothing. Something refused, asked and not answered, or taken back is no leave.
  `cannot`: in a few words, what of the agreement these%s cannot carry out, such as a limit on how much. Empty if nothing."""
INSTEAD = """
  `instead`: this person lives from `new` in place of `old` from now on: what they store in, keep up, watch over and do at the old thing, they do at the new one. Only for something lasting that was agreed, such as moving in or keeping one store together, \
and one entry for each thing that changes. To be allowed to take something is not enough. What belongs to the other also needs to be in `may_use`, without `when_short`. Mostly empty."""


def how(strongest):
    return HOW % (" and `instead`" if strongest else "") + INSTEAD * strongest


def fields(nature, known, strongest, who=None):
    """What an answer says for each line, as a schema. `who`: speaking with this person, who can give leave only for what is theirs."""
    profile, loads = nature.temperament, sorted({x for how in nature.verbs.values() for x in (how.get("takes") or {}).values()})
    thing = lambda **p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}
    mine, theirs = list(profile.get("mine", ())), [t for o, ts in profile.get("theirs", {}).items() for t in ts if who in (None, o)]
    one_of, many = lambda x: {"type": "string", "enum": list(dict.fromkeys(x)) or ["none"]}, lambda x: {"type": "array", "items": x}
    yes = {"type": "boolean"}       # two lists, so that nobody can name the wrong one's: "their larder" has a name of its own here
    use = lambda whose: many(thing(thing=one_of(whose), when_short=yes, for_days={"type": "number"}, leave_there=many(thing(what=one_of(loads), at_least={"type": "number"}))))
    return {"may_use": use(theirs), "lets_use": use(mine),
            **({"instead": many(thing(old=one_of(mine), new=one_of([*theirs, *mine, *sorted(known)])))} if strongest else {}), "cannot": {"type": "string"}}


def check(x, who, nature, known, section, own, clock=0):
    """The switches of one line, or a ValueError. `own`: the line rests only on one's own words."""
    profile, leave, free = nature.temperament, [], set()
    mine, theirs = set(profile.get("mine", ())), set(profile.get("theirs", {}).get(who, ()))
    others = {t for ts in profile.get("theirs", {}).values() for t in ts}
    asked = list(x.get("leave") or ()) + together([
        {"whose": whose, "things": [y["thing"]], "when_short": bool(y["when_short"]), **({"until": clock + int(1440 * y["for_days"])} if y.get("for_days", 0) > 0 else {}),
         **({"keep": {z["what"]: z["at_least"] if z["at_least"] >= 0 else None for z in y["leave_there"]}} if y.get("leave_there") else {})}
        for k, whose in (("may_use", "theirs"), ("lets_use", "mine")) for y in x.get(k) or ()])
    for y in asked:
        if not y["things"] or y["things"] == ["none"]:
            continue
        if set(y["things"]) - {"theirs": theirs, "mine": mine}[y["whose"]]:
            raise ValueError(f"leave for what does not belong to {who if y['whose'] == 'theirs' else 'oneself'}")
        if y["whose"] == "theirs" and own:
            raise ValueError(f"{who} has said nothing that gives leave")
        leave.append({**y, "things": sorted(set(y["things"]))})
        free |= set(y["things"]) if y["whose"] == "theirs" and not y["when_short"] else set()
    instead = []
    for y in x.get("instead") or ():
        old, new = y["old"], y["new"]
        if old == new or old not in mine or new in others and new not in free:
            raise ValueError(f"{new} cannot take the place of {old}: it needs leave")
        if not alike(old, new, nature, known):
            raise ValueError(f"{new} is not of the same kind as {old}")
        instead.append({"old": old, "new": new})
    if (leave or instead) and section != "stand":
        raise ValueError("only what stands between two can give leave")
    cannot = " ".join(str(x.get("cannot") or "").split())[:200]
    return {**({"leave": leave} if leave else {}), **({"instead": instead} if instead else {}), **({"cannot": cannot} if cannot else {})}


def alike(a, b, nature, known):
    """Can the same be done with both, and is the same amount in them?"""
    kind = lambda t: known.get(t, {}).get("kind") or nature.temperament.get("knows", {}).get(t)
    holds = [set(known[t]["state"]) for t in (a, b) if known.get(t, {}).get("state")]
    return bool(set(nature.uses(kind(a))) & set(nature.uses(kind(b)))) and (len(holds) < 2 or holds[0] == holds[1])


def together(entries):
    """What holds on the same terms is said once."""
    out = []
    for y in entries:
        same = next((z for z in out if {**z, "things": 0} == {**y, "things": 0}), None)
        if same:
            same["things"] = same["things"] + y["things"]
        else:
            out.append(y)
    return out


def fitting(x, who, nature, known, section, own, clock=0):
    """The same, but words that carry a switch which cannot be set stay as words, with the reason, so that the writer can set it right."""
    try:
        return check(x, who, nature, known, section, own, clock)
    except (ValueError, TypeError, KeyError) as e:
        return {"unfit": str(e)}


def in_force(documents, profile, clock=0):
    may, lets, instead = {}, {}, {}
    mine = set(profile.get("mine", ()))
    others = {t for ts in profile.get("theirs", {}).values() for t in ts}
    lines = [(who, x) for who, doc in documents.items() for x in doc["lines"].values()]
    for who, x in sorted(lines, key=lambda l: l[1]["since"]):       # what was agreed last holds
        for y in x.get("leave", ()):
            if clock > y.get("until", clock):
                continue
            for t in y["things"]:
                if y["whose"] == "mine":
                    lets[t] = {**lets.get(t, {}), who: y.get("keep", {})}
                else:
                    may[t] = {"who": who, "when_short": y["when_short"], "keep": y.get("keep", {})}
    for _, x in sorted(lines, key=lambda l: l[1]["since"]):
        for y in x.get("instead", ()):
            if y["new"] not in others or not may.get(y["new"], {"when_short": True})["when_short"]:
                instead[y["old"]] = y["new"]
    return {"may": may, "lets": lets, "instead": {o: n for o, n in instead.items() if o in mine and n not in instead}}


def gives(kind, nature):
    """What one gets from this kind of thing by using it up: needs met and loads."""
    out = set()
    for v in nature.uses(kind):
        if uses_up(nature, v):
            how = nature.verbs[v]
            out |= {("need", n) for n in how.get("serves", ())} | ({("load", how["takes"][kind])} if kind in (how.get("takes") or {}) else set())
    return out


def beside(thing, state, nature, known):
    """May one at least be there, and does that help? Somebody else's burning fire warms whoever has leave to use it, even when all the wood left is to stay."""
    return bool(nature.manifest.get("beside", {}).get(known.get(thing, {}).get("kind"))) and allowed(thing, state, nature, known, whatever_is_left=True)


def allowed(thing, state, nature, known, whatever_is_left=False):
    """May one use this thing of somebody else's now?"""
    x = (state.get("agreed") or {}).get("may", {}).get(thing)
    if x is None or not whatever_is_left and not some_left(known.get(thing, {}).get("state", {}), x.get("keep") or {}, nature):
        return False
    if not x["when_short"]:
        return True
    kind = lambda t: known.get(t, {}).get("kind") or nature.temperament.get("knows", {}).get(t)
    wanted = gives(kind(thing), nature)
    return not any(wanted <= gives(kind(t), nature) and not (nature.exact and used_up(known.get(t, {}))) for t in nature.temperament.get("mine", ()))


def used_up(x, least=0.05):
    """Is there nothing left of it? An empty hearth is a cold hearth like any other, so the kind does not always show it."""
    much = [v for v in x.get("state", {}).values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return bool(much) and all(v <= least for v in much)


def some_left(amounts, keep, nature, least=0.05):
    """Is there anything to take but what must stay? As far as one can see: grain counts as food where the world says so."""
    for what, much in keep.items():
        if what not in amounts:
            continue
        if much is not None:
            if amounts[what] <= much + least:
                return False
            continue
        of = nature.manifest.get("counts_as", {}).get(what)
        rest = [v - amounts[what] if k == of else v for k, v in amounts.items() if k != what and isinstance(v, (int, float))]
        if not any(v > least for v in rest):
            return False
    return True


def granted(lets, thing, who, what=None, left=None):
    """Did this person have leave for that? Not for what was to stay (`left`: how much of it is there now)."""
    if who not in lets.get(thing, ()):
        return False
    keep = lets[thing][who]
    return what not in keep or keep[what] is not None and (left is None or left >= keep[what])


def tell_switches(x, who, clock=0):
    """For whoever reads the line: what habit already goes by."""
    terms = lambda y: " when short of one's own" * y["when_short"] + "".join(f", but not the {k}" if v is None else f", but {v:g} {k} must stay" for k, v in y.get("keep", {}).items()) \
        + ("" if "until" not in y else ", which is over now" if clock > y["until"] else f", for {(y['until'] - clock) / 1440:.1f} more days")
    out = [(f"you may use {', '.join(y['things'])}" if y["whose"] == "theirs" else f"{who} may use your {', '.join(y['things'])}") + terms(y) for y in x.get("leave", ())]
    return out + [f"{y['new']} takes the place of your {y['old']}" for y in x.get("instead", ())]
