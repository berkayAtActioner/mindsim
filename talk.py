"""Talk: what one says to somebody, and what words between two people commit them to.

    code    keeps what there is to say to each person until they are in the same place, and ends a talk that goes on too long
    Jev     picks a set phrase where a greeting or thanks is all that is due
    Sonnet  writes one utterance for one person, from only what that person knows, and says what the words on both sides mean
    Opus    the same, when something between the two was broken or taken

What there is to say comes from heed.py (what others said and did, promises that ended), from the planner (`to_raise`), and from
questions one left open. What words mean becomes open matters (people.py): code checks each before it counts, works out the
steps for keeping one's own word, and lets one's own words bind only once they were heard. Nothing here knows which world it is in.
docs/design/neighbours.md says why.

Published: state["speech"], state["understood"], and state["stay"]: in the middle of a talk one does not walk off, unless a need is urgent.

Not in MODULES: pass it as an extra, together with people.py and heed.py (`Village(plans=True, heed="steps", talk=True)`).
"""
import agreed
from describe import describe
from goals import halved, skills_of, tell_lack
from mind import PERSON, Module, minutes_to
from models import claude_request, jev_request
from people import how_long_ago, names, tell_been, tell_kept_from, tell_matter, tell_people, tell_when, told_of

PHRASES = {"greet": "Good day.", "thank": "Thank you.", "no harm": "No harm done.", "nothing": "", "own words": None}
WHICH = {"action": {
    "type": "choice",
    "instructions": "Something small calls for a word from the person who is called `you` in the facts. What do they say?",
    "criteria": {"greet": "A greeting is returned, and that is all.", "thank": "Thanks for something given or done, and that is all.",
                 "no harm": "The other said sorry for a trifle.", "nothing": "Nothing needs to be said, or it has been said already.",
                 "own words": "Anything else: a question to answer, a yes or a no, a request, an offer, something that wants an explanation."}}}
KINDS = {"they promise you": "promised me", "you promise them": "promised by me", "they asked and you leave it open": "asked me", "you ask them": "asked by me"}
ENDS = {"taken back": "taken back", "answered": "answered", "said anew": "said anew"}
TONES = ["greet or thank", "answer", "ask", "agree", "refuse", "put off", "offer", "take back", "blame", "explain", "tell", "say nothing"]
BE_THERE, NONE = "be there", "none of these"
LOOK_AT, TELL = "go and look at", "tell them"

SYSTEM = """You speak for one person in some world. You get what this person knows and nothing else. Say what they would say now to the one who stands before them, and what the words between the two commit them to.

What to say:
- One or two short sentences, spoken aloud, in plain words. Leave `say` empty if silence is better: not everything wants an answer, and a talk may end.
- Speak from what this person is, holds to, needs and is out to do. It is their life and not yours: they may refuse, bargain, ask for something in return, be short with somebody, or say that something was not right.
- A yes costs hours. Look at what they already have to do and at how they are before they promise anything, and do not promise what they cannot do. "No" and "not now" are good answers. If they need to think first, let them say so.
- What was between the two counts: who gave what, who kept their word and who did not.
- Never let them say things as facts that are not given here. If they do not know, they do not know, or they ask. What somebody did not answer, they did not agree to. What somebody says they did or what befell them is not yet so. Look at what this person has seen: does it fit? If it does not, they may say so, ask, or keep their doubt to themselves, but they do not thank for it or count it.
- A definite promise is better than "something": say what, or say nothing of it.

What it means:
- `opens`: what is left to be done after these words, on either side. The other's words: a promise to you, or a question or request that you leave open for now (not one that you answer here). Your own words in `say`: a promise, or \
something you ask of them that is not over in a minute. Only what was really said. Empty for greetings, news, thanks and small talk, and for an offer that you turn down.
  `what`: in a few words, without names, as in "bring some fish". `act`, `thing` and `loads` say how one could see that it was done: "bring me fish" is give, you, food. "meet me at the bridge" is be there, bridge. Use "none of these" if no act fits.
  `thing` is what it is done to, by the name that this person uses for it. For something given it is the one who gets it, and "you" is the person you speak for. `loads`: what must be carried for it, any of these; empty if nothing.
  `only_after`: for a promise on a condition, on either side ("bring me wood and I will catch you a fish", "fish first, then you get wood"). The condition is an entry of its own: what you ask of them, what you promise, or a matter that is open already. \
Put the `what` of that entry here, word for word. The promise then counts only once that is done, and falls away if it is not. Empty if there is no condition. If it hangs on something else, such as the weather, say so in `what` and use "none of these" for `act`.
  `counts_on`: only for a promise of the other's: true if this person will now arrange things as if it will be done, false if they will go on as if it had not been said until they see it. It is what they think, and need not be what they say aloud. True for all other entries.
  `from_hours` and `by_hours`: counted from now; 0 for from_hours means at once, and 0 for by_hours means that no time was said. `shows`: an amount that will have gone up once it is done, if there is one.
- `closes`: which of the matters open between the two these words end: taken back by the one who promised it, answered, or said anew, which is for a promise that you now replace with a more exact one."""


NOTES = """

- `notes`: what must be written down at once in what this person remembers of the other, because it holds from now on and is no single promise with a term: something allowed, refused, agreed for good, or taken back ("stand"), or a question they mean to come back to ("open"). \
`so`: one plain sentence that makes sense by itself in a month, with every limit that was named. `ends`: the lines there, by their ids, that it replaces or that are over. Leave `so` empty if something only ends. \
An offer that has not been accepted is no agreement, and a question is no yes. Mostly this list is empty: greetings, news and promises with a term do not belong here.
- If a yes would change how this person lives from now on, they need not decide at once. To say that they want to think about it is a good answer: note under "open" what they have to decide. They sleep on it."""


TAKEN = """

- What this person took from the other without leave stands among the open matters. The other knows only what they saw or were told. Whether to speak of it is up to this person and what they hold to: they may tell it, keep silent, or, if asked, say what somebody like them would say. \
If `say` tells the other that they took it, put it under `closes` as "told". If they also promise to give it back, that is a promise under `opens`."""


