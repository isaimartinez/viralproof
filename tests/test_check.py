"""The arithmetic of phase 1, with invented strategies and answers by hand.

If everything came out as "does not survive", the tool would be wrong. So each
kind that can be calculated has one strategy that wins and one that does not.
"""

import json
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from cards import CARDS, FIELDS  # noqa: E402
from check import INPUTS, NO, SAVED, UNKNOWN, YES, answer, break_even, check, differ, growth, load, wins_for_a_loss  # noqa: E402


def card(kind: str, **values: object) -> dict:
    head = {"id": "x", "title": "Invented", "kind": kind, "platform": "x", "status": "approved",
            "post_read": True, "post_date": date(2026, 12, 1), "approved_on": date(2026, 12, 27)}
    return head | {n: {"origin": "said", "value": values[n]} if n in values else {"origin": "missing"} for n in FIELDS}


def assumed(**ranges: list) -> dict:
    return {name: {"range": limits, "why": "invented"} for name, limits in ranges.items()}


def rows(result: dict) -> dict:
    return {row["what"]: row["value"] for row in result["rows"]}


class Rule(unittest.TestCase):
    def test_the_three_answers(self):
        self.assertEqual(answer((0.1, 0.49)), NO)
        self.assertEqual(answer((-2.0, 0.2)), NO)
        self.assertEqual(answer((0.5, 0.9)), YES)
        self.assertEqual(answer((0.9, 0.5)), YES)
        self.assertEqual(answer((0.49, 0.9)), UNKNOWN)
        self.assertEqual(answer(None), UNKNOWN)

    def test_five_percent(self):
        self.assertFalse(differ(100, 105))
        self.assertTrue(differ(100, 105.1))
        self.assertTrue(differ(100, 94.9))


class ByHand(unittest.TestCase):
    def test_break_even(self):
        self.assertAlmostEqual(break_even(0.5, 0.05), 0.5125)  # 0.5 + 0.05 x 0.25
        self.assertAlmostEqual(break_even(0.99, 0), 0.99)
        self.assertAlmostEqual(wins_for_a_loss(0.99, 0), 99)
        self.assertAlmostEqual(wins_for_a_loss(0.90, 0), 9)

    def test_growth(self):
        self.assertAlmostEqual(growth(20, 2.5, 0, 0), 1.5)
        self.assertAlmostEqual(growth(20, 2.5, 0.05, 0.05), 1.46)  # 20 x (2.5 - 0.2) = 46%
        self.assertAlmostEqual(growth(20, -1.5, 0.05, 0.05), 0.66)  # 20 x (1.5 + 0.2) = 34%


class TwoSided(unittest.TestCase):
    def run_one(self, up: float, down: float, claim: float, rate: list) -> dict:
        c = card("two_sided", size=100, price=up, second_price=down, claimed_profit=claim)
        return check(c, {"assumed": assumed(rate=rate)})

    def test_one_that_wins(self):
        # 100 x 0.10 = 10. Fee: 100 x 0.05 x 2 x 0.2475 = 2.475
        r = self.run_one(0.45, 0.45, 7.525, [0.05, 0.05])
        self.assertEqual((r["answer"], r["kept"], r["missing"]), (YES, [1.0, 1.0], []))

    def test_one_that_loses(self):
        r = self.run_one(0.50, 0.49, 1, [0.05, 0.05])
        self.assertEqual((r["answer"], r["kept"]), (NO, [-1.4995, -1.4995]))

    def test_one_that_depends_on_the_day(self):
        r = self.run_one(0.45, 0.45, 10, [0.05, 0.15])  # keeps 75% or 26%
        self.assertEqual(r["answer"], UNKNOWN)

    def test_a_fee_that_does_not_match(self):
        c = card("two_sided", size=100, price=0.45, second_price=0.45, claimed_profit=9)
        r = check(c, {"post": {"claimed_fee": 1}, "assumed": assumed(rate=[0.05, 0.05])})
        self.assertEqual([(x["said"], x["calculated"]) for x in r["conflicts"]], [(1, 2.475)])


class Leveraged(unittest.TestCase):
    COSTS = assumed(fee_pct=[0, 0.05], slippage_pct=[0, 0.05])

    def run_one(self, target: float, claim: float) -> dict:
        c = card("leveraged", leverage=20, capital=100, trades=2, target=target, stop=1.5, claimed_profit=claim)
        return check(c, {"assumed": self.COSTS})

    def test_one_that_wins(self):
        # 100 x 1.5 x 1.5 = 225 with no cost, and 100 x 1.46 x 1.46 = 213.16 with all
        r = self.run_one(2.5, 125)
        self.assertEqual((r["answer"], r["kept"]), (YES, [0.9053, 1.0]))
        self.assertEqual(rows(r)["balance after the next signal, which lost"], [157.5, 140.6856])
        # (1.5 + 0) / 4 and (1.5 + 0.2) / 4
        self.assertEqual(rows(r)["has to be right, if every trade had the same size"], [37.5, 42.5])

    def test_one_that_the_costs_eat(self):
        # The target is 0.1%, and the costs are up to 0.2%
        self.assertEqual(self.run_one(0.1, 100)["answer"], NO)


