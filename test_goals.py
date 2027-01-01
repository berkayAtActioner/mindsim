"""python test_goals.py     (no network, no subscription use)"""
import random

from describe import describe
from goals import Goals
from hamlet import DAY, THINGS, VERBS
from mind import IDLE, WANDER, Curiosity, cost_of_dropping
from villager import ADA, GOALS, SKILLS, Life


def percept(life):
    return life.minds["ada"].sense(life.world.observe()["ada"], [])


def step(life, skill):
    m = life.minds["ada"]
    return m.module("goals").next_step(SKILLS[skill], m.state["known"], percept(life))


def test_skills_name_real_things_and_acts():
    for g in GOALS:
        assert g["skill"] in SKILLS
    for rules in SKILLS.values():
        for r in rules:
            verb, thing = r["do"]
            assert thing in THINGS and "on" in VERBS[verb]


def test_a_skill_carries_on_from_how_things_stand():
    life = Life(0).step(2)
    b = life.world.bodies["ada"]
    life.world.t = 12 * 60                                      # noon
    assert step(life, "fetch wood") == ["gather", "fallen wood"]
    b.place, b.to, b.carrying, b.amount = "wood", None, "wood", 4
    assert step(life, "fetch wood") == ["gather", "fallen wood"]    # room for more
    b.amount = 12
    assert step(life, "fetch wood") == ["store", "hearth"]
    b.place = "house"                                           # wherever it was interrupted
    assert step(life, "fetch wood") == ["store", "hearth"]


def test_tests_about_time_and_events():
    g = Goals()
    g.clock = 5 * DAY
    late, news = {"last": ["tend", "field"], "days": 2}, {"heard": "leaves", "days": 4}
    assert g.holds(late, {}, {}) and not g.holds(news, {}, {})
    g.last["tend field"], g.heard["leaves"] = 4 * DAY, 4 * DAY
    assert not g.holds(late, {}, {}) and g.holds(news, {}, {})
    g.clock = 9 * DAY
    assert g.holds(late, {}, {}) and not g.holds(news, {}, {})


def test_a_goal_pulls_but_does_not_rule():
    life = Life(0, seed=1).step(12 * 60)
    m = life.minds["ada"]
    assert max(m.state["goal_bids"].values()) > 0
    b = life.world.bodies["ada"]
    assert b.doing["do"] == "tend"                              # long work, not yet done
    b.food = 0.2015                                             # hunger grows from here
    life.step(60)
    assert b.food > 0.3


def test_a_goal_can_spare_something_but_not_to_the_death():
    life = Life(0, seed=1).step(60)
    w, b = life.world, life.world.bodies["ada"]
    w.larder = dict.fromkeys(w.larder, 0.0)
    totals = lambda: life.minds["ada"].module("executive").totals(life.minds["ada"].state)
    b.food = 0.7
    life.step(2)
    mild = totals()["seed sack"]
    b.food = 0.05
    life.step(2)
    assert mild < 0 < totals()["seed sack"]


def test_the_crop_gets_sown_and_the_seed_is_not_eaten():
    life = Life(0, seed=1).run(6)
    assert life.world.crop and life.minds["ada"].module("goals").last["sow field"] < 6 * DAY


def test_wandering_fades_when_it_finds_nothing():
    c, life = Curiosity(), Life(0).step(1)
    p, known = percept(life), life.minds["ada"].state["known"]
    pull = []
    for _ in range(10):
        pull.append(c.step({"known": known, "episode": (None, WANDER, [], None)}, p, None)
                    ["curiosity_bids"][WANDER])
    assert pull[-1] < pull[0] <= 0
    away = c.step({"known": known}, p, None)["curiosity_bids"]
    c.clock += 10 * DAY
    later = c.step({"known": known}, p, None)["curiosity_bids"]
    assert later["cottage ruins"] > away["cottage ruins"] + .1      # long unseen: go and look
    assert later["bed"] < .01                                       # in view


def test_a_stranger_starts_out_curious():
    c, life = Curiosity(), Life(0, people={"ada": {k: v for k, v in ADA.items() if k != "knows"}})
    assert c.step({}, percept(life), None)["curiosity_bids"][WANDER] == 0


