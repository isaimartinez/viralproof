import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from bets import ALMOST, PAPER, QUEUES, answers, losses, lucky, most_lost, wanted  # noqa: E402


class TheBound(unittest.TestCase):
    def test_with_no_loss_it_is_the_known_formula(self):
        for n in (10, 100, 700):
            self.assertAlmostEqual(most_lost(n, 0), 1 - 0.05 ** (1 / n), places=9)

    def test_known_values(self):
        # One side of the exact 95%, from the tables of the binomial
        self.assertAlmostEqual(most_lost(100, 3), 0.0757, places=4)
        self.assertAlmostEqual(most_lost(20, 1), 0.2161, places=4)
        self.assertEqual(most_lost(5, 5), 1.0)

    def test_what_it_can_lose_comes_from_what_it_paid(self):
        x = losses([(99, 100, 1), (99, 100, 1), (99, 100, -99)])
        self.assertEqual((x["bets"], x["lost"], x["profit"]), (3, 1, -97))
        self.assertAlmostEqual(x["can_lose"], 0.01)
        self.assertFalse(x["known_to_earn"])


class TheBest(unittest.TestCase):
    def test_without_the_best_five(self):
        self.assertEqual(lucky([100, 90, 80, 70, 60, 5, -200]), {"filled": 7, "won": 6, "profit": 205, "without_best_5": -195})


class TheAnswers(unittest.TestCase):
    def test_all_together(self):
        """Market 1 is filled always, 2 and 4 only with no delay, and 3 never. 2 wins and 4 loses."""
        def paper(start, delay, cost, profit, won):
            return ["d", start, PAPER, "x", delay, 1, cost, profit, [[-5000, won, 5000, cost / 0.5]] if cost else []]

        lines = [paper(1, d, 100, 100, True) for d in wanted(PAPER, "")] + [paper(2, 0, 100, 90, True)] + [paper(3, d, 0, 0, False) for d in (0, 250, 500)]
        lines += [paper(4, 0, 100, -100, False)] + [paper(n, d, 0, 0, False) for n in (2, 4) for d in (250, 500)]
        lines += [["d", 1, ALMOST, "w", 100, 1, 99.0, 0.9, [[-5000, True, 9900, 100]]]]
        lines += [["d", 1, case, way, 100, 10, 8] for case, way in QUEUES]
        x = answers(lines, [1.0, 2.0, 9.0])
        self.assertEqual(x["begins_late_s"], {"median": 2.0, "worst": 9.0})
        self.assertEqual(set(x["moves_measured"].values()), {0.8})
        self.assertEqual((x[PAPER]["0"]["sent"], x[PAPER]["0"]["filled"], x[PAPER]["0"]["missed"]), (4, 3, 0))
        self.assertEqual((x[PAPER]["500"]["filled"], x[PAPER]["500"]["missed"], x[PAPER]["500"]["missed_that_won"]), (1, 2, 1))
        self.assertAlmostEqual(x[PAPER]["0"]["mean_price"], 0.5)
        # The fee is inside what it cost: 100 come back, 0.9 is left, so 99.1 went out
        self.assertAlmostEqual(x[ALMOST]["w"]["can_lose"], 0.009)


if __name__ == "__main__":
    unittest.main()
