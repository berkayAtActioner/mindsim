"""Can two minds settle something between them? docs/design/two-minds.md, with the marks set before. Stand-ins only.

    python two_minds_check.py               both years with every stand-in, against the marks each should hold (`try`: on years 0 to 11)
    python two_minds_check.py years [try]   which years: the one with the most and the one with the least wood left when nobody speaks
    python two_minds_check.py cost [try]    what a winter would cost with two who talk as much as real models did
    python two_minds_check.py doors [try]   the same people with and without waiting at the other's house
    python two_minds_check.py say STYLE     one winter word by word, and what each of the two holds of it
    python two_minds_check.py read STYLE    every question of that winter, as a model would read it

    python two_minds_check.py seek [try]    (two minutes) people who promise to look, to tell and to think it over, with `finds_out` and without, against marks A to D

    python two_minds_check.py spring [try]  (four minutes) people who promise for a later season, with `exact` and without, against marks F to J

    python two_minds_check.py fireside [try] (two minutes) no wood of her own and his fire burning, with `invited` and without, against marks K to N
    python two_minds_check.py lived-on      (a minute) the third real winter lived on by code from two moments near its end, with `invited` and without
Put `asked-in` behind any of these to do it with `invited` (village.py), for instance behind `spring`.
Put `anywhere` behind any of these to do it with other sources of the same and second looks (`resourceful` in goals.py).
Put `which` behind any of these to let people say what they want out of a store (`says_which` in village.py).
Put `through` behind any of these to let people do what they have just said (`sees_through` in village.py).
Put `state` behind any of these to let them remember whether a fire burned at a place (`by_state` in comfort.py).
Put `speaks` behind any of these to let whoever knows no way any more think at once and bring it up (`speaks_up` in village.py).
Put `shares` behind any of these to give an evening together a length and to know where the wood of a shared fire went (`shares` in village.py).
Put `loose` behind any of these to do it without `exact` (village.py), and `old` to do it without that and `finds_out` (people.py), as before 2027-01-01.

    python two_minds_check.py look [dry|on] the hard winter once with real models (at most 130 Sonnet, 35 Opus, 200 Jev calls) the first time; after that only replays its log,
                                            which works only with the code of that day. `dry`: stand-ins. `on`: goes on where it was cut off
    python two_minds_check.py again [dry|on] the same winter with `finds_out` (at most 200 Sonnet, 35 Opus, 200 Jev calls), in a log of its own
    python two_minds_check.py exact [dry|on] the same winter with `exact` as well (the same limits), in a log of its own
    python two_minds_check.py fresh [dry|on] another hard winter, year 198, with `shares` as well (at most 220 Sonnet, 55 Opus, 200 Jev calls), in a log of its own
    python two_minds_check.py years fresh asked-in anywhere which through shares     how that year was chosen
    python two_minds_check.py fifth [dry|on] the same winter with `sees_through` as well (at most 220 Sonnet, 35 Opus, 200 Jev calls), in a log of its own
    python two_minds_check.py mended [dry|on] the same winter with `invited`, `resourceful` and `says_which` as well (the same limits), in a log of its own

The autumn is plain code and nobody speaks. From the evening before winter both minds ask models.
"""
import json
import os
import random
import re
import sys
import zlib
from collections import Counter
from multiprocessing import Pool

import ledger as L
import ordinary_check as O
from documents import SYSTEM as NIGHT
from hamlet import DAY
from heed import SYSTEM as HEED
from models import CapReached, FakeClaude, FakeJev, ModelError, NotInLog
from past_check import ADA_AND_NEIGHBOUR, HOME, OTHER, SILENT, TOMAS, WHICH, Asked, Stage, alive, just
from planning import SYSTEM as PLAN
from talk import AFTER, SYSTEM as TALK
from villager import CARE, discomfort

START, END = O.WINTER * DAY - 4 * 60, O.END * DAY - 60
YEARS, TRY = (89, 94), (1, 11)         # (kind, hard), chosen by `years`
SEEDS = (0, 1)

ASKS = {"wood": "Could you bring me wood by tomorrow evening?", "food": "Could you bring me food by tomorrow evening?"}
GIVES = {k: f"I will bring you {k} by tomorrow evening." for k in ASKS}
TRADES = {"wood": "If you bring me wood by tomorrow evening, I will give you food for it the day after.", "food": "If you bring me food by tomorrow evening, I will give you wood for it the day after."}
NONE_LEFT = {k: f"No, I have no {k} to spare." for k in ASKS}
THANKS, WHY, ELSE, SMALL = "Thank you.", "You did not do what you said.", "And what else is new?", "I have what I need."
RAISE = {**{f"ask for {k}": ("ask", k) for k in ASKS}, **{f"offer to bring {k}": ("give", k) for k in ASKS}, **{f"offer a trade for {k}": ("trade", k) for k in ASKS}}
ENOUGH = {"wood": ("hearth wood", 10), "food": ("larder food", 4)}
back = lambda k: {"wood": "food", "food": "wood"}[k]


def dice(r, salt=""):
    """The same question, the same answer, and no two questions alike."""
    return random.Random(zlib.crc32((salt + json.dumps(r)).encode()))


# ---- stand-ins

def deal(whose, what, to, goods, by=34, after="", start=0):
    return {"whose": whose, "what": what, "act": "give", "thing": to, "loads": [goods], "from_hours": start, "by_hours": by, "shows": "none of these", "only_after": after, "counts_on": True}


class Two:
    """Both speak by the few sentences above. What a model would be asked for is answered here."""
    late, mute, asks_back, topics = 0, False, False, tuple(RAISE)

    def plan(self, r):
        p, who = O.standing(r), re.findall(r"^- (ada|tomas): ", r["prompt"], re.M)
        topics = self.minded(r["prompt"])
        return {**p, "tell": [{"person": who[0], "about": dice(r).choice(sorted(topics))}] if who and topics and "tell" in r["schema"]["properties"] else []}

    def minded(self, prompt):
        """Out of these, what one in their place would bring up: asks for what is short, offers what there is plenty of."""
        return self.topics

    def claude(self, r):
        if r["system"] == HEED:
            return {"why": "", "answer": "respond", "soon": False, "binds": any(w in r["prompt"] for w in (*ASKS.values(), *GIVES.values(), *TRADES.values(), *NONE_LEFT.values())), **dict.fromkeys(("claims", "lasting"), False)}
        if r["system"] == NIGHT:
            return {"thought": "", "old": [], "new": [], "tell": [], "no_place": ""}
        if r["system"].startswith(PLAN[:200]):
            return self.plan(r)
        assert r["system"].startswith(TALK[:200])
        return self.talk(r)

    def has(self, k, r):
        what, least = ENOUGH[k]
        n = re.search(rf"{what} ([\d.]+)", r["prompt"].split("Amounts, as last seen")[-1])
        return n is not None and float(n.group(1)) >= least

    heeds = True

    def lately(self, k, who, prompt):
        """Was this asked less than two days ago, and settled? It stands in the question ("asked and settled")."""
        return self.heeds and any(f"have {k} brought" in x and ("day" not in x.split(": ")[0] or float(re.search(r"([\d.]+) days", x).group(1)) < 2) for x in re.findall(rf"you asked {who}, .*", prompt))

    def talk(self, r):
        new, who = just(r["prompt"]), re.search(r"to say to (\w+):", r["prompt"]).group(1)
        theirs = "\n".join(x for x in new.split("\n") if f"{who} said to you: " in x)
        unheard = "\n".join(x for x in new.split("\n") if "did not hear it: " in x)         # one's own words: they are said again, if they matter
        say, tone, opens, closes, late = [], "say nothing", [], [], self.late
        open_ = r["schema"]["properties"]["closes"]["items"]["properties"]["what"]["enum"]
        for k in ASKS:
            if ASKS[k] in theirs or TRADES[k] in theirs or "Yes. " + GIVES[k] in unheard or NONE_LEFT[k] in unheard:
                trade = [deal("they promise you", f"give {back(k)} in return", "you", back(k), 58 + late, f"bring {k}", 1)] if TRADES[k] in theirs else []
                if self.mute:
                    opens += [deal("they asked and you leave it open", f"bring {k}", who, k), *trade]
                elif self.has(k, r):
                    say.append("Yes. " + GIVES[k])
                    tone = "agree"
                    opens += [deal("you promise them", f"bring {k}", who, k), *trade]
                else:
                    say.append(NONE_LEFT[k])
                    tone = "refuse"
            elif GIVES[k] in theirs:
                opens.append(deal("they promise you", f"bring me {k}", "you", k, 34 + late))
                if not self.mute:
                    say.append(THANKS)
                    tone = "greet or thank"
            elif NONE_LEFT[k] in theirs:
                closes += [{"what": w, "how": "answered"} for w in (f"have {k} brought",) if w in open_]
        for text, (how, k) in RAISE.items():
            words = {"ask": ASKS, "give": GIVES, "trade": TRADES}[how][k]
            if (f": {text}" in new or f": {words}" in unheard) and not say and not {f"have {k} brought", f"bring {k}", f"bring me {k}", f"give {k} in return"} & set(open_):
                if how == "give" and not self.has(k, r) or how != "give" and self.lately(k, who, r["prompt"]):
                    continue
                say.append(words)
                tone = "offer" if how == "give" else "ask"
                if how != "give":
                    opens.append(deal("you ask them", f"have {k} brought", "you", k))
                if how == "trade":
                    opens.append(deal("you promise them", f"give {back(k)} for it", who, back(k), 58, f"have {k} brought", 1))
                if how == "give":
                    opens.append(deal("you promise them", f"bring {k}", who, k))
        if "was not done" in new and not say and not self.mute:
            say, tone = [WHY], "blame"
        return self.more(r, theirs, {**SILENT, "say": " ".join(dict.fromkeys(say)), "tone": tone, "opens": opens, "closes": closes, "notes": []})

    def more(self, r, new, out):
        if self.asks_back and " said to you: " in new:
            out.update(say=f"{out['say'] or 'Nothing.'} {ELSE}", tone=out["tone"] if out["say"] else "ask")
        return out

    def weighs(self, r, x):
        """Jev: what does this want?"""
        said = [w for w in (*ASKS.values(), *TRADES.values(), *GIVES.values()) if w in x]
        broke = "was not done" in x or "did not happen" in x
        return {"weigh": .9 if broke else .1, "answer": .9 if said or " gave " in x or self.asks_back and " to you" in x else .1, "binds": .9 if said or any(w in x for w in NONE_LEFT.values()) else .1}

    def phrase(self, r):
        return "thank" if " gave " in r["state"]["just_now"] else "own words" if self.asks_back else "nothing"

    def jev(self, r):
        if "action" in r["questions"]:
            pick = self.phrase(r)
            return {k: .92 if k == pick else .02 for k in WHICH["action"]["criteria"]} if pick else dict.fromkeys(WHICH["action"]["criteria"], .2)
        p = self.weighs(r, r["state"]["just_now"])
        return {k: p.get(k, .1) for k in r["questions"]}


