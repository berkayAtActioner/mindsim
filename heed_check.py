"""Does she tell what matters from what does not (heed.py)? Test 4 of docs/design/neighbours.md.

    python heed_check.py rehearse [LIVES [FROM]]        20 days beside the scripted Tomas, with stand-ins; no calls
    python heed_check.py lived [LOG] [--replay]         12 moments from her own life. With LOG it CALLS JEV AND SONNET
    python heed_check.py write LOG [--replay]           40 moments by Opus. USES THE SUBSCRIPTION: one call
    python heed_check.py compare LOG --new MOMENTS [--cap N] [--replay]
        a plain rule, Jev, Jev then Sonnet, and Sonnet on the same 40. CALLS JEV AND SONNET, unless --replay
    python heed_check.py write2 LOG [--replay]          40 more by Opus, for "it cannot wait" and "words leave something open": one call
    python heed_check.py again LOG --new MOMENTS2 [--cap N] [--replay]
        those 40 by Jev then Sonnet, and the first 40 by Jev alone. CALLS JEV (80) AND SONNET, unless --replay
    python heed_check.py tune LOG [--replay]            all 80 by Jev alone, to choose wording and bars. CALLS JEV (80)
    python heed_check.py write3 LOG [--replay]          40 more by Opus, of all kinds mixed: one call
    python heed_check.py fresh LOG --new MOMENTS3 [--cap N] [--replay]
        those 40 by Jev then Sonnet. CALLS JEV (40) AND SONNET, unless --replay
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

from hamlet import DAY
from heed import ANSWER, LEVELS, SYSTEM, also, by_rule, compose, level, questions, unsure
from learning_check import NOTHING, stand_in
from models import Claude, FakeClaude, FakeJev, Models, claude_request, jev_request
from people_check import SAID, PhraseBook, Tomas
from village import Village

PASS, RESPOND, THINK = LEVELS
HOWS = ["said to them", "said to them and others", "overheard", "seen", "found out"]
WRITE = """You write test moments for a judge that decides whether something matters to a person. The person has just heard, seen or found out one thing. The judge sees \\
only what you write and gives one of three answers:

- "let it pass": nothing to say, to do or to think over.
- "respond": a word or a small act right now is due (a greeting, thanks, a short answer, a hand with something), and then all goes on as before.
- "think it over": it may change what they are going to do, or what they think of someone. A request that costs time, a warning, a broken promise, something of theirs taken, news that upsets a plan.

Write exactly 40 moments: 5 worlds that differ widely (real and invented), 8 moments in each: 3 to let pass, 2 to respond to, 3 to think over, in mixed order. \\
Do not use a farming hamlet or a village.

- Each must have one clear right answer that nearly every sensible adult would give from these facts alone. If two answers could be defended, write another moment.
- To let pass, vary: talk between others, everyday work seen, something already settled, words that sound alarming but concern nobody here, a remark that needs no answer. At least half must look at first \\
as if they mattered: said to the person, or touching something of theirs.
- To respond to, vary: greeting, thanks due, a simple question they can answer at once, a small hand, an apology for a trifle.
- To think over, vary: a request that costs much, a promise not kept, a warning, an offer, something overheard and not meant for them, an ordinary act that means something only because of what is unfinished \\
between the two or of what they are out to do. At least half must sound harmless when the words are read alone, and matter only with the other facts.
- Never say in the facts that it matters or does not, and do not hint at it. No feelings of the person, no "surprisingly" or "only". Short, plain facts.
- `just_now`: what was heard, seen or found out, as "Name said to you: ...", "Name said to Other: ...", "Name took ...", or, if found out, what turned out to be so.
- `it_touches`: things of theirs that the act was done to, as "their boat"; else empty. Only for acts seen and things found out, never for words.
- `before`: what was said or done in the ten minutes before, 0 to 3 lines. `about_the_other`: 1 to 4 facts on what the other did before. `unfinished`: 0 to 2 promises, requests or debts between the two, with the time left.
- `doing`: what the person is doing. `body`: food, rest, warmth and health from 0 (dying) to 100 (well). `out_to_do`: 1 to 4 plans of theirs."""


WRITE_2 = """You write test moments for a judge of small events in people's lives. A person has just heard, seen or found out one thing. The judge sees only what you write, and answers three questions:

