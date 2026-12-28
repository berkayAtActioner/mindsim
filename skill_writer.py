"""Asking the strongest model for a skill that is missing, and reading its answer.

This builds one question from what the actor has lived through and what the contract says of
the world's acts, so it holds for any world. It calls no model itself. The answer is a skill
as in skills.py, or a ValueError that says what cannot be read. Whether it can work is for
skills.check() to say. The design is in docs/design/new-skills.md.
"""
import json

from describe import describe, tell_skill, tell_test
from diary import tell_day, tell_seasons
from models import claude_request
from skills import MOST_RULES, MOST_TESTS, requirements, vocabulary

SYSTEM = """A person lacks a skill, and you write it for them. A skill is a list of steps. Each step is one \
act done to one thing, with the conditions under which it is right. Whenever the person is free to choose, \
they go down the list from the top, and the first step whose conditions all hold is the next thing they do. \
Then they go down the list from the top again. So the order matters, a step that is no longer needed is \
passed over, and nothing remembers which step came before: conditions must tell from how things stand what \
comes next. If no step holds, the skill rests.

The skill is carried out by plain habit for months, in all seasons and weather, without thought. So think of \
times other than now, and of what should make a step wait.

What to know:
- Walking to the thing is done by itself. Leave it out.
{hands}- Skills are used through goals, which someone else sets. The goal says when there is enough of something and \
how much it matters. Leave that out of the skill, unless a step is pointless without it.
- The person's gut acts too: when hungry, tired or cold they turn by themselves to what is at hand to help. A \
skill is for what the gut does badly.
- Things are judged by what the person last saw of them.

A condition has `about`, `what` and `values`:
- "sense": what is a sense, values are one or more of its values.
- "looks": what is a thing, values are ways it may look.
- "amount": what is an amount, values are like "below 8" or "above 3", or both; or "yes" or "no".
- "need": what is a need, from 0 to 100, higher is better; values like "below 40".
- "at": what is a thing the person is standing at, values empty.
- "not done for": what is an act and its thing, such as "sweep yard"; values are a number of days.
- "sign": what is a kind of sign that was noticed, values are how many days ago at most.

`promise` says what the skill brings about once it is taken up, so that it can be counted: one condition, not \
"at", "not done for" or "sign", and the days within which it comes true. For an amount or need, values may also be \
"rises 5". You know only what is written in the message."""

# Only where the world says that acts put loads in the hands. Elsewhere there may be a pack.
HANDS = """- The hands hold one kind of load. Starting to fetch something else drops what they hold, and it is lost. \
Something may already be in the hands when the skill begins.
"""
ABOUT = ("sense", "looks", "amount", "need", "at", "not done for", "sign")


# Only when asked in the middle of a life (learning.py), where the trouble was noticed by code or by a plan.
IN_LIFE = """

It may be that no new skill is needed: one they have would do and only the goals are wrong, or nothing would have \
helped. Then set `needed` to false, say why in `thought`, and leave the steps empty. Do not repeat a skill they \
have; a better version of one is fine, under a new name. A skill is new to them until it has been tried, and is given up if \
what it promises mostly does not come true in time, so promise what it does directly, and as soon as it is needed."""


