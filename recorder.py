"""Writes down a whole mind at every tick, so a life can be looked at afterwards.

    sim.recorder = Recorder("lives/x.ticks.jsonl", sim)     # then run as usual
    r = Recording("lives/x.ticks.jsonl")
    r.at(1440)["state"]["deficit"]                          # everything, at one tick
    r.series("state", "deficit", "food")                    # one value, over time

Or open view.html in a browser and pick the file. No model is involved, and
recording never changes a life.

Each line is one actor at one tick. It holds what the mind was sent ("seen"),
the state its modules share ("state") and what each keeps to itself
("modules"). A full copy comes once in a while; the lines between hold only
what changed since the actor's last line, as a list of steps:

    ["set", path, value]    ["del", path]
    ["cut", path, at, n, items]     in a list: at `at`, replace n items by these
"""
import json
import pickle


def plain(v):
    """As readable JSON. One way only: use snapshots to continue a life."""
    if isinstance(v, dict):
        return {k if isinstance(k, str) else json.dumps(plain(k)): plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [plain(x) for x in v]
    if isinstance(v, set):
        return sorted(plain(x) for x in v)
    return v


def changes(a, b, path, steps):
    """The steps that turn a into b."""
    if isinstance(a, dict) and isinstance(b, dict):
        steps += [["del", path + [k]] for k in a if k not in b]
        for k in b:
            if k in a:
                changes(a[k], b[k], path + [k], steps)
            else:
                steps.append(["set", path + [k], b[k]])
    elif isinstance(a, list) and isinstance(b, list):
        x, y = [repr(i) for i in a], [repr(i) for i in b]       # repr: True is not 1 here
        if x == y:
            return
        most, start, end = min(len(x), len(y)), 0, 0
        while start < most and x[start] == y[start]:
            start += 1
        while end < most - start and x[-1 - end] == y[-1 - end]:
            end += 1
        steps.append(["cut", path, start, len(a) - start - end, b[start:len(b) - end]])
    elif repr(a) != repr(b):
        steps.append(["set", path, b])


def apply(whole, steps):
    """Carry out steps on a full copy, in place."""
    for do, path, *more in steps:
        spot = whole
        for k in path[:-1]:
            spot = spot[k]
        if do == "set":
            spot[path[-1]] = more[0]
        elif do == "del":
            del spot[path[-1]]
        else:
            at, n, items = more
            spot[path[-1]][at:at + n] = items


class Recorder:
    def __init__(self, path, controller, full_every=720):
        self.full_every = full_every
        self.last = {}              # who -> {(part, ...): (fingerprint, plain value)}
        self.since = {}             # who -> ticks since the last full copy
        self.file = open(path, "x")         # never writes over an earlier recording
        manifest = controller.world.manifest()
        self.write({"recording": 1, "who": list(controller.minds),
                    "tick_seconds": manifest["tick_seconds"], "body": manifest["body"],
                    "gain": {w: m.module("executive").GAIN for w, m in controller.minds.items()}})

    def write(self, line):
        self.file.write(json.dumps(line) + "\n")
        self.file.flush()

    def note(self, controller, tick):
        """Called by the controller at the end of every tick."""
        for who, seen in controller.news["seen"].items():
            mind = controller.minds[who]
            now = {("seen", k): v for k, v in seen.items() if k != "tick"}
            now.update({("state", k): v for k, v in mind.state.items()})
            for m in mind.modules:
                now.update({("modules", m.name, k): v for k, v in vars(m).items()})
            self.one(who, tick, now)
            if who in controller.news["died"]:
                self.write({"tick": tick, "who": who, "died": True})

    def one(self, who, tick, now):
        old, new, steps = self.last.get(who, {}), {}, []
        for path, v in now.items():
            # Most of a mind stays the same from tick to tick. Comparing bytes
            # finds that out far faster than walking through it.
            mark = pickle.dumps(v)
            if path in old and old[path][0] == mark:
                new[path] = old[path]
                continue
            new[path] = mark, plain(v)
            if path in old:
                changes(old[path][1], new[path][1], list(path), steps)
            else:
                steps.append(["set", list(path), new[path][1]])
        steps += [["del", list(path)] for path in old if path not in new]
        self.last[who] = new
        if self.since.get(who, self.full_every) >= self.full_every:
            whole = {"seen": {}, "state": {}, "modules": {}}
            for path, (_, v) in new.items():
                if path[0] == "modules":
                    whole["modules"].setdefault(path[1], {})[path[2]] = v
                else:
                    whole[path[0]][path[1]] = v
            self.write({"tick": tick, "who": who, "full": whole})
            self.since[who] = 1
        else:
            self.write({"tick": tick, "who": who, "change": steps})
            self.since[who] += 1

    def close(self):
        self.file.close()


class Recording:
    def __init__(self, path):
        with open(path) as f:
            lines = [json.loads(x) for x in f if x.endswith("\n")]     # may still be growing
        self.about = lines[0]
        self.lines = {w: [x for x in lines[1:] if x["who"] == w and "died" not in x]
                      for w in self.about["who"]}
        self.died = {x["who"]: x["tick"] for x in lines[1:] if "died" in x}

    def frames(self, who=None):
        """Every (tick, whole mind) in turn. The same object each time: copy what you keep."""
        whole = None
        for x in self.lines[who or self.about["who"][0]]:
            if "full" in x:
                whole = json.loads(json.dumps(x["full"]))
            else:
                apply(whole, x["change"])
            yield x["tick"], whole

    def at(self, tick, who=None):
        for t, whole in self.frames(who):
            if t == tick:
                return json.loads(json.dumps(whole))
        raise KeyError(f"tick {tick} was not recorded")

    def series(self, *path, who=None):
        """[(tick, value)] for one path; None where it does not exist."""
        out = []
        for t, v in self.frames(who):
            for k in path:
                v = v.get(k) if isinstance(v, dict) else None
            out.append((t, json.loads(json.dumps(v))))
        return out
