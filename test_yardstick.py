"""python test_yardstick.py     (no network, no subscription use)"""
import sys

from hamlet import DAY
from mind import Executive
from models import FakeClaude, Models
from villager import ADA, Life
from yardstick import Agent, Recalled, day, level, rest


def start(at=0.25):
    life = Life(62, {"ada": {**ADA, "goals": []}}, seed=62)
    life.minds["ada"].modules.insert(0, Recalled())
    return life.run(at).snapshot()


START = start()


def order(*acts, below=0, change=False, notes=""):
    return {"thought": "t", "acts": [{"act": a, "thing": t, "times": n} for a, t, n in acts],
            "wake_below": below, "wake_on_change": change, "notes": notes}


def agent_day(answers, bundle=START, heavy=False):
    """The answers in turn, then only waiting. Returns the life and what was asked."""
    asked, answers = [], list(answers)

    def reply(r):
        asked.append(r["prompt"])
        return answers.pop(0) if answers else order(("wait", "nothing", 20))
    models = Models(cap=0, opus_cap=999, claude=FakeClaude(reply))
    return day(bundle, "agent", models=models, heavy=heavy), asked


def test_it_does_what_it_is_told():
    life, asked = agent_day([order(("sow", "field", 1), ("eat", "larder", 2), notes="weed on day 4")])
    did = [a for a in life.day["acts"] if a[1] != "nothing"][1:]       # she was still asleep
    assert [a[1] for a in did[:4]] == ["go_to", "sow", "go_to", "eat"] and did[1][2] >= 239
    assert life.world.crop and "sow, field: you finished" in asked[1] and "weed on day 4" in asked[1]
    assert "2 times: eat, larder" in asked[1] and "the acts are done" in asked[1]


def test_it_hears_what_went_wrong():
    life, asked = agent_day([order(("harvest", "field", 1), ("sleep", "bed", 3))])
    assert "NOT DONE" in asked[1] and "an act could not be done" in asked[1]
    assert "sleep, bed" not in asked[1].split("What you did")[1]        # the rest of the list is dropped


def test_it_is_woken_when_it_asked_to_be():
    life, asked = agent_day([order(("sow", "field", 1), below=70)])
    assert "food fell" in asked[1] and "broken off: food fell" in asked[1]
    dusk = order(*[("sleep", "bed", 20)] * 2, change=True)      # it goes on into the evening
    life, asked = agent_day([dusk])
    assert "it got dark" in asked[1] or "the sky: " in asked[1]


def test_the_heavy_one_gives_few_acts_and_sees_what_changes():
    fire = [order(("light", "hearth", 1)), order(("sleep", "bed", 9), ("sleep", "bed", 9), ("sleep", "bed", 9), ("sow", "field", 1))]
    life, asked = agent_day(fire + [order(("sleep", "bed", 4))] * 99, heavy=True)
    assert "the acts are done" in asked[1]              # that its own fire burns is no news
    assert any("you see a change: hearth is now: cold hearth" in q for q in asked)
    assert not life.world.crop                          # a fourth act is not taken
    agent = life.agent
    assert agent.thoughts[1][2] == ["sleep bed x4"] * 3 and any("got dark" in q for q in asked)


def test_the_light_one_does_not_hear_of_the_fire():
    _, asked = agent_day([order(("light", "hearth", 1))] + [order(("sleep", "bed", 20))] * 3)
    assert not any("you see a change" in q for q in asked)


def test_ada_takes_over_and_remembers():
    life, _ = agent_day([order(("sow", "field", 1))])
    mind = life.minds["ada"]
    assert type(mind.module("executive")) is Executive and not life.thoughts
    assert mind.state["done_so_far"]["sow field"] == 1
    before = life.world.t
    x = Life.restore(life.snapshot()).run(1)
    assert x.living() and x.world.t == before + DAY and any(r[5] == "sleep" for r in x.log["ada"][-DAY:])


def test_the_same_answers_give_the_same_day():
    a, b = (agent_day([order(("fish", "river", 3), ("store", "larder", 1))])[0] for _ in range(2))
    assert a.log == b.log and rest(a.snapshot(), 1, 0) == rest(b.snapshot(), 1, 0)


def test_the_gut_has_no_goals_and_ada_has():
    gut, ada = day(START, "gut"), day(START, "ada")
    assert gut.day["acts"] != ada.day["acts"]
    aims = lambda life: [g["aim"] for g in life.run(0.01).minds["ada"].state["goals"]]
    assert aims(gut) == aims(ada) != []         # after the day she has them back


def test_the_level_says_when_it_cannot_say():
    rows = lambda *v: [{"day": x} for x in v]
    gut, best = rows(.30, .31, .29), rows(.10, .11, .09)
    assert "she is at 50" in level(gut, rows(.20, .21, .19), best, "day", "agent")
    assert "worse than her own gut" in level(gut, rows(.50, .51, .49), best, "day", "agent")
    assert "no level" in level(rows(.1, .3, .2), rows(.2, .1, .3), rows(.19, .1, .28), "day", "agent")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (len(sys.argv) < 2 or sys.argv[1] in name):
            fn()
            print("ok ", name)