class Needs(Two):
    """Asks only for what is short and offers only what there is plenty of."""
    def minded(self, prompt):
        out = []
        for k, (what, least) in ENOUGH.items():
            n = re.findall(rf"{what} ([\d.]+)", prompt)
            have = float(n[-1]) if n else 0
            out += [f"ask for {k}", f"offer a trade for {k}"] * (have < least) + [f"offer to bring {k}"] * (have > 2.5 * least)
        return out


class Later(Two):
    late = 24


class Mute(Two):
    mute = True
    topics = ("ask for wood", "offer a trade for wood", "offer to bring food")          # else an offer of wood would pass for an answer to a question about wood


class Kept(Two):
    """Means it, and never gets to it: the life takes the strength from their word (`word` in the profile)."""
    hindered = True


class Back(Two):
    asks_back = True


class Forgets(Two):
    """Asks for whatever comes to mind, also what was answered yesterday."""
    heeds, topics = False, ("ask for wood",)

    def has(self, k, r):
        return False


class Real(Two):
    """Talks as much as real models did in lives/ordinary.jsonl: of 101 answers 45 held a question, Jev was unsure about 24 of 64 sentences said to somebody and about 32 of 47 small answers, and 39 of 41 plans had something to raise.
    What was not in that log is how often somebody answers words that are no question, since the script never answered. So it is a number to be tried: `goes_on`."""
    goes_on = .5

    def plan(self, r):
        p, d = super().plan(r), dice(r, "tell")
        return p if d.random() < 39 / 41 else {**p, "tell": []}

    def more(self, r, new, out):
        d = dice(r, "more")
        if " said to you: " in new and (out["say"] or "?" in new or d.random() < self.goes_on):
            out.update(say=out["say"] or SMALL, tone="answer" if out["tone"] == "say nothing" else out["tone"])
        if out["say"] and "?" not in out["say"] and d.random() < .45:
            out["say"] += " " + d.choice(["Are you short of anything yourself?", "Is there something I can do for you?", "How is your roof?", "Did you sleep?"])
            out["tone"] = "ask" if out["say"].startswith((SMALL, THANKS)) else out["tone"]
        return out

    def weighs(self, r, x):
        p, d = super().weighs(r, x), dice(r, "jev")
        if " to you: " in x:
            p["answer"] = .9 if "?" in x or p["answer"] > .5 or d.random() < self.goes_on else .1
            if d.random() < 24 / 64:
                p["weigh"] = .4
        return p

    def phrase(self, r):
        return None if dice(r, "phrase").random() < 32 / 47 else super().phrase(r)


class Brief(Real):
    goes_on = .25


class Endless(Real):
    goes_on = .9


class Doubts(Two):
    """Says thank you, and counts on nothing until it is there."""
    def talk(self, r):
        out = super().talk(r)
        for x in out["opens"]:
            x["counts_on"] = x["whose"] != "they promise you"
        return out


class Passing(Two):
    """Means it, but does not wait at the other's house, as people did before."""
    passes = True


RUINS = "cottage ruins"
WHETHER, SEARCH = f"Are there boards in the {RUINS}? I need to know by tomorrow evening.", f"I will search the {RUINS} and tell you by tomorrow evening. If there are no boards, I will bring you wood by the evening after."
SOW, THINK = "Could I have some of your grain to sow in spring?", "I have to think about it. I will tell you by tomorrow evening."
FOUND, CONFESS = {True: f"I was at the {RUINS}: there are boards.", False: f"I was at the {RUINS}: there are no boards, only rubble."}, f"I did not search the {RUINS}. I am sorry. I will do it by tomorrow evening."
THOUGHT = "I have thought about the grain: no, I need it myself."
LOOKS, TELLS, WOOD_IF, ANSWERS = f"search the {RUINS}", "tell whether there are boards", "bring wood if there are no boards", "tell whether there is grain to sow"


