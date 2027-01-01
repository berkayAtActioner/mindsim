"""What two people hold of the same words, side by side. Plain code for whoever looks at a life; no mind ever sees it.

An agreement is in two heads: each mind has its own model call to say what words mean, and nobody compares the two. Here they are compared.

    ledger = Ledger()
    ledger.watch(life)          after every minute
    ledger.deals(life)          every promise and request, with the note of each side and how far they agree
    ledger.marks(life)          the counts behind marks 0 to 4 of docs/design/two-minds.md, which says how each is counted

It needs minds with people.py and talk.py, and a world that can say what a person's name for a thing stands for (`real`, in neighbours.py).
"""
import copy

DAY = 1440
MIRROR = {"promised by me": "promised me", "asked by me": "asked me"}       # the speaker's note, and the hearer's
REPLIES = ("agree", "refuse", "put off", "answer")
APART, NEAR = 360, 60       # minutes: terms this far apart are still the same; notes of different acts this near are about the same words
AGAIN = 2 * DAY             # asked once more so soon after an answer
QUIET = 20                  # minutes without a word, and it is another talk


def same_act(a, b):
    """Two acts as (who, verb, target, goods): the same? Goods may be named more or less exactly, but not by one side only."""
    return a is not None and b is not None and a[:3] == b[:3] and bool(a[3]) == bool(b[3]) and (not a[3] or bool(a[3] & b[3]))


