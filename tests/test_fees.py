"""The table of fees and rebates, against the examples of the platform."""

import json
import sys
import tomllib
import unittest
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import fees  # noqa: E402
import pair  # noqa: E402
import report  # noqa: E402
from cases import DAYS  # noqa: E402

CUT = datetime(2026, 11, 20, 23, 59, tzinfo=UTC)


class Table(unittest.TestCase):
    def test_the_change_is_at_its_minute(self):
        for market, new in ((fees.BITCOIN, 0.05), ("crypto-other", 0.01)):
            self.assertEqual((fees.rate(CUT - timedelta(seconds=1), market), fees.rate(CUT, market)), (0.07, new))
        self.assertEqual((fees.rebate("maker", CUT - timedelta(seconds=1)), fees.rebate("maker", CUT)), (0.20, 0))

    def test_a_day_without_a_row_is_an_error(self):
        for wrong in (lambda: fees.rate(date(2026, 3, 1)), lambda: fees.rebate("taker", date(2026, 10, 5)), lambda: fees.rate(CUT, "sports")):
            with self.assertRaises(LookupError):
                wrong()
        with self.assertRaises(ValueError):
            fees.rate(datetime(2026, 12, 1))

    def test_no_day_has_two_rows(self):
        t = fees.load()
        with self.assertRaises(LookupError):
            fees.row([t["fee"][0], t["fee"][0]], date(2026, 10, 5))
        day = date(2026, 5, 10)
        while day < date(2026, 12, 28):
            for market in (fees.BITCOIN, "crypto-other"):
                fees.rate(day, market)
            fees.rebate("maker", day)
            day += timedelta(days=1)

    def test_the_tiers(self):
        """The example of the platform: with 10 million, 100 dollars of fee give 15 to who waited."""
        now = date(2026, 12, 1)
        self.assertEqual([fees.rebate("maker", now, v) for v in (0, 199_999, 200_000, 999_999, 1_000_000, 10_000_000)], [0, 0, 0.03, 0.03, 0.07, 0.15])
        self.assertEqual([fees.rebate("taker", now, v) for v in (0, 200_000, 75_000_000)], [0, 0.10, 0.60])
        self.assertEqual((fees.highest("maker", now), fees.highest("taker", now)), (0.15, 0.60))
        self.assertEqual((fees.first_tier("taker", now, 0.18), fees.first_tier("taker", now, 0.61)), (1_000_000, None))

    def test_each_row_has_its_official_source(self):
        t = fees.load()
        for r in t["fee"] + t["rebate"]:
            self.assertTrue(r["sources"])
            for s in r["sources"]:
                self.assertRegex(t["sources"][s], r"^https://(web\.archive\.org/web/\d+/https://)?docs\.polymarket\.com/")

    def test_everything_uses_the_same_rates(self):
        for rate, days in DAYS.items():
            for day in days:
                self.assertEqual(fees.rate(date.fromisoformat(day)), rate, day)
        self.assertEqual({float(r) for r in pair.RATES}, {float(r) for r in report.RATES})
        self.assertEqual({fees.rate(CUT), fees.rate(CUT - timedelta(minutes=1))}, {float(r) for r in pair.RATES})
        for file in sorted((ROOT / "inputs").glob("*.toml")):
            for r in tomllib.loads(file.read_text(encoding="utf-8")).get("assumed", {}).get("rate", {}).get("range", []):
                self.assertIn(r, [0, *DAYS], file.name)  # 0 is for whoever waits

    def test_it_is_what_the_markets_answered(self):
        lines = [json.loads(x) for x in (ROOT / "reference" / "fees.jsonl").read_text(encoding="utf-8").splitlines()]
        for line in lines:
            for m in line["markets"]:
                market = fees.BITCOIN if m["market"].startswith("btc-") else "crypto-other"
                self.assertEqual(fees.rate(datetime.fromisoformat(line["read_at"]), market), m["rate"], m["market"])


if __name__ == "__main__":
    unittest.main()
