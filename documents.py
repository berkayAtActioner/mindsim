"""Memory documents: one about each person one knows, in sections, rewritten at night.

    code   keeps the full record (people.py) and the count of promises, picks who had a part in the day, checks every line
    Opus   once a night, for all of them together: from each document as it was and what that day brought, says which lines to
           keep, change or drop, and what is new
    talk   may write down at once what has just been agreed or left open (`notes`, see talk.py)

A document belongs to the one who remembers. It rests only on what they saw, heard and did, and only calls that think for them get it.
A line that still holds stays word for word, so that many nights do not blur it, and each line names the entries it rests on.
Nothing here knows which world it is in. docs/design/memory.md says why.

A line may carry two switches that reach what is done, see agreed.py: state["agreed"]. What the night wants said is state["night_says"].

Published: state["documents"] = {person: {"minute": up to when it is written, "lines": {id: {"section", "so", "on": [entry id], "since", "own"}}}}
`own`: it rests only on one's own words.

Not in MODULES: pass it as an extra, together with people.py (`Village(..., documents=True)`). It takes the place of impressions.py.
"""
import agreed
from impressions import Impressions
from models import claude_request
from people import SECTIONS, how_long_ago, tell_matter, tell_promises

MOST = {"who": 3, "think": 4, "like": 3, "stand": 6, "moments": 8, "open": 4}      # lines in each section after a night

SYSTEM = """It is night. A person goes over what they remember of the people they know. For each person who had a part in the day you get the document as it was and what this day brought. Bring the document up to date. In the days to come it is what they will know of the other when they speak with them, plan, or promise something. What is not in it will be out of their mind.

The sections:
- who: what they know of the other's life: where and how the other lives, what the other has, lacks and is good at.
- think: what they make of the other: what this one is like to deal with, what can be relied on.
- like: what the other likes, dislikes or needs. Only what was said or shown.
- stand: how things stand between the two: agreements and arrangements that hold now, what was allowed and what was refused, and who said so. It must be clear what exactly is agreed, with every limit that was named.
- moments: single things that happened and that will still matter in a month. Say when.
- open: what the person still wants to ask, tell or give back, and what the other asked and has had no answer to.
Promises with a term are counted elsewhere and shown to you. Do not list them. What they say about the other belongs in `think`.

How to write:
- `old`: what becomes of lines that are there. "keep" is right for most; a line that you do not name is kept as it is. "drop" what is over, wrong or no longer matters. "change" only if something new makes it untrue or incomplete, not to say it better.
- What is newer counts more. If something was taken back or agreed anew, the old line under `stand` must not remain as it was: drop it, and say in a new line what holds now.
- `new`: only what is really new. Most days bring little, and an empty list is a good answer. Small talk is not worth a line.
- One or two plain sentences a line (under 300 letters), as the person would put it to themselves. Each must make sense by itself in a month: no "today", no "he" without a name.
- `on`: the entries that show it, by their ids.
- What the other did counts more than what they said. What they only say is so stays something they say. An offer is not an agreement before it was accepted, and a question is not a yes. The person's own words show what they themselves offered or refused, and nothing about the other.
- Once is once: say "once". An excuse may be true. People have reasons that are not in the record. Good things count as much as bad ones.
%s
- `tell`: what the person should bring up with someone when they next meet, because of what this night made clear: above all the answer to something large that they had wanted to sleep on. Weigh it with all that stands here, and say what they decided. Mostly empty.
- `no_place`: something that should be remembered and fits no section. Mostly empty.
- Outside `tell`, do not say what to do next. You know only what is written in the message.""" % agreed.how(True)