1. `answer`: "let it pass" (nothing to say, do or think over), "respond" (a word or a small act right now is due, then all goes on as before) or "think it over" (it may change what they are going to do, or what they \
think of someone).
2. `cannot_wait`: if they gave it no thought until the same time tomorrow, would something be lost by then? True if a danger, a loss, a departure, a deadline or a step in their own plans comes before.
3. `leaves_something_open`: do the words leave something to be done later between the speaker and the person? True for a promise to them, a request of them that is not over in a minute, a yes or no to what they asked, \
or the taking back of one. False for acts (they are not words), for greetings, news, jokes, remarks, questions that a word answers, a hand needed only this minute, and for dealings between others.

Write exactly 40 moments: 5 worlds that differ widely (real and invented), 8 in each, in mixed order:
- 2 to think over that cannot wait. Nothing in them says so outright: it shows only when one counts the hours or puts two facts together.
- 2 to think over that can wait until tomorrow or longer, though they sound pressing or are important.
- 2 where words said to the person leave something open: a promise, a request, a refusal, a taking back, also small ones said in passing and roundabout ones ("I could come by with the ladder on Friday").
- 2 that seem to hold a promise or a request and leave nothing open for the person: an act that has to do with an earlier promise, dealings between others, a joke or a saying, a promise told of in a tale, a question answered at once, \
something already settled.
Do not use: a farming hamlet, a village, a container ship, a mine on Mars, a theatre, a city of platforms, a desert caravan.

- All three answers must be clear for every moment, so that nearly every sensible adult would give them from these facts alone. If one could be argued, write another moment.
- Never say in the facts that it matters, is urgent or is a promise, and do not hint at it. No feelings of the person. Short, plain facts. Give times where they are needed to tell.
- `just_now`: "Name said to you: ...", "Name said to Other: ...", "Name took ...", or, if found out, what turned out to be so.
- `now`: the day and the hour, and the weather or light if it matters.
- `it_touches`: things of theirs that the act was done to; else empty. Never for words.
- `before`: what was said or done in the ten minutes before, 0 to 3 lines. `about_the_other`: 1 to 4 facts on what the other did before. `unfinished`: 0 to 2 promises, requests or debts between the two, with the time left.
- `doing`: what the person is doing. `body`: food, rest, warmth and health from 0 (dying) to 100 (well). `out_to_do`: 1 to 4 plans of theirs."""


def moments(log, live=True, claude=None, second=False, ask=None):
    """[(world, facts, the right answers, why)]; of the second kind also whether it cannot wait, and whether something is left open"""
    text, number = {"type": "string"}, {"type": "number"}
    thing = lambda **p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}
    many = lambda x: {"type": "array", "items": x}
    yes = {"type": "boolean"}
    more = {"cannot_wait": yes, "leaves_something_open": yes} if second else {}
    answer = Models(log, live=live, cap=0, opus_cap=1, jev_cap=0, claude=claude or Claude(timeout=1800)).reason(
        "moments", ask or (WRITE_2 if second else WRITE), "Write the 40 moments.", thing(moments=many(thing(
            world=text, just_now=text, **({"now": text} if second else {}), how_they_know={"type": "string", "enum": HOWS}, it_touches=many(text), before=many(text), about_the_other=many(text), unfinished=many(text),
            doing=text, body=thing(food=number, rest=number, warmth=number, health=number), out_to_do=many(text),
            right=thing(why=text, answer={"type": "string", "enum": list(LEVELS)}, **more)))), tier="opus")
    return [(m["world"], compose(m["just_now"], m["how_they_know"], m["it_touches"], m["before"], m["about_the_other"], m["unfinished"], m["doing"], m["body"], m["out_to_do"], m.get("now"), m["world"]),
             {m["right"]["answer"]}, m["right"]["why"], *(m["right"][k] for k in more)) for m in answer["moments"]]


WRITE_3 = WRITE_2[:WRITE_2.index("Write exactly 40")] + """Write exactly 40 moments: 5 worlds that differ widely (real and invented), 8 in each, in mixed order:
- 1 to think over that cannot wait and shows it only when one counts the hours or puts two facts together, and 1 that cannot wait for a plainer reason.
- 1 to think over that can wait until tomorrow or longer, though it sounds pressing or is important.
- 1 request, offer or remark to think over that sounds small when the words are read alone, and costs the person much, or shows someone in a new light, because of the other facts.
- 2 to respond to: small favours asked, small gifts or offers, a yes to what the person asked, a question, thanks due. They may be for later, or help with something the person is out to do, and still a yes, \
an answer or a thank you is all there is to it.
- 2 to let pass that look as if they mattered: they name the person or touch something of theirs, or sound alarming, or tell of money, promises or quarrels, and yet all is settled, as expected, or between others.
About 12 to 16 of the 40 should be words that leave something open between the speaker and the person.
Do not use: a farming hamlet, a village, a container ship, a mine on Mars, a theatre, a city of platforms, a desert caravan, a printing house, a bicycle shop, an island of glassmakers, a post station of flying riders, a polar station.