def question(trouble, uses, state, percept, past, nature, days, turning, tier="opus", shown=12, in_life=False):
    """The request. `nature` holds the skills the actor has; `past` is a Moments."""
    words, skills = vocabulary(past.kept, nature), nature.temperament.get("skills", {})
    lines = ["The trouble:"] + [f"- {x}" for x in trouble]
    if uses:
        lines += ["", "Goals would use the new skill in these cases:"] + [f"- {x}" for x in uses]
    for title, known in (("What you know about life here", nature.temperament.get("lore")),
                         ("What you learned in earlier years", nature.temperament.get("learned"))):
        if known:
            lines += ["", title + ":"] + [f"- {x}" for x in known]
    lines += ["", "How things stand now.", describe(state, percept, goals=False)]
    if days:
        lines += ["", "The last days. Needs go from 0 to 100, higher is better:"] + [
            f"- {tell_day(d, turning)}" for d in days[-shown:]]
    if len(days) > shown:
        lines += ["", "The stores until now, season by season:"] + tell_seasons(days, turning)
    lines += ["", "The acts there are:"] + tell_acts(nature)
    lines += ["", "What you have seen of them:"] + (tell_seen(past, nature) or ["- nothing yet"])
    lines += ["", "What a condition can be about. Values you have met; there may be others:"] + tell_words(
        words, past, nature)
    lines += ["", "The skills you have:" + ("" if skills else " none yet")]
    for name, rules in skills.items():
        lines += [f"* {name}"] + [f"  {i}. {x}" for i, x in enumerate(tell_skill(rules), 1)]
    hands = HANDS if any(v.get("takes") for v in nature.verbs.values()) else ""
    return claude_request(tier, SYSTEM.replace("{hands}", hands) + IN_LIFE * in_life, "\n".join(lines),
                          schema(words, nature, in_life))


def again(request, answer, problems):
    """The same question once more, with the first answer and what code found."""
    told = "\n".join(f"- {p}" for p in problems)
    return {**request, "prompt": request["prompt"] + f"""

You have already written this skill:
{json.dumps(answer, indent=1)}

Code has looked at it and has these doubts:
{told}

Code knows only the past and the list of steps, so a doubt may be unfounded or not matter. Judge each one, then give \
the whole skill once more: mended where it needs it, and otherwise as it was."""}


def acts(nature):
    """What may be a step: done to a thing, and not for good."""
    return {k: v for k, v in nature.verbs.items() if v.get("on") and not v.get("forever")}


def tell_acts(nature):
    out = []
    for name, v in acts(nature).items():
        line = f"- {name}: {v.get('text', '')}; done to what looks like {', '.join(v['on'])}"
        line += f"; {v['minutes']:g} minutes" if "minutes" in v else ""
        if v.get("takes"):
            line += "; puts in the hands " + ", ".join(f"{b} (from {a})" for a, b in v["takes"].items())
        out.append(line)
    return out


def tell_seen(past, nature):
    """What each act mostly changed, and what it was never possible without."""
    out = []
    for act, seen in sorted(past.brought.items()):
        verb, _, thing = act.partition(" ")
        if verb not in acts(nature):
            continue
        came = [f"{k} ({n} of {seen['times']})" for k, n in seen.items() if k != "times" and n >= (0.05 if k.startswith("carrying ") else 0.3) * seen["times"]
                and not (k.startswith("falls ") and k[6:] in nature.body)]
        need = [tell_test(t) for t in requirements([verb, thing], past.kept, nature)]
        out.append(f"- {act}, done {seen['times']} times" + (f": {', '.join(came)}" if came else "")
                   + (f". Never possible unless {' and '.join(need)}" if need else ""))
    return out


def tell_words(words, past, nature):
    say = lambda vs: ", ".join(sorted({True: "yes", False: "no"}.get(v, str(v)) for v in vs))
    return ["- sense: " + "; ".join(f"{k} ({say(v)})" for k, v in sorted(words["senses"].items())),
            "- looks: " + "; ".join(f"{k} ({say(v)})" for k, v in sorted(words["looks"].items())),
            "- amount: " + ", ".join(sorted(f"{a} {b}" for a, b in words["amounts"])),
            "- need: " + ", ".join(nature.body),
            "- sign: " + (", ".join(sorted({h for m in past.kept for h in m["heard"]}
                                           | {t["heard"] for rules in nature.temperament.get("skills", {}).values()
                                              for r in rules for t in r["if"] if "heard" in t})) or "none yet")]