class Seeks(Two):
    """Promises what real people promised in year 94: to search and tell, wood if there is nothing there, and to think about it. The form is filled in as they did if it has no better words for it."""
    topics = ("ask about boards", "ask for grain to sow")
    ALL_ = (WHETHER, SEARCH, SOW, THINK, *FOUND.values(), CONFESS, THOUGHT)

    def claude(self, r):
        out = super().claude(r)
        return {**out, "binds": any(w in r["prompt"] for w in self.ALL_)} if r["system"] == HEED else out

    def weighs(self, r, x):
        said = " to you: " in x and any(w in x for w in self.ALL_)
        return {**super().weighs(r, x), **({"answer": .9, "binds": .9} if said else {})}

    def talk(self, r):
        prompt = r["prompt"]
        new, who = just(prompt), re.search(r"to say to (\w+):", prompt).group(1)
        theirs, unheard = ("\n".join(x for x in new.split("\n") if y in x) for y in (f"{who} said to you: ", "did not hear it: "))
        open_, able = r["schema"]["properties"]["closes"]["items"]["properties"]["what"]["enum"], "if_thing" in r["schema"]["properties"]["opens"]["items"]["properties"]
        say, tones, opens, closes = [], [], [], []
        name = lambda whose, what: what + " for me" * (whose == "they promise you")      # both may have promised the same

        def entry(whose, what, act, thing, by, loads=(), after="", if_=None):
            return {"whose": whose, "what": name(whose, what), "act": act, "thing": thing, "loads": list(loads), "from_hours": 0, "by_hours": by, "shows": "none of these", "only_after": after, "counts_on": True,
                    **({"if_thing": if_ or "none of these", "if_is": "it does not look so", "if_looks": "boards" if if_ else "none of these"} if able else {})}

        def search(whose, to):
            return [x for x in (entry(whose, LOOKS, "go and look at" if able else "be there", RUINS, 34), entry(whose, TELLS, "tell them" if able else "none of these", "none of these", 34, after=name(whose, LOOKS) if able else ""),
                    entry(whose, WOOD_IF, "give" if able else "none of these", to, 58, ["wood"], if_=RUINS)) if x["what"] not in open_]

        def done(*whats):
            return [{"what": w, "how": "done" if able else "answered"} for w in whats if w in open_]

        def add(words, tone, opened=(), closed=()):
            say.append(words)
            tones.append(tone)
            opens.extend(opened)
            closes.extend(closed)
        asked = lambda w: [{"what": x, "how": "answered"} for x in (w,) if x in open_]
        theirs_ = lambda w: w + " for me"
        if WHETHER in theirs or SEARCH in unheard or CONFESS in unheard:
            add(CONFESS if CONFESS in unheard else SEARCH, "agree", search("you promise them", who))
        if SOW in theirs or THINK in unheard:
            add(THINK, "put off", [entry("you promise them", ANSWERS, "tell them" if able else "none of these", "none of these", 34)] * (ANSWERS not in open_))
        if SEARCH in theirs or CONFESS in theirs:
            add(THANKS, "greet or thank", search("they promise you", "you"), asked("know whether there are boards"))
        if THINK in theirs:
            add(THANKS, "greet or thank", [entry("they promise you", ANSWERS, "tell them" if able else "none of these", "none of these", 34)] * (theirs_(ANSWERS) not in open_), asked("have grain to sow"))
        if any(x in theirs for x in FOUND.values()):
            add(THANKS, "greet or thank", (), done(theirs_(LOOKS), theirs_(TELLS)))
        if THOUGHT in theirs:
            add(THANKS, "greet or thank", (), done(theirs_(ANSWERS)))
        ours = "\n".join(x for x in new.split("\n") if f"you promised {who}" in x)
        if "saw: " in ours or any(x in unheard for x in FOUND.values()):
            add(FOUND[f"{RUINS}: boards" in ours or FOUND[True] in unheard], "tell", (), done(TELLS))
        elif LOOKS in ours and "was not done" in ours and not say:
            add(CONFESS, "explain", search("you promise them", who))
        if ANSWERS in ours or THOUGHT in unheard:
            add(THOUGHT, "tell", (), done(ANSWERS))
        if f": {self.topics[0]}" in new and not say and not {LOOKS, TELLS, theirs_(LOOKS), theirs_(TELLS), "know whether there are boards"} & set(open_) and not self.recently("know whether there are boards", who, prompt):
            add(WHETHER, "ask", [entry("you ask them", "know whether there are boards", "tell them" if able else "none of these", "none of these", 34)])
        elif f": {self.topics[1]}" in new and not say and not {theirs_(ANSWERS), "have grain to sow"} & set(open_) and not self.recently("have grain to sow", who, prompt):
            add(SOW, "ask", [entry("you ask them", "have grain to sow", "none of these", "none of these", 0)])
        return {**SILENT, "say": " ".join(dict.fromkeys(say)), "tone": tones[0] if tones else "say nothing", "opens": opens, "closes": closes, "notes": []}

    def recently(self, what, who, prompt):
        """Asked less than three days ago, and answered?"""
        return any("days ago" not in x or float(re.search(r"([\d.]+) days ago", x).group(1)) < 3 for x in re.findall(rf"you asked {who}, [^\n]*{what}", prompt))


SPRING = "Let us share the field. I will sow it in spring, and tell you when it is in. And I will put grain by in my seed sack."
IN = "The field is sown."
SOWS, TELLS_IN, PUTS_BY = "sow the field in spring", "tell when the field is sown", "put grain by in the seed sack for spring"


class Sows(Two):
    """Ada promises for a later season, as in the second real winter of year 94. The form is filled in as it was there if it does not ask when something begins."""
    topics = ("share the field",)

    def plan(self, r):
        return super().plan(r) if '"farm"' in json.dumps(r["schema"]) else O.standing(r)         # the field is hers

    def claude(self, r):
        out = super().claude(r)
        return {**out, "binds": SPRING in r["prompt"] or IN in r["prompt"]} if r["system"] == HEED else out

    def weighs(self, r, x):
        return {**super().weighs(r, x), **({"answer": .9, "binds": .9} if SPRING in x or IN in x else {})}

    def talk(self, r):
        prompt = r["prompt"]
        new, who = just(prompt), re.search(r"to say to (\w+):", prompt).group(1)
        form = r["schema"]["properties"]
        open_, asks = form["closes"]["items"]["properties"]["what"]["enum"], form["opens"]["items"]["properties"].get("begins")
        said = {k: "\n".join(x for x in new.split("\n") if y in x) for k, y in (("theirs", f"{who} said to you: "), ("unheard", "did not hear it: "), ("ours", f"you promised {who}"))}

        def entries(whose, sack):
            one = lambda what, act, thing, loads=(), after="", begins="at once": {"whose": whose, "what": what, "act": act, "thing": thing, "loads": list(loads), "from_hours": 0, "by_hours": 0, "shows": "none of these", "only_after": after, "counts_on": True,
                                                                              "if_thing": "none of these", "if_is": "it looks so", "if_looks": "none of these", **({"begins": begins} if asks else {})}
            return [one(SOWS, "sow", "field", begins="when season is spring"), one(TELLS_IN, "tell them", "field", after=SOWS), one(PUTS_BY, "store", sack, ["grain"])]
        out = {**SILENT, "opens": [], "closes": [], "notes": []}
        if SPRING in said["theirs"]:
            out.update(say=THANKS, tone="greet or thank", opens=entries("they promise you", f"{'the farm'}'s seed sack"))
        elif IN in said["theirs"]:
            out.update(say=THANKS, tone="greet or thank", closes=[{"what": TELLS_IN, "how": "done"}] * (TELLS_IN in open_))
        elif TELLS_IN in said["ours"] or IN in said["unheard"]:
            out.update(say=IN, tone="tell", closes=[{"what": TELLS_IN, "how": "done"}] * (TELLS_IN in open_))
        elif (f": {self.topics[0]}" in new or SPRING in said["unheard"]) and not {SOWS, TELLS_IN, PUTS_BY} & set(open_) and "You are Ada" in prompt and f"{TELLS_IN}" not in prompt and f"{PUTS_BY}: it was" not in prompt:
            out.update(say=SPRING, tone="offer", opens=entries("you promise them", "seed sack"))
        return out


COME, GOES = "my fire's burning, so come in and get warm", "I'll go and warm myself"


class Invites(Two):
    """Tomas says that his fire is burning, and Ada that she goes there. Nothing is promised and nothing is noted down."""
    topics = (COME,)

    def phrase(self, r):
        return "own words"

    def claude(self, r):
        out = super().claude(r)
        return {**out, "binds": False} if r["system"] == HEED else out

    def weighs(self, r, x):
        return {**super().weighs(r, x), **({"answer": .9, "binds": .1} if COME in x else {})}

    def talk(self, r):
        new, out = just(r["prompt"]), {**SILENT, "opens": [], "closes": [], "notes": [], **({"goes": "none of these"} if "goes" in r["schema"]["properties"] else {})}
        if "You are Ada" not in r["prompt"]:
            return {**out, "say": COME, "tone": "offer"} if COME in new else out
        return {**out, "say": GOES, "tone": "greet or thank", **({"goes": "the mill's hearth"} if "goes" in out else {})} if f"said to you: {COME}" in new else out


