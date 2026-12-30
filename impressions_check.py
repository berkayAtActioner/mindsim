"""Does what one thinks of a person come about, arrive and change? The rehearsal of step 5 in docs/design/neighbours.md. Stand-ins only: no model is called.

    python impressions_check.py lives [LIVES [FROM]]    beside the scripted Tomas, 20 days
    python impressions_check.py two [LIVES [FROM]]      two minds who always have something to say, 20 days
    python impressions_check.py days YEAR               one of the first kind: each question and what came of it
"""
import re
import sys
from collections import Counter
from multiprocessing import Pool

import talk_check
from hamlet import DAY
from impressions import SYSTEM
from models import FakeClaude, FakeJev
from people_check import Tomas
from talk_check import Heard, Polite, chatters, jev, understands
from village import Village

BAD, GOOD = ("it was not done", "take out", "took ", "there was less"), ("it was done", "gave ", "mended")


def opinion(r):
    """An Opus that counts: more bad entries than good ones, or the other way round."""
    entries = re.findall(r"^- \[(\w+)\] [^:]*: (.*)$", r["prompt"], re.M)
    bad, good = ([i for i, x in entries if any(w in x for w in ws) and not x.startswith("you")] for ws in (BAD, GOOD))
    if not bad + good:
        return {"thought": "", "lines": []}
    one, two = (bad, good) if len(bad) > len(good) else (good, bad)
    return {"thought": "", "lines": [{"so": "NOT TO BE RELIED ON" if one is bad else "CAN BE RELIED ON", "on": one[-8:], "against": two[-8:]}]}


def life_beside(year, claude=None):
    life = Village(year, scripts={"tomas": Tomas(True)}, heed="steps", talk=True, impressions=True, seed=year, models=Heard(
        cap=9999, opus_cap=999, jev_cap=9999, jev=FakeJev(jev(lambda f: "thank" if "gave" in f["just_now"] else "own words")),
        claude=FakeClaude(lambda r: opinion(r) if r["system"] == SYSTEM else words(r))))
    life.scripts["tomas"].__class__ = Polite
    words = understands(lambda: life.minds["ada"].module("talk").clock)
    return life


def lives(year):
    life = life_beside(year)
    ada, marks, seen, weighed = life.minds["ada"], [], 0, {}
    for _ in range(20 * DAY + 60):
        life.step(1)
        for e in ada.module("impressions").entries("tomas", ada.state) if "tomas" in ada.state.get("people", {}) else ():
            if e[2] >= 1:                   # as it happens: a broken promise may be kept later, and is another entry then
                weighed[e[0], e[1]] = e
        for who, name, r in getattr(life.models, "requests", [])[seen:]:            # does what is thought stand in every later question about him?
            text = str(r)
            if "tomas" in text and r.get("system") != SYSTEM and "action" not in r.get("questions", {}):
                now = ada.module("impressions").of.get("tomas", {"lines": []})["lines"]
                marks.append(all(x["so"] in text for x in now) and (bool(now) or "RELIED ON" not in text))
        seen = len(getattr(life.models, "requests", []))
    m, state = ada.module("impressions"), ada.state
    shown = {i for h in m.history for i in h["ids"]}
    shown |= {x["deed"] for x in state["settled"] if x["id"] in shown and x.get("deed")}       # a gift that kept a promise is told with it
    weighed = list(weighed.values())
    since = [e for e in weighed if e[1] <= (m.history[-1]["minute"] if m.history else 0)]
    grave = [e for e in weighed if e[3] and e[1] <= 20 * DAY]
    night = lambda t: -(-t // DAY) * DAY
    return {"year": year, "alive": "ada" in life.living(), "asked": [h["minute"] // DAY for h in m.history], "grave": len(grave),
            "late": [e[6] for e in grave if not any(h["minute"] == night(e[1]) for h in m.history)], "lost": [e[6] for e in since if e[0] not in shown],
            "empty": [h["minute"] // DAY for h in m.history if not any(h["since"] < e[1] <= h["minute"] for e in weighed)], "arrived": Counter(marks), "refused": [x for h in m.history for x in h["refused"]],
            "lines": [(h["minute"] // DAY, [f"{x['so']} {len(x['on'])}:{len(x['against'])}" for x in h["lines"]]) for h in m.history], "longest": max((len(r["prompt"]) for _, _, r in life.models.requests if r.get("system") == SYSTEM), default=0), "spent": dict(life.models.spent)}


def two(year):
    more = Village.__init__
    def with_impressions(self, *a, **k):
        more(self, *a, **{**k, "impressions": True})
    Village.__init__ = with_impressions
    try:
        life = talk_check.both(year, claude=lambda r: opinion(r) if r["system"] == SYSTEM else chatters(r))
    finally:
        Village.__init__ = more
    asked = life.models.requests
    return {"year": year, "alive": life.living(), "leaks": sum(f"what only {b} knows" in str(r) for _, a, r in asked for b in ("ada", "tomas") if a != b), "own": sum(f"what only {a} knows" in str(r) for _, a, r in asked),
            "asked": {a: [h["minute"] // DAY for h in life.minds[a].module("impressions").history] for a in ("ada", "tomas")}, "spent": {k: v / 20 for k, v in life.models.spent.items()}}


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["days"]:
        life = life_beside(int(args[1]))
        life.step(20 * DAY + 60)
        for _, _, r in life.models.requests:
            if r.get("system") == SYSTEM:
                print("=" * 100 + "\n" + r["prompt"] + "\n-> " + str(opinion(r)["lines"]))
    elif args and args[0] in ("lives", "two"):
        n, first = (int(x) for x in (args[1:] + ["12", "40"][len(args) - 1:])[:2])
        with Pool(6) as pool:
            for x in pool.imap({"lives": lives, "two": two}[args[0]], range(first, first + n)):
                print(x)
    else:
        print(__doc__)
