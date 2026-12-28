"""How good is Ada? The same day, from the same moment, lived by her gut, by Ada, and by a strong model that decides all.

    python yardstick.py show [MOMENT]            the first question to the agent; no call
    python yardstick.py scan [YEAR]              which days could go better at all? about a minute; no call
    python yardstick.py rehearse                 with a stand-in for the agent; no call
    python yardstick.py ask LOG [--cap N]        USES THE SUBSCRIPTION: about 40 to 60 calls a moment
    python yardstick.py ask LOG --replay         again from the log; no call

A life runs up to a telling moment and is saved. From there each lives one day, with the same body, senses and memories.
Then the ordinary Ada finishes the year in every branch, so that a good day bought with next week's wood shows.
Read both numbers: comfort on the day alone rewards whoever does no work.

The agent takes the place of the module that picks and carries out acts. It is told what Ada senses, remembers and
wants, and what a villager knows, and orders a few acts at a time. Its thinking takes a minute of the day.
That favours it, as a yardstick should be favoured. The rest of the mind goes on and remembers what it did.

There are two. The heavy one (the default) gives a few acts at a time and is woken whenever something it can see changes. The light one
(--light) may order hours ahead and says itself when to be woken; the first two real days were lived by it.
"""
import argparse
import json
import random
from multiprocessing import Pool

from describe import describe
from hamlet import DAY, YEAR
from mind import IDLE, WANDER, Executive, Module
from models import FakeClaude, ModelError, Models, claude_request
from villager import ADA, Life, discomfort

HERE = __file__.rsplit("/", 1)[0] if "/" in __file__ else "."
# name -> (year, day it starts, what happens). All start at six in the morning. Chosen with scan(): days on which care
# and work pull apart. The day of the harvest was dropped, as the gut, Ada and care all fare alike there.
MOMENTS = {
    "spring": (62, 0.25, "the first morning: everything is still to do, and the field must be sown some day soon"),
    "leaves": (62, 34.25, "the leaves have turned: the last day but one before winter"),
    "storm": (62, 43.25, "a winter storm of 13 hours begins three hours later")}

SYSTEM = """You live in the small world described and decide everything you do, act by act. Nothing happens by itself: without an \
order you stand still.

What counts is how you fare from now to the end of the year, and that you can go on after. Food, rest, warmth and health run from 0 to 100. \
Each is best at 100, and being very low counts far more than being a little low, for as long as it lasts. At health 0 you die.

Give your next acts in order, at most ten. For each: the act, the thing, and how many times in a row. You walk to the thing by yourself; \
that takes the minutes shown. You are asked again when the acts are done, when one cannot be done, when a need \
falls below the level you name in `wake_below`, and, if you set `wake_on_change`, when the sky changes or it gets light or dark. An act under way \
is then broken off. Order more when nothing needs watching and less when much may change; do not ask to be woken for nothing.

Your hands hold one kind of load. Taking up another drops the first. `notes` is all you will remember of your own thinking next time, beside \
the list of what you did: keep there what you plan for later."""


HEAVY = """You live in the small world described and decide everything you do, act by act. Nothing happens by itself: without an \
order you stand still.

What counts is how you fare from now to the end of the year, and that you can go on after. Food, rest, warmth and health run from 0 to 100. \
Each is best at 100, and being very low counts far more than being a little low, for as long as it lasts. At health 0 you die.

Give your next acts in order, at most three, each at most four times in a row. You walk to a thing by yourself; that takes the minutes \
shown. You are asked again when they are done, when one cannot be done, when a need falls below the level you name in `wake_below`, \
and whenever something you can see changes: the sky, the light, or the look of a thing where you are. An act under way is then broken off. \
You may think as often as you like; it costs you a minute each time. Look ahead: weigh what the next hours, the night and the rest of the year will ask.

Your hands hold one kind of load. Taking up another drops the first. `notes` is all you will remember of your own thinking next time, beside \
the list of what you did: keep there what you plan for later and what you have found out."""


