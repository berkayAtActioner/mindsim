"""Drive a world by hand: pause, step, look inside minds, branch.

python watch.py --seed 2 --agents ada bob                       # no model
python watch.py --seed 2 --agents ada bob --think lives/x.jsonl # with Sonnet
python watch.py --open lives/x.snapshot --think lives/x.jsonl   # go on from a snapshot

Ctrl-C while time is running pauses it. Type help for the commands.
"""
import argparse
import os
import shlex
import signal

import controller as ctl
from describe import shown, tell_plan
from models import CapReached, ModelError, Models, NotInLog
from recorder import Recorder
from sim import Sim
from world import DAY

HELP = """step [N]                   advance N minutes (default 1)
run DAYS                   advance some days
until WHAT [WHO]           WHAT is hurt, thinks, decides or dies; at most 30 days
look [WHO]                 look inside one mind (default: a line for each)
why WHO                    its last three plans, and what set them off
routes WHO                 the last ten moments judged: worth a thought, and whose?
food PLACE AMOUNT          change a place in this world, e.g. food orchard 0
branch NAME [afresh]       copy this moment; afresh asks the models anew
use NAME                   switch to another branch ("main" is the first)
save FILE                  write a snapshot
record FILE                write down the whole mind at every tick from here on (see view.html)
quit"""


def clock(tick):
    return f"day {tick // DAY + 1} {tick % DAY // 60:02}:{tick % 60:02}"


def line(sim, who):
    m = sim.look(who)
    if not m["alive"]:
        return f"{who}: dead"
    needs = "  ".join(f"{k} {100 * v:3.0f}" for k, v in m["needs"].items())
    doing = shown(m["intention"]) if m["intention"] else "nothing"
    return f"{who}: {needs}  doing: {doing}" + (
        f"  thinking ({m['thinking_about']})" if m["thinking_about"] else "")


def inside(sim, who):
    m = sim.look(who)
    out = [line(sim, who), f"at: {m['here'] or 'nowhere in particular'}"]
    if m["mood"] is not None:
        out.append(f"mood: {m['mood']:+.2f}   plan: "
                   + (tell_plan(m["plan"]) + f"\n  because: {m['plan']['thought']}"
                      if m["plan"] else "none"))
    out.append("urges, strongest first:")
    for o, u in m["urges"].items():
        parts = "  ".join(f"{k} {v:+.2f}" for k, v in u.items() if k != "total")
        out.append(f"  {shown(o):8} {u['total']:+.2f}  = {parts}")
    for e in m["recent"]:
        change = ", ".join(f"{k} {100 * v:+.0f}" for k, v in e["change"].items())
        out.append(f"  {e['ago']:4} min ago  {shown(e['place']):8} {change}")
    return "\n".join(out)


class Session:
    def __init__(self, sim):
        self.lives, self.name = {"main": sim}, "main"

    @property
    def sim(self):
        return self.lives[self.name]

    def advance(self, *conditions, limit):
        try:
            print(self.sim.run_until(*conditions, limit=limit))
        except (CapReached, ModelError, NotInLog) as e:
            print(f"held: {type(e).__name__}: {e}\nNothing was lost. Advancing again retries.")

    def do(self, words):
        """Runs one command. Returns False to quit."""
        what, args, sim = words[0], words[1:], self.sim
        if what == "quit":
            return False
        if what == "help":
            print(HELP)
        elif what == "step":
            self.advance(limit=int(args[0]) if args else 1)
        elif what == "run":
            self.advance(limit=int(float(args[0]) * DAY))
        elif what == "until":
            if args[0] not in ("hurt", "thinks", "decides", "dies"):
                raise ValueError(args[0])
            self.advance(getattr(ctl, args[0])(*args[1:2]), limit=30 * DAY)
        elif what == "look":
            print(inside(sim, args[0]) if args else
                  "\n".join(line(sim, w) for w in sim.minds))
        elif what == "why":
            slow = sim.minds[args[0]].module("deliberation")
            for h in slow.history[-3:] if slow else ():
                plan = h["plan"]
                print(f"{clock(h['minute'])}  [{h['tier']}] {h['reason']}\n  "
                      + (f"{plan['thought']}\n  {tell_plan(plan)}, for {plan['hours']:g} h"
                         if plan else "dropped: things had changed too much"))
        elif what == "routes":
            router = sim.minds[args[0]].module("router")
            for h in router.history[-10:] if router else ():
                sure = (f"  (think {h['think']:.2f} against {h['bar']:.2f}, "
                        f"grave {h['grave']:.2f})" if "think" in h else "")
                print(f"{clock(h['minute'])}  {h['tier'] or 'gut':6} {h['reason']}{sure}")
        elif what == "food":
            sim.world.place(args[0]).food = float(args[1])
        elif what == "branch":
            if args[0] in self.lives:
                raise ValueError(f"{args[0]} exists")
            self.lives[args[0]] = sim.branch(afresh="afresh" in args[1:])
            print(f"made {args[0]}; still in {self.name}")
        elif what == "use":
            self.lives[args[0]]
            self.name = args[0]
        elif what == "save":
            sim.save(args[0])
        elif what == "record":
            sim.recorder = Recorder(args[0], sim)
        else:
            print("unknown command; try help")
        return True


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--agents", nargs="+", default=["ada"])
    p.add_argument("--think", metavar="LOG", help="deliberate with Sonnet, recording here")
    p.add_argument("--router", choices=["code", "jev"], default="code",
                   help="who judges what deserves thought: hand-set rules, or Jev")
    p.add_argument("--cap", type=int, default=20, help="most real Sonnet calls")
    p.add_argument("--opus-cap", type=int, default=5, help="most real Opus calls")
    p.add_argument("--open", metavar="FILE", help="start from a snapshot")
    a = p.parse_args()
    models = None
    if a.think:
        os.makedirs(os.path.dirname(a.think) or ".", exist_ok=True)
        models = Models(a.think, cap=a.cap, opus_cap=a.opus_cap)
    session = Session(Sim.open(a.open, models) if a.open
                      else Sim(a.seed, agents=tuple(a.agents), models=models,
                               router=a.router))
    signal.signal(signal.SIGINT, lambda *_: session.sim.pause())
    while True:
        try:
            words = shlex.split(input(f"{session.name}, {clock(session.sim.tick)}> "))
        except EOFError:
            break
        try:
            if words and not session.do(words):
                break
        except (KeyError, ValueError, IndexError, StopIteration, OSError) as e:
            print(f"could not do that: {type(e).__name__} {e}")