def test_with_nothing_to_do_it_stays_put():
    life = Life(0, seed=1, goals=False)
    picks = []
    for _ in range(3 * 60):
        life.step(1)
        b = life.world.bodies["ada"]
        b.food = b.rest = b.warmth = b.health = 1.0
        picks.append(life.minds["ada"].state["intention"])
    assert IDLE in picks and life.world.pile >= 16              # no fire lit for want of a better idea


def test_it_learns_that_an_act_cannot_be_done():
    life = Life(0, seed=1, goals=False).step(2)
    w, b = life.world, life.world.bodies["ada"]
    w.pile, w.fire = 0, 0
    for _ in range(60):
        b.warmth, b.food, b.rest = 0.1, 1.0, 1.0
        life.step(1)
    assert life.minds["ada"].module("beliefs").expect("hearth", "warmth") < .3


def test_goals_are_told_to_a_model():
    life = Life(0, seed=1).step(12 * 60)
    text = describe(life.minds["ada"].state, percept(life))
    assert "What you are out to do:" in text and "bring in a crop" in text and "(next: " in text


def test_a_life_with_goals_survives_a_snapshot():
    a = Life(3, seed=2).run(3)
    twin = a.branch()
    assert twin.run(1).log == a.run(1).log and twin.world.save() == a.world.save()


def test_what_is_in_hand_is_used_before_something_else():
    life = Life(0).step(2)
    w, b = life.world, life.world.bodies["ada"]
    w.t, w.roof, b.carrying, b.amount = 12 * 60, 0.6, "boards", 1
    life.step(1)
    for skill in ("gather food", "fetch wood", "mend the roof"):
        assert step(life, skill) == ["mend", "roof"]
    w.roof, b.carrying = 0.9, "nothing"
    life.step(1)
    assert step(life, "mend the roof") is None                  # cannot be mended yet: fetch no boards


def test_steps_that_are_over_are_not_tried_again():
    life = Life(0, seed=1)
    failed = 0
    for _ in range(3 * DAY):
        life.step(1)
        failed += any(e["type"] == "action_rejected" for e in life.world.bodies["ada"].events)
    assert failed < 5                                           # it was about ten


def test_only_a_rising_amount_counts_as_progress():
    life = Life(0, seed=1).step(2)
    g = life.minds["ada"].module("goals")
    g.goals = [{"aim": "roof", "skill": "mend the roof", "pull": 0,
                "while": [{"thing": "roof", "state": "sound", "below": 0.95}]}]
    life.world.stock["cottage ruins"] = 0                       # no boards, so no mending
    life.step(DAY)
    g.last["store larder"] = g.clock                            # a step of the skill, but no mending
    life.step(1)
    now = life.minds["ada"].state["goals"][0]
    assert now["lacks"] == "roof sound" and now["idle"] >= DAY - 5
    b = life.world.bodies["ada"]
    b.place, b.to, b.walked = "house", None, 0
    life.world.roof += 0.1
    life.step(2)
    assert life.minds["ada"].state["goals"][0]["idle"] <= 2


def test_dropping_a_load_costs_what_it_is_worth():
    life = Life(0).step(2)
    m, b = life.minds["ada"], life.world.bodies["ada"]
    known, urges = m.state["known"], {k: 0.0 for k in m.nature.concerns}
    assert cost_of_dropping(known, urges, percept(life)) == 0       # empty hands
    b.carrying, b.amount = "water", 1
    assert cost_of_dropping(known, urges, percept(life)) == 0       # no use for it now
    assert cost_of_dropping(known, urges, percept(life), 0.4) > 0.6     # a goal wants it: 0.4 and a walk
    see = percept(life)["senses"]
    assert m.nature.drops("gather", "boards", see) and not m.nature.drops("gather", "well", see)
    assert m.nature.pulls("berries", {**urges, "food": 0.5}, see, 9.0)["eat"] == 0.5    # drops nothing


def test_goals_do_not_undo_each_other():
    """Once the roof goal fetched boards and the farm goal dropped them for water, until none were left."""
    life = Life(48, seed=48)
    w, b, lost, held = life.world, life.world.bodies["ada"], 0, "nothing"
    while life.tick < 10 * DAY:
        life.step(1)
        lost += held == "boards" and b.carrying not in ("boards", "nothing")
        held = b.carrying
    assert lost <= 1 and w.stock["cottage ruins"] >= 8