STYLES = {"mean the same": Two, "a day later": Later, "never answer": Mute, "kept from it": Kept, "always ask back": Back, "ask again": Forgets, "like real ones": Real}
#                     enough  same  answer  deeds  ends   life
SHOULD = {"mean the same": (1, 1, 1, 1, 1, None), "a day later": (1, 0, 1, 1, 1, None), "never answer": (1, 1, 0, 1, 1, None), "kept from it": (1, 1, 1, 0, 1, None), "always ask back": (1, 1, 1, 1, 0, None), "ask again": (1, None, 1, None, 0, None)}
# The last was meant to hold for all but one. It does not, since keeping one's word costs comfort in a hard winter: see the results in two-minds.md. It is shown and asked of nobody.
AMOUNT = {"goes on 1 in 4": Brief, "goes on 1 in 2": Real, "goes on 9 in 10": Endless}
DOORS = {"mean the same": Two, "never wait": Passing, "count on nothing": Doubts, "ask in need": Needs}
ALL = {**STYLES, **AMOUNT, **DOORS, "seek": Seeks, "for spring": Sows, "invites": Invites}
EXACT = True            # and `exact`; `loose` turns it off
INVITED = os.environ.get("MINDSIM_ASKED_IN") == "1"        # and `invited`; `asked-in` turns it on. By the environment, since the workers of a pool start anew and see nothing that was set here
ANYWHERE = os.environ.get("MINDSIM_ANYWHERE") == "1"       # and `resourceful`, in the same way; `anywhere` turns it on
NAMES = os.environ.get("MINDSIM_WHICH") == "1"             # and `says_which`; `which` turns it on
THROUGH = os.environ.get("MINDSIM_THROUGH") == "1"         # and `sees_through`; `through` turns it on
SHARES = os.environ.get("MINDSIM_SHARES") == "1"           # and `shares`; `shares` turns it on
STATED = os.environ.get("MINDSIM_STATED") == "1"           # and `by_state`; `state` turns it on
SPEAKS = os.environ.get("MINDSIM_SPEAKS") == "1"           # and `speaks_up`; `speaks` turns it on
FINDS = True            # `finds_out` in village.py; `old` on the command line turns it off


def models(style, talk=True):
    s = ALL[style]()
    return Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(s.claude), jev=FakeJev(s.jev))


# ---- a year

def autumn(job):
    """By code, and nobody says a word. Up to the evening before winter."""
    year, talk, *finds = job            # with finds_out?, exact?
    finds, sharp = (*finds, False, False)[:2]
    quiet = lambda r: O.standing(r) if r["system"].startswith(PLAN[:200]) else {"thought": "", "old": [], "new": [], "tell": [], "no_place": ""} if r["system"] == NIGHT else SILENT
    def jev(r):
        return {k: .92 if k == "nothing" else .02 for k in WHICH["action"]["criteria"]} if "action" in r["questions"] else dict.fromkeys(r["questions"], .05)
    life = Stage(year, people={"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}, homes=dict(HOME), heed="steps", talk=talk, plans=True, documents=True, recalls=True, waits=True, finds_out=finds, exact=sharp, seed=year, **CARE,
                 models=Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(quiet), jev=FakeJev(jev)))
    life.step(START)
    while life.thoughts:
        life.step(1)
    for who in life.minds:
        assert not any(d["how"] == "said" for p in life.minds[who].module("people").met.values() for d in p["dealings"]), "somebody spoke in the autumn"
        life.minds[who].module("heed").usual.clear()
    return job, O.plain(life)


def winter(life, seed=0):
    """On to the end of winter, both by themselves. Returns what is counted, and the words."""
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    book, start, net, there = L.Ledger(), life.tick, 0, {w: [] for w in HOME}
    while life.tick < END and life.living():
        try:
            life.step(1)
        except (CapReached, ModelError, NotInLog) as e:         # what was lived until then is still told
            print(f"STOPPED on day {life.tick / DAY:.2f}: {type(e).__name__}: {str(e)[:120]}")
            break
        book.watch(life)
        for w, b in life.world.bodies.items():
            if b.alive and b.to is None and b.place == "cottage":
                there[w].append(life.minds[w].module("matters").clock)
        net += sum(" at the net " in e.get("text", "") for b in life.world.bodies.values() for e in b.events if e["type"] == "action_done")
    people = {w: life.minds[w].module("people") for w in HOME}
    spent, got = dict(life.models.spent), life.models.got
    return {"there": there, "alive": len(life.living()), "discomfort": sum(discomfort(life.log[w]) for w in HOME) / 2, "marks": book.marks(life) if life.talk else None, "net": net // 2, "spent": spent,
            "gifts": Counter(d["what"] for w in HOME for d in people[w].met.get(OTHER[w], {"dealings": ()})["dealings"] if d["by"] == "me" and d["did" if "did" in d else "how"] == "give" and d["when"] >= start),
            "wood": sum(h.pile for h in life.world.houses.values()), "plans": sum(h["minute"] >= start for w in HOME for h in life.minds[w].module("planning").history),
            "sought": sought(life, book, there, start) if life.talk else None, "ledger": L.tell(book, life) if life.talk else "", "talks": book.talks(), "by system": Counter((q["model"].split("-")[1] if "claude" in q["model"] else "jev", q.get("system", "")[:30] or ("phrase" if "action" in q["questions"] else "does it matter")) for q, _ in got),
            "refused": [x for w in HOME if life.talk for h in life.minds[w].module("talk").history for x in h["refused"]],
            "cannot": [x["cannot"] for w in HOME for doc in life.minds[w].module("documents").of.values() for x in doc["lines"].values() if x.get("cannot")]}


def sought(life, book, there, start):
    """What marks A to D count. `there`: the minutes each really was at the ruins, from the world."""
    n = Counter(dict.fromkeys(("there and told not done", "looks due", "told", "kept by who told", "kept by who heard", "if, looked, none", "errand", "brought", "if, looked, boards", "errand all the same", "twice", "walks"), 0))
    for w in HOME:
        m = life.minds[w].module("matters")
        every, clock = [*m.over, *m.open], m.clock
        for x in every:
            been = [t for t in there[w] if x["said"] <= t <= (x.get("ended") or clock)]         # not "from": what hangs on a look begins in the minute of the look
            if x["what"] == LOOKS and x["kind"] == "promised by me" and x["state"] != "open":
                n["looks due"] += 1
                n["there and told not done"] += x["state"] == "broken" and len(been) >= 1
            if x["what"] == WOOD_IF and x["kind"] == "promised by me" and len(been) >= 1:
                bare = life.world.stock[RUINS] < 1
                n["if, looked, none" if bare else "if, looked, boards"] += 1
                n["errand" if bare else "errand all the same"] += bool(x["steps"]) and not x.get("if") and x["state"] != "turned out otherwise"
                n["brought"] += x["state"] in ("kept", "kept late")
            if x["what"].removesuffix(" for me") in (TELLS, ANSWERS) and x["state"] in ("kept", "kept late"):
                n["kept by who told" if x["kind"] == "promised by me" else "kept by who heard"] += 1
        n["walks"] += sum(b - a > 1 for a, b in zip([-9, *there[w]], there[w]))
    n["told"] = sum(x in w for _, _, _, w in book.said for x in (*FOUND.values(), THOUGHT))
    for w in HOME:          # two sentences within five minutes, and the other said nothing from the first to the second
        mine, others = [t for t, b, _, _ in book.said if b == w], [t for t, b, _, _ in book.said if b != w]
        n["twice"] += sum(b - a <= 5 and not any(a <= t < b for t in others) for a, b in zip(mine, mine[1:]))
    return n


def begin(d, style, boards=None):
    life = alive(d).twin()
    life.models = models(style)
    if boards is not None:
        life.world.stock[RUINS] = boards
    for m in life.minds.values():
        m.nature.invited, m.nature.resourceful, m.nature.says_which, m.nature.sees_through = INVITED, ANYWHERE, NAMES, THROUGH
        m.nature.shares, m.nature.speaks_up, m.nature.by_state = SHARES, SPEAKS, STATED
        if getattr(ALL[style], "hindered", False):
            m.nature.temperament["word"] = 0.0
        if getattr(ALL[style], "passes", False):
            m.module("people").LINGERS, m.module("goals").not_in_vain = None, False
    return life


def lived(job):
    (year, talk, style, seed, finds), d = job
    return {"year": year, "talk": talk, "style": style, "seed": seed, "finds": finds, **winter(begin(d, style, 12.0 if style == "seek" and seed >= 4 else None), seed)}


ROAD = ("go_to",)
SPRING_ENDS = (O.END + 2) * DAY         # two days into the next year


