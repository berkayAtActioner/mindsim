"""Puts a creature's situation into words for a language model."""
from mind import WANDER, minutes_to
from rules import tell_record, tell_rule

ALWAYS = "always"


def shown(place):
    return "wander" if place == WANDER else place


def describe(state, percept, goals=True):
    """The situation in words, from the creature's side. For any model."""
    nature, tried, here = percept["nature"], state.get("tried"), percept["here"]
    senses = [f"{k}: {'yes' if v is True else 'no' if v is False else v}"
              for k, v in sorted(percept["senses"].items()) if k != "position"]
    lines = ["Your needs:"]
    lines += [f"- {k}: {100 * (1 - d):.0f}{' (you die at 0)' if k in nature.vital else ''}"
              for k, d in percept["deficit"].items() if k in nature.body]
    if nature.beyond:
        lines += ["", "What else matters to you, as far as you know:"]
        lines += [f"- {k} ({c.text}): {100 * (1 - percept['deficit'][k]):.0f}"
                  for k, c in nature.beyond.items()]
    lines += ["", "Around you: " + "; ".join(senses + [f"you are at {here}"] * bool(here)),
              "", "Places you know:"]
    for name, thing in sorted(state["known"].items()):
        serves = nature.serves(thing["kind"], percept["senses"])
        line = f"- {name} ({thing['kind']}, "
        line += f"should help {' and '.join(serves)})" if serves else "helps no need)"
        line += f", {round(minutes_to(thing, percept, name), 1):g} minutes away"
        if tried is not None:
            line += f", visited {tried.get(name, 0)} times"
        for k, sure in state.get("beliefs", {}).get(name, {}).items():
            if sure < 0.7:
                line += f"; lately it often did not help {k}" if sure >= 0.5 else \
                    f"; you believe it no longer helps {k}"
        lines.append(line)
    if not state["known"]:
        lines.append("- none yet")
    missing = [k for k in percept["deficit"] if k in nature.served and not any(
        k in nature.serves(t["kind"], percept["senses"]) for t in state["known"].values())]
    if missing:
        lines.append(f"You know no place that should help {' or '.join(missing)}.")
    for title, field in (("Your last errands, oldest first:", "recent"),
                         ("Other times that come to mind:", "recalled")):
        seen = {e["ended"] for e in state.get("recent", [])} if field == "recalled" else ()
        told = [tell(e) for e in state.get(field, []) if e["ended"] not in seen]
        if told:
            lines += ["", title] + told
    if state.get("worked"):             # see unease.py
        lines += ["", "How each thing has worked for you in the last 4 days:"] + [f"- {x}" for x in state["worked"]]
    if goals and state.get("goals"):
        lines += ["", "What you are out to do:"] + [f"- {tell_goal(g)}" for g in state["goals"]]
    if "plan" in state or "goals" not in state:     # a mind may have goals and no such plans
        lines += ["", "Your plan until now: " + (
            tell_plan(state["plan"]) if state.get("plan") else "none")]
    if "rules" in state:
        lines += ["", "Your rules of thumb:"] + ([
            f"- {i}: {tell_rule(r)}. Why: {r['why']} "
            f"({'applies now; ' if i in state['rules_now'] else ''}"
            f"{tell_record(r, state['rules_clock'], percept['deficit'])})"
            for i, r in state["rules"].items()] or ["- none yet"])
    return "\n".join(lines)


def tell_goal(g):
    if not g["step"]:
        return f"{g['aim']} (nothing to do for it now)"
    verb, thing = g["step"]
    return f"{g['aim']} (next: {verb.replace('_', ' ')}, {shown(thing)})"


def tell_test(x):
    """One condition of a skill or goal in words."""
    one = lambda values: " or ".join({True: "yes", False: "no"}.get(v, str(v)) for v in values)
    if "sense" in x:
        return f"{x['sense'].replace('_', ' ')} is {one(x['is'])}"
    if "left_to" in x:
        return f"it is no longer up to {x['left_to']}, who promised it ({x['what']})"
    if "need" in x:
        return f"your {x['need']} is " + " and ".join(f"{k} {x[k]:g}" for k in ("below", "above") if k in x)
    if "at" in x:
        return f"you are at {x['at']}"
    if "day" in x:
        return f"the day's {x['day']} is " + " and ".join(
            f"{k} {x[k]:g}" for k in ("below", "above") if k in x)
    if "after" in x:
        return f"you have just finished: {x['after'][0].replace('_', ' ')}, {x['after'][1]}"
    if "last" in x:
        return f"you did not {x['last'][0].replace('_', ' ')} {x['last'][1]} for {x['days']} days"
    if "heard" in x:
        return f"there was a sign of \"{x['heard']}\" in the last {x['days']} days"
    if "looks" in x:
        return f"{x['thing']} looks like {one(x['looks'])}"
    return f"{x['thing']} {x['state']} is " + (one(x["is"]) if "is" in x else " and ".join(
        f"{k} {x[k]:g}" for k in ("below", "above") if k in x))


def tell_skill(rules):
    return [f"{r['do'][0].replace('_', ' ')}, {r['do'][1]}" + (
        ": if " + " and ".join(tell_test(x) for x in r["if"]) if r["if"] else "") for r in rules]


def tell(e):
    change = ", ".join(f"{k} {100 * v:+.0f}" for k, v in e["change"].items())
    before = ", ".join(f"{k} {100 * v:.0f}" for k, v in e["before"].items())
    return (f"- {e['ago'] / 60:.1f} hours ago, with {before}: {shown(e['place'])} "
            f"({e['kind']}), {round(e['ended'] - e['began'], 1):g} minutes. Change: {change}")


def tell_plan(plan):
    return "; ".join((ALWAYS if x["when_low"] == ALWAYS else f"when {x['when_low']} is low")
                     + f", {x['place']} {x['lean']:+g}" for x in plan["leanings"]) or "no leanings"
