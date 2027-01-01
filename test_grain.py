"""Food promised, and only grain in the larder. Ada once took it out and put it back for a day (ordinary winter, 2026-12-30). No model is called."""
import unittest

import ordinary_check as O
from hamlet import DAY
from models import FakeJev
from past_check import ADA_AND_NEIGHBOUR, HOME, SILENT, TOMAS, YEAR, Asked, Stage, just
from village import Village
from villager import CARE

ASKS = "Could you spare me some food by tomorrow evening?"


class Hungry(O.Neighbour):
    def __init__(self, me, words, gift=None):
        super().__init__(me, "wood")
        self.todo = [(3 * DAY + 9 * 60, words)] + [(4 * DAY + 8 * 60, None, gift)] * bool(gift)


def life(host, words, whose, load, gift=None, **how):
    def answer(r):
        if r["system"].startswith(O.PLAN[:200]):
            return O.standing(r)
        if words not in just(r.get("prompt", "")):
            return {**SILENT, "opens": []}
        return {**SILENT, "say": "Yes.", "tone": "agree", "opens": [{"whose": whose, "what": "give some " + load, "act": "give", "thing": guest if whose == "you promise them" else "you",
                "loads": [load], "from_hours": 0, "by_hours": 34, "shows": "none of these", "only_after": "", "counts_on": True}]}
    def jev(r):
        p = O.P.jev(r)
        if "action" not in r["questions"] and words in r["state"]["just_now"]:
            p.update({k: .9 for k in ("answer", "binds") if k in p})
        return p
    guest = {"ada": "tomas", "tomas": "ada"}[host]
    return Stage(YEAR, people={host: {"ada": ADA_AND_NEIGHBOUR, "tomas": TOMAS}[host]}, homes=dict(HOME), scripts={guest: Hungry(guest, words, gift)}, heed="steps", talk=True, plans=True, seed=YEAR, **{**CARE, **how},
                 models=Asked(cap=999, opus_cap=99, jev_cap=999, **{**O.fake(answer), "jev": FakeJev(jev)}))


def lived(new, days=5):
    """Only grain in her larder all the time. Returns how the matter ended, and how often she opened the larder for it."""
    new.step(3 * DAY)
    house, out, was = new.world.houses["house"], 0, None
    if "ada" in new.scripts:
        house = None
    while new.tick < days * DAY:
        if house:
            house.larder["fresh"] = 0.0
            house.larder["grain"] = max(house.larder["grain"], 9.0)
        new.step(1)
        now = (new.world.bodies["ada"].doing or {}).get("do")
        out += now == "take_out" and now != was
        was = now
    host = next(a for a in new.minds if a not in new.scripts)
    m = new.minds[host].module("matters")
    return [x["state"] for x in m.over + m.open if x["what"].startswith("give some")], out


def held(new):
    """Minutes with food in his arms in the day and a half after her promise."""
    new.step(3 * DAY + 9 * 60)
    return sum(bool(new.step(1)) and new.world.bodies["tomas"].carrying == "food" for _ in range(36 * 60))


class PutsAway(unittest.TestCase):
    def test_whoever_counts_on_food_still_puts_away_his_own(self):
        new = lambda **how: life("tomas", "I will bring you something to eat.", "they promise you", "food", gift="grain", **how)
        now, before = held(new()), held(new(puts_away=False, by_way=False))
        self.assertLess(now, 8 * 60)
        self.assertGreater(before, 20 * 60)

    def test_only_what_he_holds_and_only_if_it_is_his(self):
        new = life("tomas", "", "they promise you", "food").step(2)
        mind = new.minds["tomas"]
        goals, known = mind.module("goals"), mind.state["known"]
        percept = mind.sense(new.world.observe()["tomas"], [])

        def left(carrying, needs=None, **state):
            goals.theirs = [{"with": "ada", "what": "it", "said": 10, "by": 9999, "counts": True, "needs": needs or {"who": "ada", "did": "give", "target": "me", "what": ["food", "grain"]}}]
            percept["deficit"] = {k: 0.0 for k in percept["deficit"]}
            percept["senses"] = {**percept["senses"], "carrying": carrying}
            return set(goals.leave(known, percept, {}, state)[0])
        food = left("nothing")
        self.assertEqual(len(food), 1)
        self.assertEqual((left("food"), left("grain")), (set(), set()))
        self.assertEqual(left("wood"), food)                            # wood in his arms says nothing about food
        self.assertEqual(left("food", spoken_for="food"), food)         # it is meant for somebody
        mends = {"who": "ada", "did": "mend", "target": "roof"}
        self.assertTrue(left("boards", mends))
        self.assertEqual(left("boards", mends), left("nothing", mends)) # she does the job itself, boards or not