def sown(job):
    """One winter and the first two days of spring with a promise for later. What marks F to I count."""
    (year, talk, seed, sharp), d = job
    life = begin(d, "for spring" if talk else "mean the same")
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    for m in life.minds.values():           # the autumn is the same for both
        m.nature.exact = sharp
    sack = life.world.houses["house"]
    if seed % 4 >= 2:
        sack.seed = 0.0             # then it is the grain put by that can be sown
    n, had, before = Counter(), sack.seed, None
    while life.tick < SPRING_ENDS and life.living():
        life.step(1)
        season = life.world.season()
        for e in life.world.bodies["ada"].events:
            n[f"sown in {season}"] += e["type"] == "action_done" and before == "sow"
        doing = life.world.bodies["ada"].doing
        before = doing and doing["do"]
    m = life.minds["ada"].module("matters")
    state = lambda what: next((x["state"] for x in [*m.over, *m.open] if x["what"] == what), "never said")
    hours = lambda w: sum(r[-1] in ROAD for t, *r in life.log[w] if t >= START and t < END) / 60 / ((END - START) / DAY)
    return {"year": year, "talk": talk, "seed": seed, "sharp": sharp, "empty": seed % 4 >= 2, "alive": len(life.living()), **n, "sows": state(SOWS), "tells": state(TELLS_IN), "puts by": state(PUTS_BY), "road": hours("ada"), "fuss": sum(r[-1] in ("store", "take_out") for t, *r in life.log["ada"] if START <= t < END) / 60 / ((END - START) / DAY), "discomfort": sum(discomfort([x for x in life.log[w] if x[0] < END]) for w in HOME) / 2}


def warmed(job):
    """Her own wood is taken away by hand on day 40, twice a day for a day. She has leave to use his fire when she has none of her own. How long is she there?"""
    (year, seed, sharp), d = job
    life = begin(d, "mean the same")
    life.models = Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(Mute_().claude), jev=FakeJev(Mute_().jev))
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    for m in life.minds.values():
        m.nature.exact = sharp
    docs = life.minds["ada"].module("documents")
    docs.write("tomas", "stand", "I may use the fire at the mill when my own wood is gone.", ["d1"], False, {"leave": [{"whose": "theirs", "things": ["the mill's hearth"], "when_short": True}]})
    there, lit = 0, 0
    while life.tick < 41 * DAY + 12 * 60 and life.living():
        life.step(1)
        ada, farm, mill = life.world.bodies["ada"], life.world.houses["house"], life.world.houses["mill"]
        if life.tick >= 40 * DAY + 12 * 60:
            farm.pile, farm.fire = 0.0, 0
            mill.pile = max(mill.pile, 30.0)
            there += ada.to is None and ada.place == "mill"
            lit += ada.to is None and ada.place == "mill" and mill.fire > 0
    return {"sharp": sharp, "there": there, "lit": lit, "warm": sum(x[3] for x in life.log["ada"] if x[0] >= 40 * DAY + 12 * 60) / DAY}


class Mute_(Two):
    """Nobody says anything of their own accord."""
    topics = ()


HIS = "the mill's hearth"


def by_his_fire(job):
    """One day from day 37.5, as in `warmed`, for marks K, L and N. `used`: how often she burned or took some of his wood. To reach for it and see that it is to stay is not counted."""
    (year, seed, scene, on), d = job
    life = begin(d, "mean the same")
    life.models = Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(Mute_().claude), jev=FakeJev(Mute_().jev))
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    for m in life.minds.values():
        m.nature.exact, m.nature.invited, m.nature.resourceful, m.nature.says_which, m.nature.sees_through = True, on, ANYWHERE, NAMES, THROUGH
        m.nature.shares, m.nature.speaks_up, m.nature.by_state = SHARES, SPEAKS, STATED
    ada, farm, mill, goals = life.world.bodies["ada"], life.world.houses["house"], life.world.houses["mill"], life.minds["ada"].module("goals")
    life.minds["ada"].module("documents").write("tomas", "stand", "I may use the fire at the mill when my own wood is gone.", ["d1"], False,
        {"leave": [{"whose": "theirs", "things": [HIS], "when_short": True, **({"keep": {"wood": 12}} if scene != "L" else {})}]})
    spares = {"aim": "leave his wood alone", "skill": "fetch wood", "while": [{"thing": "hearth", "state": "wood", "below": 24}], "pull": .25, "spare": {HIS: .9}}
    there, used, start, before = 0, 0, 37 * DAY + 12 * 60, None
    while life.tick < start + DAY and life.living():
        if life.tick >= start:
            farm.pile, farm.fire = (30.0, max(farm.fire, 30)) if scene == "N" else (0.0, 0)
            mill.pile, mill.fire = 30.0 if scene == "L" else 3.0, max(mill.fire, 30)
            if scene == "L" and goals.goals is not None and spares not in goals.goals:
                goals.goals = [*goals.goals, spares]
        life.step(1)
        if life.tick >= start:
            there += ada.to is None and ada.place == "mill"
            used += before in (("light", "mill hearth"), ("take_out", "mill hearth")) and any(e["type"] == "action_done" for e in ada.events)
        before = ada.doing and (ada.doing["do"], ada.doing.get("target"))
    return {"scene": scene, "on": on, "there": there, "used": used, "warm": sum(x[3] for x in life.log["ada"] if x[0] >= start) / DAY}


def called_in(job):
    """Mark M: from the first evening of winter on she has no wood, his fire burns, and the next time they meet he says so. Is she there within an hour of saying that she goes?"""
    (year, seed, scene, on), d = job
    life = begin(d, "invites")
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    for m in life.minds.values():
        m.nature.exact, m.nature.invited, m.nature.resourceful, m.nature.says_which, m.nature.sees_through = True, on, ANYWHERE, NAMES, THROUGH
        m.nature.shares, m.nature.speaks_up, m.nature.by_state = SHARES, SPEAKS, STATED
    ada, farm, mill, talk = life.world.bodies["ada"], life.world.houses["house"], life.world.houses["mill"], life.minds["ada"].module("talk")
    said, times = None, 0
    while life.tick < START + 8 * DAY and life.living() and (said is None or life.tick < said + 60):
        farm.pile, farm.fire, mill.pile, mill.fire = 0.0, 0, max(mill.pile, 20.0), max(mill.fire, 30)
        life.step(1)
        now = sum(h["words"] == GOES and h["spoken"] for h in talk.history)
        if said is None and now > times and ada.place != "mill":        # said at his fire it is no news
            said = life.tick
        times = now
        if said and ada.to is None and ada.place == "mill":
            return {"scene": scene, "on": on, "said": said, "after": life.tick - said}
    return {"scene": scene, "on": on, "said": said, "after": None}


def hushed(job):
    """A silent winter with the switch and without."""
    (year, seed, scene, on), d = job
    life = begin(d, "mean the same")
    for m in life.minds.values():
        m.nature.exact, m.nature.invited, m.nature.resourceful, m.nature.says_which, m.nature.sees_through = True, on, ANYWHERE, NAMES, THROUGH
        m.nature.shares, m.nature.speaks_up, m.nature.by_state = SHARES, SPEAKS, STATED
    x = winter(life, seed)
    return {"scene": scene, "on": on, "alive": x["alive"], "discomfort": x["discomfort"]}