def test_it_takes_in_what_an_act_changed_before_it_chooses():
    life = Life(0, seed=1)
    b, m, held, paused = life.world.bodies["ada"], life.minds["ada"], "nothing", 0
    for _ in range(3 * DAY):
        life.step(1)
        if held == "nothing" != b.carrying:         # just filled its hands
            life.step(1)
            assert b.doing is None and m.state["intention"] is None
            paused += 1
        held = b.carrying
    assert paused > 3



def test_only_farming_puts_grain_away():
    """Mending the roof once put the whole harvest in the larder, and nothing was left to sow."""
    from villager import SKILLS
    for name, rules in SKILLS.items():
        for r in rules:
            if r["do"][0] == "store" and any(t.get("sense") == "carrying" and "grain" in t["is"] for t in r["if"]):
                assert name == "farm", name


# ---- other sources of the same, and looking again (`resourceful`)

def knows(**more):
    """Somebody who cuts reeds at the pond and has also seen some by the ditch. The reeds in the shed are somebody else's."""
    from mind import Nature
    n = Nature({"tick_seconds": 60, "body": {"calm": {"range": [0, 1], "best": 1, "text": ""}}, "verbs": {"cut": {"on": ["reeds"], "takes": {"reeds": "reed"}}, "pile": {"on": ["rack"]}, "fell": {"on": ["reeds"], "takes": {"reeds": "reed"}, "forever": True}}},
               {"knows": {"pond": "reeds", "ditch": "reeds", "shed": "reeds", "rack": "rack"}, "mine": ["rack"], "theirs": {"ilse": ["shed"]},
                "skills": {"reeds": [{"if": [{"sense": "carrying", "is": ["reed"]}], "do": ["pile", "rack"]}, {"if": [{"thing": "pond", "looks": ["reeds"]}], "do": ["cut", "pond"]}], "once": [{"if": [{"thing": "pond", "looks": ["reeds"]}], "do": ["fell", "pond"]}]}})
    n.resourceful = True
    return n


def at(nature, pond, ditch, seen=(), far=(5, 9)):
    known = {"pond": {"kind": pond, "minutes": far[0], "pos": None}, "ditch": {"kind": ditch, "minutes": far[1], "pos": None}, "rack": {"kind": "rack", "minutes": 0, "pos": None}}
    return known, {"nature": nature, "seen": {n: known[n] for n in seen}, "senses": {"carrying": "nothing"}, "pos": None}


def test_what_gives_the_same_is_as_good():
    from goals import skills_of
    n = knows()
    rules = skills_of({}, n)
    assert [r["do"] for r in rules["reeds"]] == [["pile", "rack"], ["cut", "pond"], ["cut", "ditch"]]       # not the shed
    assert len(rules["once"]) == 1                          # nothing is done for good in another place than was said
    step = lambda *a, **k: Goals().next_step(rules["reeds"], *at(n, *a, **k))
    assert step("reeds", "reeds") == ["cut", "pond"] and step("reeds", "reeds", far=(9, 5)) == ["cut", "ditch"] and step("mud", "reeds") == ["cut", "ditch"]
    n.resourceful = False
    assert skills_of({}, n) is n.temperament["skills"]


def test_what_was_gone_is_looked_at_again_and_less_often_in_vain():
    from goals import skills_of
    n, g = knows(), Goals()
    rules, looks = skills_of({}, n)["reeds"], []
    g.keep_looks(at(n, "mud", "mud", seen=("pond", "ditch"))[1])        # seen bare at the start
    for g.clock in range(0, 20 * 1440, 60):
        known, p = at(n, "mud", "mud")
        if g.next_step(rules, known, p) == ["cut", "pond"]:
            looks.append(g.clock / 1440)
            p = at(n, "mud", "mud", seen=("pond", "ditch"))[1]
            assert g.next_step(rules, known, p) is None     # one sees that there is nothing
            g.keep_looks(p)
    assert looks == [1, 3, 7, 15]
    g.keep_looks(at(n, "reeds", "mud", seen=("pond",))[1])
    assert g.looked["pond"][2] == 1440                      # it changed: a day again
    assert g.next_step(rules, *at(n, "mud", "reeds")) == ["cut", "ditch"]       # what is sure comes first


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
