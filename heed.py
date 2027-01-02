"""Does it matter? What others say and do is let pass, answered with a word, or thought over.

    code    lets pass (or answers as before) what the same person said or did three times with the same verdict
    Jev     four yes/no questions about one thing heard, seen or come to nothing; about a third of a second
    Sonnet  the same facts when Jev is unsure, not told what Jev thought

Each thing is judged by itself, so one sentence does not silence the next. What is to be thought over reaches the planner (planning.py).
What asks for an answer is only marked: talk.py speaks. Nothing here knows which world it is in. docs/design/neighbours.md says why.

Published for one tick each: state["heeded"] = [{"n", "minute", "level", "text", "by", "soon", "binds", "why", "who_judged", "how", "facts"}, ...]
    level: one of LEVELS    soon: something is lost if nobody thinks of it until tomorrow    binds: words that leave something open between the two

Not in MODULES: pass it as an extra, together with people.py (`Village(plans=True, heed="steps")`).
"""
import json

from agreed import granted
from mind import IDLE, PERSON, WANDER, Module
from models import claude_request, jev_request
from people import tell_loss, tell_matter, tell_may, tell_people, tell_signs

LEVELS = ("let it pass", "respond", "think it over")
_ask = lambda text, yes, no: {"type": "noul", "instructions": text, "criteria": {"true": yes, "false": no}}
QUESTIONS = {
    "weigh": _ask("The facts are told to one person, who is called `you` in them; `who_you_are` says who that is. After what `just_now` says, is there something this person must weigh up: \
change a plan, decide about something that costs them, or think differently of someone?",
                  "A plan of theirs no longer works or needs another way; or they are asked for or offered something that would cost them much time, money or comfort, or change how they live; or something of theirs is lost, \
taken or in danger; or someone turns out to have wronged or deceived them, or to be other than they thought.",
                  "Their plans stand and they think of everyone as before: ordinary talk or work, a matter between others, or something settled or going as expected. Also a small favour, gift or offer that takes little \
of their time or lies on their way, even when it is for later or helps with a plan: a yes or a thank you is enough."),
    "answer": _ask("Would a considerate person in their place say or do some small thing right away because of it?",
                   "They were spoken to and an answer, a greeting or thanks is due, or a small helpful act is called for.",
                   "It was not meant for them, or it needs no answer, or everything has been said."),
    "soon": _ask("Suppose they gave this no thought until the same time tomorrow. Would something be lost by then?",
                 "Counting the hours, a danger, a loss, a departure, a deadline or a step in their own plans comes before then, and by then it would be too late or much harder.",
                 "Everything could still be done as well then as now, however important it is, or there is nothing to do."),
    "binds": _ask("Do the words in `just_now` leave something to be done later between the speaker and the person?",
                  "The speaker promises the person something, asks something of them that is not over in a minute, agrees to or refuses what they asked, or takes such words back.",
                  "It is a greeting, thanks, news, a joke, a remark, a question that a word answers, a hand needed only this minute, or something between others."),
}
# Only for a mind that talks: what somebody says they did is not yet so.
CLAIMS = _ask("Does the speaker in `just_now` say that something was done or has happened which the person did not see for themselves?",
              "The speaker says what they or somebody else did, what happened to them, or what was agreed in the past; the person has only their word for it.",
              "It is about the present or the future, a wish, a question, a greeting, an opinion, or something the person saw or did themselves.")
# Only for a mind that keeps documents: such things are for the strongest model.
LASTING = _ask("Does the speaker in `just_now` ask, offer, decide or end something that would change how the person lives from now on?",
               "It would last, and touch most of their days: where or with whom they live, what they live from, sharing or giving up for good something they depend on, leaving, or the end of such an arrangement.",
               "It is over with one act or in a few days: a gift, a favour, a task, a visit, a promise with a term, a single use of something. Or it is news, small talk, or a question about something already settled.")