class Agent(Executive):
    """A model in the place of Executive. The class it extends knows how to walk, use and measure an errand."""
    MOST = 10           # acts in one answer
    TOLD = 30           # how much of what was done it is shown
    ALWAYS = 0.15       # it is woken at this level whatever it says

    def __init__(self, tier="opus", heavy=True):
        super().__init__()
        self.heavy, self.looks = heavy, {}      # thing -> how it looked when last seen
        self.most, self.times = (3, 4) if heavy else (self.MOST, 20)
        self.tier, self.count, self.waiting = tier, 0, None
        self.queue, self.done, self.notes = [], [], ""
        self.wake, self.on_change, self.awake_at = 0.0, True, {}
        self.why, self.last, self.minute, self.thoughts = "you take over now", None, 0, []

    def step(self, state, percept, rng):
        episode, commands, asked = None, [], []
        self.minute += percept["nature"].tick_minutes
        for a in percept["answers"]:
            if self.waiting and a["id"] == self.waiting:
                self.take(a["answer"], percept)
        alarm = self.alarm(percept)
        if self.current is not None:
            self.rewards.append(state.get("reward", 0.0))
            end = next((e for e in percept["events"] if e.get("action") == self.action and e["type"] != "action_started"), None)
            if alarm and not end:
                commands, over = [{"cancel": self.action}], True
                self.note(state, percept, f"broken off: {alarm}")
            elif end and end["type"] == "action_done" and not self.using:
                commands = self.use(percept)
                over = not commands
                if over:
                    self.fail(state, percept, "that cannot be done there now")
            else:
                over = bool(end)
                if end and end["type"] == "action_done":
                    self.note(state, percept, end["text"])
                elif end:
                    self.fail(state, percept, end["text"])
            if over:
                episode = (self.current[1], self.current[0], self.rewards, state["situation"])
                self.current = None
        if alarm:
            self.queue, self.why = [], alarm
        elif self.current is None and not commands and state.get("situation") is not None:
            if self.queue:
                commands = self.start(state, percept)
        if self.current is None and not self.queue and not self.waiting and state.get("known"):
            asked = [self.ask(state, percept)]
        return {"commands": commands, "episode": episode, "thoughts": asked,
                "intention": self.current[0] if self.current else None, "decision": self.decisions, "doubt": 0.0,
                "errand": self.verb, "held_back": None}

    # ---- carrying out

    def start(self, state, percept):
        act = self.queue[0]
        act["times"] -= 1
        if act["times"] <= 0:
            self.queue = self.queue[1:]
        choice = {"wait": IDLE, "wander": WANDER}.get(act["act"], act["thing"])
        self.current, self.rewards, self.using, self.verb = (choice, state["situation"]), [], False, act["act"]
        self.decisions += 1
        if choice not in (IDLE, WANDER) and percept["seen"].get(choice, {}).get("minutes") != 0:
            return self.command("go_to", target=choice)
        commands = self.use(percept)
        if not commands:
            self.fail(state, percept, "that cannot be done there now")
            self.current = None
        return commands

    def fail(self, state, percept, text):
        self.note(state, percept, f"NOT DONE: {text}")
        self.queue, self.why = [], "an act could not be done"

    def note(self, state, percept, text):
        thing = self.current[0]
        what = self.verb.replace("_", " ") + ("" if thing in (IDLE, WANDER) else f", {thing}")
        have = percept["seen"].get(thing, {}).get("state", {})
        load = percept["senses"]["carrying"]
        text += "".join(f"; {k} there now {v:g}" for k, v in have.items() if not isinstance(v, bool)) + (
            f"; you hold {load}" + (", arms full" if percept["senses"].get("arms_full") else "") if load != "nothing" else "")
        if self.done and self.done[-1][1] == what and self.done[-1][2].split(";")[0] == text.split(";")[0]:
            self.done[-1][2:] = [text, self.done[-1][3] + 1, self.minute]       # the amounts as they are now
        else:
            self.done.append([self.minute, what, text, 1, self.minute])

    def alarm(self, percept):
        """Why to wake it, or None. A need wakes it once: when it falls below, not for as long as it is."""
        now = [percept["senses"].get("sky"), percept["senses"].get("dark")]
        was, self.last = self.last, now
        body = {k: 1 - percept["deficit"][k] for k in percept["body"]}
        fell = [k for k, v in body.items() for line in {self.wake, self.ALWAYS}
                if v < line <= self.awake_at.get(k, 1.0)]
        self.awake_at = body
        mine = self.current and self.current[0]         # its own doing is no news
        turned = [f"{t} is now: {x['kind']}" for t, x in percept["seen"].items()
                  if x["minutes"] == 0 and t != mine and self.looks.get(t, x["kind"]) != x["kind"]]
        self.looks = {**self.looks, **{t: x["kind"] for t, x in percept["seen"].items()}}
        if self.waiting:
            return None
        if fell:
            return f"{' and '.join(dict.fromkeys(fell))} fell"
        if turned and self.heavy:
            return "you see a change: " + ", ".join(turned)
        if self.on_change and was and was != now:
            return f"the sky: {now[0]}" if was[0] != now[0] else "it got dark" if now[1] else "it got light"
        return None

    # ---- asking

    def ask(self, state, percept):
        nature, things = percept["nature"], sorted(state["known"])
        lines = [f"You are asked because {self.why}." if self.count else "This is your first decision.", ""]
        lines += ["What a grown villager knows:"] + [f"- {x}" for x in nature.temperament.get("lore", ())]
        lines += ["", "Acts, with the minutes one takes, and the looks a thing must have:"]
        for v, d in nature.verbs.items():
            if v != "go_to":
                lines.append(f"- {v}: {d['text']}, {d.get('minutes', '?')} min" + (f"; on: {', '.join(d['on'])}" if "on" in d else "")
                             + (" (CANNOT BE UNDONE)" if d.get("forever") else ""))
        lines += ["", describe(state, percept), "", "Amounts, as last seen:"]
        known = {**state["known"], **percept["seen"]}
        lines += [f"- {t} {k}: {v}" for t in things for k, v in known[t].get("state", {}).items()]
        now = self.start_minute + self.minute
        lines += ["", f"It is day {now // 1440 + 1} of the year's 48, {clock(now)}. What you did since you began to decide, oldest first:"]
        lines += [f"- {clock(self.start_minute + a)}{'' if n == 1 else f' to {clock(self.start_minute + b)}, {n} times'}: {what}: {text}"
                  for a, what, text, n, b in self.done[-self.TOLD:]] or ["- nothing yet"]
        lines += ["", f"Your notes: {self.notes or 'none'}"]
        acts = [v for v in nature.verbs if v != "go_to"]
        asks = ["thought", "acts", "wake_below", *["wake_on_change"] * (not self.heavy), "notes"]
        schema = {"type": "object", "additionalProperties": False, "required": asks,
                  "properties": {
                      "thought": {"type": "string", "description": "one to three sentences"},
                      "acts": {"type": "array", "items": {
                          "type": "object", "additionalProperties": False, "required": ["act", "thing", "times"], "properties": {
                              "act": {"type": "string", "enum": acts},
                              "thing": {"type": "string", "enum": [*things, "nothing"], "description": "nothing: only to wait or wander"},
                              "times": {"type": "integer"}}}},
                      "wake_below": {"type": "integer", "description": "0 to 100, for food, rest, warmth and health alike"},
                      **({} if self.heavy else {"wake_on_change": {"type": "boolean"}}),
                      "notes": {"type": "string", "description": "short"}}}
        self.count += 1
        self.waiting = f"y{self.count}"
        return {"id": self.waiting, "cost_ticks": 1, "model": self.tier,
                "request": claude_request(self.tier, HEAVY if self.heavy else SYSTEM, "\n".join(lines), schema)}

    start_minute = 0        # of the year, when it took over

    def take(self, answer, percept):
        self.waiting = None
        self.queue = [{**a, "times": max(1, min(self.times, a["times"]))} for a in answer["acts"][:self.most]
                      if a["thing"] != "nothing" or a["act"] in ("wait", "wander")]
        self.wake, self.on_change, self.notes = answer["wake_below"] / 100, self.heavy or answer["wake_on_change"], answer["notes"]
        self.why = "the acts are done" if self.queue else "your last answer held nothing that can be done"
        self.awake_at = {k: 1 - percept["deficit"][k] for k in percept["body"]}
        self.thoughts.append([self.minute, answer["thought"], [f"{a['act']} {a['thing']} x{a['times']}" for a in self.queue]])


