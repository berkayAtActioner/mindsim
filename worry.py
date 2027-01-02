"""Worry: a reason to act before it happens again. Plain code; no model is called, and it knows no world.

What one lived through or was told raises it, quiet days let it fade. By itself it only makes one see to the door (the skill that the
profile names under "guard"). The planner and the night are told of it, and what else follows is for them. docs/design/safety.md says why.

Published: state["worry"] = {"level": 0 to 1, "n": how often something of one's own raised it, "causes": [{"when", "kind", "text", "much", "own"}]}
           state["cares"] = goals of its own (Goals reads them)
"""
from agreed import granted
from mind import PERSON, Module
from people import how_long_ago, near, tell_loss, uses_up

NOT_THEMSELVES = (PERSON, "somebody", "tracks")     # kinds of things that are not in `paths` and no animals either


def creatures(percept):
    """What is here, moves and is nobody: it has no place one could go to."""
    ways = percept.get("paths")
    return sorted(n for n, x in percept["seen"].items() if ways and n not in ways and x["minutes"] == 0 and x["kind"] not in NOT_THEMSELVES)


def at_home(percept):
    return bool(set(percept["nature"].temperament.get("mine", ())).intersection(near(percept)))


def unknown_here(percept):
    return sorted(n for n, x in percept["seen"].items() if x["kind"] == "somebody" and x["minutes"] == 0)


def away(percept):
    """Who lives here too and is not to be seen. In the dark that may be the somebody over there."""
    return [w for w in percept["nature"].temperament.get("with", ()) if w not in percept["seen"]]


def strangers(percept):
    """Whoever one cannot make out, beyond those who live here and may well be it. A thief can be taken for one's own."""
    return unknown_here(percept)[len(away(percept)):]


def takers(state, percept):
    """Who is taking or using up what is one's own right now, without leave: [(who, thing)]."""
    nature, lets = percept["nature"], (state.get("agreed") or {}).get("lets", {})
    out = []
    for n, x in sorted(percept["seen"].items()):
        if x["kind"] != PERSON or x["minutes"] != 0 or n in nature.temperament.get("with", ()):
            continue
        verb, _, thing = str(x.get("state", {}).get("doing", "")).partition(", ")
        if thing in nature.temperament.get("mine", ()) and uses_up(nature, verb.replace(" ", "_")) and not granted(lets, thing, n):
            out.append((n, thing))
    return out


class Worry(Module):
    name = "worry"
    HALF = 2 * 1440         # minutes in which it halves
    AGAIN = 360             # the same kind of thing counts once in so long
    ACTS = 0.15             # from here on one sees to the door
    FORGET = 0.02
    LEFT_OFF = 3            # minutes: what somebody took is known a moment after they have done it

    tries = False           # whether somebody who was stopped in time counts as well

    def __init__(self, tries=False):
        if tries:
            self.tries, self.at = True, {}          # who -> [which thing, when last seen at it]
        self.clock, self.n, self.lost, self.warned = 0, 0, 0, 0
        self.causes = []        # {"when", "kind", "text", "much", "own"}

    def raise_(self, kind, much, text, own=True):
        last = next((c for c in reversed(self.causes) if c["kind"] == kind), None)
        if last and self.clock - last["when"] < self.AGAIN:
            last["much"] = max(last["much"], much)
            return
        self.causes.append({"when": self.clock, "kind": kind, "text": text, "much": much, "own": own})
        self.n += own

    def step(self, state, percept, rng):
        nature, profile = percept["nature"], percept["nature"].temperament
        self.clock += nature.tick_minutes
        self.causes = [c for c in self.causes if self.now(c) > self.FORGET]
        mine, home = set(profile.get("mine", ())), at_home(percept)
        lost = state.get("missing", ())
        new, self.lost = lost[self.lost:], len(lost)
        for x in new:
            if x.get("may") and set(x["about"]) <= set(x["may"]):
                continue                # whoever may use it has used it
            if x.get("into"):
                self.raise_(f"loss {x['thing']}", .1, tell_loss(x))
            elif "text" in x:
                self.raise_(f"broken {x['thing']}", .4, f"you found that {x['text']}")
            else:
                self.raise_(f"loss {x['thing']}", .15 + .35 * (x["was"] - x["is"]) / max(x["was"], 1), f"there was less {x['what']} in your {x['thing']} than you had left, and you did not see why")
        for d in state.get("dealt", ()):
            if d["how"] == "used me" and not d.get("leave") and d["who"] not in profile.get("with", ()):
                self.raise_(f"{d['who']} takes", .2, d["text"])
            elif d["how"] == "harmed me" and nature.verbs.get(d["did"], {}).get("harms"):
                self.raise_(f"{d['who']} harms", .4 if d["did"] == "strike" else .2, d["text"])
        if self.tries:
            self.attempts(state, percept)
        beasts = creatures(percept)
        for e in percept["events"]:
            if e["type"] == "noise" and (e.get("thing") in beasts or home and e.get("thing") in mine):
                self.raise_(f"noise {e['thing']}", .3, e["text"])
            elif e["type"] == "noise":
                self.raise_("far", .1, e["text"])
            elif e["type"] == "hurt" and (beasts or unknown_here(percept)):     # thorns hurt as well, and are nothing to fear at night
                self.raise_("wound", .5, e["text"])
        if home and percept["senses"].get("dark") and strangers(percept):
            self.raise_("somebody", .2, "somebody you could not make out was at your home in the dark")
        for h in state.get("heeded", ()):
            if h.get("danger"):
                self.raise_(f"told by {h['by']}", .15, f"{h['text']} (you have only their word for it)", own=False)
        level = 1.0
        for c in self.causes:
            level *= 1 - self.now(c)
        level = round(1 - level, 3)
        return {"worry": {"level": level, "n": self.n, "causes": [{k: c[k] for k in ("when", "kind", "text", "much", "own")} for c in self.causes[-6:]]}, "cares": self.cares(level, profile, state, percept)}

    def attempts(self, state, percept):
        for d in state.get("dealt", ()):
            if d["how"] == "used me":           # they got it: that is counted above
                self.at.pop(d["who"], None)
        for who, thing in takers(state, percept):
            self.at[who] = [thing, self.clock]
        for who, (thing, when) in list(self.at.items()):
            if self.clock - when >= self.LEFT_OFF:
                del self.at[who]
                self.raise_(f"{who} tries", .15, f"{who} was about to take from your {thing} without having asked you, and as far as you saw got nothing")

    def now(self, c):
        return c["much"] * .5 ** ((self.clock - c["when"]) / self.HALF)

    def cares(self, level, profile, state, percept):
        skill = profile.get("guard")
        if level < self.ACTS or not skill or state.get("alarm", {}).get("on"):
            return []
        # Nobody is barred out who lives here. With a lock they have a key.
        door = {**state.get("known", {}), **percept["seen"]}.get(profile.get("door"), {})
        if not door.get("state", {}).get("lock") and percept["senses"].get("dark") and len(away(percept)) > len(unknown_here(percept)):
            return []
        return [{"aim": "be safe at home", "skill": skill, "pull": round(.4 + .6 * level, 2), "quick": True}]


def tell_worry(worry, clock):
    """For whoever thinks. What to make of it is not said."""
    level = worry["level"]
    how = "not worried" if level < .1 else "a little uneasy" if level < .25 else "worried" if level < .6 else "very worried"
    return [f"How safe you feel: {how}." + (" What is behind it:" if worry["causes"] and level >= .1 else "")] + [f"- {how_long_ago(clock - c['when'])}: {c['text']}" for c in worry["causes"] if level >= .1]
