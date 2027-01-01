"""Calls to outside models, recorded so that a life can be replayed exactly.

Every call goes through Models, which looks in the log first and only then asks
the real model. Same seed + same log = same life. Use one log file per life:
two lives sharing a log would also share answers.

    python models.py sonnet      # one real call, to check that access works
    python models.py opus
    python models.py jev
"""
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SONNET = "claude-sonnet-5-6"
# "opus" is a role throughout: the strongest model there is. Set this to try another in it, in a life of
# its own: a log replays only with the model that wrote it.
OPUS = os.environ.get("MINDSIM_STRONGEST", "claude-opus-5-6")
JEV = "jev-1.14.0"          # pinned: an alias could change under a running study


class ModelError(RuntimeError):
    """The model failed or gave an unusable reply. Such replies are not logged."""


class CapReached(RuntimeError):
    """The run has used up its allowance of real calls."""


class NotInLog(RuntimeError):
    """Replaying, but this life asked something the recorded one did not."""


# ---- clients: send() talks to the model, read() checks a reply and extracts it

class Claude:
    """Slow reasoning by Sonnet or Opus, through Claude Code on the owner's subscription login."""
    # An allowlist, so neither API keys nor the settings of a surrounding
    # Claude Code session (effort level and so on) reach the actor's mind.
    KEEP = ("HOME", "PATH", "USER", "LOGNAME", "LANG", "TMPDIR", "CLAUDE_CONFIG_DIR")
    # Without these the actor is told today's date, the folder and the machine.
    HIDE = ("CLAUDE_CODE_DISABLE_CURRENT_DATE", "CLAUDE_CODE_DISABLE_ENVIRONMENT_INFO",
            "CLAUDE_CODE_DISABLE_CLAUDE_MDS", "CLAUDE_CODE_DISABLE_ATTACHMENTS")

    def __init__(self, command="claude", timeout=180):
        self.command, self.timeout = command, timeout

    def send(self, request):
        env = {k: os.environ[k] for k in self.KEEP if k in os.environ}
        env.update({k: "1" for k in self.HIDE})
        args = [self.command, "-p", "--safe-mode", "--model", request["model"],
                "--effort", request["effort"], "--tools", "",
                "--system-prompt", request["system"], "--no-session-persistence",
                "--output-format", "json",
                "--json-schema", json.dumps(request["schema"])]
        with tempfile.TemporaryDirectory() as empty:
            try:
                done = subprocess.run(args, input=request["prompt"], env=env, cwd=empty,
                                      capture_output=True, encoding="utf-8",
                                      timeout=self.timeout)
            except (OSError, subprocess.TimeoutExpired) as e:
                raise ModelError(f"could not run Claude Code: {type(e).__name__}") from e
        try:
            return json.loads(done.stdout)
        except ValueError:
            raise ModelError(f"Claude Code exited {done.returncode} without JSON: "
                             f"{(done.stderr or done.stdout)[-300:]}") from None

    def read(self, request, reply):
        if not isinstance(reply, dict) or reply.get("is_error", True):
            why = reply.get("result") if isinstance(reply, dict) else reply
            raise ModelError(f"Claude call failed: {why}")
        used = set(reply.get("modelUsage", {}))
        if used != {request["model"]}:
            raise ModelError(f"wanted {request['model']}, answered by {sorted(used)}")
        if reply.get("structured_output") is None:
            raise ModelError("reply has no structured_output")
        return reply["structured_output"]