def clock(minute):
    m = minute % 1440
    return f"{m // 60:02}:{m % 60:02}"


class Recalled(Module):
    """Gives Ada the goals a model really set in this year, at the times it set them. Calls nobody."""
    name = "recalled"

    def __init__(self, path=f"{HERE}/lives/goals-62.json"):
        with open(path) as f:
            self.plans = json.load(f)
        self.minute, self.on = 0, True

    def step(self, state, percept, rng):
        self.minute += percept["nature"].tick_minutes
        now = [p for p in self.plans if p["minute"] <= self.minute]
        return {"new_goals": {"n": now[-1]["n"], "goals": now[-1]["goals"]} if now and self.on else {"n": -1, "goals": []}}


# ---- the comparison

def saved(moment):
    year, day, _ = MOMENTS[moment]
    life = Life(year, {"ada": {**ADA, "goals": []}}, seed=year)
    life.minds["ada"].modules.insert(0, Recalled())
    return life.run(day).snapshot()


def swap(mind, module):
    """Put another in the place of the executive. Its count of acts goes on, so that no act has a name twice."""
    i = next(i for i, m in enumerate(mind.modules) if m.name == "executive")
    old, mind.modules[i] = mind.modules[i], module
    module.actions, module.decisions = old.actions, old.decisions
    return old


