"""python test_router.py     (no network, no subscription use)"""
from controller import decides
from experiments import empty_orchard
from mind import Nature
from models import FakeClaude, FakeJev, Models
from router import Router
from sim import Sim
from toy import TEMPERAMENT, ToyWorld

NATURE = Nature(ToyWorld().manifest(), TEMPERAMENT)
FINE = dict.fromkeys(("food", "rest", "warmth", "health"), 0.1)
IDLE = {"thought": "", "leanings": [], "hours": 6}


def life(think=None, grave=0.0, **more):
    """A life with stand-ins for all models. Returns (sim, requests to Claude, to Jev)."""
    claude, jev = [], []
    models = Models(cap=999, opus_cap=999, claude=FakeClaude(lambda r: claude.append(r) or IDLE),
                    jev=FakeJev(lambda r: jev.append(r) or {"think": think, "grave": grave}))
    return Sim(2, models=models, router="code" if think is None else "jev", **more), claude, jev


def errand(place, kind, need, before, change, ended=1):
    return {"place": place, "kind": kind, "ended": ended,
            "before": {**dict.fromkeys(FINE, 0.9), need: before},
            "change": {**dict.fromkeys(FINE, 0.0), need: change}}


def test_every_rule():
    ok, hungry = {"deficit": FINE}, {"deficit": {**FINE, "food": .6}}
    useless = [errand("a", "food", "food", .4, -.01, t) for t in (1, 2, 3)]
    for state, expected in [
            (ok, None), (hungry, None), ({"deficit": {**FINE, "food": .8}}, "danger"),
            ({**hungry, "recent": useless}, "stuck"), ({**ok, "prediction_error": -.1}, "surprised"),
            ({**hungry, "familiarity": .1}, "unfamiliar"), ({**ok, "familiarity": .1}, None),
            ({**hungry, "doubt": .95}, "unsure"), ({**ok, "doubt": .95}, None)]:
        got = Router().reason_to_think(state, NATURE)
        assert (got and got.split(":")[0]) == expected, (state, got)


def test_rules_send_grave_matters_to_opus():
    r = Router()
    r.rules({"deficit": {**FINE, "food": .8}}, NATURE)
    assert r.route["tier"] == "sonnet"
    r.rules({"deficit": {**FINE, "food": .8}}, NATURE)
    assert len(r.history) == 1                          # same danger, already thought about
    r.clock += 300
    r.alarmed.clear()
    r.rules({"deficit": {**FINE, "food": .8}}, NATURE)
    assert r.route["tier"] == "opus"                    # thinking about it did not help
    r = Router()
    for _ in range(3):
        r.rules({"deficit": FINE, "prediction_error": .1}, NATURE)
        r.clock += 300
    assert [h["tier"] for h in r.history] == ["sonnet"] * 3     # surprises are ordinary
    r = Router()
    r.rules({"deficit": {**FINE, "health": .5}}, NATURE)
    assert r.route["tier"] == "opus"                    # life itself is running out


def test_jev_verdicts_choose_the_tier():
    for think, grave, tier in ((.2, .9, None), (.8, .2, "sonnet"), (.8, .9, "opus")):
        r = Router("jev")
        r.asking = {"id": "r1", "noticed": ["x"]}
        r.judge({"think": {"noul": think}, "grave": {"noul": grave}})
        assert (r.route and r.route["tier"]) == tier and r.history[-1]["tier"] == tier


def test_bar_rises_after_thinking_and_falls_again():
    r, went = Router("jev"), []
    for wait in (0, 5, 300):
        r.clock += wait
        r.asking = {"id": "r1", "noticed": ["x"]}
        r.judge({"think": {"noul": .7}, "grave": {"noul": 0}})
        went.append(r.history[-1]["tier"])
    assert went == ["sonnet", None, "sonnet"]


def test_noticing():
    percept = {"nature": NATURE, "events": [], "here": "thornbush"}
    def notices(state, *events):
        r = Router("jev")
        r.due = True
        r.notice({"deficit": FINE, **state}, {**percept, "events": list(events)})
        return " / ".join(r.noticed)
    assert notices({}) == "" == notices({}, {"type": "appeared", "text": "x"})
    assert "food has fallen to 30" in notices({"deficit": {**FINE, "food": .7}})
    assert "hurt you at thornbush" in notices({}, {"type": "hurt", "text": "x"})
    assert "price of bread rose" in notices({}, {"type": "price", "text": "price of bread rose"})
    for kind in ("heard", "saw"):
        assert "Ilse did x" in notices({}, {"type": kind, "text": "Ilse did x"})
    assert "worse than expected" in notices({"prediction_error": -.04})
    failed = errand("orchard", "food", "food", .4, -.02)
    assert "orchard should have helped food but did not" in notices({"recent": [failed]})


def test_same_thing_is_not_noticed_again_at_once():
    r, percept = Router("jev"), {"nature": NATURE, "here": None,
                                 "events": [{"type": "hurt", "text": "x"}]}
    counts = []
    for wait in (0, 10, 200):
        r.clock += wait
        r.notice({"deficit": FINE}, percept)
        counts.append(len(r.noticed))
    assert counts == [1, 1, 2]


def test_ignored_moments_cost_no_thinking():
    s, claude, jev = life(think=0.0)
    s.run(2)
    assert jev and not claude
    plain = Sim(2).run(2)
    assert s.log == plain.log               # judged and dismissed: nothing changes


def test_every_tier_answers_in_one_life():
    for grave, model in ((.1, "claude-sonnet-5-6"), (.9, "claude-opus-5-6")):
        s, claude, jev = life(think=1.0, grave=grave)
        assert s.run_until(decides())
        while not claude:
            s.step()
        assert claude[0]["model"] == model and jev[0]["model"] == "jev-1.14.0"
        s.run(1)
        done = s.minds["ada"].module("deliberation").history
        assert done and done[0]["minute"] + (30 if grave > .5 else 15) <= s.tick


def test_jev_gets_plain_questions():
    s, _, jev = life(think=0.0)
    s.run(1)
    text = str([r["state"] for r in jev])
    assert "- thornbush (food, should help food)" in text
    assert set(jev[0]["questions"]) == {"think", "grave"}


def test_crisis_is_noticed():
    s, _, jev = life(think=0.0)
    s.run(2)
    calm = len(jev)
    empty_orchard(s)
    s.run(1)
    assert any("orchard should have helped food" in str(r["state"]["just_noticed"])
               for r in jev[calm:])


def test_jev_routed_life_replays_after_a_snapshot():
    s, _, _ = life(think=.8, grave=.5)
    s.run(1)
    twin = s.branch()
    assert twin.run(1).log == s.run(1).log


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
