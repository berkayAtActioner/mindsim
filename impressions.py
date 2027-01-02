"""What one thinks of a person: a few lines, drawn at night from the record of what was between the two.

    code   picks the night and the person, by what has happened since the last time
    Opus   reads the record and writes at most four lines, each with the entries it rests on and those against it
    code   refuses a line whose entries do not exist, or that rests only on one's own words, and counts what each rests on

people.py keeps the record; this never changes it, and decides nothing by itself. The lines are read by whoever talks, plans or
judges what matters (`tell_people`). Nothing here knows which world it is in. docs/design/neighbours.md says why (step 5).

Published: state["impressions"] = {person: {"minute", "lines": [{"so", "on": [entry id], "against": [entry id]}, ...]}}

Not in MODULES: pass it as an extra, together with people.py (`Village(..., impressions=True)`).
"""
from mind import Module
from models import claude_request
from people import how_long_ago, tell_deal, tell_loss, tell_matter, tell_may, told_of, tell_signs

SYSTEM = """It is night, and a person thinks about somebody they know. From the record of what was between the two you say what they make of the other: what this one is like to deal with, what can be relied on, what this one seems to want. \
They will read your lines for weeks before they speak with the other, promise something or believe something. An unfair line does harm, and so does a blind one.

- At most four lines, one or two plain sentences each (under 300 letters), in words the person would use to themselves. Fewer is better. None is a good answer if nothing can be said yet.
- `on`: the entries that show it, by their ids. `against`: entries that speak against it. Look for these too.
- What the other did counts more than what they said. What they only say is so stays something they say; where it stands beside what was known at that time, compare the two.
- The person's own words prove nothing about the other: having thanked for something does not mean that it was done.
- Once is once: say "once", and do not make a character of it. An excuse may be true. People have reasons that are not in the record.
- Good things count as much as bad ones. Something given in return for something is a trade and no gift.
- Your lines replace the ones from before. Keep what still holds, change what the new entries change, and drop what does not matter any more.
- Do not say what to do next. Someone else decides that. You know only what is written in the message."""


