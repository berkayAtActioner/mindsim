"""python test_models.py     (no network, no subscription use)"""
import copy
import json
import os
import random
import stat
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from models import (CapReached, FakeJev, FakeClaude, Jev, ModelError, Models,
                    NotInLog, Claude, sample, claude_request)

SCHEMA = {"type": "object"}


def counting():
    """A fake that never gives the same answer twice, like a hosted model."""
    calls = []
    def answer(request):
        calls.append(request)
        return {"plan": len(calls)}
    return FakeClaude(answer)


def ask(m, prompt="p", who="ada"):
    return m.reason(who, "s", prompt, SCHEMA)["plan"]


def raises(kind, fn, *args):
    try:
        fn(*args)
    except kind as e:
        return str(e)
    raise AssertionError(f"{kind.__name__} not raised")


def test_replay_is_exact_and_makes_no_calls():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "life.jsonl")
        m = Models(path, claude=counting(), jev=FakeJev(lambda r: {"a": .3, "b": .7}))
        lived = [ask(m), ask(m), ask(m, "other"), m.choose("ada", "s", "i", {"a": None, "b": None})]
        assert lived[:3] == [1, 2, 3]           # repeats are separate calls
        fake = counting()
        r = Models(path, live=False, claude=fake)
        assert [ask(r), ask(r), ask(r, "other"),
                r.choose("ada", "s", "i", {"a": None, "b": None})] == lived
        assert fake.sent == 0 and not any(r.spent.values())
        raises(NotInLog, ask, r)
        row = json.loads(open(path).readline())
        assert row["request"]["prompt"] == "p" and row["reply"]["is_error"] is False


def test_live_run_resumes_from_log():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "life.jsonl")
        ask(Models(path, claude=counting()))
        with open(path, "a") as f:
            f.write('{"who": "ada", "ha')       # crash in mid-write
        fake = counting()
        m = Models(path, claude=fake)
        ask(m), ask(m)
        assert fake.sent == 1
        assert len(Models(path, live=False).log.replies) == 2


def test_cap_counts_real_calls_including_failures():
    def broken(request):
        raise ModelError("down")
    m = Models(cap=2, claude=FakeClaude(broken))
    raises(ModelError, ask, m)
    m.clients["sonnet"] = counting()
    assert ask(m) == 1                          # the failure was not recorded
    raises(CapReached, ask, m)


def test_calls_run_side_by_side_and_branches_share_one():
    meet = threading.Barrier(3, timeout=5)      # opens only if three calls overlap
    def answer(request):
        meet.wait()
        return {"plan": request["prompt"]}
    m = Models(claude=FakeClaude(answer))
    requests = [claude_request("sonnet", "s", str(i), SCHEMA) for i in range(3)]
    keys = [m.key("sonnet", "ada", r) for r in requests]
    waiting = [m.submit(k, "sonnet", r) for k, r in zip(keys, requests)]
    assert m.submit(keys[0], "sonnet", requests[0]).result() == waiting[0].result()
    assert [f.result()["plan"] for f in waiting] == ["0", "1", "2"]
    assert m.spent["sonnet"] == 3


def test_forks_share_answers_and_cap_but_not_position():
    a = Models(cap=3, claude=counting())
    ask(a)
    b = copy.deepcopy(a)
    assert ask(a) == ask(b) == 2                # same question, same point: same answer
    ask(b, "elsewhere")
    raises(CapReached, ask, a, "third")


def test_actors_do_not_disturb_each_other():
    m = Models(claude=counting())
    assert ask(m, who="ada") != ask(m, who="bob")
    assert {k[2] for k in m.log.replies} == {0}


def test_callers_cannot_alter_the_log():
    m = Models(claude=FakeClaude(lambda r: {"steps": [1]}))
    b = copy.deepcopy(m)
    m.reason("ada", "s", "p", SCHEMA)["steps"].append(2)
    assert b.reason("ada", "s", "p", SCHEMA) == {"steps": [1]}


def test_bad_sonnet_replies_are_refused():
    s, req = Claude(), {"model": "m"}
    good = {"is_error": False, "modelUsage": {"m": {}}, "structured_output": {"x": 1}}
    assert s.read(req, good) == {"x": 1}
    for change in ({"is_error": True}, {"modelUsage": {"other": {}}},
                   {"modelUsage": {"m": {}, "other": {}}}, {"structured_output": None}):
        raises(ModelError, s.read, req, {**good, **change})