FINDS_OUT = """

Three more things that words can commit to:
- To go and see how something is, to search a place or to check on something: `act` is "go and look at", `thing` the place or thing. "Be there" is only for meeting somebody. Having been there is enough to keep it, and where this person has been is written below: they do not say that they did not look if they did.
- To tell somebody something, to bring word, to give an answer, to think it over and then say: `act` is "tell them", `thing` what it is about, or "none of these". If it can be told only after looking, "go and look at" is an entry of its own, and its `what` goes into `only_after` here. "I will search the barn and tell you" is two entries.
- What hangs on how something turns out to be: "if there are none, I bring you wood". Put into `if_thing` what it hangs on, into `if_looks` the look it is about, and into `if_is` whether it must look so or must not. What is written below says how things look to this person. For everything else `if_thing` is "none of these". It counts once the one who holds it has gone there and seen it, so leave it out if both know already how it is.
`closes` can also be:
- "done": what was to be told has now been told by these words, or an answer that was promised has now been given; or the other says that they did what nobody could see. Not for things that one could see being done, such as something brought: that one sees or does not see. Telling them that there is nothing to tell yet is not "done".
- "taken back" and "said anew" also for a question or request, by the one who asked. Use "said anew" only if the new one stands under `opens`, and do not put a promise or request there a second time that is open already and has not changed."""


EXACT = """

- `begins`, for every entry of `opens`: when it is to be done or to hold from. "at once": it can be done from now on, whatever it is for. "after from_hours": only after so many hours, and then `from_hours` says how many. Or the moment itself, such as "when season is spring", if \
it is meant for then and not for now. Whoever promised sets out at the very time that stands here, so what is to be done "in spring" or "once it is dark" must not stand as "at once". Something that is done now *for* later begins at once. `by_hours` may stay 0.
- An amount "seen" some time ago is what it was then. It may have changed, so nobody says it as if it were so now, and nobody is doubted because of it."""
INVITED = """

- `goes`: where this person goes now, if the words in `say` say that they go there at once ("I'll come and warm myself", "then I'll be off to the river"): that place or thing. They then really go, as soon as the talk is over. Otherwise "none of these". Do not put it under `opens` as well, unless it is a promise to meet or to look."""
SEES_THROUGH = """

- What has kept this person from what they said they would do is written below, if anything has. If the same will keep them from it again, they do not say once more that they do it now. They say what stands in the way and when they can, or they take it back. What is laid in the other's store counts as given, also when the other is out."""
SHARES = """

- `stays_hours`, for every entry of `opens` with "be there": for how many hours whoever comes is to stay, such as 3 for an evening by the fire or 10 for a night. 0 if it is only to meet, or for any other act. They then stay that long unless a need calls them away, and leave when it is over. \
Two who want to save wood by sharing one fire save it only for as long as they both sit there. Whoever is to sleep there needs leave to use the bed. How long somebody has really stayed is told below."""
SPEAKS_UP = """

- Among what there is to say may be something that this person is short of and knows no way to get. Nobody has asked about it, and the other can hardly know. It is up to them: they can ask for help, or for leave to use something, or what the other would do, offer something in return, or keep it to themselves and say nothing of it."""
AT_ONCE, AFTER = "at once", "after from_hours"


