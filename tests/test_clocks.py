"""The clocks, with invented series whose error is known."""

import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from clocks import NO, UNKNOWN, Available, Seen, arrival, by_speed, compare_seen, read, table  # noqa: E402

T0 = 1_795_500_000_000


def series(minutes: float = 10, faster: float = 0.0, ahead: float = 0.0, road: float = 20.0, jitter: float = 30.0, seed: int = 1, every: int = 100) -> list[Seen]:
    """One message each 100 ms. The clock of the source runs `faster`, and the road takes 20 ms or more."""
    dice = random.Random(seed)
    return [Seen(T0 + t * (1 + faster) + ahead, T0 + t + road + dice.expovariate(1 / jitter) if jitter else T0 + t + road)
            for t in range(0, int(minutes * 60000), every)]


class TheClockOfTheOwner(unittest.TestCase):
    def test_a_clock_that_runs_a_ten_thousandth_faster(self):
        """0.01% faster is 60 ms at the 10 minutes: 600,000 x 0.0001."""
        r = compare_seen(series(seed=1), series(faster=0.0001, seed=2))
        self.assertTrue(r["enough"] and r["growing"])
        self.assertAlmostEqual(r["ahead_ms"]["start"], 0, delta=3)
        self.assertAlmostEqual(r["ahead_ms"]["middle"], 30, delta=3)
        self.assertAlmostEqual(r["ahead_ms"]["end"], 60, delta=3)
        self.assertAlmostEqual(r["grows_ms"], 60, delta=3)
        self.assertAlmostEqual(r["clock_faster_pct"], 0.01, delta=0.0005)

    def test_and_one_that_runs_slower(self):
        r = compare_seen(series(), series(faster=-0.0001, seed=2))
        self.assertAlmostEqual(r["ahead_ms"]["end"], -60, delta=3)

    def test_the_same_clock_does_not_grow(self):
        r = compare_seen(series(seed=1), series(seed=2))
        self.assertTrue(r["enough"])
        self.assertFalse(r["growing"])
        self.assertAlmostEqual(r["ahead_ms"]["end"], 0, delta=3)

    def test_one_that_is_ahead_and_does_not_grow(self):
        r = compare_seen(series(seed=1), series(ahead=400, seed=2))
        self.assertAlmostEqual(r["ahead_ms"]["start"], 400, delta=3)
        self.assertAlmostEqual(r["ahead_ms"]["end"], 400, delta=3)
        self.assertFalse(r["growing"])

    def test_a_clock_that_jumps_is_not_a_line(self):
        jump = [Seen(s.source_ms + (300 if s.source_ms > T0 + 420000 else 0), s.received_ms) for s in series(seed=2)]
        r = compare_seen(series(seed=1), jump)
        self.assertFalse(r["enough"])
        self.assertIn("around its line", r["why"])

    def test_a_source_that_is_missing_half_of_the_time(self):
        half = [s for s in series(seed=2) if s.received_ms < T0 + 300000]
        r = compare_seen(series(seed=1), half)
        self.assertFalse(r["enough"])
        self.assertIn("% of the time", r["why"])

    def test_a_source_that_speaks_little(self):
        """One message in each 3 seconds is enough. It is not a hole."""
        r = compare_seen(series(2, seed=1), series(2, seed=2, every=3000))
        self.assertTrue(r["enough"])

    def test_without_the_time_of_reception(self):
        r = compare_seen(series(), [Seen(s.source_ms) for s in series()])
        self.assertEqual(r["enough"], False)
        self.assertIn("does not say when", r["why"])


class NoFuture(unittest.TestCase):
    def test_the_two_times_are_not_mixed(self):
        self.assertEqual(arrival(Seen(1000, 1080), 500), (1080, True))
        self.assertEqual(arrival(Seen(1000), 500), (1500, False))
        self.assertEqual(arrival(Seen(1000, 1080), 500, 250), (1330, True))

    def test_only_what_had_arrived(self):
        # The second one was made before, and arrived after
        data = Available([(Seen(1000, 1100), "a"), (Seen(990, 1200), "b")], 0)
        self.assertEqual([data.last(t) for t in (1000, 1100, 1101, 1200, 1201)], [None, None, "a", "a", "b"])
        self.assertEqual(data.assumed, 0)

    def test_an_assumed_delay_is_counted(self):
        data = Available([(Seen(1000), "a"), (Seen(1000, 1010), "b")], 300)
        self.assertEqual((data.last(1300), data.last(1301), data.assumed), ("b", "a", 1))

    def test_the_extra_delay(self):
        self.assertIsNone(Available([(Seen(1000, 1100), "a")], 0, 50).last(1150))


class Speed(unittest.TestCase):
    def test_what_the_delays_say(self):
        say = lambda *p: by_speed(dict(zip((0, 50, 250, 1000), p)), True)  # noqa: E731
        self.assertIsNone(say(10, 9, 8, 7))
        self.assertIsNone(say(10, 9, 8, -1))
        self.assertEqual(say(10, -1, -2, -3), "Only works if you are faster than 50 ms")
        self.assertEqual(say(10, 5, 0, 3), "Only works if you are faster than 250 ms")
        self.assertEqual(say(-1, -1, -2, 0), NO)
        self.assertEqual(say(-1, 4, 4, 4), UNKNOWN)

    def test_without_clocks_it_never_works(self):
        self.assertEqual(by_speed({0: 10, 50: 9, 250: 8, 1000: 7}, False), UNKNOWN)
        self.assertEqual(by_speed({0: -1, 50: -1, 250: -1, 1000: -1}, False), NO)

    def test_all_the_delays_are_there(self):
        with self.assertRaisesRegex(ValueError, "250"):
            by_speed({0: 1, 50: 1, 1000: 1}, True)

    def test_the_table(self):
        self.assertEqual(table({"x": {0: 1234.5, 50: 2, 250: 0, 1000: -3}}).splitlines()[-1], "| x | 1,234.50 | 2.00 | 0.00 | -3.00 |")


class Rows(unittest.TestCase):
    def test_the_two_times_of_a_row(self):
        row = lambda raw: json.dumps({"recv_ts": 1795500000.5, "raw": raw and json.dumps(raw)}).encode()  # noqa: E731
        change = row({"event_type": "price_change", "timestamp": "1795500000400"})
        picture = row({"event_type": "book", "timestamp": "1795400000000"})
        price = row({"topic": "crypto_prices_chainlink", "timestamp": 1795500000300, "payload": {"timestamp": 1795500000000, "value": 1}})
        self.assertEqual(list(read([change, picture, price, row(None), b"{"])), [Seen(1795500000400, 1795500000500), Seen(1795500000000, 1795500000500)])


if __name__ == "__main__":
    unittest.main()
