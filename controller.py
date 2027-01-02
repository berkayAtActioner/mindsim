"""The run controller: owns the clock and drives one world and all its minds.

Nothing moves unless told to: step(), run_until() and run() advance time, and
between calls the world is simply paused. Slow thoughts are answered in the
background; the world is held only when an answer falls due and is not there
yet. Neither that wait nor a pause can change a life.
"""
import copy
import json
import os
import random
import threading
from collections import defaultdict
from concurrent.futures import TimeoutError as NotYet

from contract import VERSION
from mind import Mind, Module, Nature


class Paused(Exception):
    """pause() was called while the world was being held for an answer."""


# ---- any mind as plain data

def pack(v):
    """Python values as JSON data, without losing tuples, sets or odd keys."""
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, list):
        return [pack(x) for x in v]
    if isinstance(v, tuple):
        return {"~tuple": [pack(x) for x in v]}
    if isinstance(v, set):
        return {"~set": [pack(x) for x in sorted(v)]}
    if isinstance(v, Module):                               # one that another keeps for itself
        return {"~module": [type(v).__name__, pack(vars(v))]}
    pairs = [[pack(k), pack(x)] for k, x in v.items()]      # anything else must be a dict
    if isinstance(v, defaultdict):
        return {"~counts": pairs}
    if all(isinstance(k, str) and not k.startswith("~") for k in v):
        return dict(pairs)
    return {"~dict": pairs}


def unpack(v):
    if isinstance(v, list):
        return [unpack(x) for x in v]
    if not isinstance(v, dict):
        return v
    if len(v) == 1:
        (tag, x), = v.items()
        if tag == "~tuple":
            return tuple(unpack(i) for i in x)
        if tag == "~set":
            return {unpack(i) for i in x}
        if tag == "~module":
            return load_module(*x)
        if tag in ("~counts", "~dict"):
            d = {unpack(k): unpack(i) for k, i in x}
            return defaultdict(float, d) if tag == "~counts" else d
    return {k: unpack(x) for k, x in v.items()}


def kinds(cls=Module):
    """Every kind of module that exists, by class name."""
    found = {}
    for c in cls.__subclasses__():
        found.update({c.__name__: c, **kinds(c)})
    return found


def load_module(name, inside):
    m = kinds()[name].__new__(kinds()[name])
    vars(m).update(unpack(inside))
    return m


SWITCHES = ("own_use", "by_way", "exact", "invited", "resourceful", "says_which", "sees_through", "shares", "speaks_up", "by_state")       # set on a nature after it was made (villager.py); without them a restored life goes another way


def save_mind(mind):
    return {"switches": {k: v for k, v in vars(mind.nature).items() if k in SWITCHES}, "temperament": pack(mind.nature.temperament), "state": pack(mind.state),
            "modules": [[type(m).__name__, pack(vars(m))] for m in mind.modules]}


def load_mind(data, manifest):
    mind = Mind.__new__(Mind)
    mind.nature = Nature(manifest, unpack(data["temperament"]))
    vars(mind.nature).update(data.get("switches", {}))         # snapshots from before 2026-12-31 have none
    mind.state = unpack(data["state"])
    mind.modules = [load_module(*x) for x in data["modules"]]
    return mind


# ---- the controller

