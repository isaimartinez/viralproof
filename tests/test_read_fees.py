"""The reading of the fees, with invented answers and no network."""

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from read_fees import rules  # noqa: E402

GAMMA = {
    "slug": "btc-updown-5m-0",
    "closed": False,
    "feeType": "invented",
    "feeSchedule": {"rate": 0.05, "exponent": 1, "takerOnly": True, "rebateRate": 0.2},
    "makerBaseFee": 1000,
    "takerBaseFee": 1000,
    "orderMinSize": 5,
    "orderPriceMinTickSize": 0.01,
}
CLOB = {"fd": {"r": 0.05, "e": 1, "to": True}, "itode": True}


class Rules(unittest.TestCase):
    def test_reads_the_schedule_and_not_the_base_fee(self):
        found = rules(GAMMA, CLOB)
        self.assertEqual((found["rate"], found["min_shares"], found["taker_delay"]), (0.05, 5, True))
        self.assertNotIn(1000, found.values())

    def test_a_closed_market_is_refused(self):
        with self.assertRaisesRegex(ValueError, "not open"):
            rules(GAMMA | {"closed": True}, CLOB)
        unclear = {key: value for key, value in GAMMA.items() if key != "closed"}
        with self.assertRaisesRegex(ValueError, "not open"):
            rules(unclear, CLOB)

    def test_two_different_rates_are_refused(self):
        other = copy.deepcopy(CLOB)
        other["fd"]["r"] = 0.01
        with self.assertRaisesRegex(ValueError, "disagree"):
            rules(GAMMA, other)

    def test_a_delay_that_nobody_declared_stays_unknown(self):
        self.assertIsNone(rules(GAMMA, {"fd": CLOB["fd"]})["taker_delay"])


if __name__ == "__main__":
    unittest.main()
