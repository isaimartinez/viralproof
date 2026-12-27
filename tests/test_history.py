"""The public history, with invented accounts and answers by hand."""

import json
import sys
import unittest
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from history import BACKED, DATA, NOT_BACKED, SAVED, SOME, back, biggest_fall, by_day, by_month, load, losing_streak, one_good_month, traded  # noqa: E402

START = date(2026, 1, 1)


def point(when: datetime, profit: float | None, income: float = 0, trades: int = 0) -> dict:
    return {"timestamp": int(when.timestamp()), "profit": profit, "income": income, "fees": 0, "volume": 0, "trades": trades}


def closes(*totals: float | None) -> list[dict]:
    """The total at the end of each day, from January 1. So the first one is at midnight of January 2."""
    first = datetime(2026, 1, 2, tzinfo=UTC)
    return [point(first + timedelta(days=i), t) for i, t in enumerate(totals)]


def days(*profits: float, start: date = START) -> dict:
    return {start + timedelta(days=i): {"profit": p, "income": 0, "fees": 0, "volume": 0, "trades": 1} for i, p in enumerate(profits)}


def pairs(*profits: float) -> list:
    return [(d, x["profit"]) for d, x in days(*profits).items()]


class Days(unittest.TestCase):
    def test_a_point_at_midnight_closes_the_day_before(self):
        found, unfinished = by_day(closes(10, 15, 5))
        self.assertEqual({str(d): x["profit"] for d, x in found.items()}, {"2026-01-01": 10, "2026-01-02": 5, "2026-01-03": -10})
        self.assertIsNone(unfinished)

    def test_the_day_of_today_is_not_finished(self):
        found, unfinished = by_day([*closes(10, 15), point(datetime(2026, 1, 3, 19, 14, tzinfo=UTC), -20)])
        self.assertEqual((found[date(2026, 1, 3)]["profit"], unfinished), (-35, date(2026, 1, 3)))

    def test_a_day_without_data_is_missing_and_not_zero(self):
        found, _ = by_day(closes(10, None, 30, 35))
        # The third day would mix two, so it is missing too
        self.assertEqual({d.day: x["profit"] for d, x in found.items()}, {1: 10, 4: 5})

    def test_a_month_is_the_sum_of_its_days(self):
        months = by_month(days(*[1] * 31, 10, -4))
        self.assertEqual([(m["month"], m["days"], m["winning_days"], m["profit"], m["a_day"]) for m in months],
                         [("2026-01", 31, 31, 31, 1), ("2026-02", 2, 1, 6, 3)])

    def test_only_the_days_with_trades(self):
        some = days(10, 2, -4)
        some[date(2026, 1, 2)]["trades"] = 0
        self.assertEqual(traded(some), {"days": 2, "winning_days": 1, "a_day": 3})


class Streaks(unittest.TestCase):
    def test_losing_days_in_a_row(self):
        self.assertEqual(losing_streak(pairs(5, -1, -2, 3, -1, -1, -4, 9)), {"days": 3, "from": "2026-01-05", "lost": 6})
        self.assertEqual(losing_streak(pairs(-3, -3, 5, -1))["days"], 2)  # the longest is not the last
        self.assertEqual(losing_streak(pairs(5, 0, 1))["days"], 0)

    def test_a_missing_day_breaks_it(self):
        broken = [(date(2026, 1, 1), -1), (date(2026, 1, 3), -1)]
        self.assertEqual(losing_streak(broken)["days"], 1)

    def test_the_biggest_fall(self):
        # Total: 10, 30, 25, 27, 12, 40, 35. From 30 to 12
        fall = biggest_fall(pairs(10, 20, -5, 2, -15, 28, -5))
        self.assertEqual((fall["lost"], fall["high"], fall["from"], fall["to"], fall["days"]), (18, 30, "2026-01-02", "2026-01-05", 3))

    def test_a_fall_from_the_start(self):
        fall = biggest_fall(pairs(-10, -5, 20))
        self.assertEqual((fall["lost"], fall["high"], fall["from"]), (15, 0, "2025-12-31"))


class GoodMonth(unittest.TestCase):
    def test_one_month_does_it_all(self):
        # January 100 a day and February 1 a day. Average 53, and 1 without January
        self.assertEqual(one_good_month(days(*[100] * 31, *[1] * 28)), {"month": "2026-01", "without_it": 1, "answer": True})

    def test_a_steady_one(self):
        self.assertEqual(one_good_month(days(*[10] * 31, *[9] * 28)), {"month": "2026-01", "without_it": 9, "answer": False})

    def test_with_a_loss_or_one_month_there_is_no_answer(self):
        self.assertIsNone(one_good_month(days(*[1] * 31, *[-10] * 28))["answer"])
        self.assertIsNone(one_good_month(days(5, 5))["answer"])


class TheRule(unittest.TestCase):
    def test_backed(self):
        r = back(days(*[95] * 20), date(2026, 1, 20), 100, None)
        self.assertEqual((r["answer"], r["a_day"], r["days"]), (BACKED, 95, 20))

    def test_only_in_some_days(self):
        # 10 days of 0 and then 10 of 100. The last 7 to 10 reach 95
        r = back(days(*[0] * 10, *[100] * 10), date(2026, 1, 20), 100, None)
        self.assertEqual((r["answer"], r["a_day"], r["last_days_that_do"]), (SOME, 50, [7, 10]))

    def test_six_good_days_are_too_few(self):
        self.assertEqual(back(days(*[0] * 10, *[100] * 6), date(2026, 1, 16), 100, None)["answer"], NOT_BACKED)

    def test_what_came_after_the_post_does_not_count(self):
        r = back(days(*[10] * 10, *[1000] * 10), date(2026, 1, 10), 100, None)
        self.assertEqual((r["answer"], r["to"], r["days"]), (NOT_BACKED, "2026-01-10", 10))

    def test_the_days_that_the_post_says(self):
        # The last 5 days are 100, and the ones before are 0
        r = back(days(*[0] * 10, *[100] * 5), date(2026, 1, 15), 100, 5)
        self.assertEqual((r["answer"], r["from"], r["days"]), (BACKED, "2026-01-11", 5))


class Saved(unittest.TestCase):
    def setUp(self):
        self.saved = json.loads(SAVED.read_text(encoding="utf-8"))

    def test_the_months_add_up_to_the_total(self):
        self.assertEqual(len(self.saved), 3)
        for r in self.saved:
            self.assertAlmostEqual(sum(m["profit"] for m in r["months"]), r["whole"]["profit"], 1)
            self.assertAlmostEqual(r["until_the_post"]["profit"] + r["after_the_post"]["profit"], r["whole"]["profit"], 1)

    def test_nobody_is_named(self):
        self.assertNotRegex(SAVED.read_text(encoding="utf-8"), r"0x[0-9a-fA-F]{6}|@|http")

    @unittest.skipUnless(DATA.is_dir(), "the days are not in git")
    def test_the_saved_results_come_from_the_data(self):
        self.assertEqual(self.saved, [load(r["id"]) for r in self.saved])


if __name__ == "__main__":
    unittest.main()