def day(bundle, kind, seed=0, models=None, meet=None, heavy=True):
    """One day by "gut", "ada" or "agent". Returns the life after it, with Ada back in charge."""
    life = Life.restore(bundle, models)
    if meet:
        meet(life)
    mind, start = life.minds["ada"], len(life.log["ada"])
    life.rngs["ada"] = random.Random(f"yardstick {seed}")
    if kind == "agent":
        agent = Agent(heavy=heavy)
        agent.start_minute = life.world.t
        plain = swap(mind, agent)
        life.agent = agent
    mind.module("recalled").on = kind != "gut"
    life.step(DAY)
    mind.module("recalled").on = True
    if kind == "agent":
        plain.current = None
        swap(mind, plain)
        life.thoughts = []          # a question still open is nobody's now
    log, w = life.log["ada"][start:], life.world
    life.day = {"kind": kind, "days": len(log) / DAY, "day": discomfort(log), "acts": acts(log),
                "lowest": {k: round(100 * min(r[i] for r in log)) for i, k in enumerate(("food", "rest", "warmth", "health"), 1)},
                "left": {"larder": round(sum(w.larder.values()), 1), "wood": round(w.pile), "seed": round(w.seed, 1)}}
    return life


def acts(log):
    """What was done, in order: [minute of the day, act, minutes]."""
    out = []
    for r in log:
        if out and out[-1][1] == (r[5] or "nothing"):
            out[-1][2] += 1
        else:
            out.append([r[0] % DAY, r[5] or "nothing", 1])
    return out


def rest(bundle, seed, start):
    """Ada finishes the year. Returns what the whole stretch since `start` was like."""
    life = Life.restore(bundle)
    life.rngs["ada"] = random.Random(f"after {seed}")
    if life.living():
        life.run(YEAR - life.world.t / DAY)
    return {"after": discomfort(life.log["ada"][start:]), "alive": bool(life.living()), "seed kept": life.world.seed > 0.5}


def _one(job):
    bundle, kind, seed = job
    life = day(bundle, kind, seed)
    return {**life.day, **rest(life.snapshot(), seed, len(bundle["log"]["ada"]))}


def _rest(job):
    return rest(*job)


def compare(moment, models, agent="agent", seeds=8, pool=None, meet=None, heavy=True):
    """Rows for the table: each with its `seeds` lives. The agent lives its day once; Ada finishes it `seeds` times."""
    bundle = pool.apply(saved, (moment,))
    life = day(bundle, "agent", models=models, meet=meet, heavy=heavy)
    after, start = life.snapshot() if life.living() else None, len(bundle["log"]["ada"])
    rows = pool.map(_one, [(bundle, k, s) for k in ("gut", "ada") for s in range(seeds)], chunksize=1)
    ends = pool.map(_rest, [(after, s, start) for s in range(seeds)], chunksize=1) if after else []
    return {"gut": rows[:seeds], "ada": rows[seeds:], agent: [{**life.day, **e} for e in ends] or [
        {**life.day, "after": 9.0, "alive": False, "seed kept": False}]}, life


