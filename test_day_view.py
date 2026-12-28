"""python test_day_view.py     (no network, no subscription use)"""
import json
import sys

from day_view import page, watch
from hamlet import DAY
from learning_check import life


def lived(days=4):
    return watch(life(80, "keep the night", learn=True), days)


def test_watching_changes_nothing():
    a, b = life(80, "keep the night", learn=True), life(80, "keep the night", learn=True)
    watch(a, 4)
    assert a.log == b.run(4).log and a.minds["ada"].state["learned"] == b.minds["ada"].state["learned"]


def test_every_act_has_its_reason():
    d = lived(2)
    assert d["minutes"] == 2 * DAY and len(d["rows"]) == 2 * DAY / 10 and len(d["days"]) == 2
    for e in d["errands"]:
        assert e["pulls"][0][0] == e["to"] and e["verb"]
        for _, total, parts in e["pulls"]:
            assert abs(total - sum(parts.values())) < 0.1       # small pulls are left out
    assert any(e["goal"] and e["aims"] for e in d["errands"])
    assert not any(e["goal"] and e["verb"] == "eat" for e in d["errands"])      # no goal of hers is to eat
    assert sum(sum(h.values()) for h in d["hours"].values()) == 2 * DAY


def test_every_thought_has_its_question_and_answer():
    d = lived()
    kinds = [x["kind"] for x in d["thoughts"]]
    assert kinds[0] == "planning" and "learning" in kinds
    for x in d["thoughts"]:
        assert x["told"] and x["why"] and x["due"] > x["at"]
        assert "thought" in x
    skill = next(x for x in d["thoughts"] if x["kind"] == "learning")
    assert "keep warm and rested" in skill["lines"][0] and skill["lines"][-1] == "code let it in"


def test_the_page_carries_its_data_safely():
    d = lived(1)
    d["thoughts"][0]["thought"] = "</script><b>"
    text = page(d)
    assert "</script><b>" not in text and "/*DATA*/null" not in text
    line = next(x for x in text.splitlines() if x.startswith("const D="))
    assert json.JSONDecoder().raw_decode(line[len("const D="):])[0]["year"] == 80


def test_a_log_that_ends_early_still_gives_a_page():
    x = life(80)
    x.models.caps["sonnet"] = 0
    d = watch(x, 1)
    assert d["stopped"] and page(d)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (len(sys.argv) < 2 or sys.argv[1] in name):
            fn()
            print("ok ", name)