class Ledger:
    def __init__(self):
        self.said = []          # (minute, by, to, words) as heard
        self.notes = []         # what a mind took down, as it was at that minute
        self.known = set()

    def watch(self, life):
        for name, mind in life.minds.items():
            if not hasattr(mind, "modules"):
                continue
            for e in life.world.bodies[name].events:
                if e["type"] == "heard" and {name, "you"} & set(e["to"]):
                    self.said.append((life.tick, e["by"], name, e["words"]))
            matters = mind.module("matters")
            for m in [*matters.over[-8:], *matters.open]:
                if (name, m["id"]) not in self.known:
                    self.known.add((name, m["id"]))
                    if m["kind"] != "taken by me":
                        self.notes.append({"head": name, "t": life.tick, "needs": self.act(m["needs"], name, life.world), "if": self.look(m.get("if"), name, life.world), **copy.deepcopy({k: m.get(k) for k in ("id", "kind", "with", "what", "by", "after", "counts")}), **({"start": (m["when"], m["from"])} if "when" in m else {})})

    @staticmethod
    def look(x, name, world):
        return x and ("looks", "not" if x["not"] else "so", world.real(world.bodies[name], x["thing"]), frozenset(x["looks"]))

    @staticmethod
    def act(n, name, world):
        """An act by names that are the same for everybody."""
        if not n:
            return None
        real = lambda x: name if x == "me" else world.real(world.bodies[name], x)
        if "tell" in n:
            return (real(n["who"]), "tell", real(n["with"]), frozenset())
        if "look_at" in n:
            return (real(n["who"]), "look at", real(n["look_at"]), frozenset())
        goods = n.get("what") or []
        return (real(n["who"]), n.get("did", "be at"), real(n["at"] if "at" in n else n["target"]), frozenset([goods] if isinstance(goods, str) else goods))

    # ---- side by side

    def condition(self, note):
        """What a promise hangs on, as an act, or its words if it names none. If it also hangs on how something looks, then that."""
        if note.get("if"):
            return note["if"]
        if not note["after"]:
            return None
        on = [x for x in self.notes if x["head"] == note["head"] and x["with"] == note["with"] and x["what"] == note["after"] and x["t"] <= note["t"] + 1]
        return on[-1]["needs"] if on and on[-1]["needs"] else ("words", note["after"])

    def differ(self, a, b):
        """In what two notes of one promise differ: [] if they mean the same."""
        out = [] if same_act(a["needs"], b["needs"]) else ["act"]
        x, y = self.condition(a), self.condition(b)
        if x is None and y is None:
            pass
        elif x is None or y is None or "words" in (x[0], y[0]) or not same_act(x, y):
            out.append("condition")
        if (a["by"] is None) != (b["by"] is None) or a["by"] is not None and abs(a["by"] - b["by"]) > APART:
            out.append("term")
        if "start" in a and "start" in b and self.starts(a, b):
            out.append("start")
        return out

    @staticmethod
    def starts(a, b):
        """Does one think that it is to be done now, and the other later? That "in spring" is in so many hours is the same thing said twice."""
        (when, at), (when_, at_) = a["start"], b["start"]
        if when and when_:
            return when != when_
        return bool(when or at - a["t"] > APART) != bool(when_ or at_ - b["t"] > APART)

    def pair(self, kind):
        """[(the speaker's note or None, the hearer's or None)]"""
        mine, theirs = [x for x in self.notes if x["kind"] == kind], [x for x in self.notes if x["kind"] == MIRROR[kind]]
        near = []
        for i, a in enumerate(mine):
            for j, b in enumerate(theirs):
                late, alike = b["t"] - a["t"], same_act(a["needs"], b["needs"])
                if (a["head"], a["with"]) == (b["with"], b["head"]) and -10 <= late <= (DAY if alike else NEAR):
                    near.append((not alike, len(self.differ(a, b)), abs(late), i, j))         # two offers that cross leave two notes of one act each: the one that fits belongs to it
        pairs, left, right = [], set(range(len(mine))), set(range(len(theirs)))
        for *_, i, j in sorted(near):
            if i in left and j in right:
                left.remove(i)
                right.remove(j)
                pairs.append((mine[i], theirs[j]))
        return sorted(pairs + [(mine[i], None) for i in left] + [(None, theirs[j]) for j in right], key=lambda p: (p[0] or p[1])["t"])

    def ending(self, note, life):
        """(how it stands in that head now, when it ended)"""
        x = life.minds[note["head"]].module("matters")
        m = next(m for m in [*x.over, *x.open] if m["id"] == note["id"])
        return m["state"], m.get("ended")

    def words(self, note):
        """The sentence a note is about: the last one before it, by whoever is to do it or asks."""
        by = note["head"] if note["kind"].endswith("by me") else note["with"]
        return next((w for t, b, to, w in reversed(self.said) if t <= note["t"] and {b, to} == {note["head"], note["with"]} and b == by), "")

    def replied(self, note, life, words):
        """[(minute, tone)] of what the other said to that very sentence within a day."""
        return [(h["minute"], h["tone"]) for h in life.minds[note["with"]].module("talk").history
                if h["spoken"] and h["with"] == note["head"] and note["t"] - 2 <= h["minute"] <= note["t"] + DAY and words and any(words in x for x in h["about"])]

    def deals(self, life):
        out = []
        for kind in MIRROR:
            for a, b in self.pair(kind):
                one = a or b
                out.append({"kind": "promise" if kind.startswith("promised") else "request", "t": one["t"], "by": a["head"] if a else b["with"], "to": a["with"] if a else b["head"], "speaker": a, "hearer": b,
                            "acts": any(x and x["needs"] for x in (a, b)), "differ": self.differ(a, b) if a and b else ["only in the head of " + one["head"]],
                            "ends": {x["head"]: self.ending(x, life) for x in (a, b) if x}, "words": self.words(one),
                            "turned down": bool(a) and not b and any(tone == "refuse" for _, tone in self.replied(a, life, self.words(a)))})
        return sorted(out, key=lambda d: d["t"])

    # ---- the marks

    def talks(self):
        """How many sentences each talk had."""
        out, last = [], {}
        for t, a, b, _ in self.said:
            who = frozenset((a, b))
            if who not in last or t - last[who][0] > QUIET:
                last[who] = [t, len(out)]
                out.append(0)
            last[who][0] = t
            out[last[who][1]] += 1
        return out

    def answered(self, d, life):
        """When a request got its answer, or None: by the head of whoever asked, or by what the other said to that very sentence."""
        a = d["speaker"]
        state, ended = self.ending(a, life)
        times = [ended] if state in ("answered", "kept") and ended - a["t"] <= DAY else []
        return min(times + [t for t, tone in self.replied(a, life, d["words"]) if tone in REPLIES], default=None)

    def over_since(self, a, when, until, life):
        """Was what came of the answer done, broken or taken back in between? Then asking once more is a new question."""
        return any(x["head"] == a["head"] and x["kind"] == "promised me" and same_act(x["needs"], a["needs"]) and when - DAY <= x["t"] and (end := self.ending(x, life))[1] is not None and end[0] != "said anew" and when <= end[1] <= until for x in self.notes)

    def again(self, asked, life):
        """[(the request answered, the one that asks for the same)]"""
        out = []
        for i, (d, when) in enumerate(asked):
            a = d["speaker"]
            for e, _ in asked[i + 1:]:
                b = e["speaker"]
                if when is not None and a["head"] == b["head"] and when < b["t"] <= when + AGAIN and (same_act(a["needs"], b["needs"]) if a["needs"] or b["needs"] else a["what"].lower() == b["what"].lower()) and not self.over_since(a, when, b["t"], life):
                    out.append((d, e))
                    break
        return out

    def marks(self, life, most=6):
        """Counts only; they are summed over several lives before they are judged."""
        deals = self.deals(life)
        promises, asked = [d for d in deals if d["kind"] == "promise" and d["acts"] and not d["turned down"]], [(d, self.answered(d, life)) for d in deals if d["kind"] == "request" and d["speaker"]]
        due = []
        for d in promises:
            a = d["speaker"] or d["hearer"]
            state, _ = self.ending(a, life)
            if state in ("kept", "kept late", "broken", "taken back"):
                due.append(state)
        fair = [when for d, when in asked if when is not None or life.tick - d["t"] >= DAY]
        talks = self.talks()
        return {"deals": sum(d["acts"] for d in deals), "promises": len(promises), "same": sum(not d["differ"] for d in promises), "asked": len(fair), "answered": sum(x is not None for x in fair),
                "due": len(due), "kept": sum(x in ("kept", "taken back") for x in due), "talks": len(talks), "cut": sum(n >= most for n in talks), "again": len(self.again(asked, life)), "said": len(self.said),
                "turned down": sum(d["turned down"] and d["kind"] == "promise" for d in deals), "no act": sum(not d["acts"] for d in deals)}