class Directional(unittest.TestCase):
    def run_one(self, right: float, claim: float) -> dict:
        c = card("directional", price=0.5, win_rate=right, size=51.25, trades=10, claimed_profit=claim)
        return check(c, {"assumed": assumed(rate=[0.05, 0.05])})

    def test_one_that_wins(self):
        # 51.25 buys 100 shares with the fee. 10 trades x 100 x (0.60 - 0.5125) = 87.5
        r = self.run_one(60, 87.5)
        self.assertEqual((r["answer"], r["kept"]), (YES, [1.0, 1.0]))

    def test_one_that_loses(self):
        # Right 51% of the times is more than half, and the fee asks for 51.25%
        self.assertEqual(self.run_one(51, 10)["answer"], NO)

    def test_without_the_hits_there_is_no_answer(self):
        c = card("directional", price=0.5, size=100, trades=10, claimed_profit=50)
        r = check(c, {"assumed": assumed(rate=[0, 0.05])})
        self.assertEqual(r["answer"], UNKNOWN)
        self.assertIn("win_rate", r["missing"])
        self.assertNotIn("price", r["missing"])


class MarketMaker(unittest.TestCase):
    def run_one(self, trading: float, rebates: float) -> dict:
        c = card("market_maker", size=5, claimed_profit=100, rebates=rebates)
        post = {"trading": trading, "fees": 0, "open_positions": 0, "days": 10, "volume": 10000, "claimed_a_day": 10,
                "won_from_40": trading, "lost_under_40": 0, "per_market_pct": 1}
        return check(c, {"post": post, "assumed": assumed(average_price=[0.5, 0.5])})

    def test_one_that_wins(self):
        r = self.run_one(90, 10)
        self.assertEqual((r["answer"], r["kept"], r["conflicts"]), (YES, [0.9, 1.0], []))
        # 10,000 / 5 = 2,000 trades. 100 dollars are 5 cents in each one
        self.assertEqual(rows(r)["profit in each trade, with rebates and without"], [5.0, 4.5])
        # 20,000 shares x 0.001 = 20
        self.assertEqual(rows(r)["what is left without rebates, if each share costs 0.1 cents more"], [70.0, 70.0])

    def test_one_that_lives_on_rebates(self):
        self.assertEqual(self.run_one(20, 80)["answer"], UNKNOWN)

    def test_a_total_that_does_not_add_up(self):
        self.assertEqual([c["what"] for c in self.run_one(60, 10)["conflicts"]], ["the total"])


class TheSixCases(unittest.TestCase):
    """Each number that is told to people, calculated apart."""

    def has(self, name: str, what: str, expected: object, places: int = 2) -> None:
        found = rows(check(*load(name)))[what]
        for one, other in zip(*((x if isinstance(x, list) else [x]) for x in (found, expected)), strict=True):
            self.assertAlmostEqual(one, other, places)

    def test_the_pair(self):
        # 55 closed for 11 failed is 5 for each one. 52.4447 x 5 and 18.54258 x 5
        self.assertEqual(load("134-net-in-one-trade")[1]["post"]["closed"] / 11, 5)
        self.has("134-net-in-one-trade", "all the profit goes if each failed one loses", [262.22, 92.71])

    def test_the_streak(self):
        name = "68-to-5249-in-11-trades"
        self.has(name, "11 in a row, if it is right 50% of the times: one in", 2048)
        # A win multiplies by 1.492 and a loss by 0.692. At the break-even, together they do nothing
        right = rows(check(*load(name)))["has to be right, for the balance not to shrink when it goes all in"][0] / 100
        self.assertAlmostEqual(1.492**right * 0.692 ** (1 - right), 1, 4)
        # The balances before each trade add up to (5,249.71 - 68.30) / 0.48398 = 10,705.8. By 40, 428,232
        self.has(name, "fee that its own total gives", 100 * 171.64 / 428232, 4)

    def test_99_cents(self):
        name = "2500-a-day-at-99-cents"
        self.has(name, "days of the claimed profit that one loss of the size of its example takes", 11.58)
        # 62% of 2,500 is 1,550. Each dollar at 0.99 leaves 1/99
        self.has(name, "money that goes through 0.99 or more in each day, with no loss", [153450, 1550 * 0.999 / 0.00095005], 0)
        c, inputs = load(name)
        wrong = inputs | {"post": inputs["post"] | {"example_profit": 500}}
        self.assertEqual([x["what"] for x in check(c, wrong)["conflicts"]], ["the profit of its example"])

    def test_810(self):
        self.has("bot-810-a-day", "profit in each market", 0.9375, 4)  # 810 / (3 x 288)

    def test_paper(self):
        name = "paper-10k-to-50k"
        # Of 100 signals, 60 win. It misses 46, and 70% of them win: 32.2. In the 54 filled there are 27.8
        self.has(name, "right in the filled ones, if the signal is right 60% and the missed ones 70%", 100 * 27.8 / 54)
        self.has(name, "profit in each bet at least, with 3% of the balance", 100 * 1.60976 / 120.96)


class Real(unittest.TestCase):
    def test_only_approved_cards(self):
        c = card("two_sided", size=1, price=0.4, second_price=0.4, claimed_profit=1) | {"status": "draft"}
        with self.assertRaisesRegex(ValueError, "only an approved card"):
            check(c, {"assumed": assumed(rate=[0, 0])})

    def test_every_range_says_why(self):
        for name in (p.stem for p in CARDS.glob("*.toml")):
            for what, r in load(name)[1].get("assumed", {}).items():
                with self.subTest(f"{name}: {what}"):
                    self.assertTrue(r["why"] and len(r["range"]) == 2 and r["range"][0] <= r["range"][1])
        self.assertEqual({p.stem for p in INPUTS.glob("*.toml")}, {p.stem for p in CARDS.glob("*.toml")})

    def test_the_saved_results_are_the_ones_of_today(self):
        saved = json.loads(SAVED.read_text(encoding="utf-8"))
        self.assertEqual(saved, [check(*load(r["id"])) for r in saved])
        self.assertEqual(len(saved), 6)


if __name__ == "__main__":
    unittest.main()
