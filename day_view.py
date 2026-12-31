"""Any day of a life in the hamlet, minute by minute, as one page to open in a browser.

    python day_view.py LOG --year 62 --reflect [--learn ...] --out FILE.html

Takes the options the life was lived with (see villager.py plan) and lives it again from its log. No model
is called, and watching changes nothing. The page needs no network. It shows the world as it truly is; what
the actor believes about places out of sight can differ.
"""
import json

from describe import tell_skill
from hamlet import DAY, PATHS, SEASON, SEASONS, THINGS, YEAR
from learning import tell_record
from lessons import tell_lesson
from planning import tell_goal_whole
from villager import discomfort, options, planned

PULLS = {"reflex_bids": "need", "value_bids": "paid off before", "habit_bids": "habit", "goal_bids": "goal", "upkeep_bids": "keep it going", "comfort_bids": "what being there costs", "enough_bids": "until it is enough", "second_look_bids": "on second thoughts",
         "curiosity_bids": "curiosity", "belief_bids": "wants to find out", "caution_bids": "it hurt there",
         "plan_bids": "plan", "rule_bids": "rule"}


class Watcher:
    """Sits where a recorder sits. Notes changes, not every minute."""

    def __init__(self, life, who="ada"):
        self.life, self.who, self.mind = life, who, life.minds[who]
        self.rows, self.way, self.sky, self.errands, self.acts = [], [], [], [], []
        self.thoughts, self.goals, self.lessons, self.skills, self.hours = [], [], [], [], {}
        self.choice = None
        act = self.mind.module("executive")
        plain = act.choose

        def choose(state, rng):
            option = plain(state, rng)
            self.choice = self.weigh(act, state, option)
            return option
        act.choose = choose

    def weigh(self, act, state, option):
        """What pulled at it, for the option it took and the strongest others."""
        total = act.totals(state)
        order = sorted(total, key=total.get, reverse=True)
        shown = [option] + [o for o in order if o != option][:2]
        out = []
        for o in shown:
            pull = {PULLS[f]: g * state.get(f, {}).get(o, 0.0) for f, g in act.GAIN.items()}
            pull["distrust"] = total[o] - sum(pull.values())
            out.append([o, round(total[o], 2), {k: round(v, 2) for k, v in pull.items() if abs(v) >= 0.02}])
        aims = [g["aim"] for g in state.get("goals", ()) if g["step"] and g["step"][1] == option]
        return {"to": option, "pulls": out, "aims": aims, "act": state.get("goal_acts", {}).get(option),
                "goal": state.get("goal_bids", {}).get(option, 0.0) > max(
                    0.0, sum(act.GAIN[f] * state.get(f, {}).get(option, 0.0) for f in act.GUT)),
                "spared": act.held_back}

    def note(self, life, t):
        w, b, state = life.world, life.world.bodies[self.who], self.mind.state
        seen = life.news["seen"][self.who]["senses"]
        if t % 10 == 0:
            self.rows.append([round(100 * x) for x in (b.food, b.rest, b.warmth, b.health)] + [
                round(sum(w.larder.values()), 1), round(w.pile, 1), round(w.seed, 1), round(100 * w.roof),
                b.carrying, round(b.amount, 1), int(w.fire > 0)])
        self.change(self.way, t, [b.place, b.to], [b.walked])
        self.change(self.sky, t, [seen["sky"], seen["dark"]])
        if self.choice:
            verb = self.mind.module("executive").verb
            self.choice["goal"] &= self.choice.pop("act") == verb   # a goal's pull can also lead to the gut's own act there
            self.errands.append({"at": t, "verb": verb, "for": self.serves(verb, self.choice["to"]), **self.choice, "end": []})
            self.choice = None
        self.change(self.acts, t, [(b.doing or {}).get("do"), (b.doing or {}).get("target")])
        for e in life.news["events"].get(self.who, ()):
            if e["type"] != "action_started" and self.errands and e["text"] not in ("you arrived",):
                self.errands[-1]["end"].append([t, e["text"]])
        self.change(self.goals, t, [[tell_goal_whole(g) for g in state.get("goal_list") or ()]])
        self.change(self.lessons, t, [[tell_lesson(x) for x in state.get("lessons", {}).values()]])
        self.change(self.skills, t, [[f"{k}: {tell_record(x)}" for k, x in state.get("learned", {}).items()]], every=DAY)
        day = self.hours.setdefault(t // DAY, {})
        purpose = state.get("purpose") or "nothing in particular"
        day[purpose] = day.get(purpose, 0) + 1
        for x in life.news["thoughts"]:
            module = self.mind.module({"g": "planning", "n": "reflection", "s": "learning"}[x["id"][0]])
            why = module.waiting.get("reason") or module.waiting.get("why") or module.waiting.get("trouble")
            self.thoughts.append({"at": t, "due": x["due"], "model": x["model"], "kind": module.name,
                                  "why": why if isinstance(why, str) else "; ".join(why or ()),
                                  "system": x["request"]["system"], "told": x["request"]["prompt"]})

    @staticmethod
    def change(rows, t, new, more=(), every=1):
        if not rows or rows[-1][1:1 + len(new)] != new and t - rows[-1][0] >= every:
            rows.append([t, *new, *more])

    def serves(self, verb, thing):
        nature, kind = self.mind.nature, self.life.world.kind(thing) if thing in THINGS else None
        needs = list(nature.verbs.get(verb, {}).get("serves", ()))
        for name, c in nature.temperament.get("concerns", {}).items():
            if any(h["verb"] == verb and kind in h.get("on", [kind]) for h in c["helps"]):
                needs.append(name)
        return needs

    def answers(self):
        """Put with each thought what came of it, in the order in which each module had them."""
        for kind in ("planning", "reflection", "learning"):
            module = self.mind.module(kind)
            for x, h in zip([x for x in self.thoughts if x["kind"] == kind], module.history if module else ()):
                if kind == "planning":
                    lines = [tell_goal_whole(g) for g in h["goals"]]
                    lines += ["held back: this cannot be undone, so Opus was asked"] * h["held"]
                    lines += [f"not used: {r}" for r in h["refused"]]
                elif kind == "reflection":
                    lines = [g["so"] for g in h["lessons"]] + [f"not kept: {r}" for r in h["refused"]]
                    lines += [f"beyond me: {h['beyond']}"] * bool(h["beyond"])
                else:
                    lines = [f"\"{h['skill']['name']}\""] + tell_skill(h["skill"]["rules"]) if h["skill"] else []
                    lines += [f"code: {r}" for r in h["problems"]] + (
                        ["code let it in"] if h.get("kept") else [] if h["skill"] or h["problems"] else ["no new skill"])
                x.update(thought=h["thought"], lines=lines)

    def data(self, stopped=None):
        self.answers()
        log, days = self.life.log[self.who], []
        for d in range(0, len(log), DAY):
            days.append(round(discomfort(log[d:d + DAY]), 3))
        return {"who": self.who.capitalize(), "year": self.life.world.number, "day": DAY, "season": SEASON,
                "seasons": list(SEASONS), "minutes": len(log), "discomfort": round(discomfort(log), 3),
                "alive": bool(self.life.living()), "stopped": stopped, "days": days,
                "paths": [[a, b, n] for (a, b), n in PATHS.items()], "things": THINGS, "rows": self.rows, "way": self.way,
                "sky": self.sky, "errands": self.errands, "acts": self.acts, "thoughts": self.thoughts, "goals": self.goals,
                "lessons": self.lessons, "skills": self.skills, "hours": self.hours}


def watch(life, days=YEAR):
    seen, stopped = Watcher(life), None
    life.recorder = seen
    try:
        life.run(days)
    except Exception as e:          # the log ends here: show what there is
        stopped = str(e)[:200]
    return seen.data(stopped)


def page(data):
    here = __file__.rsplit("/", 1)[0] if "/" in __file__ else "."
    with open(f"{here}/day.html") as f:
        return f.read().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c"))


if __name__ == "__main__":
    p = options("day_view.py")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    a.replay = True
    data = watch(planned(a), a.days)
    with open(a.out, "w") as f:
        f.write(page(data))
    print(f"{a.out}: {data['minutes'] / DAY:.1f} days, {len(data['errands'])} errands, {len(data['thoughts'])} thoughts"
          + (f"; stopped: {data['stopped']}" if data["stopped"] else ""))
