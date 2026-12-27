"""The arithmetic of a pair, with answers calculated by hand."""

import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from books import compare  # noqa: E402
from pair import fee, pair  # noqa: E402


class Pair(unittest.TestCase):
    def test_the_table_of_the_platform(self):
        """100 shares, from its page of fees."""
        for price, rate, expected in (("0.50", "0.05", "1.25"), ("0.30", "0.05", "1.05"), ("0.50", "0.01", "0.25")):
            self.assertEqual(fee(D(100), D(price), D(rate)), D(expected))

    def test_by_hand(self):
        # 0.43 x 0.57 + 0.53 x 0.47 = 0.4942.  3430 x 0.05 x 0.4942 = 84.7553.  3430 x 0.04 = 137.20
        r = pair(D(3430), D("0.43"), D("0.53"), D("0.05"))
        self.assertEqual((r["before"], r["fee"], r["left"]), (D("137.20"), D("84.7553"), D("52.4447")))

    def test_one_that_wins_and_one_that_loses(self):
        # 100 x 0.10 = 10, minus 100 x 0.05 x (0.2475 + 0.2475) = 2.475
        self.assertEqual(pair(D(100), D("0.45"), D("0.45"), D("0.05"))["left"], D("7.525"))
        # 100 x 0.01 = 1, minus 100 x 0.05 x (0.25 + 0.2499) = 2.4995
        self.assertEqual(pair(D(100), D("0.50"), D("0.49"), D("0.05"))["left"], D("-1.4995"))


class Books(unittest.TestCase):
    UP = {"timestamp": "1", "asks": [{"price": "0.55", "size": "10"}], "bids": [{"price": "0.53", "size": "4"}]}
    DOWN = {"timestamp": "1", "asks": [{"price": "0.47", "size": "4"}], "bids": [{"price": "0.45", "size": "10"}]}

    def test_one_book(self):
        self.assertEqual(compare(self.UP, self.DOWN), {"same_clock": True, "one_book": True, "sum": D("1.02")})

    def test_two_books(self):
        other = self.DOWN | {"bids": [{"price": "0.45", "size": "9"}], "asks": [{"price": "0.40", "size": "4"}]}
        found = compare(self.UP, other)
        self.assertFalse(found["one_book"])
        self.assertEqual(found["sum"], D("0.95"))


if __name__ == "__main__":
    unittest.main()