def schema(words, nature, in_life=False):
    def thing(**fields):
        return {"type": "object", "additionalProperties": False, "required": list(fields), "properties": fields}
    text = {"type": "string"}
    condition = thing(about={"type": "string", "enum": list(ABOUT)}, what=text, values={"type": "array", "items": text})
    return thing(
        thought={"type": "string", "description": "a few sentences: what goes wrong, and what the skill must see to"},
        **({"needed": {"type": "boolean"}} if in_life else {}),
        name={"type": "string", "description": "a few words"},
        steps={"type": "array", "description": f"at most {MOST_RULES}, the first that holds is done", "items": thing(
            act={"type": "string", "enum": list(acts(nature))},
            thing={"type": "string", "enum": sorted(words["looks"])},
            when={"type": "array", "items": condition, "description": f"all must hold; at most {MOST_TESTS}"})},
        promise=thing(then=condition, within_days={"type": "number"}))


# ---- reading the answer

def read(answer, words):
    """The skill as skills.py wants it."""
    then = answer["promise"]["then"]
    return {"name": answer["name"],
            "rules": [{"if": [test(c, words) for c in s["when"]], "do": [s["act"], s["thing"]]}
                      for s in answer["steps"]],
            "for": {"then": test(then, words, promise=True), "within": answer["promise"]["within_days"]}}


def test(c, words, promise=False):
    about, what, values = c["about"], c["what"], c["values"]
    if about == "sense":
        yes = {str(v): v for v in words["senses"].get(what, ())}
        if set(map(type, yes.values())) == {bool}:
            yes = {"yes": True, "no": False}
        return {"sense": what, "is": [yes.get(v, v) for v in values]}
    if about == "looks":
        return {"thing": what, "looks": list(values)}
    if about == "at":
        return {"at": what}
    if about == "not done for":
        verb, _, thing = what.partition(" ")
        return {"last": [verb, thing], "days": number(values)}
    if about == "sign":
        return {"heard": what, "days": number(values)}
    if about == "need":
        out = {"need": what}
    else:
        pair = next((p for p in words["amounts"] if " ".join(p) == what), None)
        if pair is None:
            raise ValueError(f"\"{what}\" cannot be measured")
        out = {"thing": pair[0], "state": pair[1]}
        if set(values) <= {"yes", "no"}:
            return {**out, "is": [v == "yes" for v in values]}
    for v in values:
        side, _, level = v.partition(" ")
        if side not in ("below", "above") + ("rises",) * promise:
            raise ValueError(f"\"{v}\" is not a level")
        out[side] = number([level])
    return out


def number(values):
    try:
        return float(values[0].split()[0])
    except (ValueError, IndexError):
        raise ValueError(f"{values} is not a number") from None


def as_answer(skill):
    """The reverse of read(), for stand-ins and tests."""
    say = lambda v: {True: "yes", False: "no"}.get(v, str(v))
    def back(t):
        about = next(k for k in ("sense", "looks", "need", "at", "last", "heard", "state") if k in t)
        if about in ("sense", "looks"):
            return {"about": about, "what": t["sense" if about == "sense" else "thing"],
                    "values": [say(v) for v in t["is" if about == "sense" else "looks"]]}
        if about == "at":
            return {"about": "at", "what": t["at"], "values": []}
        if about in ("last", "heard"):
            return {"about": {"last": "not done for", "heard": "sign"}[about],
                    "what": " ".join(t["last"]) if about == "last" else t["heard"], "values": [str(t["days"])]}
        what = t["need"] if about == "need" else f"{t['thing']} {t['state']}"
        return {"about": "need" if about == "need" else "amount", "what": what, "values": (
            [say(v) for v in t["is"]] if "is" in t else [f"{k} {t[k]}" for k in ("below", "above", "rises") if k in t])}
    return {"thought": "", "name": skill["name"], "steps": [
        {"act": r["do"][0], "thing": r["do"][1], "when": [back(t) for t in r["if"]]} for r in skill["rules"]],
        "promise": {"then": back(skill["for"]["then"]), "within_days": skill["for"]["within"]}}
