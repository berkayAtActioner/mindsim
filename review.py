"""Looking back on a whole life: a detailed report, and what a strong model would change.

    python review.py LOG --year N                 write the two reports; no model is called
    python review.py LOG --year N --ask OUT       also ask Opus, twice: USES THE SUBSCRIPTION

LOG holds the model calls of a life from `villager.py plan`; the life is replayed from it.
Two readers get two reports and may propose different things:
- the person, who knows only what they lived through: lessons, goals, skills, what matters to them
- the designer of the mind, who also sees its inner numbers and its code
Nothing they propose is applied. It is written down to be read and tested.
"""
import argparse
import json
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from describe import tell_skill
from hamlet import DAY, SEASON, SEASONS, YEAR
from mind import IDLE, WANDER
from models import Claude, Models
from planning import tell_goal_whole
from villager import Life


class Diary:
    """Follows one life minute by minute and adds it up. Changes nothing in it."""

    def __init__(self, life, who="ada"):
        self.life, self.who, self.mind = life, who, life.minds[who]
        self.days, self.spans = [], []      # per day, and per span between two answers
        self.version, self.before, self.asked = None, {}, {}

    def fresh(self):
        return {"from": self.life.tick, "minutes": 0, "body": Counter(), "low": {}, "deficit": Counter(),
                "act": Counter(), "goal": Counter(), "came": {}, "won": Counter(), "news": Counter(),
                "sky": Counter(), "start": self.amounts()}

    def amounts(self):
        """Stores as this person last saw them."""
        out = {}
        for name, thing in sorted(self.mind.state.get("known", {}).items()):
            for k, v in thing.get("state", {}).items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    out[f"{name} {k}"] = v
        return out

    def run(self, days):
        while self.life.living() and self.life.tick < days * DAY:
            if self.life.tick % DAY == 0:
                self.days.append(self.fresh())
            planner = self.mind.module("planning")
            if planner.version != self.version:
                self.version = planner.version
                self.spans.append({**self.fresh(), "goals": list(planner.goals)})
            self.minute()
        for group in (self.days, self.spans):
            ends = [x["start"] for x in group[1:]] + [self.amounts()]
            for x, end in zip(group, ends):
                x["end"] = end
        return self

    def purpose(self, state):
        """Whom this minute belongs to: the strongest goal that wants it, else the gut."""
        aim, verb = state.get("intention"), self.mind.module("executive").verb
        steps = {g["aim"]: g["step"] for g in state.get("goals", ())}
        fits = [g for g in self.mind.module("goals").goals if steps.get(g["aim"]) == [verb, aim]]
        if fits:
            return max(fits, key=lambda g: g["pull"])["aim"]
        return {WANDER: "no goal: wandering", IDLE: "no goal: staying put"}.get(
            aim, f"no goal: {(verb or 'nothing').replace('_', ' ')}, {aim}")

    def minute(self):
        old = self.mind.state
        self.life.step(1)
        state, seen = self.mind.state, self.life.news["seen"][self.who]
        act = self.life.log[self.who][-1][5]
        act = {None: "nothing", "go_to": "walk"}.get(act, act.replace("_", " ") if act else act)
        why, here = self.purpose(state), (self.days[-1], self.spans[-1])
        for c in state.get("commands", ()):
            self.asked[c.get("id")] = (why, f"{c['do'].replace('_', ' ')} {c.get('target') or ''}".strip())
        won = None
        if state.get("decision") != old.get("decision") and state.get("intention"):
            pulls = {f[:-5]: g * old.get(f, {}).get(state["intention"], 0.0)
                     for f, g in self.mind.module("executive").GAIN.items()}
            won = max(pulls, key=pulls.get)
        for x in here:
            x["minutes"] += 1
            x["act"][act] += 1
            x["goal"][why] += 1
            x["sky"][seen["senses"]["sky"]] += 1
            for k, v in seen["body"].items():
                x["body"][k] += v
                x["low"][k] = min(v, x["low"].get(k, 1))
            for k, v in state["deficit"].items():
                x["deficit"][k] += v
            if won:
                x["won"][won] += 1
            for e in seen["events"]:
                if not e["type"].startswith("action_"):
                    x["news"][e["text"]] += 1
                elif e["type"] in ("action_done", "action_rejected", "action_failed"):
                    whose, what = self.asked.get(e["action"], ("?", "?"))
                    if e["type"] != "action_done":
                        x["news"][f"could not {what}"] += 1
                    elif not what.startswith("go to"):
                        note = f"{what} ({e['text']})" if e["text"].startswith("you caught") else what
                        x["came"].setdefault(whose, Counter())[note] += 1

    # ---- in words

    def feeling(self, x):
        return ", ".join(f"{k} {100 * v / x['minutes']:.0f} (lowest {100 * x['low'][k]:.0f})"
                         for k, v in x["body"].items())

    @staticmethod
    def change(x):
        return ", ".join(f"{k} {x['start'].get(k, v):g} -> {v:g}" for k, v in x["end"].items())

    def tell_day(self, n, x, inner):
        hours = ", ".join(f"{k} {v / 60:.1f}" for k, v in x["act"].most_common() if v >= 15)
        line = [f"Day {n} ({SEASONS[n // SEASON % 4]}). Average {self.feeling(x)}.",
                f"  Hours: {hours}. Storm: {x['sky']['storm'] / 60:.0f} h.",
                f"  Stores: {self.change(x)}."]
        if x["news"]:
            line.append("  Also: " + "; ".join(f"{k}" + f" ({v} times)" * (v > 1) for k, v in x["news"].items()))
        if inner:
            line.append("  Inside, average deficit: " + ", ".join(
                f"{k} {v / x['minutes']:.2f}" for k, v in x["deficit"].items()))
            line.append("  Inside, largest pull behind each choice: " + ", ".join(
                f"{k} {v}" for k, v in x["won"].most_common()))
        return line

    def tell_span(self, x):
        days = x["minutes"] / DAY
        out = [f"From day {x['from'] / DAY:.1f}, for {days:.1f} days. Average {self.feeling(x)}.",
               f"  Stores: {self.change(x)}.", "  Hours a day, and acts completed:"]
        for why, m in x["goal"].most_common():
            did = ", ".join(f"{k} x{v}" for k, v in x["came"].get(why, Counter()).most_common(6))
            if m / 60 / days >= 0.1 or did and why in {g["aim"] for g in x["goals"]}:
                out.append(f"  - {m / 60 / days:.1f} h/day  {why}" + (f": {did}" if did else ""))
        idle = [g["aim"] for g in x["goals"] if g["aim"] not in x["goal"]]
        return out + (["  Goals that got no time: " + "; ".join(idle)] if idle else [])

    def report(self, inner=False):
        profile, planner = self.mind.nature.temperament, self.mind.module("planning")
        lines = ["# What was known about life here at the start"] + [f"- {x}" for x in profile["lore"]]
        lines += ["", "# What mattered beyond the body"] + [
            f"- {k}: {c['text']}. Measured by {c['thing']} {c['state']}; {c['best']:g} is best, weight {c['weight']:g}"
            for k, c in profile["concerns"].items()]
        lines += ["", "# Skills"]
        for name, rules in profile["skills"].items():
            lines += [f"* {name}"] + [f"  {i}. {x}" for i, x in enumerate(tell_skill(rules), 1)]
        lines += ["", "# Each time goals were set, and why"]
        for h in planner.history:
            lines += [f"Day {h['minute'] / DAY:.1f}, {h['reason']}. Thought: {h['thought']}"]
            lines += [f"  - {tell_goal_whole(g)}" for g in h["goals"]]
            lines += [f"  not used: {x}" for x in h["refused"]]
        lines += ["", "# Where the time went between those moments",
                  "An hour belongs to the strongest goal that wanted that very act, walking included; "
                  "otherwise to no goal."]
        for x in self.spans:
            if x["minutes"] >= 60:
                lines += self.tell_span(x)
        lines += ["", "# Day by day", "Body from 0 to 100, 100 is best. Stores are as last seen."]
        for n, x in enumerate(self.days):
            lines += self.tell_day(n, x, inner)
        end = "alive" if self.life.living() else "dead"
        lines += ["", f"# The end: {end} after {self.life.tick / DAY:.1f} days"]
        if inner:
            lines += ["", "# What it had learned by the end"] + self.learned()
        return "\n".join(lines)

    def learned(self):
        m = self.mind
        value, habit, beliefs, caution = (m.module(n) for n in ("value", "habit", "beliefs", "caution"))
        top = lambda d: sorted(d.items(), key=lambda x: -abs(x[1]))[:15]
        return ([f"value of {o} when {s}: {v:+.3f}" for (s, o), v in top(value.q)]
                + [f"habit of {o} when {s}: {v:.2f}" for (s, o), v in top(habit.h)]
                + [f"belief that {p} helps {k}: {beliefs.expect(p, k):.2f}" for p, k in sorted(beliefs.evidence)]
                + [f"harm expected at {p}: {v:.2f}" for p, v in caution.harm.items() if v >= 0.01])