class Grain(unittest.TestCase):
    def test_a_promise_of_food_is_kept_with_grain(self):
        ended, times = lived(life("ada", ASKS, "you promise them", "food"))
        self.assertEqual(ended, ["kept"])
        self.assertLessEqual(times, 2)

    def test_whoever_was_promised_food_and_gets_grain_was_not_let_down(self):
        self.assertEqual(lived(life("tomas", "I will bring you something to eat.", "they promise you", "food", gift="grain"))[0], ["kept"])

    def test_a_promise_of_grain_is_not_kept_with_fish(self):
        self.assertEqual(lived(life("tomas", "I will bring you seed.", "they promise you", "grain", gift="food"))[0], ["broken"])

    def test_nobody_fetches_the_seed_to_keep_a_word_about_food(self):
        mind = Village(3, seed=3, **CARE).minds["ada"]
        known = {k: {"kind": v} for k, v in ADA_AND_NEIGHBOUR["knows"].items()}
        from talk import Talk
        steps = Talk.steps("give", "tomas", ["food"], known, mind.nature)
        self.assertEqual(steps[0]["if"][0]["is"], ["food", "grain"])
        self.assertNotIn("seed sack", [r["do"][1] for r in steps])
        self.assertIn("larder", [r["do"][1] for r in steps])
        self.assertEqual(Talk.steps("give", "tomas", ["grain"], known, mind.nature)[0]["if"][0]["is"], ["grain"])


class SayingWhich(unittest.TestCase):
    """`says_which`: out of a store that holds several things one gets what one names."""
    def world(self, fresh, grain):
        from neighbours import Neighbours
        w = Neighbours(year=1)
        w.houses["house"].larder.update(fresh=fresh, grain=grain)
        return w, w.bodies["ada"]

    def take(self, w, **what):
        w.step({"ada": [{"id": "x", "do": "take_out", "target": "larder", **what}]})
        seen = [e["type"] for e in w.bodies["ada"].events]
        for _ in range(6):
            w.step({})
            seen += [e["type"] for e in w.bodies["ada"].events]
        return w.bodies["ada"].carrying, "action_failed" in seen

    def test_the_larder_gives_what_is_named(self):
        both = lambda: self.world(3.0, 3.0)[0]
        self.assertEqual(self.take(both()), ("food", False))                # as before
        self.assertEqual(self.take(both(), what=["grain"]), ("grain", False))
        self.assertEqual(self.take(both(), what=["food", "grain"]), ("food", False))
        self.assertEqual(self.take(self.world(0.0, 3.0)[0], what=["food", "grain"]), ("grain", False))

    def test_what_is_not_there_is_not_replaced(self):
        w = self.world(3.0, 0.0)[0]
        self.assertEqual(self.take(w, what=["grain"]), ("nothing", True))
        self.assertAlmostEqual(w.houses["house"].larder["fresh"], 3.0, places=1)

    def test_steps_name_what_will_do(self):
        from mind import Nature
        from talk import Talk
        w = self.world(3.0, 3.0)[0]
        n = Nature(w.manifest(), ADA_AND_NEIGHBOUR)
        n.exact = True
        known = {"larder": {"kind": "stocked larder", "state": {"food": 6.0, "grain": 3.0}}, "seed sack": {"kind": "empty sack", "state": {"grain": 0.0}}}
        before = Talk.steps("give", "tomas", ["grain"], known, n)
        self.assertFalse(any("what" in r for r in before))
        n.says_which = True
        named = {tuple(r["do"]): r.get("what") for r in Talk.steps("give", "tomas", ["grain"], known, n)}
        self.assertEqual(named[("take_out", "larder")], ["grain"])
        self.assertEqual({tuple(r["do"]): r.get("what") for r in Talk.steps("give", "tomas", ["food"], known, n)}[("take_out", "larder")], ["food", "grain"])


if __name__ == "__main__":
    unittest.main()
