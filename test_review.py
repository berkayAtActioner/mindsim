"""python test_review.py     (no network, no subscription use)"""
import json

from fake_planner import life
from hamlet import DAY
from review import KINDS, Diary, requests, tell


def test_watching_does_not_change_the_life():
    seen, plain = life("sensible", 3), life("sensible", 3)
    diary = Diary(seen).run(2)
    assert seen.log == plain.run(2).log
    assert len(diary.days) == 2 and all(x["minutes"] == DAY for x in diary.days)
    for x in diary.days + diary.spans:              # every minute belongs to one purpose and one act
        assert sum(x["goal"].values()) == sum(x["act"].values()) == x["minutes"]


def test_each_reader_gets_only_their_own_view():
    asked = requests(Diary(life("sensible", 3)).run(2))
    person, designer = asked["person"][1], asked["designer"][1]
    assert "Inside," not in person and "class Mind" not in person
    assert "Inside, average deficit" in designer and "class Mind" in designer
    assert "class Hamlet" not in designer and "GOALS = [" not in designer       # no answers given away
    for _, _, schema in asked.values():
        json.dumps(schema)


def test_answers_can_be_read():
    for reader, kinds in KINDS.items():
        p = dict.fromkeys(("evidence", "change", "expect", "wrong_if"), "x")
        text = tell(reader, {"what_happened": "much", "would_like_to_know": ["why"], "proposals": [
            {**p, "title": "a better roof", "kind": kinds[0], "sure": 0.5}]})
        assert "## 1. a better roof" in text and "- why" in text


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
