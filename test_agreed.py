"""python test_agreed.py     (no network, no subscription use)"""
import json

import agreed
from controller import load_mind, save_mind
from documents import SYSTEM as NIGHT
from heed import Heed, questions
from mind import Nature, moved
from talk import Talk
from test_documents import GIVES, NOTHING, Nights, line, said
from test_people import ME, SHOP, saw
from village import ADA_AND_NEIGHBOUR, THEIRS, Village

leave = lambda whose="theirs", things=("ilse's rack",), when_short=False: {"whose": whose, "things": list(things), "when_short": when_short}
swap = lambda old="my rack", new="ilse's rack": {"old": old, "new": new}
KNOWN = {"my rack": {"kind": "rack", "state": {"saws": 3}}, "ilse's rack": {"kind": "rack", "state": {"saws": 1}}}


def refused(x, section="stand", own=False):
    try:
        agreed.check(x, "ilse", Nature(SHOP, ME), KNOWN, section, own)
    except ValueError as e:
        return str(e)


def test_only_what_can_be_given_is_given():
    assert not refused({"leave": [leave()]}) and not refused({"leave": [leave("mine", ["my rack"])]}) and not refused({"leave": [leave()], "instead": [swap()]})
    assert refused({"leave": [leave(things=["my rack"])]}) and refused({"leave": [leave("mine", ["ilse's rack"])]})      # not theirs, not mine
    assert refused({"leave": [leave()]}, own=True) and not refused({"leave": [leave("mine", ["my rack"])]}, own=True)      # nobody gives themselves leave
    assert refused({"leave": [leave()]}, section="open")
    assert refused({"instead": [swap()]}) and refused({"leave": [leave(when_short=True)], "instead": [swap()]})       # it needs leave without a condition
    assert refused({"leave": [leave(things=["ilse's rack", "ilse's tea"])], "instead": [swap(new="ilse's tea")]}) and refused({"instead": [swap("my rack", "my rack")]})


def test_leave_lasts_as_long_as_the_line():
    s = Nights(lambda r: {**NOTHING, "new": [{**line("stand", "I may use her rack."), "leave": [leave()]}]}).tick(said("Use my rack when you like.")).night().tick()
    assert s.mind.state["agreed"]["may"] == {"ilse's rack": {"who": "ilse", "when_short": False}} and set(s.mind.state["restraint"]) == {"ilse's tea"}
    s.says = lambda r: {**NOTHING, "old": [{"line": "l1", "do": "drop", "so": "", "on": []}]}
    s.tick(said("Keep off my rack.")).night().tick()
    assert "ilse's rack" in s.mind.state["restraint"] and not s.mind.state["agreed"]["may"]


def test_each_list_names_only_the_right_ones_things():
    f = agreed.fields(ME, (), True)
    names = lambda k: f[k]["items"]["properties"]["thing"]["enum"]
    assert names("may_use") == ["ilse's rack", "ilse's tea"] and names("lets_use") == ["my rack"]
    x = agreed.check({"may_use": [{"thing": "ilse's rack", "when_short": True}], "lets_use": [{"thing": "my rack", "when_short": False}]}, "ilse", Nature(SHOP, ME), KNOWN, "stand", False)
    assert x == {"leave": [leave(when_short=True), leave("mine", ["my rack"])]}


def test_a_switch_that_cannot_be_set_leaves_the_words_and_says_why():
    s = Nights(lambda r: {**NOTHING, "new": [{**line("stand", "I may use my own rack of hers."), "leave": [leave(things=["my rack"])]}]}).tick(GIVES).night()
    assert s.lines() and "does not belong" in s.m.unfit[0]["why"] and not s.mind.state["agreed"]["may"]
    s.says = lambda r: NOTHING
    assert "NOT IN FORCE" in s.tick(GIVES).night().asked[1]["prompt"]
    assert all(x in s.asked[0]["schema"]["properties"]["new"]["items"]["properties"] for x in ("may_use", "lets_use", "instead", "cannot")) and "instead" in NIGHT


def test_a_note_of_the_day_gives_leave_at_once_and_a_wrong_one_only_words():
    s = Nights().tick(said("Use my rack when you like."))
    note = lambda n, **more: s.mind.state.update(noted_down={"n": n, "notes": [{"with": "ilse", "section": "stand", "so": f"line {n}", "ends": [], **more}]})
    note(1, leave=[leave()])
    s.tick().tick()
    assert "ilse's rack" not in s.mind.state["restraint"]
    note(2, leave=[leave(things=["my rack"])])
    s.tick().tick()
    assert len(s.lines()) == 2 and len(s.m.unfit) == 1 and "leave" not in s.m.of["ilse"]["lines"]["l2"]