class Jev:
    """Fast choice between options, over HTTP."""

    def __init__(self, url="https://api.typesafe.ai/v1/systemone", timeout=30, pause=1.0):
        self.url, self.timeout, self.pause = url, timeout, pause

    def send(self, request):
        key = os.environ.get("TYPESAFE_API_KEY")
        if not key:
            raise ModelError("TYPESAFE_API_KEY is not set")
        http = urllib.request.Request(
            self.url, json.dumps(request).encode(),
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(http, timeout=self.timeout) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code in (429, 529) and attempt < 3:      # busy: wait, try again
                    time.sleep(self.pause * 2 ** attempt)
                    continue
                raise ModelError(f"Jev HTTP {e.code}: {e.read()[:300]!r}") from e
            except (OSError, ValueError) as e:
                raise ModelError(f"Jev call failed: {e}") from e

    def read(self, request, reply):
        try:
            if reply["model"] != request["model"]:
                raise ModelError(f"wanted {request['model']}, got {reply['model']}")
            answers = {}
            for name, question in request["questions"].items():
                a = answers[name] = reply["answers"][name]
                if question["type"] == "noul":          # how likely the answer is yes
                    if not 0 <= a["noul"] <= 1:
                        raise ModelError(f"{name}: not a probability: {a['noul']}")
                    continue
                if set(a["probabilities"]) != set(question["criteria"]):
                    raise ModelError(f"{name}: options do not match the question")
                a["choice"], a["confidence"]
            return answers
        except (KeyError, TypeError) as e:
            raise ModelError(f"malformed Jev reply: {e!r}") from e


# ---- stand-ins for tests: same reply shape as the real thing, no network

class FakeClaude(Claude):
    def __init__(self, answer):
        self.answer, self.sent = answer, 0      # answer(request) -> dict

    def send(self, request):
        self.sent += 1
        return {"is_error": False, "modelUsage": {request["model"]: {}},
                "structured_output": self.answer(request)}


class FakeJev(Jev):
    def __init__(self, answer):
        # answer(request) -> {option: probability}, or {question: probability of yes}
        self.answer, self.sent = answer, 0

    def send(self, request):
        self.sent += 1
        p = self.answer(request)
        if isinstance(p.get("action"), dict):       # a choice and yes/no questions in one
            best = max(p["action"], key=p["action"].get)
            return {"model": request["model"], "answers": {k: {"type": "choice", "choice": best, "confidence": v[best], "probabilities": v} if k == "action" else {"type": "noul", "noul": v} for k, v in p.items()}}
        if "action" not in request["questions"]:
            return {"model": request["model"], "answers": {
                k: {"type": "noul", "noul": v} for k, v in p.items()}}
        best = max(p, key=p.get)
        return {"model": request["model"], "answers": {"action": {
            "type": "choice", "choice": best, "confidence": p[best], "probabilities": p}}}


# ---- the one door to all models

class Log:
    """One JSON object per line: who asked, what exactly, and the full reply."""

    def __init__(self, path=None, writable=True):
        self.path, self.replies = path, {}
        if path is None or (writable and not os.path.exists(path)):
            return
        with open(path, "rb") as f:
            data = f.read()
        whole = data[:data.rfind(b"\n") + 1]
        if whole != data and writable:          # a crash cut the last line short
            os.truncate(path, len(whole))
        for line in whole.decode("utf-8").splitlines() if whole else ():
            row = json.loads(line)
            key = (row["who"], row["hash"], row["n"])
            if key in self.replies:
                raise ValueError(f"{path}: call recorded twice: {key}")
            self.replies[key] = row["reply"]

    def add(self, key, client, request, reply):
        if self.path is not None:
            who, digest, n = key
            row = {"who": who, "hash": digest, "n": n, "client": client,
                   "request": request, "reply": reply}
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
        self.replies[key] = reply


def claude_request(tier, system, prompt, schema, effort="medium"):
    return {"model": {"sonnet": SONNET, "opus": OPUS}[tier], "effort": effort, "system": system, "prompt": prompt,
            "schema": schema}


def jev_request(state, questions):
    return {"model": JEV, "state": state, "questions": questions}


class Models:
    """Log first, real model second, never more than the allowed real calls.

    `cap`, `opus_cap` and `jev_cap` limit Sonnet, Opus and Jev separately.

    live=False replays only: anything missing from the log raises NotInLog.
    A failed call raises and is not logged, so rerunning with the same log
    repeats the life up to that point for free and then carries on.

    reason() and choose() wait for the answer. submit() does not: up to
    `side_by_side` calls run at once, each answer delivered through a Future.
    """

    def __init__(self, log_path=None, live=True, cap=50, opus_cap=10, jev_cap=2000,
                 claude=None, jev=None, side_by_side=8):
        claude = claude or Claude()
        self.clients = {"sonnet": claude, "opus": claude, "jev": jev or Jev()}
        self.log = Log(log_path, writable=live)
        self.live = live
        self.caps = {"sonnet": cap, "opus": opus_cap, "jev": jev_cap}
        self.spent = dict.fromkeys(self.caps, 0)    # real calls, shared by all forks
        self.asked = {}                         # (who, hash) -> times asked
        self.lock = threading.Lock()
        self.pool = ThreadPoolExecutor(side_by_side)
        self.under_way = {}                     # key -> Future

    def __deepcopy__(self, memo):
        """For branches: copy the place in the log; share log, clients and cap.

        A branch that asks the same thing at the same point gets the same answer.
        """
        twin = copy.copy(self)
        twin.asked = dict(self.asked)
        memo[id(self)] = twin
        return twin

    def afresh(self, log_path=None):
        """Same clients and allowance, but an empty log, so answers can differ."""
        twin = copy.deepcopy(self)
        twin.log, twin.under_way = Log(log_path), {}
        if twin.log.replies:
            raise ValueError(f"{log_path} already holds a life")
        return twin

    def reason(self, who, system, prompt, schema, effort="medium", tier="sonnet"):
        """Ask Sonnet or Opus. Returns a dict that fits `schema`."""
        return self._call(tier, who, claude_request(tier, system, prompt, schema, effort))

    def choose(self, who, state, instructions, options):
        """Ask Jev. `options` maps each name to a description (or None).

        Returns {"choice", "confidence", "probabilities"}. Pick with sample().
        """
        return self._call("jev", who, jev_request(state, {"action": {
            "type": "choice", "instructions": instructions, "criteria": dict(options)}}))["action"]

    def _call(self, name, who, request):
        key = self.key(name, who, request)
        try:
            return self.fetch(key, name, request)
        except Exception:
            self.asked[key[:2]] -= 1            # it was never answered
            raise

    def key(self, name, who, request):
        """Name this call and count it. Same life, same order, same keys."""
        # Not sorted: the model sees the order of options, so it counts.
        digest = hashlib.sha256(json.dumps([name, request]).encode()).hexdigest()
        # Counted per actor, so the order in which actors act does not matter.
        n = self.asked.get((who, digest), 0)
        self.asked[who, digest] = n + 1
        return (who, digest, n)

    def submit(self, key, name, request):
        """Start fetching in the background. Two branches asking alike share one call."""
        with self.lock:
            f = self.under_way.get(key)
            if f is None or f.done():
                f = self.under_way[key] = self.pool.submit(self.fetch, key, name, request)
            return f

    def fetch(self, key, name, request):
        client = self.clients[name]
        with self.lock:
            reply = self.log.replies.get(key)
            if reply is None:
                if not self.live:
                    raise NotInLog(f"{key[0]}, {name}, occurrence {key[2]}: "
                                   f"{json.dumps(request)[:200]}")
                if self.spent[name] >= self.caps[name]:
                    raise CapReached(f"all {self.caps[name]} allowed {name} calls used")
                self.spent[name] += 1           # failures use the allowance too
        if reply is None:
            reply = client.send(request)        # not under the lock: calls overlap
            client.read(request, reply)         # refuse a bad reply before logging it
            with self.lock:
                if key in self.log.replies:
                    reply = self.log.replies[key]
                else:
                    self.log.add(key, name, request, reply)
        return copy.deepcopy(client.read(request, reply))   # callers cannot alter the log


def sample(probabilities, rng):
    """Pick an option with the actor's own seeded random generator."""
    names = sorted(probabilities)
    return rng.choices(names, [probabilities[n] for n in names])[0]


if __name__ == "__main__":
    if sys.argv[1:] in (["sonnet"], ["opus"]):
        print(Models(cap=1, opus_cap=1).reason(
            "check", "You are the deliberate reasoning of a small creature.",
            "You are hungry. The orchard is empty. The thornbush is untested. Which do you try?",
            {"type": "object", "additionalProperties": False,
             "properties": {"target": {"type": "string", "enum": ["orchard", "thornbush"]},
                            "why": {"type": "string"}},
             "required": ["target", "why"]}, tier=sys.argv[1]))
    elif sys.argv[1:] == ["jev"]:
        print(Models(jev_cap=1).choose(
            "check", "Very hungry. The orchard is empty. The thornbush is untested.",
            "What does this creature do next?", {"go to orchard": None, "go to thornbush": None}))
    else:
        sys.exit(__doc__)
