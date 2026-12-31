"""Finishing what does the body good (enough.py), goals that give way with their walk, and turning back when called. No model is called."""
import unittest

from enough import Enough
from hamlet import DAY
from villager import CARE, Life


class Nature:
    body = ("food", "rest")
    verbs = {"eat": {"serves": ["food"]}, "light": {"serves": ["food"]}, "look": {}}


def meal(module, lacks, goal=0.0, restraint=(), away=False):
    """The wish to go on, minute by minute, while the lack of food is as given and one eats from the second minute on."""
    out = []
    for i, food in enumerate(lacks):
        state = {"commands": [{"do": "eat", "target": "larder"}] if i == 1 else [], "goal_bids": {"larder": goal}, "restraint": restraint}
        percept = {"nature": Nature, "deficit": {"food": food, "rest": 0.0}, "seen": {"larder": {"minutes": 5 if away else 0}}}
        out.append(module.step(state, percept, None)["enough_bids"].get("larder", 0.0))
    return out


class Finishing(unittest.TestCase):
    LACKS = (.50, .50, .45, .30, .15, .08)

    def test_the_wish_to_go_on_makes_up_for_what_the_meal_took_away_until_it_is_enough(self):
        bids = meal(Enough(), self.LACKS)
        for lack, bid in zip(self.LACKS[2:5], bids[2:5]):
            self.assertAlmostEqual(lack + bid, .50)
        self.assertEqual((bids[0], bids[5]), (0.0, 0.0))

    def test_it_does_not_hold_for_what_is_spared_or_anothers_or_left(self):
        for how in ({"goal": -.5}, {"restraint": {"larder": .5}}, {"away": True}):
            self.assertEqual(set(meal(Enough(), self.LACKS, **how)), {0.0}, how)

    def test_an_act_that_does_not_itself_help_is_not_gone_on_with(self):
        self.assertEqual(set(meal(Enough(), (.50, .51, .52, .53))), {0.0})

    def test_a_life_that_looks_after_itself_can_be_saved_and_goes_on_alike(self):
        new = Life(3, seed=3, **CARE).run(3)
        again = Life.restore(new.snapshot())
        self.assertEqual(new.step(DAY).log["ada"][-1], again.step(DAY).log["ada"][-1])


class GivingWay(unittest.TestCase):
    def test_to_the_starving_nothing_far_away_calls_louder_than_the_larder(self):
        pulls = {}
        for wholly in (False, True):
            life = Life(3, seed=3, yields=(0.1, 0.4), wholly=wholly).run(2)
            life.step(10 * 60)
            life.world.bodies["ada"].food = 0.4
            life.world.larder.update({k: 5.0 for k in life.world.larder})
            life.step(3)
            state = life.minds["ada"].state
            pulls[wholly] = max((v for o, v in state["goal_bids"].items() if o != "larder"), default=0.0)
        self.assertLessEqual(pulls[True], 1e-9)
        self.assertGreaterEqual(pulls[False], pulls[True])


class Loads(unittest.TestCase):
    def test_boards_are_worth_nothing_to_one_whose_own_roof_is_sound(self):
        """Ada froze with boards in her hands, because the roof of the mill was worn."""
        from mind import cost_of_dropping
        from village import Village
        mind = Village(3, seed=3, **CARE).minds["ada"]
        known = {"roof": {"kind": "sound roof", "minutes": 0, "pos": None}, "the mill's roof": {"kind": "worn roof", "minutes": 18, "pos": None}, "cottage ruins": {"kind": "boards", "minutes": 38, "pos": None}}
        percept, urges = {"nature": mind.nature, "senses": {"carrying": "boards"}, "pos": None}, dict.fromkeys(mind.nature.beyond, .02)
        self.assertEqual(cost_of_dropping(known, urges, percept), 0.0)
        known["roof"]["kind"] = "worn roof"
        self.assertGreater(cost_of_dropping(known, urges, percept), .3)
        mind.nature.own_use, known["roof"]["kind"] = False, "sound roof"
        self.assertGreater(cost_of_dropping(known, urges, percept), .3)


class Called(unittest.TestCase):
    def test_whoever_is_called_while_setting_out_goes_back_to_them(self):
        """Year 46: he speaks as she gets up and leaves. From the path her answer does not reach him."""
        from multiprocessing import Pool
        from talk_check import promises
        with Pool(2) as pool:
            there, gone = pool.starmap(promises, [((46, True, 20), how) for how in ({**CARE, "own_use": False, "by_way": False}, {**CARE, "own_use": False, "by_way": False, "turns_back": False})])
        self.assertEqual((there["wrong"], gone["wrong"]), ([], ["11 matters of 12"]))


if __name__ == "__main__":
    unittest.main()