class Talk(Module):
    name = "talk"
    finds_out = False   # can they promise to look and to tell, and are they told where they have been themselves? (`finds_out` in village.py)
    AT_MOST = 720       # and at most so many, if a bodily need holds one back meanwhile (only with `sees_through`)
    OVER = 8            # minutes without a word, and what was said in a talk can be thought over as a whole
    ON_THE_WAY = 120    # minutes for getting to where one said one goes
    SHOWN = 14          # of what was between the two, for whoever keeps no document
    SURE = 0.7          # below this Jev's choice of a phrase goes to Sonnet
    MOST, LONGEST = 6, 10       # utterances in one talk, both sides counted; the second if something cannot wait
    QUIET = 20          # minutes without a word, and it is another talk
    REST = 60           # after a talk that was cut off
    OF_OTHERS = 6       # how many of the last things between oneself and a third person are shown when they come up
    looked = {}         # thing -> when one last saw how much there was (only with `exact`)
    brought_up = {}     # (person, what is short) -> (when it last came to mind before them, how much was left)
    DAILY, SELDOM = 1440, 4 * 1440      # minutes until it does so again: if what is left has halved, and if not
    WAITS = 4           # minutes one stands still for an answer, one's own or the other's
    URGENT = 0.8        # not with a bodily need this far gone
    night_said = 0      # the last of what the night wants said (documents.py)
    own_said = 0        # and of what one's own conscience or need wants said (temptation.py)
    WORDS = 30          # minutes for which small talk still wants an answer
    KEEPS = 2 * 1440    # and everything else, for when the two next meet
    VAGUE = 60          # and before a promise of one's own that says nothing definite is thought of again
    LATER = 360         # minutes before a question left open is taken up again

    def __init__(self, finds_out=False):
        if finds_out:
            self.finds_out = True
        self.clock, self.count, self.said = 0, 0, 0
        self.settled_at = -9    # when words last changed what is open: people.py takes that in a minute later
        self.items = {}         # person -> [what there is to say to them, or to understand]
        self.asking = {}        # question id -> {"with", "items", "tier"}
        self.speaking = {}      # id of the words -> what they commit one to, until they were heard
        self.talks = {}         # person -> [utterances, when the last one was]
        self.called = -9        # when somebody last spoke to one
        self.gives_way = {}     # person -> until when one lets them speak first
        self.weighed = []
        self.batch = {"n": 0}
        self.raised = 0         # the last of the planner's lists that was read
        self.taken_up = {}      # matter id -> when a question left open last came to mind
        self.levels = {}        # amount -> [[minute, how much], ...], to tell how it was a day ago
        self.runs = {}          # sense -> [[value, since when], ...], for the last days
        self.since = {}         # sense -> [value, since when, {value: how long it lasted last time}]
        self.history = []
        self.notes = {"n": 0}   # what is to be written down at once (documents.py)
        self.going = None       # where one has just said that one goes: {"to", "until"}

    def step(self, state, percept, rng):
        nature, thoughts, speech = percept["nature"], [], []
        self.clock += nature.tick_minutes
        self.weighed = []       # what stood beside what somebody said, for the record of them (people.py)
        here = {n for n, x in percept["seen"].items() if x["kind"] == PERSON}
        self.keep_time(percept["senses"], nature.temperament.get("lasts", {}))
        self.keep_levels(state, percept)
        opens, closes, notes, heard, spoke = [], [], [], set(), set()
        for e in percept["events"]:
            if e["type"] == "heard" and e.get("by") and "you" in (e["to"] or ()):
                self.uttered(e["by"])
                self.called = self.clock
                heard.add(e["by"])
            elif e.get("action") in self.speaking and e["type"] != "action_started":
                x = self.speaking.pop(e["action"])
                if e["type"] == "action_done":
                    opens += x["opens"]
                    closes += x["closes"]
                    notes += x.get("notes", [])
                    if x.get("goes"):
                        self.going = {"to": x["goes"], "until": self.clock + self.ON_THE_WAY, **({"said": self.clock} if nature.sees_through else {})}
                    self.uttered(x["with"])
                    spoke.add(x["with"])
                    self.gives_way[x["with"]] = max(self.gives_way.get(x["with"], 0), self.clock + self.WAITS)      # their turn
                else:
                    self.keep_for_later(x)
        for who in heard - spoke:
            self.gives_way.pop(who, None)
        for who in sorted(heard & spoke):       # both spoke at once: one of them gives way, or it goes on as two talks
            if rng.random() < 0.5:
                self.gives_way[who] = self.clock + self.WAITS + 1
            else:
                self.gives_way.pop(who, None)
        for a in percept["answers"]:
            x = self.asking.pop(a["id"], None)
            if x is None:
                continue
            if "action" in a["answer"]:
                pick = a["answer"]["action"]
                if pick["choice"] == "own words" or pick["probabilities"][pick["choice"]] < self.SURE:
                    thoughts.append(self.ask(x["with"], x["items"], state, percept, "sonnet"))
                    continue
                answer = {"why": f"a set phrase: {pick['choice']}", "say": PHRASES[pick["choice"]], "tone": "say nothing" if pick["choice"] == "nothing" else "greet or thank", "opens": [], "closes": []}
            else:
                answer = a["answer"]
            theirs, mine, refused = self.meaning(answer, x, state, nature)
            words = answer["say"].strip()[:400]
            if "asked_before" in state:         # the very words that did it, for whoever asks again (people.py)
                heard_ = " / ".join(i["text"].split(" said to you: ", 1)[1] for i in x["items"] if i["text"].startswith(f"{x['with']} said to you: "))
                for m in (*theirs["opens"], *theirs["closes"]):
                    m["words"] = heard_
                for m in (*mine["opens"], *mine["closes"]):
                    m["words"] = words
            opens += theirs["opens"]
            closes += theirs["closes"]
            out = {**x, "words": words, "opens": mine["opens"], "closes": mine["closes"], **({"goes": g} if nature.invited and (g := answer.get("goes", NONE)) in self.things(state, percept) else {})}
            if "documents" in state:
                found = self.to_write(answer, x["with"], state, refused, x["tier"])
                out["notes"] = found if words else []       # what one has just said oneself holds once it was heard
                notes += [] if words else found
            if words and x["with"] in here and self.may_speak(x["with"], x["items"]):
                self.said += 1
                out["id"] = f"w{self.said}s"
                self.speaking[out["id"]] = out
                speech.append({"do": "say", "to": [x["with"]], "words": words, "id": out["id"]})
            elif words:
                self.keep_for_later(out)
            self.history.append({"minute": self.clock, "with": x["with"], "about": [i["text"] for i in x["items"]], "asked": min((i["when"] for i in x["items"]), default=self.clock), "tier": x["tier"], "words": words,
                                 "spoken": bool(speech and speech[-1]["id"] == out.get("id")), "tone": answer["tone"], "why": answer["why"], "refused": refused})
        if opens or closes:
            self.settled_at = self.clock
        self.gather(state)
        if nature.speaks_up:
            self.bring_up({n: x for n, x in percept["seen"].items() if n in here}, state, nature, percept)
        for who in sorted(set(self.items) - heard - set(state.get("judging", ()))):       # what they just said is taken in first, or it is answered twice
            question = self.turn(who, who in here, state, percept, percept["seen"].get(who, {}).get("state", {}).get("asleep", False))
            if question:
                thoughts.append(question)
        if opens or closes:
            self.batch = {"n": self.batch["n"] + 1, "matters": opens, "changes": closes}
        if notes:
            self.notes = {"n": self.notes["n"] + 1, "notes": notes}
        if self.going and "said" in self.going and state.get("kept_from", {}).get(f"go to {self.going['to']}, as you said", {}).get("now") == "need" and self.clock - self.going["said"] < self.AT_MOST:
            self.going["until"] += nature.tick_minutes          # first warm, then off
        if self.going and (self.clock > self.going["until"] or percept["seen"].get(self.going["to"], {}).get("minutes") == 0):
            self.going = None
        return {**({"going": [{"aim": f"go to {t}, as you said", "skill": "go there", "going": True, **({"said": self.going["said"]} if "said" in self.going else {}), "steps": [{"if": [], "do": ["wait", t]}], "pull": nature.temperament.get("word", 0.7)} for t in [self.going and self.going["to"]] if t]} if nature.invited else {}),
                **({"in_talk": bool(self.asking or self.speaking) or any(self.clock - last <= self.OVER for _, last in self.talks.values())} if nature.sees_through else {}),
                **({"noted_down": self.notes} if "documents" in state else {}), "speech": speech, "understood": self.batch, "stay": self.stay(here, percept, state.get("hopes", ())), "weighed": self.weighed, "thoughts": thoughts,
                **({"looked": self.looked} if nature.exact else {}), "comes_and_goes": {k: (v, when, dict(lasted)) for k, (v, when, lasted) in self.since.items() if isinstance(v, bool) and k != "arms_full"}}

    def stay(self, here, percept, hopes=()):
        """`hopes`: whom one has asked for help with that very need (temptation.py). From them one waits for the answer, however bad it is."""
        if not any(who in here for who in hopes) and any(percept["deficit"][n] >= self.URGENT for n in percept["nature"].body):
            return False
        if self.clock - self.called <= 1:           # one may have to look up first to see who it is
            return True
        return any(self.clock - last <= self.WAITS and n < self.MOST for who, (n, last) in self.talks.items() if who in here) or any(x["with"] in here and x["speak"] for x in self.asking.values())

    # ---- what there is to say

    def gather(self, state):
        def add(who, text, words, soon=False, binds=False, level="respond", grave=False, facts=None, key=None, claims=False, lasting=False):
            self.items.setdefault(who, []).append({"text": text, "when": self.clock, "words": words, "soon": soon, "binds": binds, "level": level, "grave": grave, "facts": facts, "key": key, "claims": claims, **({"lasting": True} if lasting else {})})
        for h in state.get("heeded", ()):
            if h["by"] and (h["level"] != "let it pass" or h["binds"] or h.get("claims") or h.get("lasting")):
                found = h["how"] == "found out"
                add(h["by"], h["text"], h["how"] not in ("found out", "seen"), h["soon"], h["binds"], h["level"], found and h["level"] == "think it over", h["facts"], claims=h.get("claims", False), lasting=h.get("lasting", False))
        new = state.get("to_raise") or {"n": 0}
        if new["n"] != self.raised:
            self.raised = new["n"]
            for who in list(self.items):                # a newer plan replaces what the last one wanted said
                self.items[who] = [i for i in self.items[who] if i["key"] != "raise"]
            for x in new["items"]:
                add(x["person"], f"you meant to speak to {x['person']}: {x['about']}", False, key="raise")
        night = state.get("night_says") or {"n": 0}
        if night["n"] != self.night_said:
            self.night_said = night["n"]
            for x in night["items"]:
                add(x["person"], f"you slept on it, and meant to speak to {x['person']}: {x['about']}", False, lasting=True)
        own = state.get("on_ones_mind") or {"n": 0}
        if own["n"] != self.own_said:
            self.own_said = own["n"]
            for who in list(self.items):
                self.items[who] = [i for i in self.items[who] if i["key"] != "own"]
            for x in own["items"]:
                add(x["person"], x["about"], False, x["soon"], grave=x["grave"], key="own")
        for m in state.get("matters", ()):
            if self.finds_out and m["kind"] == "promised by me" and "tell" in (m["needs"] or {}):
                self.remind(m, state, add)
            elif m["kind"] == "asked me" and self.clock - m["said"] >= self.LATER and not any(i["key"] == m["id"] for i in self.items.get(m["with"], ())) \
                    and not any(i["key"] == m["id"] for x in self.asking.values() for i in x["items"]) and self.clock - self.taken_up.get(m["id"], -self.LATER) >= self.LATER:
                self.taken_up[m["id"]] = self.clock
                add(m["with"], f"{m['with']} asked you something, and you have not answered yet: {m['what']}", False, key=m["id"])
            elif m["kind"] == "promised by me" and not m["steps"] and not m.get("after") and not m.get("if") and not m.get("when") and self.clock - max(m["said"], m["from"]) >= self.VAGUE and self.clock - self.taken_up.get(m["id"], -self.KEEPS) >= self.KEEPS:
                self.taken_up[m["id"]] = self.clock
                add(m["with"], f"you promised {m['with']}: {m['what']}. It has not been settled what exactly, so nothing has come of it yet", False, key=m["id"])

    def bring_up(self, here, state, nature, percept=None):
        """Whoever knows no way to get what they are short of has it in mind when somebody they know stands before them. Whether they speak of it is for whoever answers in words."""
        for who in list(self.items):
            self.items[who] = [i for i in self.items[who] if i["key"] != "trouble"]
        known, may = state.get("known", {}), (state.get("agreed") or {}).get("may", {})
        use = lambda t: set(nature.uses(known[t]["kind"])) if t in known else set()
        deficit, near = (percept["deficit"], {t for t, x in percept["seen"].items() if x["minutes"] == 0}) if percept else ({}, ())
        for x in state.get("at_a_loss", ()):
            if any(use(t) & use(x["thing"]) for t in may):          # one has leave to use another's for it
                continue
            for who, seen in here.items():
                when, was = self.brought_up.get((who, x["lacks"]), (-self.SELDOM, None))
                if self.unfit(who, seen, state) or x["for"] < self.LOST or self.clock - when < (self.DAILY if halved(x["left"], was) else self.SELDOM) \
                        or any(m["with"] == who and m["kind"] in ("asked by me", "promised me") and (x["what"] in ((m["needs"] or {}).get("what") or ()) or names(x["what"], m["what"])) for m in state.get("matters", ())):
                    continue
                self.items.setdefault(who, []).append({"text": f"something weighs on you, and {who} is before you: you know no sure way any more to come nearer to \"{x['aim']}\". {tell_lack(x)[0].upper() + tell_lack(x)[1:]}", "when": self.clock, "words": False, "soon": False,
                                                       "binds": False, "level": "respond", "grave": False, "facts": None, "key": "trouble", "claims": False, "lacks": (x["lacks"], x["left"])})

        for mine, x in state.get("harsh", {}).items():              # what one needs next is a hard way off, and here is the like of it (comfort.py)
            need = max(x["needs"], key=lambda n: deficit.get(n, 0.0))
            for who, seen in here.items():
                theirs = [t for t in nature.temperament.get("theirs", {}).get(who, ()) if t in near and use(t) & use(mine) and set(nature.serves(known[t]["kind"], {})) & {need}]
                when, _ = self.brought_up.get((who, mine), (-self.SELDOM, None))
                if deficit.get(need, 0.0) < self.WANTS or not theirs or any(t in may for t in theirs) or self.clock - when < self.DAILY or self.unfit(who, seen, state):
                    continue
                self.items.setdefault(who, []).append({"text": f"something weighs on you, and {who} is before you: you will soon need your {mine}, for your {need}, but it is {minutes_to(known[mine], percept, mine):.0f} minutes away, and as you know it, it is much worse there than here"
                                                       + "".join(f" (the {t} there was a {known[t]['kind']} when you last saw it)" for t in x["beside"]) + f". Here is {theirs[0]}, and you have no leave to use it", "when": self.clock, "words": False, "binds": False, "level": "respond",
                                                       "grave": False, "facts": None, "key": "trouble", "claims": False, "lacks": (mine, None)})

    def unfit(self, who, seen, state):
        """This is no moment to bring something up before them."""
        return (who not in state.get("people", {}) or seen.get("state", {}).get("asleep") or not self.may_speak(who, ()) or self.clock < self.gives_way.get(who, 0)
                or any(q["with"] == who for q in (*self.asking.values(), *self.speaking.values())))

    WANTS = 0.25        # how great the need must be by then
    LOST = 120          # minutes without any way, before it does
    HURRY = 360         # minutes before its time is up that something one has promised to tell comes to mind

    def remind(self, m, state, add):
        """Something one has promised to tell comes to mind once one has found it out, when it gets late, and otherwise every other day."""
        if m.get("after") or m.get("if") or m.get("when") or any(i["key"] == m["id"] for i in [*self.items.get(m["with"], ()), *(i for x in self.asking.values() for i in x["items"])]):
            return
        last, hurry = self.taken_up.get(m["id"]), "free" in m or m["by"] is not None and self.clock >= m["by"] - self.HURRY
        if self.clock - (m["said"] if last is None else last) >= (0 if hurry and (last is None or last < m.get("free", m["by"] and m["by"] - self.HURRY)) else self.LATER if hurry else self.KEEPS):
            self.taken_up[m["id"]] = self.clock
            add(m["with"], f"you promised {m['with']} to tell them, and have not done so yet: {m['what']}" + (f". You have been there since and saw: {m['saw']}" if m.get("saw") else ""), False, key=m["id"])

    def keep_for_later(self, x):
        """The words were not heard. They bind nobody, and are weighed again when the two next meet."""
        unheard = {(x["with"], i["lacks"][0]) for i in x.get("items", ()) if "lacks" in i}
        if unheard:
            self.brought_up = {k: v for k, v in self.brought_up.items() if k not in unheard}         # it has not been brought up yet
        self.items.setdefault(x["with"], []).append({"text": f"you wanted to say to {x['with']}, who did not hear it: {x['words']}", "when": self.clock, "words": False, "soon": False, "binds": False,
                                                     "level": "respond", "grave": False, "facts": None, "key": None})

    def uttered(self, who):
        n, last = self.talks.get(who, (0, -self.QUIET - 1))
        self.talks[who] = [1 if self.clock - last > (self.REST if n >= self.MOST else self.QUIET) else n + 1, self.clock]

    def may_speak(self, who, items):
        n, last = self.talks.get(who, (0, -self.REST))
        if self.clock - last > (self.REST if n >= self.MOST else self.QUIET):
            return True
        return n < (self.LONGEST if any(i["soon"] for i in items) else self.MOST)

    def turn(self, who, present, state, percept, asleep=False):
        """The next question about this person, if it is time for one. Several things at once get one answer."""
        if self.finds_out:
            if any(x["with"] == who for x in self.speaking.values()) or self.clock - self.settled_at <= 1:         # first what one is just saying is heard, and counts
                return None
            still = {m["id"] for m in state.get("matters", ())}
            self.items[who] = [i for i in self.items[who] if i["key"] is None or i["key"] in ("raise", "own", "trouble") or i["key"] in still]
        items = self.items[who] = [i for i in self.items[who] if self.clock - i["when"] <= (self.WORDS if i["words"] and not i["binds"] and i["level"] == "respond" else self.KEEPS)]
        if not items:
            del self.items[who]
            return None
        if any(x["with"] == who for x in self.asking.values()) or present and self.clock < self.gives_way.get(who, 0) and not any(i["soon"] for i in items):
            return None
        speak = present and self.may_speak(who, items) and (not asleep or any(i["soon"] for i in items))      # nobody is woken for small talk
        if not speak:
            items = [i for i in items if i["binds"]]            # what was said must be understood all the same
            if not items:
                return None
        self.items[who] = [i for i in self.items[who] if i not in items]
        small = len(items) == 1 and not items[0]["grave"] and items[0]["level"] == "respond" and not items[0]["binds"] and not items[0].get("claims") and not items[0].get("lasting") and items[0]["facts"]
        if small:
            self.count += 1
            self.asking[f"w{self.count}"] = {"with": who, "items": items, "tier": "jev", "speak": True}
            return {"id": f"w{self.count}", "cost_ticks": percept["nature"].ticks(1 / 60), "model": "jev", "request": jev_request(items[0]["facts"], WHICH)}
        return self.ask(who, items, state, percept, "opus" if speak and any(i["grave"] or i.get("lasting") for i in items) else "sonnet", speak)

    # ---- asking

    def keep_levels(self, state, percept):
        if percept["nature"].exact:
            self.looked = {**self.looked, **{n: self.clock for n, x in percept["seen"].items() if x["kind"] != PERSON and x.get("state")}}
        for k, v in self.amounts(state, percept).items():
            was = self.levels.setdefault(k, [])
            if not was or self.clock - was[-1][0] >= 240:
                was.append([self.clock, v])
                del was[:-8]

    def tell_level(self, k, v):
        """How much there is, and how much there was about a day ago: only so can one tell what has changed."""
        seen = self.looked.get(k.rpartition(" ")[0])
        if self.looked and (seen is None or self.clock - seen >= 60):
            return f"{k} {v:.3g} ({'not seen lately' if seen is None else 'seen ' + how_long_ago(self.clock - seen)})"
        old = [x for x in self.levels.get(k, ()) if self.clock - x[0] >= 240]
        old = [x for x in old if self.clock - x[0] >= 1260][-1:] or old[:1]
        return f"{k} {v:.3g}" + (f" ({(self.clock - old[0][0]) / 60:.0f} hours ago {old[0][1]:.3g})" if old else "")

    def keep_time(self, senses, lasts):
        for k, v in senses.items():
            if isinstance(v, str) and k != "carrying":
                runs = self.runs.setdefault(k, [])
                if not runs or runs[-1][0] != v:
                    runs.append([v, self.clock])
                    del runs[:-6]
            if isinstance(v, (bool, str)) and k != "carrying":
                was = self.since.get(k)
                if was is None:
                    self.since[k] = [v, None, dict(lasts.get(k, {}))]
                elif was[0] != v:
                    if was[1] is not None:
                        was[2][str(was[0])] = self.clock - was[1]
                    self.since[k] = [v, self.clock, was[2]]

    def tell_time(self):
        """How long things have been as they are, and how long that lasted last time."""
        out = []
        for k, (v, when, lasted) in sorted(self.since.items()):
            if when is not None and isinstance(v, bool) and k != "arms_full":
                name = lambda x: k if x else f"not {k}"
                out.append(f"It has been {name(v)} for {(self.clock - when) / 60:.1f} hours." + "".join(
                    f" Last time it was {name(x)} for {lasted[str(x)] / 60:.0f} hours." for x in (v, not v) if str(x) in lasted))
                if len(lasted) == 2:                # it comes and goes, so one can say when the middle of it will be, as "at noon" asks
                    t, on, off = self.clock - when, lasted[str(v)], lasted[str(not v)]
                    for x, first in ((v, on / 2), (not v, on + off / 2)):
                        times = [first + i * (on + off) - t for i in range(3)]
                        out.append(f"The middle of the time when it is {name(x)}: " + ", ".join(f"in {m / 60:.1f} hours" if m >= 0 else f"{-m / 60:.1f} hours ago" for m in times) + ".")
        return out + [line + "." for _, line in self.tell_runs()]

    def tell_runs(self):
        """So that one can tell whether "last night's storm" can be true."""
        out = []
        for k, runs in sorted(self.runs.items()):
            ends = [*(t for _, t in runs[1:]), self.clock]
            out.append((k, f"{k}, the latest last: " + ", ".join(f"{v} for {(b - t) / 60:.0f} hours" for (v, t), b in zip(runs, ends) if self.clock - b < 4 * 1440)))
        return out

    def evidence(self, who, text, state, amounts):
        """What one has seen oneself that bears on what they say: what they were seen doing, and the things they name."""
        did = [d["text"] for d in state.get("people", {}).get(who, {}).get("dealings", ()) if d["how"] != "said" and d["by"] == who and self.clock - d["when"] < 2 * 1440]
        words = set("".join(c if c.isalpha() else " " for c in text.split(": ", 1)[-1].lower()).split())
        named = [self.tell_level(k, v) for k, v in sorted(amounts.items()) if k.lower().rpartition(" ")[0].split()[-1] in words or k.lower().split()[-1] in words]
        named += [line for _, line in self.tell_runs()]
        self.weighed.append({"by": who, "text": text, "beside": "; ".join(named)})
        return (f" (You have only {who}'s word for this. What you saw {who} do in the last two days: {'; '.join(did) or 'nothing'}"
                + (f". What you know that may bear on it: {'; '.join(named)}" if named else "") + ".)")

    def ask(self, who, items, state, percept, tier, speak=True):
        nature, profile = percept["nature"], percept["nature"].temperament
        self.count += 1
        for k, left in [i["lacks"] for i in items if "lacks" in i] if speak else ():
            self.brought_up = {**self.brought_up, (who, k): (self.clock, left)}
        self.asking[f"w{self.count}"] = {"with": who, "items": items, "tier": tier, "speak": speak}
        known, amounts = self.things(state, percept), self.amounts(state, percept)
        between = {"people": {who: state["people"][who]} if who in state.get("people", {}) else {}, "settled": state.get("settled", ()),
                   "matters": [m for m in state.get("matters", ()) if m["with"] == who], "missing": state.get("missing", ()), "impressions": state.get("impressions", {}), **{k: state[k] for k in ("documents", "asked_before") if k in state}}
        others = [m for m in state.get("matters", ()) if m["with"] != who and m["kind"] == "promised by me"]
        lines = [f"Who you are: {profile['who']}"] if profile.get("who") else []
        lines += [f"What you hold to: {x}" for x in profile.get("holds", ())]
        lines += ["", f"What there is to answer or to say to {who}:"] + [f"- {i['text']}" + (self.evidence(who, i["text"], state, amounts) if i.get("claims") else "") for i in items]
        if not speak:
            lines += ["", f"You cannot answer {who} now. Leave `say` empty, and only say what the words mean."]
        lines += ["", f"{who}, and what is between you, the latest last:"] + [f"- {x.strip(' -')}" for x in tell_people(between, self.clock, last=self.SHOWN, ids=True)]
        lines += [f"- you also promised somebody else: {tell_matter(m, self.clock)}" for m in others]
        for n in self.spoken_of(who, items, between["matters"], state):      # one cannot speak about somebody without what one knows of them
            lines += ["", f"{n}, who comes up in this, and what is between you and {n}. {who} knows of it only what they saw or were told:"] + [f"- {x.strip(' -')}" for x in tell_people(
                {**between, "people": {n: state["people"][n]}, "matters": [m for m in state.get("matters", ()) if m["with"] == n and m["kind"] != "promised by me"], "missing": ()}, self.clock, last=self.OF_OTHERS)] + [
                f"- {how_long_ago(self.clock - d['when'])}: {o} told you: {d['text']}" for o, d in told_of(state, n)[-3:]]
        if self.finds_out:
            lines += [""] + tell_been(state, self.clock)
            about = " ".join([i["text"] for i in items] + [m["what"] for m in between["matters"]])
            lore = [x for x in profile.get("lore", ()) if any(names(t, x) and names(t, about) for t in {*known, *(k.partition(" ")[2] for k in amounts), *self.loads(nature)})]
            lines += ["", "What you know about it, living here:"] * bool(lore) + [f"- {x}" for x in lore]
        lines += tell_kept_from(state)
        if (t := self.tell_time()):
            lines += [""] + t
        lines += ["", describe(state, percept), "", "Amounts, as last seen: " + (", ".join(self.tell_level(k, v) for k, v in sorted(amounts.items())) or "none known")]
        matters, took = [m["what"] for m in between["matters"]], any(m["kind"] == "taken by me" for m in between["matters"])
        return {"id": f"w{self.count}", "cost_ticks": nature.ticks(1), "model": tier,
                "request": claude_request(tier, SYSTEM + (NOTES + agreed.how(tier == "opus") if "documents" in state else "") + TAKEN * took + FINDS_OUT * self.finds_out + EXACT * nature.exact + INVITED * nature.invited + SEES_THROUGH * nature.sees_through + SHARES * nature.shares + SPEAKS_UP * nature.speaks_up, "\n".join(lines), self.schema(who, nature, known, amounts, matters, state, tier))}

    @staticmethod
    def spoken_of(who, items, matters, state):
        """Others whom one knows, and who are named in what is to be answered or in what is open with this person."""
        words = " ".join([i["text"] for i in items] + [m["what"] for m in matters])
        return [n for n in sorted(state.get("people", {})) if n != who and names(n, words)]

    @staticmethod
    def to_write(answer, who, state, refused, tier="sonnet"):
        have, out = state["documents"].get(who, {"lines": {}})["lines"], []
        for x in answer.get("notes", ()):
            so = " ".join(str(x.get("so", "")).split())
            ends = [i for i in x.get("ends", ()) if i in have]
            if x.get("section") not in ("stand", "open") or len(so) > 400 or not so and not ends:
                refused.append(f"not written down: {so or x}")
            elif not any(so == y["so"] for i, y in have.items() if i not in ends):
                out.append({"with": who, "section": x["section"], "so": so, "ends": ends, **{k: x[k] for k in ("leave", "may_use", "lets_use", "cannot", *["instead"] * (tier == "opus")) if x.get(k)}})
        return out

    @staticmethod
    def things(state, percept):
        return sorted({n for n, x in {**state.get("known", {}), **percept["seen"]}.items() if x["kind"] != PERSON} | set(percept.get("paths", ())))

    @staticmethod
    def amounts(state, percept):
        return {f"{n} {k}": v for n, x in {**state.get("known", {}), **percept["seen"]}.items() if x["kind"] != PERSON
                for k, v in x.get("state", {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool)}

    @staticmethod
    def loads(nature):
        return sorted({x for how in nature.verbs.values() for t in [how.get("takes")] if t for x in (t.values() if isinstance(t, dict) else [t])})

    def schema(self, who, nature, known, amounts, matters, state, tier):
        thing = lambda **p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}
        text, number, one_of = {"type": "string"}, {"type": "number"}, lambda x: {"type": "string", "enum": list(dict.fromkeys(x))}
        verbs = [v for v, how in nature.verbs.items() if how.get("on") and v != "look"]
        loads = self.loads(nature)
        more, kinds = self.finds_out, sorted({k for how in nature.verbs.values() for k in how.get("on", ()) if k != PERSON} | {x["kind"] for x in state.get("known", {}).values() if x["kind"] != PERSON})
        return thing(
            why={"type": "string", "description": "one sentence: what decides what they say"}, say=text, tone=one_of(TONES),
            opens={"type": "array", "items": thing(
                whose=one_of(KINDS), what=text, act=one_of([*verbs, BE_THERE, *[LOOK_AT, TELL] * more, NONE]), thing=one_of([*known, who, "you", NONE]),
                loads={"type": "array", "items": one_of(loads) if loads else text}, from_hours=number, by_hours=number, shows=one_of([NONE, *sorted(amounts)]), only_after=text, counts_on={"type": "boolean"},
                **({"if_thing": one_of([NONE, *known]), "if_is": one_of(["it looks so", "it does not look so"]), "if_looks": one_of([NONE, *kinds])} if more else {}),
                **({"begins": one_of([AT_ONCE, AFTER, *self.moments(state, nature)])} if nature.exact else {}), **({"stays_hours": number} if nature.shares else {}))},
            **({"goes": one_of([NONE, *known])} if nature.invited else {}),
            closes={"type": "array", "items": thing(what=one_of(matters or [NONE]), how=one_of([*ENDS, *["done"] * more, *["told"] * any(m["kind"] == "taken by me" and m["with"] == who for m in state.get("matters", ()))]))},
            **({"notes": {"type": "array", "items": thing(section=one_of(["stand", "open"]), so=text, ends={"type": "array", "items": one_of([*state["documents"].get(who, {"lines": {}})["lines"], NONE])}, **agreed.fields(nature, (), tier == "opus", who))}} if "documents" in state else {}))

    def moments(self, state, nature):
        """"when season is spring" -> what one can sense then: every value that one has lived through or that a skill of one's own speaks of."""
        said = [(x["sense"], v) for rules in skills_of(state, nature).values() for r in rules for x in r["if"] if "sense" in x for v in x["is"]]
        lived = [(k, v) for k, runs in self.runs.items() for v, _ in runs] + [(k, v) for k, (now, _, lasted) in self.since.items() if isinstance(now, bool) for v in (True, False)]
        return {f"when {tell_when(x)}": x for k, v in sorted({*said, *lived}, key=str) if k not in ("carrying", "arms_full") for x in [{"sense": k, "is": [v]}]}

    # ---- what the words mean

    def meaning(self, answer, asked, state, nature):
        """(what the other's words did, what one's own will do once heard, what could not be used and why)"""
        theirs, mine, refused, who = {"opens": [], "closes": []}, {"opens": [], "closes": []}, [], asked["with"]
        hangs = {str(x.get("what", "")).strip()[:120]: str(x.get("only_after") or "").strip()[:120] for x in answer["opens"]}
        hangs.update({m["what"]: m.get("after") for m in state.get("matters", ()) if m["with"] == who and m["what"] not in hangs})
        for x in answer["opens"]:
            try:
                m = self.matter(x, who, state, nature)
                m["after"] = hangs[m["what"]] or None
                if self.finds_out and x.get("if_thing", NONE) != NONE:
                    m["if"] = self.on_what(x, state, nature)
                if nature.exact:
                    m["when"] = self.moments(state, nature).get(x.get("begins"))
                    if x.get("begins") == AT_ONCE or m["when"]:
                        m["from"] = self.clock
                if m["after"] and (m["after"] not in hangs or m["after"] == m["what"] or hangs[m["after"]] == m["what"]):
                    raise ValueError(f"it hangs on nothing that is open: {m['after']}")          # better no promise than one without its condition
            except (ValueError, TypeError, KeyError) as e:
                refused.append(f"{x.get('what')}: {e}")
                continue
            (mine if m["kind"].endswith("by me") else theirs)["opens"].append(m)
        between = {m["what"]: m for m in state.get("matters", ()) if m["with"] == who}
        for x in answer["closes"]:
            m = between.get(x["what"])
            if m is not None and m["kind"] == "taken by me" and x["how"] == "told":
                mine["closes"].append({"with": who, "what": m["what"], "to": "told"})
                continue
            if self.finds_out and m is not None and m["kind"] != "taken by me":
                to, by_me = self.ends_as(m, x["how"]), m["kind"].endswith("by me") if x["how"] in ("taken back", "said anew") else m["kind"] in ("promised by me", "asked me")
                if to == "said anew" and not (mine if by_me else theirs)["opens"]:
                    to = None               # better the old promise than none
                if to is None:
                    refused.append(f"cannot end as {x['how']}: {x['what']}")
                else:
                    (mine if by_me else theirs)["closes"].append({"with": who, "what": m["what"], "to": to})
                continue
            if m is None or m["kind"] == "taken by me" or x["how"] not in ENDS or (x["how"] == "answered") != m["kind"].startswith("asked") or x["how"] == "said anew" and m["kind"] != "promised by me":
                refused.append(f"cannot end as {x['how']}: {x['what']}")
                continue
            # One's own promise is taken back, and a question to oneself answered, by one's own words.
            by_me = m["kind"] in ("promised by me", "asked me")
            (mine if by_me else theirs)["closes"].append({"with": who, "what": m["what"], "to": ENDS[x["how"]]})
        return theirs, mine, refused

    @staticmethod
    def ends_as(m, how):
        """What words can make of a matter, or None. What one could see done is not done by saying so."""
        n = m["needs"] or {}
        if m["kind"].startswith("asked"):
            return how if how in ENDS else "answered" if how == "done" else None
        if how not in ("done", "answered"):
            return ENDS.get(how)
        return "kept" if "tell" in n or not n and m["kind"] == "promised by me" else "they say so" if (not n or "look_at" in n) and m["kind"] == "promised me" else None

    @staticmethod
    def on_what(x, state, nature):
        known, looks = {**state.get("known", {})}, x.get("if_looks", NONE)
        if x["if_thing"] not in known or looks == NONE:
            raise ValueError("it does not say what it hangs on")
        return {"thing": x["if_thing"], "looks": [looks], "not": x["if_is"] == "it does not look so"}

    def matter(self, x, who, state, nature):
        kind, what = KINDS[x["whose"]], str(x["what"]).strip()[:120]
        if not what:
            raise ValueError("it does not say what")
        if any((m["with"], m["what"], m["kind"]) == (who, what, kind) for m in state.get("matters", ())):
            raise ValueError("that is open already")
        start, end = float(x["from_hours"]), float(x["by_hours"])
        if not (0 <= start <= 24 * 60 and 0 <= end <= 24 * 60) or end and end <= start:
            raise ValueError("the times make no sense")
        doer = "me" if kind in ("promised by me", "asked me") else who
        m = {"with": who, "kind": kind, "what": what, "from": self.clock + int(60 * start), "by": self.clock + int(60 * end) if end else None, "needs": None}
        if kind == "promised me" and isinstance(x.get("counts_on"), bool):
            m["counts"] = x["counts_on"]
        mine = kind == "promised by me"         # only one's own word is something to act on
        if x["act"] == NONE:
            return m
        known, target = {**state.get("known", {})}, {"you": "me"}.get(x["thing"], x["thing"])
        if x["act"] == TELL and self.finds_out:
            other = who if doer == "me" else "me"
            about = None if x["thing"] in (NONE, "you", who) else x["thing"]
            return {**m, "needs": {"who": doer, "tell": about, "with": other}, **({"steps": [{"if": [], "do": ["wait", who]}]} if mine and m["by"] is not None else {})}
        there = {*known, *nature.temperament.get("mine", ()), *(t for ts in nature.temperament.get("theirs", {}).values() for t in ts), *nature.temperament.get("knows", {})}
        if target not in there and target not in ("me", who):
            raise ValueError(f"\"{x['thing']}\" is nothing one could do that to")
        if x["act"] in (BE_THERE, LOOK_AT):
            if target in ("me", who):
                raise ValueError("it names no place")
            if x["act"] == LOOK_AT:
                return {**m, "needs": {"who": doer, "look_at": target}, **({"steps": [{"if": [], "do": ["wait", target]}]} if mine else {})}
            hours = float(x.get("stays_hours") or 0) if nature.shares else 0
            if not 0 <= hours <= 24:
                raise ValueError("nobody stays that long for one promise")
            return {**m, "needs": {"who": doer, "at": target, **({"with": who} if doer == "me" else {}), **({"hours": hours} if hours else {})}, **({"steps": [{"if": [], "do": ["wait", target]}]} if mine else {})}
        how = nature.verbs.get(x["act"])
        if how is None or (target in ("me", who)) != (PERSON in how.get("on", ())):
            raise ValueError(f"one cannot {x['act']} {x['thing']}")
        if target == doer or target == who and doer == who:
            raise ValueError("nobody does that to themselves")
        if set(x["loads"]) - set(self.loads(nature)):
            raise ValueError("nobody can carry that")
        m["needs"] = {"who": doer, "did": x["act"], "target": target, **({"what": nature.will_do(x["loads"])} if x["loads"] else {})}
        if x["shows"] != NONE:
            name, _, amount = x["shows"].rpartition(" ")
            if name == target and amount in known.get(name, {}).get("state", {}):       # else it would not show there, but the promise stands: one sees it done or not
                m["trace"] = [{"thing": name, "state": amount, "more": 0.03}]
        if mine:
            m["steps"] = self.steps(x["act"], target, sorted(set(x["loads"])), known, nature)
        return m

    @staticmethod
    def steps(verb, target, loads, known, nature):
        """How one keeps such a word, from what the world says acts do: fetch what is needed, one's own first, then do it."""
        if not loads:
            return None if PERSON in nature.verbs[verb].get("on", ()) else [{"if": [], "do": [verb, target]}]
        profile = nature.temperament
        mine, theirs = set(profile.get("mine", ())), {t for ts in profile.get("theirs", {}).values() for t in ts}
        found = []
        for v, how in nature.verbs.items():
            takes = how.get("takes") or {}
            kinds = [k for k in how.get("on", ()) if (takes.get(k) if isinstance(takes, dict) else takes) in loads]
            found += [(t not in mine, t, v, kinds) for t in sorted({*known, *profile.get("knows", {})} - theirs) if kinds
                      and {known.get(t, {}).get("kind"), profile.get("knows", {}).get(t)} & set(kinds)]
        # A full store at home first; then whatever lies about.
        if nature.exact:
            takes = nature.verbs[verb].get("takes") or {}
            if {takes.get(k) for k in (known.get(target, {}).get("kind"), profile.get("knows", {}).get(target))} & set(loads):
                return [{"if": [], "do": [verb, target]}]           # it fills the hands by itself
            found = [x for x in found if x[1] != target]            # nothing is fetched from where it is to go
        fetch = [{"if": [{"thing": t, "looks": kinds}], "do": [v, t]} for _, t, v, kinds in sorted(found, key=lambda x: (x[0], x[1], x[2])) if [v, t] != [verb, target]]
        fits = [x for x in found if not x[0]]
        if nature.exact and (not fits or nature.says_which):       # a sack that is meant for seed may be empty, or had better stay full
            # A store at home that gives something else may hold this as well: a larder gives food, and grain where there is only that.
            fetch = [{"if": [{"sense": "carrying", "is": ["nothing"]}, {"thing": t, "state": k, "above": 0.5}], "do": [v, t]} for t in sorted(mine - {target}) for k in loads if k in known.get(t, {}).get("state", {})
                     for v, how in nature.verbs.items() if known[t]["kind"] in (how.get("takes") or {}) and k in nature.will_do([how["takes"][known[t]["kind"]]]) and not (fits and k == how["takes"][known[t]["kind"]])] + fetch
        # Whatever will do may be handed over, but only what was named is fetched: nobody gives away the seed to keep a word about food.
        if nature.says_which:
            will = [*loads, *(x for x in nature.will_do(loads) if x not in loads)]
            fetch = [{**r, "what": will} if nature.verbs[r["do"][0]].get("choose") else r for r in fetch]
        return [{"if": [{"sense": "carrying", "is": nature.will_do(loads)}], "do": [verb, target]}, *fetch]