class Impressions(Module):
    """Needs People and Matters."""
    name = "impressions"
    NIGHT = 1440
    ENOUGH = 3          # so much must have happened since the last time
    GAP = 2 * 1440      # between two thoughts about the same person, unless something grave happened
    MOST, LONGEST = 4, 400      # lines, and letters in one
    NEW, OLD = 60, 40   # entries shown: the latest since the last time, and what weighed before that
    MINUTES = 30

    def __init__(self):
        self.clock, self.count = 0, 0
        self.of = {}            # person -> what is thought of them
        self.last = {}          # person -> when they were last thought about
        self.waiting = None
        self.history = []

    def step(self, state, percept, rng):
        self.clock += percept["nature"].tick_minutes
        thoughts = []
        for a in percept["answers"]:
            if self.waiting and a["id"] == self.waiting["id"]:
                self.answered(a["answer"])
        if self.clock % self.NIGHT < percept["nature"].tick_minutes and not self.waiting:
            found = [(grave, weight, who) for who in sorted(state.get("people", {})) for weight, grave in [self.news(who, state)]
                     if grave or weight >= self.ENOUGH and self.clock - self.last.get(who, -self.GAP) >= self.GAP]
            if found:
                thoughts = [self.think(max(found)[2], state, percept)]        # the others have their turn another night
        return {"thoughts": thoughts, "impressions": self.of}

    # ---- the record

    def entries(self, who, state):
        """[(id, minute, weight, grave, by whom, text)], oldest first."""
        out, deeds = [], {m.get("deed") for m in state.get("settled", ()) if m["with"] == who} - {None}
        for d in state["people"][who]["dealings"]:
            if d["id"] in deeds:            # told with the promise that it kept: one thing between two people counts once
                continue
            how, theirs = d["how"], d["by"] == who
            weight = {"used me": 3, "harmed me": 3, "harmed them": 2, "helped me": 2, "helped them": .5, "used them": .5, "seen": 0}.get(how, 2 if d.get("claim") else .2 if theirs else 0)
            beside = f" (you have only their word for it{'; you knew then: ' + d['beside'] if d.get('beside') else ''})" if d.get("claim") else ""
            weight = .5 if d.get("leave") else weight
            out.append((d["id"], d["when"], weight, how == "used me" and not d.get("leave"), d["by"], how == "said", tell_deal(d) + beside))
        out += [(d["id"], d["when"], .2, False, o, True, f"{tell_deal(d)} (about {who}; you have only {o}'s word for it)") for o, d in told_of(state, who)]
        for m in state.get("settled", ()):
            if m["with"] == who and (m["state"] not in ("answered", "said anew") or m.get("deed")):
                promised = m["kind"] == "promised me"
                out.append((m["id"], m["ended"], 3 if promised and m["state"] != "taken back" else 1, promised and m["state"] == "broken", None, False, tell_matter(m)))
        for i, x in enumerate(state.get("missing", ())):
            if who in x["about"] and x.get("into"):
                out.append((f"x{i + 1}", x["when"], .2 if x.get("may") else .5, False, None, False, f"{tell_loss(x)}{tell_may(x)}"))
            elif who in x["about"]:
                out.append((f"x{i + 1}", x["when"], .5 if x.get("may") else 2, not x.get("may"), None, False, (x["text"] if "text" in x else f"there was less {x['what']} in your {x['thing']} than you had left") + f", and you did not see why{tell_signs(x)}; seen near in the hours before: {', '.join(x['about'])}{tell_may(x)}"))
        return sorted(out, key=lambda e: e[1])

    def news(self, who, state):
        new = [e for e in self.entries(who, state) if e[1] > self.last.get(who, -1)]
        return sum(e[2] for e in new), any(e[3] for e in new)

    # ---- asking

    def think(self, who, state, percept):
        profile, last, all_ = percept["nature"].temperament, self.last.get(who, -1), self.entries(who, state)
        was = self.of.get(who, {"lines": []})["lines"]
        used = {i for x in was for i in x["on"] + x["against"]}
        new = [e for e in all_ if e[1] > last][-self.NEW:]
        old = [e for e in all_ if e[1] <= last and (e[2] >= 1 or e[0] in used)][-self.OLD:]
        show = lambda es: [f"- [{e[0]}] {how_long_ago(self.clock - e[1])}: {e[6]}" for e in es] or ["- nothing"]
        lines = [f"Who the person is: {profile['who']}"] if profile.get("who") else []
        lines += [f"What they hold to: {x}" for x in profile.get("holds", ())]
        lines += ["", f"The other: {who}. \"You\" is the person.", "", f"What you thought of {who} until now:"]
        lines += [f"- {x['so']} (rests on {', '.join(x['on'])}{'; against it: ' + ', '.join(x['against']) if x['against'] else ''})" for x in was] or ["- nothing yet"]
        lines += ["", "What weighed before that, the latest last:"] + show(old) if last >= 0 else []
        lines += ["", "What is new, the latest last:"] + show(new)
        left = [tell_matter(m, self.clock) for m in state.get("matters", ()) if m["with"] == who]
        if left:
            lines += ["", "Still open between you:"] + [f"- {x}" for x in left]
        self.count += 1
        ids = [e[0] for e in old + new]
        self.last[who] = self.clock
        self.waiting = {"id": f"i{self.count}", "who": who, "minute": self.clock, "since": last, "ids": ids,
                        "mine": [e[0] for e in old + new if e[4] == "me" and e[5]]}
        entry = {"type": "array", "items": {"type": "string", "enum": ids}}
        thing = lambda **p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}
        return {"id": self.waiting["id"], "cost_ticks": percept["nature"].ticks(self.MINUTES), "model": "opus", "request": claude_request("opus", SYSTEM, "\n".join(lines), thing(
            thought={"type": "string", "description": "one or two sentences: what the new entries show"},
            lines={"type": "array", "items": thing(so={"type": "string"}, on=entry, against=entry), "description": "at most four"}))}

    def answered(self, answer):
        asked, self.waiting = self.waiting, None
        good, refused = [], []
        for x in answer["lines"]:
            try:
                good.append(self.check(x, asked, good))
            except (ValueError, TypeError, KeyError) as e:
                refused.append(f"{x.get('so')}: {e}")
        if good or not answer["lines"]:             # nothing usable: what was thought before stays
            self.of = {**self.of, asked["who"]: {"minute": asked["minute"], "lines": good}}
        self.history.append({**asked, "thought": answer["thought"], "lines": good, "refused": refused})

    def check(self, x, asked, good):
        so, on, against = " ".join(str(x["so"]).split()), list(dict.fromkeys(x["on"])), list(dict.fromkeys(x["against"]))
        if not so or len(so) > self.LONGEST:
            raise ValueError("it is empty or too long")
        if len(good) == self.MOST:
            raise ValueError(f"more than {self.MOST}")
        if any(so == g["so"] for g in good):
            raise ValueError("said twice")
        if set(on + against) - set(asked["ids"]):
            raise ValueError("it names entries that were not shown")
        if not set(on) - set(asked["mine"]):
            raise ValueError("it rests on nothing but one's own words")
        return {"so": so, "on": on, "against": [i for i in against if i not in on]}