# ---- the two questions

SHARED = """ Nothing you propose will be applied by itself. Each proposal will be read, and tried out on many \
other years where possible, so propose what should hold in other years too, not what would only have \
helped in this one. One year is little evidence: say how sure you are. Fewer, well supported proposals \
are better than many. Look at the numbers before the explanations given at the time, which may be wrong. \
Put the most valuable proposal first."""

PERSON = """You are Ada, looking back in peace on the year you have just lived. While it went on, you ran on \
habit and need, and now and then you stopped to set goals, which then pulled at you alongside your needs. \
Now you have all the time you want. Another year is coming; its weather, its frost and its luck may be \
quite different.

Study the report. Work out what really happened and why, what served you, what cost you more than it gave, \
and what you misunderstood. Being alive is not the only thing that counts; so does living well. Then say \
what you would change about yourself: what you know, what you aim for, how you do things, what you care \
about and how much is enough.""" + SHARED

DESIGNER = """You design a mind for simulated people. It is not made for one world: this one is only where it \
is being tried, and you cannot change the world. The mind should use the right level of intelligence at the \
right moment: plain code for body, needs, habit, learned value and carrying out skills, and language models \
(Sonnet, and Opus, which is stronger and dearer) for setting goals now and then. Work should move down over a \
life: what a model works out should become a skill, a habit or a rule, so that it is cheaper next time.

You get the full record of one life with the inner numbers, and the code of the mind that lived it. Study \
both. Work out where the mind itself served the person badly or well, and tell apart faults in the code, \
badly chosen numbers, missing abilities, poor instructions to the models, and mere bad luck. Then say what \
you would change in the mind.""" + SHARED