class Controller:
    World = None        # subclasses name the world, so that snapshots can be loaded

    def __init__(self, world, minds, rngs, models=None):
        manifest = world.manifest()
        if manifest["contract"] != VERSION:
            raise ValueError(f"world speaks contract {manifest['contract']}, not {VERSION}")
        self.world, self.minds, self.rngs, self.models = world, minds, rngs, models
        self.thoughts = []          # filed and not yet delivered; plain data
        self.calls = {}             # (who, thought id) -> Future; never saved
        self.news = {}              # what the last tick brought, for conditions
        self.recorder = None        # see recorder.py; a branch starts without one
        self._pause = threading.Event()

    # ---- time

    @property
    def tick(self):
        return self.world.tick

    def living(self):
        return list(self.world.observe())

    def step(self, n=1):
        """Advance n ticks (fewer if everyone dies)."""
        for _ in range(n):
            if not self._tick():
                break
        return self

    def run_until(self, *conditions, limit=None):
        """Advance until a condition returns a reason. Returns that reason.

        Also stops for pause(), after `limit` ticks, and when nobody is alive.
        A condition is any function of the controller; see hurt(), thinks()...
        """
        self._pause.clear()
        done = 0
        while limit is None or done < limit:
            if self._pause.is_set():
                return "paused"
            try:
                if not self._tick():
                    return "nobody is alive"
            except Paused:
                return "paused"
            done += 1
            for c in conditions:
                why = c(self)
                if why:
                    return why
        return f"{limit} ticks passed"

    def pause(self):
        """Stop run_until() at the next tick boundary. Safe from another thread."""
        self._pause.set()

    def _tick(self):
        """One tick. Anything that can fail or wait comes first, before any change."""
        seen, t = self.world.observe(), self.world.tick
        if not seen:
            return False
        due = [x for x in self.thoughts if x["due"] <= t and x["who"] in seen]
        for x in due:
            self._wait_for(x)
        self.thoughts = [x for x in self.thoughts if x not in due and x["who"] in seen]
        commands, filed = {}, []
        for who, observation in seen.items():
            answers = [{"id": x["id"], "answer": x["answer"]} for x in due if x["who"] == who]
            commands[who], thoughts = self.minds[who].tick(observation, self.rngs[who], answers)
            filed += [self._file(who, x, t) for x in thoughts]
        self.world.step(commands)
        after = self.world.observe()
        self.news = {"seen": seen, "thoughts": filed, "answers": due,
                     "died": [w for w in seen if w not in after],
                     "events": {w: after[w]["events"] for w in after}}
        self.after_tick(t, list(seen))
        if self.recorder:
            self.recorder.note(self, t)
        return True

    def after_tick(self, t, who_lived):
        """For subclasses that keep a record."""

    # ---- slow thoughts

    def _file(self, who, x, t):
        if self.models is None:
            raise RuntimeError(f"{who} wants to think, but there are no models")
        x = {"who": who, "id": x["id"], "due": t + x["cost_ticks"], "model": x["model"],
             "request": x["request"], "answer": None,
             "key": list(self.models.key(x["model"], who, x["request"]))}
        self.thoughts.append(x)
        self._ask(x)
        return x

    def _ask(self, x):
        self.calls[x["who"], x["id"]] = self.models.submit(tuple(x["key"]), x["model"],
                                                           x["request"])

    def _wait_for(self, x, patient=False):
        """Fill in x["answer"]. If it fails, the next attempt asks again."""
        where = x["who"], x["id"]
        while x["answer"] is None:
            if where not in self.calls:
                self._ask(x)
            try:
                x["answer"] = self.calls[where].result(timeout=0.2)
            except NotYet:
                if self._pause.is_set() and not patient:
                    raise Paused from None
                continue
            except Exception:
                del self.calls[where]
                raise
            del self.calls[where]

    # ---- snapshots and branches

    def snapshot(self):
        """Everything needed to go on from here, as plain JSON data.

        Waits for thoughts under way, so that the answers are part of it.
        """
        for x in self.thoughts:
            try:
                self._wait_for(x, patient=True)
            except Exception:
                pass                # saved unanswered; asked again after loading
        bundle = {"contract": VERSION, "tick": self.tick, "world": self.world.save(),
                  "minds": {w: save_mind(m) for w, m in self.minds.items()},
                  "rngs": {w: pack(r.getstate()) for w, r in self.rngs.items()},
                  "thoughts": self.thoughts,
                  "asked": pack(self.models.asked) if self.models else None}
        return json.loads(json.dumps(bundle))       # a copy, and proof that it is plain

    @classmethod
    def load_world(cls, data):
        return cls.World.load(data)

    @classmethod
    def restore(cls, bundle, models=None):
        """Go on from a snapshot. Give it a Models on the same log to stay the same life."""
        if bundle["contract"] != VERSION:
            raise ValueError(f"snapshot is from contract {bundle['contract']}, not {VERSION}")
        bundle = copy.deepcopy(bundle)
        new = cls.__new__(cls)
        world = cls.load_world(bundle["world"])
        rngs = {w: random.Random() for w in bundle["rngs"]}
        for w, r in rngs.items():
            r.setstate(unpack(bundle["rngs"][w]))
        minds = {w: load_mind(m, world.manifest()) for w, m in bundle["minds"].items()}
        Controller.__init__(new, world, minds, rngs, models)
        new.thoughts = bundle["thoughts"]
        if models is not None and bundle["asked"] is not None:
            models.asked = unpack(bundle["asked"])
        return new

    def save(self, path):
        whole = json.dumps(self.snapshot())
        with open(path + ".part", "w") as f:        # never leave half a snapshot
            f.write(whole)
        os.replace(path + ".part", path)

    @classmethod
    def open(cls, path, models=None):
        with open(path) as f:
            return cls.restore(json.load(f), models)

    def branch(self, change=None, afresh=False, log_path=None):
        """A second life from this moment on; the original is untouched.

        `change(branch)` may alter one thing. By default both lives share the
        call log, so they get the same answers for as long as they ask the
        same questions. afresh=True asks the models anew from here.
        """
        models = copy.deepcopy(self.models)
        bundle = self.snapshot()
        if afresh and models is not None:
            models = self.models.afresh(log_path)
            for x in bundle["thoughts"]:
                x["answer"] = None
        twin = self.restore(bundle, models)
        if change:
            change(twin)
        return twin

    # ---- looking inside

    def look(self, who):
        """What is going on in one mind right now, as plain data. Changes nothing."""
        mind, s = self.minds[who], self.minds[who].state
        now = self.world.observe().get(who)
        bids = {f[:-5]: s[f] for f in s if f.endswith("_bids")}
        gain = mind.module("executive").GAIN
        total = mind.module("executive").totals(s)
        return copy.deepcopy({
            "who": who, "tick": self.tick, "alive": now is not None,
            "body": now and now["body"], "here": next(
                (t["id"] for t in now["things"] if t["minutes_away"] == 0), None) if now else None,
            "needs": {k: 1 - d for k, d in s.get("deficit", {}).items()},
            "mood": s.get("mood"), "intention": s.get("intention"),
            "urges": {o: {"total": total[o], **{k: gain[f"{k}_bids"] * b.get(o, 0.0)
                                                for k, b in bids.items()}}
                      for o in sorted(total, key=total.get, reverse=True)},
            "beliefs": s.get("beliefs", {}), "plan": s.get("plan"), "route": s.get("route"), "thinking_about": s.get("thinking_about"),
            "recent": s.get("recent", []), "recalled": s.get("recalled", [])})


# ---- conditions for run_until(); `who` limits them to one actor

def hurt(who=None):
    return lambda c: next((f"{w} was hurt" for w, events in c.news["events"].items()
                           if who in (None, w) and any(e["type"] == "hurt" for e in events)), None)


def thinks(who=None):
    return lambda c: next((f"{x['who']} started to think" for x in c.news["thoughts"]
                           if who in (None, x["who"])), None)


def decides(who=None):
    """A plan has come back."""
    return lambda c: next((f"{x['who']} finished thinking" for x in c.news["answers"]
                           if who in (None, x["who"])), None)


def dies(who=None):
    return lambda c: next((f"{w} died" for w in c.news["died"] if who in (None, w)), None)


def reaches(tick):
    return lambda c: f"tick {tick}" if c.tick >= tick else None
