"""STAGE 3. Mood, and memory of single events. Plain code, no model.

Recall does not influence the gut. It only gives deliberation something to
think about.
"""
import math

from mind import IDLE, PERSON, WANDER, Module


def tone(gain):
    """How good or bad a change in discomfort feels, from -1 to 1."""
    return math.tanh(gain / 0.05)


class Mood(Module):
    """A slow running average of how recent errands turned out."""
    name = "mood"

    def __init__(self, rate=0.1):
        self.rate, self.level = rate, 0.0

    def step(self, state, percept, rng):
        done = state.get("episode")
        if done is not None:
            self.level += self.rate * (tone(sum(done[2])) - self.level)
        return {"mood": self.level}


class EpisodicMemory(Module):
    """Stores each finished errand; at each decision, brings a few back.

    Unlike the value table, the match is graded: being very hungry at dusk
    still recalls being fairly hungry at noon. Needs are kept as shares of
    their best, so 1 is always good, whatever units the world uses.
    """
    name = "memory"

    def __init__(self, keep=500, recall=8, per_place=2):
        self.keep, self.n_recall, self.per_place = keep, recall, per_place
        self.episodes, self.tried = [], {}
        self.clock = 0              # the actor's own count of minutes lived
        self.decision = 0
        self.start = None           # (minute, needs, setting) when the errand began

    def step(self, state, percept, rng):
        self.clock += percept["nature"].tick_minutes
        done, new = state.get("episode"), state.get("decision", 0) != self.decision
        needs = {k: 1 - d for k, d in percept["deficit"].items()}
        nature = percept["nature"]
        if done is not None and self.start is not None:
            self.store(done, state, needs, nature)
        if not new:
            return {}
        self.decision = state["decision"]
        self.start = (self.clock, needs, percept["setting"])
        found, familiarity = self.recall(
            needs, percept["setting"], state.get("mood", 0.0), nature.weight)
        return {"recalled": found, "familiarity": familiarity,
                "recent": [self.view(e) for e in self.episodes[-5:]],
                "tried": dict(self.tried)}

    def store(self, done, state, needs, nature):
        began, before, setting = self.start
        place = done[1]
        kind = {WANDER: "wander", IDLE: "stay"}.get(place) or state["known"].get(place, {"kind": PERSON})["kind"]
        self.episodes.append({
            "place": place, "kind": kind, "began": began, "ended": self.clock,
            "setting": setting, "before": before,
            "change": {k: needs[k] - before[k] for k in needs},
            "tone": tone(nature.discomfort({k: 1 - v for k, v in before.items()})
                         - nature.discomfort({k: 1 - v for k, v in needs.items()}))})
        self.tried[place] = self.tried.get(place, 0) + 1
        if len(self.episodes) > self.keep:      # forget what is dull and old
            older = self.episodes[:self.keep // 2]
            self.episodes.remove(min(older, key=lambda e: abs(e["tone"])))

    @staticmethod
    def similarity(e, needs, setting, weight):
        gap = sum(weight[k] * (e["before"][k] - needs[k]) ** 2 for k in needs)
        return math.exp(-gap / (2 * 0.2 ** 2)) * (1.0 if e["setting"] == setting else 0.7)

    def recall(self, needs, setting, mood, weight):
        """Returns the memories that come to mind, and how familiar this is (0 to 1)."""
        scored, familiarity = [], 0.0
        for i, e in enumerate(self.episodes):
            alike = self.similarity(e, needs, setting, weight)
            familiarity = max(familiarity, alike)
            hours = (self.clock - e["ended"]) / 60
            scored.append((alike + 0.5 * (1 + hours) ** -0.3 + 0.3 * mood * e["tone"], i))
        # A few per place at most, or one routine would crowd out all else.
        found, count = [], {}
        for _, i in sorted(scored, reverse=True):
            e = self.episodes[i]
            if count.get(e["place"], 0) < self.per_place:
                count[e["place"]] = count.get(e["place"], 0) + 1
                found.append(self.view(e))
                if len(found) == self.n_recall:
                    break
        return found, familiarity

    def view(self, e):
        return {**e, "ago": self.clock - e["ended"]}