def test_sonnet_process_is_isolated():
    with tempfile.TemporaryDirectory() as d:
        fake = os.path.join(d, "claude")
        with open(fake, "w") as f:
            f.write("""#!/usr/bin/env python3
import json, os, sys
print(json.dumps({"is_error": False, "modelUsage": {"claude-sonnet-5-6": {}},
  "structured_output": {"env": dict(os.environ), "args": sys.argv[1:],
                        "files": os.listdir("."), "stdin": sys.stdin.read()}}))""")
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IXUSR)
        leaks = {"ANTHROPIC_API_KEY": "x", "ANTHROPIC_AUTH_TOKEN": "x", "CLAUDE_EFFORT": "max"}
        with mock.patch.dict(os.environ, leaks):
            got = Models(claude=Claude(fake)).reason("ada", "sys", "héllo", SCHEMA)
    assert not set(leaks) & set(got["env"])
    assert got["files"] == [] and got["stdin"] == "héllo"
    assert "--safe-mode" in got["args"] and "--bare" not in got["args"]
    assert got["args"][got["args"].index("--tools") + 1] == ""


def test_jev_over_http_retries_when_busy_and_keeps_key_out_of_log():
    seen, codes = [], [429, 529, 200, 401]
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((self.headers["Authorization"], body))
            self.send_response(codes[len(seen) - 1])
            self.end_headers()
            self.wfile.write(json.dumps({"model": body["model"], "answers": {"action": {
                "type": "choice", "choice": "a", "confidence": .6,
                "probabilities": {"a": .6, "b": .4}}}}).encode())
        def log_message(self, *args):
            pass
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.dict(os.environ, {"TYPESAFE_API_KEY": "sekrit"}):
            path = os.path.join(d, "life.jsonl")
            m = Models(path, jev=Jev(f"http://127.0.0.1:{server.server_port}", pause=0))
            assert m.choose("ada", "s", "i", {"a": None, "b": "x"})["choice"] == "a"
            assert len(seen) == 3 and seen[0][0] == "Bearer sekrit"
            assert seen[0][1]["questions"]["action"]["type"] == "choice"
            assert "sekrit" not in open(path).read()
            raises(ModelError, m.choose, "ada", "s", "i", {"a": None, "b": "x"})
            assert len(seen) == 4               # 401 is not retried
    finally:
        server.shutdown()
        server.server_close()


def test_tiers_have_their_own_model_and_allowance():
    seen = []
    m = Models(cap=1, opus_cap=1, claude=FakeClaude(lambda r: seen.append(r["model"]) or {"plan": 0}),
               jev=FakeJev(lambda r: {"a": 1.0}))
    ask(m)
    m.reason("ada", "s", "p", SCHEMA, tier="opus")
    assert seen == ["claude-sonnet-5-6", "claude-opus-5-6"]
    for tier in ("sonnet", "opus"):
        raises(CapReached, lambda: m.reason("ada", "s", "new", SCHEMA, tier=tier))
    m.choose("ada", "s", "i", {"a": None})
    assert m.spent == {"sonnet": 1, "opus": 1, "jev": 1}


def test_jev_yes_no_questions():
    ask = {"model": "jev-1.14.0", "questions": {"q": {"type": "noul"}}}
    reply = lambda v: {"model": "jev-1.14.0", "answers": {"q": v}}
    assert Jev().read(ask, reply({"type": "noul", "noul": .3}))["q"]["noul"] == .3
    for bad in ({"noul": 1.3}, {}, {"noul": None}):
        raises(ModelError, Jev().read, ask, reply(bad))


def test_bad_jev_replies_are_refused():
    m = Models(jev=FakeJev(lambda r: {"a": 1.0}))
    raises(ModelError, m.choose, "ada", "s", "i", {"a": None, "b": None})
    raises(ModelError, Jev().read, {"model": "m", "questions": {}}, {})
    with mock.patch.dict(os.environ, {}, clear=True):
        assert "TYPESAFE_API_KEY" in raises(ModelError, Jev().send, {})


def test_sample_is_seeded_and_ignores_reply_order():
    a, b = random.Random(1), random.Random(1)
    assert [sample({"x": .5, "y": .5}, a) for _ in range(20)] == \
           [sample({"y": .5, "x": .5}, b) for _ in range(20)]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