def test_when_short_means_nothing_of_ones_own_would_do():
    nature = Nature(Village(3).world.manifest(), ADA_AND_NEIGHBOUR)
    state = {"agreed": {"may": {THEIRS[2]: {"who": "tomas", "when_short": True}}}}
    kinds = lambda larder: {"larder": {"kind": larder}, "hearth": {"kind": "cold hearth"}, "seed sack": {"kind": "seed grain"}, THEIRS[2]: {"kind": "stocked larder"}}
    assert agreed.allowed(THEIRS[2], state, nature, kinds("empty larder")) and not agreed.allowed(THEIRS[2], state, nature, kinds("stocked larder"))
    assert not agreed.allowed(THEIRS[1], state, nature, kinds("empty larder"))


def test_what_somebody_with_leave_takes_is_no_theft():
    for lets in ({}, {"my rack": ["ilse"]}):
        s = Nights()
        s.m.step = lambda *a: {"documents": {}, "agreed": {"may": {}, "lets": lets}}
        s.tick().tick(saw("take", "my rack", "saw"))
        assert s.mind.state["people"]["ilse"]["dealings"][-1].get("leave", False) == bool(lets)


def test_a_loss_with_leave_is_no_news_unless_most_is_gone():
    lost = lambda left, may: {"missing": [{"when": 0, "thing": "my rack", "what": "saws", "was": 10, "is": left, "since": 0, "about": ["ilse"], **({"may": may} if may else {})}]}
    news = lambda *a: bool(Heed("nobody").notice(lost(*a), {"nature": Nature(SHOP, ME), "seen": {}, "events": []}))
    assert news(6, None) and not news(6, ["ilse"]) and news(2, ["ilse"])


def test_in_place_of_moves_cares_skills_and_goals_and_leaves_the_rest():
    nature, home = Nature(Village(3).world.manifest(), ADA_AND_NEIGHBOUR), dict(zip(("larder", "bed"), (THEIRS[2], THEIRS[0])))
    new = moved(nature, home)
    assert new.beyond["stored food"].thing == THEIRS[2] and nature.beyond["stored food"].thing == "larder" and new.beyond["firewood"].thing == "hearth"
    text = json.dumps(new.temperament["skills"])
    assert '["store", "larder"]' not in text and json.dumps(["store", THEIRS[2]]) in text and json.dumps(["sleep", THEIRS[0]]) in text
    assert new.temperament["mine"] == nature.temperament["mine"] and "larder" not in json.dumps([g.get("while") for g in new.temperament["goals"]]).replace(THEIRS[2], "")
    assert moved(nature, {}).temperament == nature.temperament


def test_the_mind_goes_by_it_and_can_be_saved():
    both = [{**line("stand", "I keep my saws at hers."), "leave": [leave()], "instead": [swap()]}]
    s = Nights(lambda r: {**NOTHING, "new": both}).tick(said("Keep your saws at mine from now on.")).night().tick()
    assert s.mind.state["agreed"]["instead"] == {"my rack": "ilse's rack"} and s.mind.nature_now() is not s.mind.nature
    twin = load_mind(json.loads(json.dumps(save_mind(s.mind))), SHOP)
    assert twin.nature_now().temperament == s.mind.nature_now().temperament and twin.nature.temperament == s.mind.nature.temperament
    s.m.strike("ilse", "l1")
    assert s.tick().tick().mind.nature_now() is s.mind.nature


def test_only_the_strongest_model_puts_one_thing_in_place_of_another():
    note = {"section": "stand", "so": "I live there now.", "ends": [], "leave": [leave()], "instead": [swap()], "cannot": ""}
    write = lambda tier: Talk.to_write({"notes": [note]}, "ilse", {"documents": {}}, [], tier)[0]
    assert "instead" in write("opus") and "instead" not in write("sonnet") and "leave" in write("sonnet")
    fields = lambda strongest: agreed.fields(ME, (), strongest)
    assert "instead" in fields(True) and "instead" not in fields(False)


def test_what_would_change_how_one_lives_goes_to_the_strongest_model():
    from test_heed import P
    import test_talk
    for p, tier in ((.9, "opus"), (.1, "sonnet")):
        s = test_talk.Shop(lambda q: {"say": "Let me think."} if "Live here" in q else {}, lambda f: {**P(answer=.9), "lasting": {"noul": p}})
        s.mind.module("heed").lasting = True
        s.ticks(6)
        s.asked.clear()
        s.tick(said("Live here with me.")).ticks(4)
        assert s.asked[-1]["model"] == tier and len(s.asked) == 1 + (p < .5), (p, [x["model"] for x in s.asked])
    facts = {"how_they_know": "said to them"}
    assert "lasting" in questions(facts, True, True) and "lasting" not in questions(facts, True)


def test_what_the_night_decided_is_brought_up():
    s = Nights(lambda r: {**NOTHING, "tell": [{"person": "ilse", "about": "yes, I will share the rack"}, {"person": "nobody", "about": "x"}]}).tick(said("Shall we share one rack?")).night().tick()
    assert s.mind.state["night_says"] == {"n": 1, "items": [{"person": "ilse", "about": "yes, I will share the rack"}]}
    talk = Talk()
    talk.gather(s.mind.state)
    talk.gather(s.mind.state)
    assert [(i["text"], i["lasting"]) for i in talk.items["ilse"]] == [("you slept on it, and meant to speak to ilse: yes, I will share the rack", True)]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