# Only for a mind that worries (worry.py).
DANGER = _ask("Does the speaker in `just_now` tell of a danger or a loss that could come to the person too?",
              "The speaker tells of theft, a break-in, prowling strangers, wild animals or an attack, near here and lately, or warns of it.",
              "It is about hunger, weather, work or somebody's health, about long ago or far away, or about something else.")
SOON, BINDS = 0.45, 0.3     # they count from here: a miss costs more than a false alarm


def questions(facts, talks=False, lasting=False, danger=False):
    """Only words said to one can leave something open between the two."""
    return {**QUESTIONS, **({"claims": CLAIMS} if talks else {}), **({"lasting": LASTING} if lasting else {}), **({"danger": DANGER} if danger else {})} if facts["how_they_know"].startswith("said to them") else {k: v for k, v in QUESTIONS.items() if k != "binds"}


def also(facts, answer):
    """The two lesser answers, from Jev (probabilities) or Sonnet (yes or no)."""
    return {"soon": answer["soon"] >= SOON, "binds": facts["how_they_know"].startswith("said to them") and answer["binds"] >= BINDS, **{k: answer[k] >= BINDS for k in ("claims", "lasting", "danger") if k in answer}}


SYSTEM = """Someone in some world has just heard, seen or found out something. You get the facts as they know them. Say what a sensible person in their place would do with it:

- "let it pass": nothing to say, to do or to think over. Most of what people around one say and do is like this: small talk between others, everyday work, things already settled.
- "respond": a word or a small act right now is due, such as a greeting, thanks, a short answer, a hand with something, and then all goes on as before.
- "think it over": it may change what they are going to do, or what they think of someone. A request that costs time, a warning, a broken promise, something of theirs taken, news that upsets a plan. \
Also when an answer is due but should be thought about first.

Look at what is between the two and at what they are out to do: the same words can be nothing from one person and much from another. A thing need not be said to them to matter to them."""
ANSWER = {"type": "object", "additionalProperties": False, "required": ["why", "answer", "soon", "binds"], "properties": {
    "why": {"type": "string", "description": "one sentence: the fact that decides it"},
    "answer": {"type": "string", "enum": list(LEVELS)},
    "soon": {"type": "boolean", "description": "true if something would be lost by giving it no thought until this time tomorrow"},
    "binds": {"type": "boolean", "description": "true if the words leave something to be done later between the speaker and the person: a promise, a request that is not over in a minute, a yes or no to what was asked, or the taking back of one"}}}

TALKS = {**ANSWER, "required": [*ANSWER["required"], "claims"], "properties": {**ANSWER["properties"],
    "soon": {"type": "boolean", "description": "counting the hours, does a danger, a loss, a departure or a deadline come before this time tomorrow, so that thinking of it then would be too late? \
That somebody stands there and waits for an answer is not meant: false for a question, an offer, thanks or an excuse that could be answered tomorrow as well"},
    "claims": {"type": "boolean", "description": "true if the speaker says that something was done or has happened which the person did not see for themselves"}}}


LASTS = {**TALKS, "required": [*TALKS["required"], "lasting"], "properties": {**TALKS["properties"],
    "lasting": {"type": "boolean", "description": "true if the speaker asks, offers, decides or ends something that would change how the person lives from now on, for most of their days: where or with whom they live, what they live from, \
sharing or giving up for good something they depend on. False for gifts, favours, tasks and promises with a term"}}}


def form(talks, lasting, danger):
    """What Sonnet is to answer."""
    f = LASTS if lasting else TALKS if talks else ANSWER
    return f if not danger else {**f, "required": [*f["required"], "danger"], "properties": {**f["properties"], "danger": {"type": "boolean", "description": "true if somebody tells them of a theft, a break-in, prowling strangers, wild animals or an attack, near here and lately, that could come to them too"}}}


def level(p):
    return LEVELS[2] if p["weigh"] >= 0.5 else LEVELS[1] if p["answer"] >= 0.5 else LEVELS[0]