def level(gut, ada, best, key, name):
    """Where Ada stands between the two, or that these lives cannot say."""
    def of(rows):
        x = [r[key] for r in rows]
        m = sum(x) / len(x)
        return m, sum((v - m) ** 2 for v in x) / max(1, len(x) - 1) / len(x)       # mean, its error squared (0 for a day lived once)
    (g, eg), (a, ea), (b, eb) = of(gut), of(ada), of(best)
    clear = lambda gap, e: abs(gap) > 2 * e ** .5
    says = f"Ada {'fares worse' if a > b else 'fares better'} than the {name} by {abs(a - b):.3f}" if clear(
        a - b, ea + eb) else f"no clear difference between Ada and the {name} ({a - b:+.3f} ± {(ea + eb) ** .5:.3f})"
    if a > g and clear(a - g, ea + eg):
        return f"{says}, and worse than her own gut by {a - g:.3f}"
    if g > b and clear(g - b, eg + eb):
        return f"{says}; with the gut at 0 and the {name} at 100 she is at {100 * (g - a) / (g - b):.0f} (± {100 * ea ** .5 / (g - b):.0f})"
    return f"{says}; no level, as the {name} did not clearly beat the gut"


def show(moment, table, life, calls):
    print(f"\n{moment}: year {MOMENTS[moment][0]}, day {int(MOMENTS[moment][1]) + 1} from 06:00; {MOMENTS[moment][2]}")
    print("             discomfort: that day   to year's end   alive   seed kept   food/rest/warmth at worst   larder, wood, seed after")
    mean = lambda rows, f: sum(f(x) for x in rows) / len(rows)
    for kind, rows in table.items():
        a, b = (mean(rows, lambda x: x[k]) for k in ("day", "after"))
        sd = lambda k, m: (mean(rows, lambda x: (x[k] - m) ** 2)) ** .5
        print(f"  {kind:11} {a:11.3f} (±{sd('day', a):.3f}) {b:9.3f} (±{sd('after', b):.3f})   {sum(x['alive'] for x in rows)}/{len(rows)}"
              f"   {sum(x['seed kept'] for x in rows):6}/{len(rows)}      "
              + "/".join(f"{mean(rows, lambda x: x['lowest'][k]):.0f}" for k in ("food", "rest", "warmth")) + " " * 12
              + ", ".join(f"{mean(rows, lambda x: x['left'][k]):.1f}" for k in ("larder", "wood", "seed")))
    top = list(table)[-1]
    for name, key in (("that day", "day"), ("to the year's end", "after")):
        print(f"  {name}: {level(table['gut'], table['ada'], table[top], key, top)}")
    print(f"  calls to a model: gut 0, Ada 0 (her goals were set by {len(Recalled().plans)} calls over the year), {top} {calls}")
    for minute, thought, what in life.agent.thoughts:
        print(f"    {clock(life.agent.start_minute + minute)} {thought}\n          -> {', '.join(what)}")


# ---- a stand-in, to see that the machinery works and that a day can go better at all

class Careful:
    """Plain rules, for a rehearsal. It looks at the world itself, but only at what can be seen or remembered at home."""

    def __init__(self):
        self.life = None

    def __call__(self, request):
        w = self.life.world
        b, wake = w.bodies["ada"], 40
        cold, out = w.season() == "winter", []
        do = lambda act, thing, times=1: out.append({"act": act, "thing": thing, "times": times})
        if b.carrying == "grain":
            do("store", "seed sack" if w.seed < 1.9 else "larder")
        elif b.carrying == "food":
            do("store", "larder")
        elif b.carrying == "wood":
            do("store", "hearth")
        elif cold and w.kind("hearth") == "cold hearth" and w.pile > 0:      # how long it will burn cannot be seen
            do("light", "hearth")
        elif b.food < 0.7 and sum(w.larder.values()) > 0.3:
            do("eat", "larder", 2)
        elif w.kind("field") == "ripe field" and not w.dark() and not w.storm() and b.rest > 0.4:
            do("harvest", "field")
        elif b.rest < 0.85:
            do("sleep", "bed")
        else:
            do("wait", "nothing", 6)
        return {"thought": "", "acts": out, "wake_below": wake, "wake_on_change": True, "notes": ""}


