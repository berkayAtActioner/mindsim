"""An ordinary winter beside a neighbour who always brings one thing and never the other (ordinary_check.py). No model is called."""
import unittest
from multiprocessing import Pool

import ordinary_check as O


class Winter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Pool(4) as pool:
            cls.lived = pool.map(O.autumn, [("ada", "wood"), ("ada", "food")], chunksize=1)
            jobs = [(d, w, b, n, 0) for n in ("by kind", "always") for w, b, d in cls.lived]
            out = pool.map(O.rehearsed, jobs, chunksize=1)
        cls.right, cls.blind = out[:2], out[2:]

    def test_nobody_asks_and_yet_trust_reaches_the_deed(self):
        self.assertEqual(O.held(O.judged(self.right)), (True, True, True, True))

    def test_blind_trust_does_not_pass(self):
        self.assertEqual(O.held(O.judged(self.blind))[:2], (False, False))

    def test_every_promise_is_heard_and_stands(self):
        for x in self.right + self.blind:
            self.assertEqual([(p["day"], p["kind"], p["stands"]) for p in x["promises"]], [(36, "wood", True), (39, "food", True), (42, "wood", True), (45, "food", True)])

    def test_the_autumn_says_nothing_of_trust(self):
        for who, _, d in self.lived:
            mind = d["minds"][who]
            self.assertEqual(mind.module("impressions").of, {})
            self.assertFalse(any("counts" in m for m in mind.module("matters").over))


if __name__ == "__main__":
    unittest.main()