def unsure(p, low=0.3, high=0.7):
    """Would a little more or less have changed the verdict?"""
    return low < p["weigh"] < high or p["weigh"] <= low and low < p["answer"] < high


def by_rule(facts):
    """A plain rule, to compare with: what is said to one or done to one's things counts, the rest does not."""
    text, how = facts["just_now"], facts["how_they_know"]
    if how in ("said to them", "said to them and others"):
        return LEVELS[2] if "?" in text else LEVELS[1]
    return LEVELS[2] if how == "found out" or facts["it_touches"] else LEVELS[0]


def compose(just_now, how, touches, before, about, unfinished, doing, body, aims, now=None, who=None):
    """The facts as models read them. Also used for moments from other worlds (heed_check.py)."""
    return {**({"who_you_are": who} if who else {}), "just_now": just_now, **({"now": now} if now else {}), "how_they_know": how, "it_touches": touches or [],
            "in_the_minutes_before": before or ["nothing said or done"], "what_they_know_of_the_other": about or ["nothing yet"],
            "unfinished_between_them": unfinished or ["nothing"], "what_they_are_doing": doing,
            "body_0_to_100": body, "what_they_are_out_to_do": aims or ["no plans"]}


class Heed(Module):
    name = "heed"
    USUAL = 3           # so many equal verdicts in a row, and code gives the next one
    AT_ONCE = 4         # questions out at a time
    STALE = 30          # minutes after which what was not said to one is no longer worth a question
    BEFORE = 10         # minutes that count as "just before"
    LOOKS = 360         # minutes before the same look of the same person is looked at again

    lasting = False     # also asked whether it would change how one lives from now on

    danger = False      # and whether somebody tells of a danger (worry.py)

    def __init__(self, ask="steps", talks=False, lasting=False, danger=False):
        if ask not in ("steps", "jev", "sonnet", "rule", "nobody"):       # nobody: takes down what it would ask
            raise ValueError(ask)
        self.ask, self.talks, self.lasting = ask, talks, lasting        # `talks`: also asked whether something is only said to be so
        if danger:
            self.danger = True
        self.clock, self.count, self.missed = 0, 0, 0
        self.queue = []             # noticed, not asked yet
        self.asking = {}            # question id -> what it is about
        self.usual = {}             # what it was, from whom -> the last verdicts by a model
        self.recent = []            # [minute, text], what was said and done lately
        self.looks = {}             # person -> [how they looked, {look: when it was last looked at}]
        self.lost = 0               # how many losses were looked at
        self.known = set()          # persons met
        self.history = []

    def step(self, state, percept, rng):
        nature, thoughts, done = percept["nature"], [], []
        self.clock += nature.tick_minutes
        for a in percept["answers"]:
            x = self.asking.pop(a["id"], None)
            if x is None:
                continue
            if "answer" in a["answer"] and isinstance(a["answer"]["answer"], str):
                done.append(self.verdict(x, a["answer"]["answer"], {**also(x["facts"], a["answer"]), "why": a["answer"]["why"]}, "sonnet"))
                continue
            p = {k: v["noul"] for k, v in a["answer"].items()}
            if self.ask == "steps" and unsure(p):
                thoughts.append(self.up({**x, "jev": p}, nature))
            else:
                done.append(self.verdict({**x, "jev": p}, level(p), {**also(x["facts"], p), "why": ""}, "jev"))
        for x in self.notice(state, percept):
            self.count += 1
            x = {**x, "n": self.count, "minute": self.clock}
            x["facts"] = self.facts(x, state, percept)
            habit = self.habit(x, state)
            if self.ask == "nobody":
                self.history.append(x)
            elif self.ask == "rule":
                done.append(self.verdict(x, by_rule(x["facts"]), {"soon": False, "binds": False, "why": ""}, "code"))
            elif habit:
                done.append(self.verdict(x, habit, {"soon": False, "binds": False, "why": "as always"}, "code"))
            else:
                self.queue.append(x)
        self.recent = [r for r in self.recent if self.clock - r[0] <= self.BEFORE]
        old = [x for x in self.queue if self.clock - x["minute"] > self.STALE and not x["to_me"]]
        self.missed += len(old)
        self.queue = sorted((x for x in self.queue if x not in old), key=lambda x: (not x["to_me"], x["n"]))
        while self.queue and len(self.asking) < self.AT_ONCE:
            x = self.queue.pop(0)
            if self.ask == "sonnet":
                thoughts.append(self.up({**x, "jev": {}}, nature))
            else:
                self.asking[f"h{x['n']}"] = x
                thoughts.append({"id": f"h{x['n']}", "cost_ticks": nature.ticks(1 / 60), "model": "jev", "request": jev_request(x["facts"], questions(x["facts"], self.talks, self.lasting, self.danger))})
        judging = {x["by"] for x in [*self.queue, *self.asking.values()] if x["by"] and x["to_me"]}
        return {"thoughts": thoughts, "heeded": done, "judging": sorted(judging)}

    def up(self, x, nature):
        self.asking[f"h{x['n']}+"] = x
        return {"id": f"h{x['n']}+", "cost_ticks": nature.ticks(0.2), "model": "sonnet",
                "request": claude_request("sonnet", SYSTEM, json.dumps(x["facts"], indent=1), form(self.talks, self.lasting, self.danger))}

    def verdict(self, x, what, more, who):
        if who != "code" and x["key"]:
            self.usual[x["key"]] = [*self.usual.get(x["key"], []), None if more["binds"] or more.get("claims") or more.get("lasting") or more.get("danger") else what][-self.USUAL:]      # what leaves something open is never routine
        out = {"n": x["n"], "minute": x["minute"], "level": what, "text": x["text"], "by": x["by"], "to_me": x["to_me"],
               "soon": more["soon"], "binds": more["binds"], "why": more["why"], "who_judged": who, "how": x["how"], "facts": x["facts"], **({"claims": more.get("claims", False)} if self.talks else {}), **({"lasting": True} if more.get("lasting") else {}), **({"danger": True} if more.get("danger") else {})}
        self.history.append({**out, "decided": self.clock, "jev": x.get("jev")})
        return out

    def habit(self, x, state):
        """What came of the same thing from the same person before. While something is unfinished between them, words may mean
        more than they did, and so may an act that has to do with it."""
        was = self.usual.get(x["key"], []) if x["key"] else []
        if len(was) < self.USUAL or len(set(was)) > 1 or was[0] in (None, LEVELS[2]):
            return None
        for m in state.get("matters", ()):
            n = m["needs"] or {}
            if m["with"] in x["who"] and (not x["act"] or x["act"] == [n.get("did"), n.get("target")] or x["act"][1] in (n.get("at"), *[t["thing"] for t in m["trace"] or ()])):
                return None
        return was[0]

    # ---- what there is to judge

    def notice(self, state, percept):
        profile, out = percept["nature"].temperament, []
        mine, lets = set(profile.get("mine", ())), (state.get("agreed") or {}).get("lets", {})
        def see(text, how, by=None, to_me=False, key=None, touches=(), who=None, act=None):
            out.append({"text": text, "how": how, "by": by, "to_me": to_me, "key": key, "touches": list(touches), "who": [by] if who is None and by else who or [], "act": act})
        said = [c["words"] for c in state.get("speech", ())]
        self.recent += [[self.clock, f"they said: {w}"] for w in said]
        for name, x in percept["seen"].items():
            if x["kind"] != PERSON:
                continue
            look, (was, when) = x.get("state", {}).get("looks"), self.looks.get(name, [None, {}])
            if name not in self.known and name not in state.get("people", {}):
                see(f"{name} is here, whom they have not met before" + (f", looking {look}" if look else ""), "seen", name)
            elif look and was and look != was and self.clock - when.get(look, -self.LOOKS) >= self.LOOKS:
                see(f"{name} looks {look} now, and looked {was} before", "seen", name, key=f"{name} looks {look}")
                when = {**when, look: self.clock}
            self.known.add(name)
            self.looks[name] = [look or was, when]
        for e in percept["events"]:
            if e["type"] == "heard":
                to = e["to"] or ()
                me = "you" in to
                see(e["text"], "said to them and others" if me and len(to) > 1 else "said to them" if me else "overheard", e.get("by"), me,
                    f"{e.get('by')} says {'to me' if me else 'to others'}: {e['words'].lower().strip()}")
            elif e["type"] == "noise":
                see(e["text"], "heard", key=f"noise {e['text']}", touches=[f"their {e['thing']}"] if e.get("thing") in mine else [])
            elif e["type"] == "saw":
                target = e.get("target")
                touches = ["themselves"] if target == "you" else [f"their {target}"] if target in mine else []
                ok = granted(lets, target, e.get("by"), e.get("what"))
                see(e["text"] + " (as agreed)" * ok, "seen", e.get("by"), target == "you", f"{e.get('by')} {e['did']} {target} {e.get('what')}", touches, act=[e["did"], "me" if target == "you" else target])
        for e in state.get("own_events", ()):
            just = [d for d in state.get("people", {}).get(e["with"], {}).get("dealings", ())[-5:] if d["how"] != "said" and d["when"] >= self.clock - 3]
            # What was just seen being done, or said, or done by oneself, is one thing and not two.
            if not (e["how"] in ("kept", "kept late") and (just or e["kind"] == "promised by me") or e["how"] in ("taken back", "answered", "fell away", "said anew", "they say so", "turned out otherwise")):
                see(e["text"], "found out", e["with"])
        lost = state.get("missing", ())
        new, self.lost = lost[self.lost:], len(lost)
        for x in new:
            if x.get("into") and set(x["about"]) <= set(x["may"] or ()):
                continue            # it warmed the house
            if x.get("into"):
                see(f"{tell_loss(x)}{tell_may(x)}", "found out", touches=[f"their {x['thing']}"], who=x["about"])
                continue
            if set(x["about"]) <= set(x.get("may", ())) and x.get("may") and "text" not in x and x["is"] >= x["was"] / 2:
                continue            # whoever may use it has used it. If most of it is gone, that is news all the same
            see((x["text"] if "text" in x else f"there is less {x['what']} in your {x['thing']} than you had left ({x['was']:.3g}, now {x['is']:.3g})") + f"; you did not see why{tell_may(x)}{tell_signs(x)}"
                + (f". Seen near in the hours before: {', '.join(x['about'])}" if x["about"] else ""), "found out", touches=[f"their {x['thing']}"], who=x["about"])
        return out

    def facts(self, x, state, percept):
        people = {n: p for n, p in state.get("people", {}).items() if n in x["who"]}
        matters = [tell_matter(m, self.clock) for m in state.get("matters", ()) if m["with"] in x["who"]]
        about = [line.strip(" -") for line in tell_people({"people": people, "settled": state.get("settled", ()), "impressions": state.get("impressions", {}), **({"documents": state["documents"]} if "documents" in state else {})}, self.clock, last=5, sections=("stand", "open"))]
        before = [t for w, t in self.recent if self.clock - w <= self.BEFORE][-5:]
        self.recent.append([self.clock, x["text"]])
        thing, verb = state.get("intention"), state.get("errand")
        doing = "nothing in particular" if thing in (None, IDLE) else "strolling about" if thing == WANDER else f"{(verb or 'going to').replace('_', ' ')}, {thing}"
        now = "; ".join(k if v is True else f"not {k}" if v is False else f"{k}: {v}" for k, v in sorted(percept["senses"].items()) if isinstance(v, (bool, str)) and k != "arms_full")
        return compose(x["text"], x["how"], x["touches"], before, about, matters, doing,
                       {n: round(100 * (1 - percept["deficit"][n])) for n in percept["nature"].body}, [g["aim"] for g in state.get("goals", ()) or ()], now,
                       percept["nature"].temperament.get("who"))