class Documents(Impressions):
    """Needs People and Matters. The record and its entries are read as in impressions.py."""
    name = "documents"
    DAY, LONGEST, SHOWN = 1440, 400, 120
    NOTED = 30          # minutes back in which the words lie that a note rests on

    def __init__(self):
        super().__init__()
        self.lines, self.noted, self.heard_of = 0, [], 0
        self.to_tell = {"n": 0, "items": []}    # what is to be brought up, decided at night (talk.py)
        self.unfit = []         # notes of the day whose switches could not be set, and why
        self.gone = []          # lines that were dropped or changed: {"who", "id", "section", "so", "on", "since", "until"}

    def step(self, state, percept, rng):
        self.clock += percept["nature"].tick_minutes
        for a in percept["answers"]:
            if self.waiting and a["id"] == self.waiting["id"]:
                self.answered(a["answer"], percept["nature"], {**state.get("known", {}), **percept["seen"]})
        new, thoughts = state.get("noted_down") or {"n": 0}, []
        if new["n"] != self.heard_of:
            self.heard_of = new["n"]
            for x in new["notes"]:
                self.note(x, state, percept)
        if self.clock % self.DAY < percept["nature"].tick_minutes and not self.waiting:
            who = [n for n in sorted(state.get("people", {})) if self.touched(n, state)]
            if who:
                thoughts = [self.think(who, state, percept)]
        return {"thoughts": thoughts, "documents": self.of, "agreed": agreed.in_force(self.of, percept["nature"].temperament, self.clock), "night_says": self.to_tell}

    def touched(self, who, state):
        """Did anything pass between the two since the document was written? To have seen the other fishing is not enough."""
        return any(e[5] or e[2] > 0 for e in self.entries(who, state) if e[1] > self.last.get(who, -1))

    # ---- lines

    def write(self, who, section, so, on, own, switches=None):
        self.lines += 1
        if (switches or {}).get("unfit"):
            self.unfit.append({"minute": self.clock, "so": so, "why": switches["unfit"]})
        doc = self.of.get(who) or {"minute": self.last.get(who, -1), "lines": {}}
        self.of = {**self.of, who: {**doc, "lines": {**doc["lines"], f"l{self.lines}": {"section": section, "so": so, "on": on, "since": self.clock, "own": own, **(switches or {})}}}}

    def strike(self, who, id):
        doc = self.of[who]
        self.gone.append({"who": who, "id": id, **doc["lines"][id], "until": self.clock})
        self.of = {**self.of, who: {**doc, "lines": {i: x for i, x in doc["lines"].items() if i != id}}}

    def text(self, so):
        so = " ".join(str(so).split())
        if not so or len(so) > self.LONGEST:
            raise ValueError("it is empty or too long")
        return so

    def note(self, x, state, percept):
        """Written down in the middle of the day by whoever spoke. It rests on what was said just now, and on what the lines it replaces rested on:
        the yes comes today, and the offer came yesterday."""
        who, before = x["with"], []
        for i in x["ends"]:
            if i in self.of.get(who, {"lines": {}})["lines"]:
                before += self.of[who]["lines"][i]["on"]
                self.strike(who, i)
        if x["so"]:
            said = [d for d in state["people"].get(who, {"dealings": ()})["dealings"][-20:] if d["how"] == "said" and self.clock - d["when"] <= self.NOTED][-4:]
            before = [d for d in state["people"].get(who, {"dealings": ()})["dealings"] if d["id"] in before and d not in said]
            said = before + said
            own = all(d["by"] == "me" for d in said)
            switches = agreed.fitting(x, who, percept["nature"], {**state.get("known", {}), **percept["seen"]}, x["section"], own, self.clock)
            self.write(who, x["section"], x["so"], [d["id"] for d in said], own, switches)

    # ---- the night

    def think(self, people, state, percept):
        profile, parts, asked = percept["nature"].temperament, [], {}
        for who in people:
            last, all_, doc = self.last.get(who, -1), self.entries(who, state), self.of.get(who, {"lines": {}})
            used = {i for x in doc["lines"].values() for i in x["on"]}
            new, old = [e for e in all_ if e[1] > last][-self.SHOWN:], [e for e in all_ if e[1] <= last and e[0] in used]
            show = lambda es: [f"- [{e[0]}] {how_long_ago(self.clock - e[1])}: {e[6]}" for e in es] or ["- nothing"]
            parts += ["", f"==== {who} ====", f"The document about {who} until now:"]
            for s, title in SECTIONS.items():
                rows = [(i, x) for i, x in doc["lines"].items() if x["section"] == s]
                parts += [f"{s} ({title}; at most {MOST[s]} lines):"] + ([f"- [{i}] {x['so']} (written {how_long_ago(self.clock - x['since'])}, rests on {', '.join(x['on']) or 'nothing'}{''.join('; ' + y for y in agreed.tell_switches(x, who, self.clock))}{'; NOT IN FORCE, because ' + x['unfit'] if x.get('unfit') else ''})" for i, x in rows] or ["- nothing"])
            parts += ["", "Promises, as counted:"] + ([f"- {x}" for x in tell_promises(state, who, self.clock)] or ["- none"])
            parts += (["", "What the older lines rest on:"] + show(old) if old else []) + ["", "What this day brought, the latest last:" if last >= 0 else "What was between you so far, the latest last:"] + show(new)
            left = [tell_matter(m, self.clock) for m in state.get("matters", ()) if m["with"] == who and m["kind"].startswith("asked")]
            parts += ["", "Asked, and not settled yet:"] + [f"- {x}" for x in left] if left else []
            took = [tell_matter(m, self.clock) for m in state.get("matters", ()) if m["with"] == who and m["kind"] == "taken by me"]
            parts += ["", "Taken without leave, and not put right. Only the person knows of it, unless it says that the other saw it:"] + [f"- {x}" for x in took] if took else []
            asked[who] = {"ids": [e[0] for e in old + new], "mine": [e[0] for e in old + new if e[4] == "me" and e[5]], "since": last}
            self.last[who] = self.clock
        self.count += 1
        self.waiting = {"id": f"i{self.count}", "minute": self.clock, "asked": asked}
        lines = [f"Who the person is: {profile['who']}"] if profile.get("who") else []
        lines += [f"What they hold to: {x}" for x in profile.get("holds", ())] + ["", '"You" is the person.'] + parts
        thing = lambda **p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}
        text, one_of, many = {"type": "string"}, lambda x: {"type": "string", "enum": list(x)}, lambda x: {"type": "array", "items": x}
        switches = agreed.fields(percept["nature"], state.get("known", {}), True)
        entry = one_of(dict.fromkeys(i for x in asked.values() for i in x["ids"]))
        had = [i for who in people for i in self.of.get(who, {"lines": {}})["lines"]]
        return {"id": self.waiting["id"], "cost_ticks": percept["nature"].ticks(self.MINUTES), "model": "opus", "request": claude_request("opus", SYSTEM, "\n".join(lines), thing(
            thought={"type": "string", "description": "one or two sentences: what this day changed"},
            old=many(thing(line=one_of(had or ["none"]), do=one_of(["keep", "change", "drop"]), so={"type": "string", "description": "the new words, only for change; give its `may_use`, `lets_use` and `instead` anew as well"}, on=many(entry), **switches)),
            new=many(thing(person=one_of(people), section=one_of(SECTIONS), so=text, on=many(entry), **switches)), tell=many(thing(person=one_of(people), about=text)), no_place=text))}

    def answered(self, answer, nature, known):
        asked, self.waiting = self.waiting, None
        refused, done = [], {"kept": 0, "changed": 0, "dropped": 0, "new": 0}
        whose = {i: who for who in asked["asked"] for i in self.of.get(who, {"lines": {}})["lines"]}
        def attempt(x, go):
            try:
                go()
            except (ValueError, TypeError, KeyError) as e:
                refused.append(f"{x.get('so') or x.get('line')}: {e}")
        def old(x):
            who = whose[x["line"]]
            line = self.of[who]["lines"][x["line"]]
            if x["do"] == "drop":
                self.strike(who, x["line"])
                done["dropped"] += 1
            elif x["do"] == "change":
                so, on, own = self.text(x["so"]), *self.rests(x["on"], asked["asked"][who], line["section"])
                switches = agreed.fitting(x, who, nature, known, line["section"], own, self.clock)
                self.strike(who, x["line"])
                self.write(who, line["section"], so, on, own, switches)
                done["changed"] += 1
        def new(x):
            who, section = x["person"], x["section"]
            so, on, own = self.text(x["so"]), *self.rests(x["on"], asked["asked"][who], section)
            switches = agreed.fitting(x, who, nature, known, section, own, self.clock)
            have = [y for y in self.of.get(who, {"lines": {}})["lines"].values() if y["section"] == section]
            if any(y["so"] == so for y in have):
                raise ValueError("it is there already")
            if len(have) >= MOST[section]:
                raise ValueError(f"no room under {section}")
            self.write(who, section, so, on, own, switches)
            done["new"] += 1
        for x in sorted(answer["old"], key=lambda x: x.get("do") != "drop"):
            attempt(x, lambda: old(x))
        for x in answer["new"]:
            attempt(x, lambda: new(x))
        told = [{"person": x["person"], "about": self.text(x["about"])} for x in answer.get("tell", ()) if x.get("person") in asked["asked"] and 0 < len(str(x.get("about", "")).strip()) <= self.LONGEST]
        if told:
            self.to_tell = {"n": self.to_tell["n"] + 1, "items": told}
        for who in asked["asked"]:
            self.of = {**self.of, who: {**self.of.get(who, {"lines": {}}), "minute": asked["minute"]}}
        done["kept"] = sum(len(self.of[w]["lines"]) for w in asked["asked"]) - done["changed"] - done["new"]
        self.history.append({"minute": asked["minute"], "people": list(asked["asked"]), "thought": answer["thought"], **done, "refused": refused, "no_place": answer["no_place"],
                             "after": {w: dict(self.of[w]["lines"]) for w in asked["asked"]}})

    def rests(self, on, asked, section):
        """What a line rests on, and whether that is only one's own words: enough for what one offered, refused or wants to ask, and for nothing about the other."""
        on = list(dict.fromkeys(on))
        if not on or set(on) - set(asked["ids"]):
            raise ValueError("it rests on nothing that was shown about this person")
        own = not set(on) - set(asked["mine"])
        if own and section not in ("stand", "open"):
            raise ValueError("it rests on nothing but one's own words")
        return on, own