def rehearse(moment, pool, seeds=8, heavy=True):
    """As compare(), with the stand-in tied to the life it lives in."""
    models = Models(cap=0, opus_cap=2000, claude=FakeClaude(Careful()))
    meet = lambda life: setattr(models.clients["opus"].answer, "life", life)
    return compare(moment, models, "careful", seeds, pool, meet, heavy), models.spent["opus"]


def _scan(job):
    bundle, kind, seed = job
    if kind != "careful":
        return day(bundle, kind, seed).day["day"]
    models = Models(cap=0, opus_cap=2000, claude=FakeClaude(Careful()))
    return day(bundle, "agent", models=models, meet=lambda life: setattr(
        models.clients["opus"].answer, "life", life)).day["day"]


def scan(year, pool, seeds=4):
    """Where can a day go better at all? Every day of a year, by the gut, Ada and the stand-in. No call."""
    life = Life(year, {"ada": {**ADA, "goals": []}}, seed=year)
    life.minds["ada"].modules.insert(0, Recalled())
    life.run(0.25)
    bundles = []
    for _ in range(YEAR - 1):
        bundles.append(life.snapshot())
        life.run(1)
    kinds = [("gut", s) for s in range(seeds)] + [("ada", s) for s in range(seeds)] + [("careful", 0)]
    got = pool.map(_scan, [(b, k, s) for b in bundles for k, s in kinds], chunksize=3)
    rows = []
    for i in range(len(bundles)):
        x = got[i * len(kinds):(i + 1) * len(kinds)]
        rows.append((i + 1, sum(x[:seeds]) / seeds, sum(x[seeds:-1]) / seeds, x[-1]))
    return rows


def main():
    p = argparse.ArgumentParser(prog="yardstick.py")
    p.add_argument("what", choices=["show", "scan", "rehearse", "ask"])
    p.add_argument("where", nargs="?", help="the log for ask, a moment to show, or a year to scan")
    p.add_argument("--moment", choices=list(MOMENTS), action="append")
    p.add_argument("--light", action="store_true", help="the agent that orders hours ahead")
    p.add_argument("--cap", type=int, default=60, help="calls at most, for each moment")
    p.add_argument("--replay", action="store_true")
    a = p.parse_args()
    if a.what == "show":
        got = []
        models = Models(cap=0, opus_cap=1, claude=FakeClaude(lambda r: got.append(r) or {
            "thought": "", "acts": [], "wake_below": 0, "wake_on_change": False, "notes": ""}))
        try:
            day(saved(a.where or "storm"), "agent", models=models, heavy=not a.light)
        except Exception:
            pass                # it may ask only once here
        print(got[0]["system"], "\n\n-----\n\n" + got[0]["prompt"])
        return
    if a.what == "ask" and not a.where:
        p.error("ask needs a log")
    with Pool(7) as pool:
        if a.what == "scan":
            print("day   gut    ada    careful   what care would gain over Ada")
            for d, g, x, c in scan(int(a.where or 62), pool):
                print(f"{d:3} {g:6.3f} {x:6.3f} {c:8.3f} {x - c:+8.3f} {'#' * max(0, round(100 * (x - c)))}")
            return
        for moment in a.moment or MOMENTS:
            if a.what == "rehearse":
                (table, life), calls = rehearse(moment, pool, heavy=not a.light)
            else:
                models = Models(a.where, live=not a.replay, cap=0, opus_cap=a.cap)
                try:
                    table, life = compare(moment, models, "light agent" if a.light else "heavy agent", pool=pool, heavy=not a.light)
                except (ModelError, RuntimeError) as e:
                    print(f"\n{moment}: stopped after {models.spent['opus']} real calls: {str(e)[:200]}\n"
                          "The answers are in the log. The same command goes on from there.")
                    continue
                calls = life.agent.count
            show(moment, table, life, calls)


if __name__ == "__main__":
    main()