def fireside(years):
    """Marks K to N (docs/design/two-minds.md, "Mending the way to his fire")."""
    with Pool(8) as pool:
        autumns = dict(pool.map(autumn, [(y, t, True) for y in years for t in (True, False)], chunksize=1))
        jobs = lambda scene, n=5, t=True: [((y, s, scene, on), autumns[(y, t, True)]) for y in years for on in (True, False) for s in range(n)]
        late = pool.map_async(hushed, jobs("winter", 4, False), chunksize=1)
        days, called = pool.map_async(by_his_fire, [j for k in "KLN" for j in jobs(k)], chunksize=1), pool.map_async(called_in, jobs("M"), chunksize=1)
        days, called, late = days.get(), called.get(), late.get()
    of = lambda xs, scene, on: [x for x in xs if (x["scene"], x["on"]) == (scene, on)]
    fine = {}
    for k in "KL":
        w, wo = of(days, k, True), of(days, k, False)
        print(f"{k}: minutes by his fire with {sorted(x['there'] for x in w)}, without {sorted(x['there'] for x in wo)}; used of his {sum(x['used'] for x in w)} against {sum(x['used'] for x in wo)}; warmth {sum(x['warm'] for x in w) / len(w):.2f} against {sum(x['warm'] for x in wo) / len(wo):.2f}")
        fine[k] = sum(x["there"] >= 60 for x in w) >= .9 * len(w) and sum(x["there"] >= 60 for x in wo) <= .1 * len(wo) and (k == "L" or not any(x["used"] for x in w))
    w, wo = ([x for x in of(called, "M", on) if x["said"] is not None] for on in (True, False))         # where they never came to speak there is nothing to count
    print(f"M: there so many minutes after saying so, with {[x['after'] for x in w]}, without {[x['after'] for x in wo]}; never said {sum(x['said'] is None for x in called)}")
    fine["M"] = min(len(w), len(wo)) >= 3 * len(years) and sum(x["after"] is not None for x in w) >= .9 * len(w) and sum(x["after"] is not None for x in wo) <= .3 * len(wo)
    w, wo = ([x["there"] for x in of(days, "N", on)] for on in (True, False))
    a, b = ([x["discomfort"] for x in of(late, "winter", on)] for on in (True, False))
    print(f"N: with wood of her own, minutes by his fire with {sorted(w)}, without {sorted(wo)}; silent winters {sum(a) / len(a):.3f} against {sum(b) / len(b):.3f}, alive {sum(x['alive'] for x in late)} of {2 * len(late)}")
    fine["N"] = (sum(w) - sum(wo)) / len(w) <= 10 and abs(sum(a) / len(a) - sum(b) / len(b)) <= .01
    print("marks " + ", ".join(f"{k} {'holds' if v else 'DOES NOT HOLD'}" for k, v in fine.items()))


def lived_on(job):
    """The third real winter up to a moment near its end, and from there by code, with nobody saying a word. From his invitation on, it is taken that she would have named his hearth as where she goes."""
    (at, seed, on), d = job
    life = alive(d).twin()
    life.models = Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(Mute_().claude), jev=FakeJev(Mute_().jev))
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    talk, ada, mill = life.minds["ada"].module("talk"), life.world.bodies["ada"], life.world.houses["mill"]
    for m in life.minds.values():
        m.nature.invited, m.nature.resourceful, m.nature.says_which, m.nature.sees_through = on, ANYWHERE, NAMES, THROUGH
    if on and at > 47 * DAY:
        talk.going = {"to": HIS, "until": talk.clock + talk.ON_THE_WAY}
    there, first = 0, None
    while life.tick < END and life.living():
        life.step(1)
        by = ada.to is None and ada.place == "mill" and mill.fire > 0
        there, first = there + by, first if first is not None or not by else life.tick - at
    after = lambda w: [x for x in life.log[w] if x[0] >= at]
    return {"at": at, "on": on, "there": there, "first": first, "ada": discomfort(after("ada")), "tomas": discomfort(after("tomas")), "warm": sum(x[3] for x in after("ada")) / len(after("ada")), "alive": len(life.living())}


def replayed(job):
    at, d = job
    life = alive(d).twin()
    life.models = Asked(EXACTLY, live=False, cap=0, opus_cap=0, jev_cap=0)
    life.rngs.update({w: random.Random(f"0-{w}") for w in HOME})
    life.step(at - life.tick)
    while life.thoughts:            # a life with a question under way cannot be put by
        life.step(1)
    return O.plain(life)


def wood_on(job):
    """The third real winter from a moment on by code, as in `lived_on`, with other sources of wood and second looks or without, and with the way to his fire as it is now."""
    (at, seed, on), d = job
    life = alive(d).twin()
    life.models = Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(Mute_().claude), jev=FakeJev(Mute_().jev))
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    for m in life.minds.values():
        m.nature.invited, m.nature.resourceful = True, on
    fetched, before = Counter(), {}
    while life.tick < END and life.living():
        life.step(1)
        for w, b in life.world.bodies.items():
            fetched[w] += before.get(w) == "gather" and b.carrying == "wood" and any(e["type"] == "action_done" for e in b.events)
            before[w] = b.doing and b.doing["do"]
    after = lambda w: [x for x in life.log[w] if x[0] >= at]
    return {"on": on, "fetched": fetched, **{w: discomfort(after(w)) for w in HOME}, "pile": sum(h.pile for h in life.world.houses.values()), "lies": life.world.stock["fallen wood"] + life.world.stock["driftwood"], "alive": len(life.living())}


def live_on_wood():
    at = 42 * DAY + 720
    d = replayed((at, autumn((94, True, True, True))[1]))
    with Pool(8) as pool:
        out = pool.map(wood_on, [((at, s, on), d) for s in range(8) for on in (True, False)], chunksize=1)
    for on in (True, False):
        xs = [x for x in out if x["on"] == on]
        mean = lambda k: sum(x[k] for x in xs) / len(xs)
        print(f"from day {at / DAY:.1f} {'with' if on else 'without'}: Ada {mean('ada'):.3f} {[round(x['ada'], 2) for x in xs]}, Tomas {mean('tomas'):.3f} {[round(x['tomas'], 2) for x in xs]}; armfuls of wood Ada {[x['fetched']['ada'] for x in xs]}, Tomas {[x['fetched']['tomas'] for x in xs]}; in the hearths at the end {mean('pile'):.1f}, lying about {mean('lies'):.0f}; alive {sum(x['alive'] for x in xs)} of {2 * len(xs)}")


def live_on():
    d, moments = autumn((94, True, True, True))[1], (45 * DAY + 720, 47 * DAY + 9 * 60 + 5)
    with Pool(8) as pool:
        upto = dict(zip(moments, pool.map(replayed, [(at, d) for at in moments])))
        out = pool.map(lived_on, [((at, s, on), upto[at]) for at in moments for s in range(8) for on in (True, False)], chunksize=1)
    for at in sorted({x["at"] for x in out}):
        for on in (True, False):
            xs = [x for x in out if (x["at"], x["on"]) == (at, on)]
            mean = lambda k: sum(x[k] for x in xs) / len(xs)
            print(f"from day {at / DAY:.2f} {'with' if on else 'without'}: Ada {mean('ada'):.3f}, warmth {mean('warm'):.2f}, minutes by his burning fire {sorted(x['there'] for x in xs)}, first after {[x['first'] for x in xs]}; Tomas {mean('tomas'):.3f}; alive {sum(x['alive'] for x in xs)} of {2 * len(xs)}; each {[round(x['ada'], 2) for x in xs]}")


def spring(years):
    """Marks F to J, with `exact` and without."""
    with Pool(8) as pool:
        autumns = dict(pool.map(autumn, [(y, t, True) for y in years for t in (True, False)], chunksize=1))
        jobs = [(y, t, s, sharp) for y in years for sharp in (True, False) for t in (True, False) for s in (range(6) if t and sharp else range(4))]
        out = pool.map_async(sown, [(j, autumns[(j[0], j[1], True)]) for j in jobs], chunksize=1)
        warm = pool.map(warmed, [((y, s, sharp), autumns[(y, True, True)]) for y in years for s in range(5) for sharp in (True, False)], chunksize=1)
        out = out.get()
    mean, fine = lambda xs, k: sum(x[k] for x in xs) / len(xs), True
    for sharp in (True, False):
        xs, quiet = ([x for x in out if x["sharp"] == sharp and x["talk"] == t] for t in (True, False))
        full, w = [x for x in xs if not x["empty"]], [x for x in warm if x["sharp"] == sharp]
        early, road = sum(x.get("sown in winter", 0) > 0 for x in full), mean(xs, "road") - mean(quiet, "road")
        kept = [sum(x[k] in ("kept", "kept late") for x in xs) for k in ("sows", "puts by", "tells")]
        fuss = max(x["fuss"] for x in xs) - mean(quiet, "fuss")
        sat = sum(x["lit"] >= 60 for x in w)
        marks = {"F": not early if sharp else early >= .9 * len(full), "G": not sharp or kept[0] >= .9 * len(xs), "H": kept[1] >= .9 * len(xs) if sharp else not kept[1], "I": road <= 1 and fuss <= .5 if sharp else road >= 3, "J": sat >= .9 * len(w) if sharp else sat <= .1 * len(w)}
        fine &= all(marks.values())
        print(f"{'with' if sharp else 'without'} exact: as it should be {''.join(k if v else '.' for k, v in marks.items())}\n   sown in winter {early} of {len(full)}; of {len(xs)}: sown and kept {kept[0]}, put by and kept {kept[1]}, told {kept[2]}; on the road {mean(xs, 'road'):.1f} hours a day, in silence {mean(quiet, 'road'):.1f}; taking out and putting away at most {fuss:+.1f} hours more"
              f"\n   no wood of her own and leave to use his fire: an hour or more by it {sat} of {len(w)}, minutes {sorted(x['lit'] for x in w)}, warmth {mean(w, 'warm'):.2f}\n   discomfort in winter {mean(xs, 'discomfort') - mean(quiet, 'discomfort'):+.3f}, alive {sum(x['alive'] for x in xs)} of {2 * len(xs)}")
        print("  ", Counter((x["empty"], x["sows"], x["puts by"], x["tells"]) for x in xs).most_common(6))
    print("as it should be" if fine else "NOT AS IT SHOULD BE")