KINDS = {"person": ["lesson", "goal", "skill", "rule of thumb", "what matters and how much is enough",
                    "how I set goals"],
         "designer": ["fault in the code", "number", "learning", "new ability", "instructions to the models",
                      "what the models are told", "when to think and who thinks", "skills"]}


def schema(reader):
    text = lambda what: {"type": "string", "description": what}
    thing = lambda **f: {"type": "object", "additionalProperties": False, "required": list(f), "properties": f}
    return thing(
        what_happened=text("the true story of this year in one or two paragraphs"),
        proposals={"type": "array", "description": "at most 10, most valuable first", "items": thing(
            title=text("a short name"), kind={"type": "string", "enum": KINDS[reader]},
            evidence=text("what in the report supports it, with days and numbers"),
            change=text("exactly what to change, precise enough to carry out"),
            expect=text("what should get better, and what it may cost"),
            wrong_if=text("what result in other years would show that this is a mistake"),
            sure={"type": "number", "description": "0 to 1"})},
        would_like_to_know={"type": "array", "items": text("something missing from the report")})


def requests(diary):
    """What each reader is sent: (system, prompt, schema)."""
    here = os.path.dirname(os.path.abspath(__file__))
    code = []
    for name in ("mind.py", "goals.py", "planning.py"):
        with open(os.path.join(here, name)) as f:
            code += [f"\n===== {name} =====", f.read()]
    return {"person": (PERSON, diary.report(), schema("person")),
            "designer": (DESIGNER, "\n".join(
                [diary.report(inner=True), "", "# The code of the mind"] + code), schema("designer"))}


def tell(reader, answer):
    lines = [f"# What the {reader} would change", "", answer["what_happened"], ""]
    for i, p in enumerate(answer["proposals"], 1):
        lines += [f"## {i}. {p['title']}", f"*{p['kind']}, sure {p['sure']:g}*", "",
                  f"**Evidence.** {p['evidence']}", "", f"**Change.** {p['change']}", "",
                  f"**Expect.** {p['expect']}", "", f"**Wrong if.** {p['wrong_if']}", ""]
    return "\n".join(lines + ["## Would like to know"] + [f"- {x}" for x in answer["would_like_to_know"]]) + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("log")
    p.add_argument("--year", type=int, default=0)
    p.add_argument("--ask", help="where to log the two Opus calls, a new .jsonl")
    p.add_argument("--out", default=".", help="folder for the reports and answers")
    a = p.parse_args()
    life = Life(a.year, seed=a.year, plans=True, models=Models(a.log, live=False))
    asked = requests(Diary(life).run(YEAR))
    for reader, (_, prompt, _) in asked.items():
        with open(os.path.join(a.out, f"report-{reader}.md"), "w") as f:
            f.write(prompt)
        print(f"{reader}: {len(prompt)} characters")
    if not a.ask:
        return
    models = Models(a.ask, cap=0, jev_cap=0, opus_cap=2, claude=Claude(timeout=1500))
    with ThreadPoolExecutor(2) as pool:
        calls = {r: pool.submit(models.reason, r, *q, "high", "opus") for r, q in asked.items()}
        for reader, call in calls.items():
            try:
                answer = call.result()
            except Exception as e:
                print(f"{reader}: failed: {e}")
                continue
            with open(os.path.join(a.out, f"proposals-{reader}.md"), "w") as f:
                f.write(tell(reader, answer))
            print(f"{reader}: {len(answer['proposals'])} proposals")
    print("real calls:", models.spent)


if __name__ == "__main__":
    main()
