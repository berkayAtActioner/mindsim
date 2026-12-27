"""Live one life and print a daily summary.

python run.py --days 10 --seed 2 --off habit value
python run.py --days 2 --seed 2 --think lives/seed2.jsonl     # with Sonnet
"""
import argparse
import os
from collections import Counter

from describe import tell_plan
from mind import ESSENTIAL, MODULES
from models import CapReached, ModelError, Models, NotInLog
from recorder import Recorder
from sim import Sim
from rules import tell_rule
from world import DAY

SLOW = ["mood", "memory", "router", "deliberation"]

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--days", type=int, default=10)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--off", nargs="*", default=[],
                   choices=[m.name for m in MODULES if m.name not in ESSENTIAL] + SLOW)
    p.add_argument("--think", metavar="LOG", help="deliberate with Sonnet and Opus, recording to this "
                   "file; calls already in it are replayed. One file per life")
    p.add_argument("--replay", action="store_true", help="never call the real model")
    p.add_argument("--router", choices=["code", "jev"], default="code",
                   help="who judges what deserves thought: hand-set rules, or Jev")
    p.add_argument("--cap", type=int, default=20, help="most real Sonnet calls in this run")
    p.add_argument("--opus-cap", type=int, default=5, help="most real Opus calls")
    p.add_argument("--record", metavar="FILE", help="write down the whole mind at every tick; "
                   "look at it with view.html")
    p.add_argument("--brake", action="store_true",
                   help="falling health holds the actor back from what hurts it")
    p.add_argument("--beliefs", action="store_true",
                   help="the actor learns which places can be relied on")
    p.add_argument("--rules", action="store_true",
                   help="thinking can leave rules of thumb that last (needs --think)")
    p.add_argument("--famine", type=float, metavar="DAY", help="the orchard goes empty after this "
                   "many days")
    a = p.parse_args()
    if a.rules and not a.think:
        p.error("--rules needs --think")
    if not a.think and (a.replay or set(a.off) & set(SLOW)):
        p.error("--replay and switching off %s need --think" % ", ".join(SLOW))
    models = None
    if a.think:
        os.makedirs(os.path.dirname(a.think) or ".", exist_ok=True)
        models = Models(a.think, live=not a.replay, cap=a.cap, opus_cap=a.opus_cap)
    sim = Sim(a.seed, tuple(a.off), models=models, router=a.router, brake=a.brake,
              beliefs=a.beliefs, rules=a.rules)
    if a.record:
        sim.recorder = Recorder(a.record, sim)
    slow = sim.minds["ada"].module("deliberation")
    told = 0
    print("day  food  rest  warm  health  asleep  orchard  thornbush   (last three in minutes)")
    for d in range(a.days):
        try:
            if a.famine is not None and d <= a.famine < d + 1:
                sim.run(a.famine - d)
                sim.world.place("orchard").food = 0.0
                sim.run(d + 1 - a.famine)
            else:
                sim.run(1)
        except (CapReached, ModelError, NotInLog) as e:
            print(f"stopped on day {d + 1}: {type(e).__name__}: {e}")
            break
        day = sim.log["ada"][d * DAY:]
        b, eat = day[-1], Counter(r[7] for r in day if r[6] == "eat")
        print(f"{d + 1:3}  {b[1]:.2f}  {b[2]:.2f}  {b[3]:.2f}  {b[4]:.2f}"
              f"  {sum(r[6] == 'sleep' for r in day):8}{eat['orchard']:9}{eat['thornbush']:11}")
        for h in slow.history[told:] if slow else ():
            print(f"     {h['minute'] % DAY // 60:02}:{h['minute'] % 60:02} [{h['tier']}] "
                  f"{h['reason']}\n           " + (
                      f"{h['plan']['thought']}\n           for {h['plan']['hours']:g} h: "
                      f"{tell_plan(h['plan'])}" if h["plan"]
                      else "answer dropped: things had changed too much"))
        told = len(slow.history) if slow else 0
        if not sim.bodies["ada"].alive:
            print(f"died after {len(sim.log['ada']) / DAY:.1f} days")
            break
    if a.rules:
        for x in sim.minds["ada"].module("rules").log:
            print(f"rule {x['id']} {x['what']} on day {x['minute'] // DAY + 1}: {tell_rule(x)}  "
                  f"(followed {x['followed']} of {x['chances']} times; {x['why']})")
    if models:
        print(f"times it thought: {len(slow.history) if slow else 0}; "
              f"real calls this run: {models.spent}")