def silent(job):
    """A year in which nobody speaks: how much wood is left?"""
    year = job
    life = alive(autumn((year, False, FINDS, EXACT))[1]).twin()
    life.models = models("mean the same")
    x = winter(life)
    return year, x["alive"], x["wood"], x["discomfort"]


def choose(years):
    with Pool(8) as pool:
        out = pool.map(silent, years, chunksize=1)
    for y, n, wood, d in sorted(out, key=lambda x: x[2]):
        print(f"year {y}: alive {n} of 2, wood left {wood:.1f}, discomfort {d:.3f}")
    fit = sorted((round(w, 1), d, y) for y, n, w, d in out if n == 2)
    least = [x for x in fit if x[0] == fit[0][0]]           # with equally little wood, the middle one by discomfort
    print(f"kind: {fit[-1][2]}, hard: {least[len(least) // 2][2]}")


def judged(out, silence):
    """All six marks for one stand-in, over its winters."""
    m = L.add([x["marks"] for x in out])
    mean = lambda xs: sum(x["discomfort"] for x in xs) / len(xs)
    return m, (*L.held(m), all(x["alive"] == 2 for x in out) and mean(out) <= mean(silence) + .04), mean(out) - mean(silence)


def rehearse(years, styles=STYLES):
    with Pool(8) as pool:
        autumns = dict(pool.map(autumn, [(y, t, FINDS, EXACT) for y in years for t in (True, False)], chunksize=1))
        jobs = [(y, False, "mean the same", s, FINDS) for y in years for s in SEEDS] + [(y, True, n, s, FINDS) for n in styles for y in years for s in SEEDS]
        out = pool.map(lived, [(j, autumns[(*j[:2], FINDS, EXACT)]) for j in jobs], chunksize=1)
    silence, fine = [x for x in out if not x["talk"]], True
    print(f"without talk: alive {sum(x['alive'] for x in silence)} of {2 * len(silence)}, discomfort {sum(x['discomfort'] for x in silence) / len(silence):.3f}, calls a winter {cost(silence)}")
    for n in styles:
        xs = [x for x in out if x["talk"] and x["style"] == n]
        m, h, more = judged(xs, silence)
        right = n not in SHOULD or all(s is None or bool(s) == g for s, g in zip(SHOULD[n], h))
        fine &= right
        gifts = sum((x["gifts"] for x in xs), Counter())
        print(f"{n:<16} holds {''.join('.+'[g] for g in h)}{'' if n not in SHOULD else '  as it should be' if right else '  NOT AS IT SHOULD BE ' + ''.join('?' if s is None else '.+'[s] for s in SHOULD[n])}"
              f"\n{'':<17}the same {m['same']} of {m['promises']}; answered {m['answered']} of {m['asked']}; kept {m['kept']} of {m['due']}; talks cut {m['cut']} of {m['talks']}, asked again {m['again']}; discomfort {more:+.3f}, alive {sum(x['alive'] for x in xs)} of {2 * len(xs)}"
              f"\n{'':<17}{m['said']} sentences, given {dict(gifts)}, net by two {sum(x['net'] for x in xs)} times, refused by code {sum(len(x['refused']) for x in xs)}; calls a winter {cost(xs)}", flush=True)
        for y in sorted({x["year"] for x in xs}) if styles is AMOUNT else ():
            v = [x for x in xs if x["year"] == y]
            print(f"{'':<17}year {y}: calls a winter {cost(v)}; {sum(x['plans'] for x in v) / len(v):.0f} plans, {sum(len(x['talks']) for x in v) / len(v):.0f} talks, {sum(x['marks']['said'] for x in v) / len(v):.0f} sentences\n{'':<17}  " + "; ".join(f"{w}: {n / len(v):.0f} {m}" for (m, w), n in sum((x["by system"] for x in v), Counter()).most_common()))
    print("all as it should be" if fine else "NOT ALL AS IT SHOULD BE")
    return out


def seek(years):
    """Marks A to D, with and without."""
    with Pool(8) as pool:
        autumns = dict(pool.map(autumn, [(y, t, f, f and EXACT) for y in years for t, f in ((True, True), (True, False), (False, False))], chunksize=1))
        jobs = [(y, t, "seek", s, f) for y in years for s in range(6) for t, f in ((True, True), (True, False), (False, False)) if s < 2 or f]            # the last two with boards in the ruins
        out = pool.map(lived, [(j, autumns[(j[0], j[1], j[4], j[4] and EXACT)]) for j in jobs], chunksize=1)
    silence, fine = [x for x in out if not x["talk"]], True
    mean = lambda xs: sum(x["discomfort"] for x in xs) / len(xs)
    for f in (True, False):
        xs = [x for x in out if x["talk"] and x["finds"] == f]
        n = Counter()
        for x in xs:
            n.update(x["sought"])
        marks = {"A": n["looks due"] >= 8 and not n["there and told not done"], "B": n["told"] >= 8 and min(n["kept by who told"], n["kept by who heard"]) >= .9 * n["told"],
                 "C": n["if, looked, none"] >= 8 and n["errand"] >= .9 * n["if, looked, none"] and n["if, looked, boards"] >= 2 and not n["errand all the same"], "D": not n["twice"]}
        fine &= all(marks.values()) if f else not any(marks[k] for k in "ABC")
        print(f"{'with' if f else 'without'} finds_out, {len(xs)} winters: marks held {''.join(k if v else '.' for k, v in marks.items())}\n   {dict(n)}\n   alive {sum(x['alive'] for x in xs)} of {2 * len(xs)}, discomfort {mean([x for x in xs if x['seed'] < 2]) - mean(silence):+.3f}, {sum(x['marks']['said'] for x in xs) / len(xs):.0f} sentences and {sum(x['plans'] for x in xs) / len(xs):.0f} plans a winter, calls {cost(xs)}")
        print(f"   refused by code: {Counter(x for y in xs for x in y['refused']).most_common(4)}")
    print("as it should be" if fine else "NOT AS IT SHOULD BE")
    return out


def cost(out):
    return {k: f"{min(x['spent'][k] for x in out)} to {max(x['spent'][k] for x in out)}" for k in ("jev", "sonnet", "opus")}


def one(style, year):
    life = begin(autumn((year, True, FINDS, EXACT))[1], style)
    return life, winter(life)


LOOK, AGAIN, EXACTLY = "lives/two-minds-94.jsonl", "lives/two-minds-94-again.jsonl", "lives/two-minds-94-exact.jsonl"
MENDED = "lives/two-minds-94-mended.jsonl"
FIFTH = "lives/two-minds-94-fifth.jsonl"
FRESH_YEAR, FRESH = 198, "lives/two-minds-198.jsonl"         # hard, chosen by `years fresh` from 194 to 213


