"""The sure profit and the change of fees, with answers by hand."""

import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cut  # noqa: E402
import sure  # noqa: E402
from sure import EARNED, LOST, LOW, PARTS, REAL, TOOK, UNKNOWN, WAITED  # noqa: E402
from test_simulator import DOWN, UP, market, trade  # noqa: E402


class TheRealTrades(unittest.TestCase):
    def test_each_trade_has_two_buyers(self):
        """100 shares: one waited for Up at 0.95, and the other took Down at 0.05. Up won."""
        found = sure.real(market(trade(1000, UP, 0.95, 100), won=UP), 0.05)
        self.assertEqual([round(x, 5) for x in found[REAL, WAITED].parts[PARTS[0]]], [1, 100, 95, 0, 100, 4.75])
        # The fee: 100 x 0.05 x 0.05 x 0.95 = 0.2375
        self.assertEqual([round(x, 5) for x in found[REAL, TOOK].parts[LOW]], [1, 100, 5, 0.2375, 0, 0])

    def test_selling_the_cheap_side_is_buying_the_other(self):
        """Who takes at 0.04 for Down sold it: whoever waited has Down, and the one who took is with Up at 0.96."""
        found = sure.real(market(trade(1000, DOWN, 0.04, 50), won=UP), 0.05)
        self.assertEqual([round(x, 5) for x in found[REAL, TOOK].parts[PARTS[1]]], [1, 50, 48, 0.096, 50, 0])

    def test_between_the_two_only_the_fee_is_lost(self):
        tape = market(trade(1000, UP, 0.95, 100), trade(2000, DOWN, 0.30, 70), trade(3000, UP, 0.62, 10), won=DOWN)
        total = sum(x[4] - x[2] - x[3] for s in sure.real(tape, 0.05).values() for x in s.parts.values())
        paid = sum(x[3] for s in sure.real(tape, 0.05).values() for x in s.parts.values())
        self.assertGreater(paid, 0)
        self.assertAlmostEqual(total, -paid)

    def test_only_inside_its_five_minutes(self):
        found = sure.real(market(trade(-1, UP, 0.95, 100), trade(300_000, UP, 0.95, 100), won=UP), 0.05)
        self.assertEqual(found[REAL, WAITED].parts, {})

    def test_the_parts_of_the_price(self):
        self.assertEqual([sure.part(p) for p in (9000, 9001, 9500, 9510, 9899, 9900, 9990)], [LOW, PARTS[0], PARTS[0], PARTS[1], PARTS[1], PARTS[2], PARTS[2]])


class WhatItNeeds(unittest.TestCase):
    def test_by_hand(self):
        """Two markets of 100 shares at 0.95 that took, and one lost: it needs 95.24 and had 50."""
        found = sure.sure([(0, 1, 100, 95, 0.2375, 100, 0), (3600, 1, 100, 95, 0.2375, 0, 0)], 1)
        self.assertAlmostEqual(found["needs"], 95.2375)
        self.assertEqual((found["had"], found["markets"], found["markets_that_lost"]), (50, 2, 1))
        self.assertAlmostEqual(found["profit"], -90.475)
        self.assertIsNone(sure.sure([], 1))

    def test_the_rule(self):
        self.assertEqual([sure.judge(*x) for x in ((-2, -1, 50), (1, 2, 10), (1, 2, 9), (-1, 2, 50), (0, 1, 50))], [LOST, EARNED, UNKNOWN, UNKNOWN, UNKNOWN])

    def test_the_rebate_of_the_simulation(self):
        """A volume of 10,000 a day is 300,000 in 30 days: 3% after the change, and 20% before without any volume."""
        line = [(0, 1, 40_000, 20_000, 0, 20_000, 10_000)]
        after, before = sure.rebates(line, ["2026-12-01"], 0.05), sure.rebates(line, ["2026-10-05"], 0.07)
        self.assertEqual((after["part"], before["part"]), (0.03, 0.20))
        self.assertAlmostEqual(after["a_day"], 15)
        self.assertAlmostEqual(before["a_day"], 140)


class TheCut(unittest.TestCase):
    def days(self, first, *lines):
        return {first + timedelta(days=i): {"profit": p, "income": x, "fees": 0} for i, (p, x) in enumerate(lines)}

    def test_a_rebate_goes_with_the_day_when_it_was_earned(self):
        """On the 20th it earns 30 of rebate, and they arrive on the 21st."""
        days = self.days(date(2026, 11, 19), (100, 0), (100, 10), (35, 30), (5, 0))
        found = cut.split(days, {date(2026, 11, 19): 10, date(2026, 11, 20): 30, date(2026, 11, 22): 99})
        b, a = found["before"], found["after"]
        self.assertEqual((b["days"], b["profit"], b["rebates"], b["other_income"], b["without_rebates"]), (2, 230, 40, 0, 190))
        self.assertEqual(b["since_the_first_of_that_month_a_day"], 115)
        # What was earned on the last day is not paid yet
        self.assertEqual((a["days"], a["profit"], a["rebates"], a["other_income"]), (2, 10, 0, 0))

    def test_an_account_that_began_later(self):
        self.assertEqual(list(cut.split(self.days(date(2026, 11, 25), (1, 0), (2, 0)), {})), ["after"])


if __name__ == "__main__":
    unittest.main()
