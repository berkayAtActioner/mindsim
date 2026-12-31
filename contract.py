"""What may cross between a world and a mind. CONTRACT.md explains why.

These checks are for tests and for writing a new world; a run does not need them.
"""
import json

VERSION = "0.1"
ENDINGS = ("action_rejected", "action_done", "action_failed", "action_interrupted")
CORE_EVENTS = ENDINGS + ("action_started", "appeared", "vanished", "hurt", "heard", "saw")


def _plain(x, what):
    assert json.loads(json.dumps(x)) == x, f"{what} is not plain JSON data"


def check_manifest(m):
    _plain(m, "manifest")
    assert m["contract"] == VERSION and m["tick_seconds"] > 0
    assert set(m["supports"]) == {"step", "snapshot", "realtime"}
    for name, b in m["body"].items():
        low, high = b["range"]
        assert low <= b["best"] <= high and low < high and b["text"], name
    for name, v in m["verbs"].items():
        assert v["text"], name
        assert set(v.get("serves", ())) <= set(m["body"]), name
        assert set(v.get("takes", ())) <= set(v.get("on", ())), name
        assert set(v.get("spoils", ())) <= set(v.get("on", ())), name
    assert all(isinstance(x, str) and x != of for x, of in m.get("counts_as", {}).items())


def check_observation(m, o):
    _plain(o, "observation")
    assert set(o) - {"paths"} == {"tick", "body", "senses", "things", "affordances", "events"}
    assert all(minutes >= 0 for minutes in o.get("paths", {}).values())
    assert set(o["body"]) == set(m["body"])
    assert all(t["id"] and t["kind"] and t["minutes_away"] >= 0 for t in o["things"])
    assert all(isinstance(t.get("state", {}), dict) for t in o["things"])
    assert all(a["verb"] in m["verbs"] for a in o["affordances"])
    for e in o["events"]:
        assert e["text"], "every event needs a plain description"
        assert not e["type"].startswith("action_") or e["action"]
        if e["type"] in ("heard", "saw"):
            assert e["by"] is None or e["by"], "who did it, or None if the actor cannot tell"
        if e["type"] == "heard":
            assert e["words"] and (e["to"] is None or isinstance(e["to"], list))
        if e["type"] == "saw":
            assert e["did"]