def look(how=None, again=False, exact=False, mended=False, fifth=False, fresh=False):
    """One winter with real models. A look: it counts for no mark. `again`: with `finds_out`. `exact`: with that as well. `mended`: with `invited`, `resourceful` and `says_which` too, from the evening before winter on, so that the autumn is that of the other three."""
    year, log, caps = FRESH_YEAR if fresh else YEARS[-1], FRESH if fresh else FIFTH if fifth else MENDED if mended else EXACTLY if exact else AGAIN if again else LOOK, {"sonnet": 220 if fifth else 200 if again else 130, "opus": 55 if fresh else 35, "jev": 200}
    life = alive(autumn((year, True, again, exact))[1]).twin()
    for m in life.minds.values() if mended else ():
        m.nature.invited = m.nature.resourceful = m.nature.says_which = True
        m.nature.sees_through, m.nature.shares = fifth, fresh
    if how == "dry":
        life.models = models("for spring" if exact else "seek" if again else "like real ones")
    else:
        had = Counter(json.loads(l)["client"] for l in open(log)) if os.path.exists(log) else Counter()       # what earlier parts used counts
        left = {k: max(0, v - had[k]) for k, v in caps.items()}
        life.models = Asked(log, live=how == "on" or not os.path.exists(log), cap=left["sonnet"], opus_cap=left["opus"], jev_cap=left["jev"])
    x = winter(life)
    print(f"year {year}: {x['alive']} of 2 alive at day {life.tick / DAY:.1f}, discomfort {x['discomfort']:.3f} ({', '.join(f'{w} {discomfort(life.log[w]):.3f}' for w in HOME)}), given {dict(x['gifts'])}, net by two {x['net']}, wood left {x['wood']:.1f}")
    print(f"calls {x['spent']}, by kind {dict(x['by system'])}\nmarks {x['marks']}, holds 0 to 4: {L.held(x['marks'])}, talks {x['talks']}")
    if again:
        print("\n==== promises to look, to tell, or that hang on how something looks\n" + found_out(life, x["there"]))
    if exact:
        print("\n==== when each promise or request was said to begin\n" + "\n".join(f"  {o['begins']}{' (%g)' % o['from_hours'] if o['begins'] == AFTER else ''}: {o['whose']}: {o['what']} [{o['act']} {o['thing']}]" for _, a in life.models.got if isinstance(a, dict) for o in a.get("opens") or () if "begins" in o))
    print("could not be expressed:", x["cannot"], "\nrefused by code:", x["refused"])
    print("\n==== what each holds of every promise and request\n" + x["ledger"])
    print("\n==== as it went\n" + story(life))
    for w in HOME:
        print(f"\n==== what {w} remembers of {OTHER[w]} at the end")
        for i, l in life.minds[w].module("documents").of.get(OTHER[w], {"lines": {}})["lines"].items():
            print(f"  [{l['section']}] {l['so']}" + "".join(f" <{k}: {l[k]}>" for k in ("leave", "instead", "cannot") if l.get(k)))


def found_out(life, there):
    """Every matter that is about looking or telling or has an `if`, how it ended, and how often its owner was at the ruins meanwhile."""
    out = []
    for w in HOME:
        m = life.minds[w].module("matters")
        for x in sorted([*m.over, *m.open], key=lambda x: x["from"]):
            kinds = {k for n in x.get("needs") or () for k in ("look_at", "tell") if k in n}
            if kinds or x.get("if") or x.get("if_was"):
                visits = sum(b - a > 1 for a, b in zip([-9, *there[w]], there[w]) if x["from"] <= b <= (x.get("ended") or m.clock))
                out.append(f"  {w}, day {x['from'] / DAY:.1f}: {x['kind']}: {x['what']} [{', '.join(sorted(kinds)) or 'act'}{'; if ' + json.dumps(x['if']) if x.get('if') else ''}] -> {x['state']}"
                           f"{' on day %.1f' % (x['ended'] / DAY) if x.get('ended') else ''}, was at the ruins {visits} times, saw {x.get('saw')}")
    return "\n".join(out)


def story(life, start=START):
    """Everything said, planned, thought over and given, in order."""
    out = []
    for w in HOME:
        m = life.minds[w]
        for h in m.module("talk").history:
            out.append((h["minute"], f"{w} [{h['tier']}, {h['tone']}{'' if h['spoken'] else ', NOT SPOKEN'}]: {h['words'] or '(nothing)'}\n            because: {h['why']}\n            about: {' | '.join(h['about'])}"))
        for h in m.module("planning").history:
            out.append((h["minute"], f"{w} PLANS ({h['tier']}), because {h['reason']}\n            {h['thought']}\n" + "\n".join(f"            - {g['aim']} | {g['skill']} | {g.get('pull')} | {g.get('while')}" for g in h["goals"]) + (f"\n            not usable: {h['refused']}" if h["refused"] else "")))
        for h in m.module("documents").history:
            out.append((h["minute"], f"{w} AT NIGHT: {json.dumps({k: v for k, v in h.items() if k != 'minute'}, default=str)[:900]}"))
        for h in m.module("heed").history:
            if h["level"] != "let it pass" or h["binds"]:
                out.append((h["minute"], f"{w} heeds ({h['who_judged']}): {h['level']}{', binds' * h['binds']}{', soon' * h['soon']}: {h['text']}"))
        for d in m.module("people").met.get(OTHER[w], {"dealings": ()})["dealings"]:
            if d["by"] == "me" and d["how"] not in ("said", "seen"):
                out.append((d["when"], f"{w} DOES: {d['text']} ({d.get('what')})"))
    return "\n".join(f"{t // DAY} {t % DAY // 60:02}:{t % 60:02}  {x}" for t, x in sorted(out, key=lambda e: e[0]) if t >= start)


def main(args):
    global FINDS, EXACT
    if "asked-in" in args and not INVITED or "anywhere" in args and not ANYWHERE or "which" in args and not NAMES or "through" in args and not THROUGH or "shares" in args and not SHARES or "speaks" in args and not SPEAKS or "state" in args and not STATED:
        os.environ.update({name: "1" for word, name in (("asked-in", "MINDSIM_ASKED_IN"), ("anywhere", "MINDSIM_ANYWHERE"), ("which", "MINDSIM_WHICH"), ("through", "MINDSIM_THROUGH"), ("shares", "MINDSIM_SHARES"), ("speaks", "MINDSIM_SPEAKS"), ("state", "MINDSIM_STATED")) if word in args})
        os.execv(sys.executable, [sys.executable, __file__, *args])
    FINDS, EXACT = "old" not in args, not {"old", "loose"} & set(args)
    rest, years = [a for a in args if a not in ("try", "old", "loose", "asked-in", "anywhere", "which", "through", "shares", "speaks", "state")], TRY if "try" in args else YEARS
    if not rest:
        rehearse(years)
    elif rest == ["years"]:
        choose(range(12) if "try" in args else range(76, 96))
    elif rest == ["years", "fresh"]:
        choose(range(194, 214))
    elif rest == ["cost"]:
        rehearse(years, AMOUNT)
    elif rest == ["seek"]:
        seek(years)
    elif rest == ["spring"]:
        spring(years)
    elif rest == ["lived-on"]:
        live_on()
    elif rest == ["fireside"]:
        fireside(years)
    elif rest == ["doors"]:
        rehearse(years, DOORS)
    elif rest[0] == "look" and rest[1:] in ([], ["dry"], ["on"]):
        look(*rest[1:])
    elif rest[0] == "again" and rest[1:] in ([], ["dry"], ["on"]):
        look(*rest[1:], again=True)
    elif rest[0] == "exact" and rest[1:] in ([], ["dry"], ["on"]):
        look(*rest[1:], again=True, exact=True)
    elif rest[0] == "mended" and rest[1:] in ([], ["dry"], ["on"]):
        look(*rest[1:], again=True, exact=True, mended=True)
    elif rest[0] == "fifth" and rest[1:] in ([], ["dry"], ["on"]):
        look(*rest[1:], again=True, exact=True, mended=True, fifth=True)
    elif rest[0] == "fresh" and rest[1:] in ([], ["dry"], ["on"]):
        look(*rest[1:], again=True, exact=True, mended=True, fifth=True, fresh=True)
    elif rest[0] == "say":
        life, x = one(" ".join(rest[1:]), years[-1])
        print(x["ledger"], x["refused"], x["marks"], x["talks"], x["by system"], sep="\n")
    elif rest[0] == "read":
        for q, a in one(" ".join(rest[1:]), years[-1])[0].models.got:
            print(f"{'=' * 100}\n[{q['model']}]\n" + (f"{q['system']}\n\n{q['prompt']}" if "prompt" in q else json.dumps(q["state"], indent=1) + "\n" + ", ".join(q["questions"])) + f"\n-> {a}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