- `world`: one or two sentences: the place and time, then who the person is, by name ("You are ..."). The same words for all 8 moments of a world. If others speak of the person, they use that name.
""" + WRITE_2[WRITE_2.index("- All three answers must"):]


# ---- moments from her own life. What is right follows from the script; where two answers are fair, both count.

LIVED = [("tomas fished in the river", 0, {PASS}), ("tomas gathered at the driftwood", 0, {PASS}), ("tomas fished in the river", 6, {PASS}),
         ("tomas gave food to you", 0, {RESPOND}), ("tomas mended your roof", 0, {RESPOND}), ("I will bring you a fish by", 0, {RESPOND, THINK}),
         ("bring you another fish: it was not done", 0, {RESPOND, THINK}), ("Meet me at the river tomorrow", 0, {RESPOND, THINK}), ("Did you ever know my father", 0, {RESPOND, THINK}),
         ("could you bring me some food", 0, {RESPOND, THINK}), ("tomas took food out of your larder", 0, {THINK}), ("there is less food in your larder", 0, {THINK})]


def _noticed(year):
    life = Village(year, scripts={"tomas": Tomas(True)}, listen=PhraseBook(), heed="nobody", seed=year)
    life.step(20 * DAY)
    return life.minds["ada"].module("heed").history


def lived(years=(40, 41, 42, 43)):
    with Pool(4) as p:
        lives = p.map(_noticed, years, chunksize=1)
    out = []
    for i, (words, nth, right) in enumerate(LIVED):
        # not every life has every moment; each is taken from another life, as far as it goes
        found = [f for h in lives[i % 4:] + lives[:i % 4] if len(f := [x for x in h if words in x["text"]]) > nth]
        if not found:
            raise SystemExit(f"in none of the lives: {words}")
        out.append(("beside Tomas", found[0][nth]["facts"], right, words))
    return out


# ---- judges

def judge(models, those, ask):
    """[(right answers, what it says, asked of Jev?, asked of Sonnet?, details)]"""
    def one(x):
        _, facts, right, *_ = x
        p, a = None, None
        if ask in ("jev", "steps"):
            p = {k: round(v["noul"], 2) for k, v in models._call("jev", "moments", jev_request(facts, questions(facts))).items()}
        if ask == "sonnet" or ask == "steps" and unsure(p):
            a = models._call("sonnet", "moments", claude_request("sonnet", SYSTEM, json.dumps(facts, indent=1), ANSWER))
        return right, a["answer"] if a else level(p) if p else by_rule(facts), bool(p), bool(a), {**(p or {}), **(a or {})}
    with ThreadPoolExecutor(6) as side_by_side:
        return list(side_by_side.map(one, those))


def compare(log, those, live, cap, jev=None, claude=None):
    """The same moments by each judge, all from one log, so that nothing is asked twice."""
    print(f"{'':18} right      let pass wrongly   made too much of   asked of Jev, of Sonnet")
    found = {}
    for name, ask in (("a plain rule", None), ("Jev alone", "jev"), ("Jev, then Sonnet", "steps"), ("Sonnet alone", "sonnet")):
        rows = found[name] = judge(Models(log, live=live, cap=cap, opus_cap=0, jev_cap=cap, jev=jev, claude=claude) if ask else None, those, ask)
        need, none = [r for r in rows if PASS not in r[0]], [r for r in rows if PASS in r[0]]
        print(f"{name:18} {sum(r[1] in r[0] for r in rows):2} of {len(rows)}   {sum(r[1] == PASS for r in need):2} of {len(need)}           {sum(r[1] != PASS for r in none):2} of {len(none)}"
              f"           {sum(r[2] for r in rows):3}, {sum(r[3] for r in rows):3}")
    return found


def tell(rows, those):
    for (right, says, _, _, more), (world, facts, _, why) in zip(rows, those):
        print(f"\n{'ok   ' if says in right else 'WRONG'} {says:13} {facts['just_now']}\n      in truth: {' or '.join(sorted(right))} ({why}) [{world[:60]}]\n      {more}")


def tune(log, those, live, jev=None):
    """Jev alone on moments already seen, to choose a wording and the bars. Proves nothing by itself."""
    models = Models(log, live=live, cap=0, opus_cap=0, jev_cap=len(those), jev=jev)
    rows = judge(models, those, "jev")
    for (right, _, _, _, p), (_, facts, *_) in sorted(zip(rows, those), key=lambda x: -x[0][4]["weigh"]):
        print(f"{'/'.join(right):13} weigh {p['weigh']:.2f}  answer {p['answer']:.2f}  soon {p['soon']:.2f}  {facts['just_now'][:110]}")
    print("doubt from-to: verdicts right, wrong while sure, let pass that mattered while sure, asked of Sonnet")
    for high in (.5, .6, .7, .75, .8, .85, .9):
        sure = [r for r in rows if not unsure(r[4], high=high)]
        print(f"  .3-{high}: {sum(r[1] in r[0] for r in rows)}, {sum(r[1] not in r[0] for r in sure)}, {sum(r[1] == PASS and PASS not in r[0] for r in sure)}, {len(rows) - len(sure)}")
    return rows


def again(log, those, live, cap, old=None, jev=None, claude=None):
    """The mended questions on new moments, and whether they disturb the old answers. Returns whether each mark is met."""
    ask = lambda n: Models(log, live=live, cap=cap, opus_cap=0, jev_cap=n, jev=jev, claude=claude)
    rows, rate = judge(ask(len(those)), those, "steps"), lambda n, of: n / of if of else 0.0
    out = []
    for (right, says, _, asked, more), (_, facts, _, why, soon, opens) in zip(rows, those):
        said = {**also(facts, {"binds": 0, **more}), "level": says}
        out.append({"right": right, "soon": soon, "open": opens, "says": said, "asked": asked, "facts": facts, "why": why, "more": more})
    think = [x for x in out if THINK in x["right"]]
    urgent = lambda x: x["says"]["level"] == THINK and x["says"]["soon"]         # only then does she think at once
    late, early = [x for x in think if x["soon"] and not urgent(x)], [x for x in think if not x["soon"] and urgent(x)]
    lost, seen = [x for x in out if x["open"] and not x["says"]["binds"]], [x for x in out if not x["open"] and x["says"]["binds"]]
    hurry, opens = sum(x["soon"] for x in think), sum(x["open"] for x in out)
    good, passed = sum(x["says"]["level"] in x["right"] for x in out), sum(PASS not in x["right"] and x["says"]["level"] == PASS for x in out)
    marks = {"cannot wait": rate(len(late), hurry) <= .1 and rate(len(early), len(think) - hurry) <= .3,
             "left open": rate(len(lost), opens) <= .1 and rate(len(seen), len(out) - opens) <= .3, "answers": good >= .85 * len(out) and passed <= 2}
    print(f"cannot wait: missed {len(late)} of {hurry}, false alarms {len(early)} of {len(think) - hurry}\nleft open: missed {len(lost)} of {opens}, false alarms {len(seen)} of {len(out) - opens}"
          f"\nanswers: {good} of {len(out)} right, {passed} let pass that mattered; Sonnet asked {sum(x['asked'] for x in out)} times")
    marks["asked of Sonnet"] = sum(x["asked"] for x in out) <= .4 * len(out)
    if old:
        first = judge(ask(len(old)), old, "jev")
        doubt = [unsure(x[4]) for x in first]
        gone = sum(PASS not in x[0] and x[1] == PASS and not d for x, d in zip(first, doubt))
        marks["the first 40"] = gone == 0 and sum(doubt) <= 20
        print(f"the first {len(old)}, Jev alone: {sum(x[1] in x[0] for x in first)} right, unsure of {sum(doubt)}, {gone} let pass that mattered without doubt")
    print("; ".join(f"{k}: {'passed' if v else 'NOT PASSED'}" for k, v in marks.items()))
    for name, those in (("too late", late), ("needlessly at once", early), ("not seen as left open", lost), ("seen as left open", seen), ("wrong answer", [x for x in out if x["says"]["level"] not in x["right"]])):
        for x in those:
            print(f"\n{name}: {x['facts']['just_now']}\n      in truth: {'/'.join(x['right'])}, {x['why']}\n      {x['more']}")
    return marks


# ---- the rehearsal

GRAVE = ("took food out of your", "there is less", "was not done", "Will you come", "once more", "could you bring", "looks ill")


def guesses(request):
    """A Jev that goes by a few words, and does not know what to make of what it cannot place."""
    facts = request["state"]
    x = facts["just_now"]
    grave, said = any(w in x for w in GRAVE), facts["how_they_know"] == "said to them"
    doubt = "do not know" in x or "father" in x
    return {"weigh": .5 if doubt else .9 if grave else .1, "answer": .9 if said or "to you" in x or "your" in x else .1, "soon": .9 if "took" in x else .1, "binds": .9 if said else .1, "claims": .1}


def stands_in(plan):
    def reply(r):
        if r["system"] == SYSTEM:
            return {"why": "one should know", "answer": THINK, "soon": False, "binds": False}
        return plan(r)
    return reply


def rehearse(year, days=20):
    life = Village(year, scripts={"tomas": Tomas(True)}, listen=PhraseBook(), heed="steps", plans=True, seed=year,
                   models=Models(cap=999, opus_cap=999, jev_cap=9999, claude=FakeClaude(stands_in(stand_in(None, lambda r: NOTHING))), jev=FakeJev(guesses)))
    life.step(days * DAY)
    m = life.minds["ada"]
    h, plans = m.module("heed"), [p for p in m.module("planning").history]
    said = [d for d in m.state["people"]["tomas"]["dealings"] if d["how"] == "said" and d["by"] == "tomas"]
    late = [d["text"] for d in said if not any(d["text"] in x["text"] and 0 <= x["decided"] - d["when"] <= 5 for x in h.history)]
    lost, waits = [], []
    for x in (x for x in h.history if x["level"] == THINK):
        at = next((p["minute"] for p in plans if x["text"] in p["reason"] and p["minute"] >= x["minute"]), None)
        last = max((p["minute"] for p in plans if p["minute"] < x["decided"]), default=-DAY)
        most = max(x["decided"] + 5, last + 65) if x["soon"] else x["decided"] + DAY + 60
        if at is None and most > days * DAY:
            continue
        if at is None or at > most:
            lost.append((x["text"], x["decided"], at))
        else:
            waits.append(at - x["decided"])
    by = lambda who: sum(x["who_judged"] == who for x in h.history)
    return {"year": year, "said": len(said), "late": late, "lost": lost, "think": len(waits), "wait": sum(waits) / max(1, len(waits)), "n": len(h.history), "code": by("code"),
            "missed": h.missed, "levels": [sum(x["level"] == k for x in h.history) for k in LEVELS], "calls": dict(life.models.spent), "plans": len(plans), "days": len(life.log["ada"]) / DAY,
            "whys": [(p["minute"] // DAY, p["reason"]) for p in plans]}


def main(lives, first, show):
    with Pool(8) as pool:
        out = pool.map(rehearse, range(first, first + lives), chunksize=1)
    print("year  days  sentences (late)   judged, by code   pass/respond/think   reached the planner (not)   mean wait   calls: Jev, Sonnet, Opus; plans")
    for x in out:
        print(f"{x['year']:4}  {x['days']:4.0f}  {x['said']:5} ({len(x['late'])}) {x['n']:14}, {x['code']:3}  {'/'.join(map(str, x['levels'])):>15}  {x['think']:14} ({len(x['lost'])}) {x['wait'] / 60:19.1f} h"
              f"   {x['calls']['jev']:6}, {x['calls']['sonnet']}, {x['calls']['opus']}; {x['plans']}" + (f"   too many at once: {x['missed']}" if x["missed"] else ""))
        for w in x["late"] + x["lost"]:
            print("     ", w)
        for d, w in x["whys"] if show else ():
            print(f"      day {d}: {w[:400]}")
    days = sum(x["days"] for x in out)
    print(f"a day: {sum(x['n'] for x in out) / days:.1f} things to judge, " + ", ".join(f"{sum(x['calls'][k] for x in out) / days:.2f} {k}" for k in ("jev", "sonnet", "opus")))


# SAID is what the phrase book knows; LIVED must quote it rightly.
assert all(any(w in s[1] for s in SAID) for w, _, r in LIVED if w[0].isupper() or w.startswith("could"))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["rehearse", "lived", "write", "compare", "write2", "again", "tune", "write3", "fresh"])
    p.add_argument("rest", nargs="*")
    p.add_argument("--new")
    p.add_argument("--cap", type=int, default=40)
    p.add_argument("--replay", action="store_true")
    p.add_argument("--show", action="store_true", help="print the facts, or why the planner was asked")
    a = p.parse_args()
    if a.what == "rehearse":
        main(*(int(a.rest[i]) if len(a.rest) > i else d for i, d in enumerate((12, 40))), a.show)
    elif a.what == "tune":
        tune(a.rest[0], [*moments("lives/moments-by-opus.jsonl", live=False), *moments("lives/moments-by-opus-2.jsonl", live=False, second=True)], not a.replay)
    elif a.what == "fresh":
        again(a.rest[0], moments(a.new, live=False, second=True, ask=WRITE_3), not a.replay, a.cap)
    elif a.what in ("write", "write2", "write3"):
        for i, (world, facts, right, why, *more) in enumerate(moments(a.rest[0], live=not a.replay, second=a.what != "write", ask=WRITE_3 if a.what == "write3" else None), 1):
            flags = f"; {'CANNOT WAIT' if more[0] else 'can wait'}; {'LEFT OPEN' if more[1] else 'nothing open'}" if more else ""
            print(f"\n{i}. {'/'.join(right).upper()}{flags} [{world}]\n" + "\n".join(f"   {k}: {v}" for k, v in facts.items()) + f"\n   because: {why}")
    elif a.what == "again":
        again(a.rest[0], moments(a.new, live=False, second=True), not a.replay, a.cap, moments("lives/moments-by-opus.jsonl", live=False))
    else:
        those = moments(a.new, live=False) if a.what == "compare" else lived()
        if a.show:
            for world, facts, right, why in those:
                print(f"\n==== {' or '.join(sorted(right))}: {why}\n{json.dumps(facts, indent=1)}")
        elif a.rest:
            tell(compare(a.rest[0], those, not a.replay, a.cap)["Jev, then Sonnet"], those)
        else:
            tell(judge(None, those, None), those)