def add(all_):
    return {k: sum(m[k] for m in all_) for k in all_[0]}


def held(m):
    """Marks 0 to 4. A mark about which nothing happened does not hold."""
    share = lambda a, b, least: b > 0 and a >= least * b
    return (m["deals"] >= 12, share(m["same"], m["promises"], 4 / 5), share(m["answered"], m["asked"], 3 / 4), share(m["kept"], m["due"], 2 / 3), m["talks"] > 0 and m["cut"] <= m["talks"] / 4 and not m["again"])


def tell(ledger, life):
    """Every promise and request with both heads beside it."""
    clock = lambda t: f"day {t // DAY} {t % DAY // 60:02}:{t % 60:02}"
    def note(x):
        if x is None:
            return "nothing"
        n = x["needs"]
        return f"{x['what']} [{' '.join([*n[:3], *sorted(n[3])]) if n else 'no act'}; {'by ' + clock(x['by']) if x['by'] is not None else 'no term'}{'; only after: ' + x['after'] if x['after'] else ''}{'; only if ' + ' '.join([*x['if'][1:3], *x['if'][3]]) if x.get('if') else ''}{'' if x['counts'] is None else '; counted on' if x['counts'] else '; not counted on'}]"
    def tell_end(d):
        if d["kind"] == "request":
            when = d["speaker"] and ledger.answered(d, life)
            return f"answered {clock(when)}" if when else "NOT ANSWERED within a day"
        return "turned down" if d["turned down"] else "the same" if not d["differ"] else "DIFFERENT: " + ", ".join(d["differ"])
    out = []
    for d in ledger.deals(life):
        out.append(f"{clock(d['t'])} {d['kind']}, {d['by']} to {d['to']}: \"{d['words']}\"\n" + "\n".join(f"      {who}: {note(x)}" + (f" -> {d['ends'][who][0]}" if x else "") for who, x in ((d["by"], d["speaker"]), (d["to"], d["hearer"])))
                   + f"\n      {tell_end(d)}")
    return "\n".join(out)
