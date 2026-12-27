"""The rebuilt book, with an invented day whose answer is known."""

import copy
import gzip
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from rebuild import Book, fails, fails_from_whole, members, percentile, study, verdict  # noqa: E402

HOUR = 1_795_500_000  # the start of an hour, and of a market
UP, DOWN = "11", "22"


def picture(token: str, ms: int, bids: dict, asks: dict, market: str = "a") -> dict:
    side = lambda levels: [{"price": p, "size": s} for p, s in levels.items()]  # noqa: E731
    return {"event_type": "book", "market": market, "asset_id": token, "timestamp": str(ms), "bids": side(bids), "asks": side(asks)}


def change(ms: int, *items: tuple, market: str = "a") -> dict:
    return {"event_type": "price_change", "market": market, "timestamp": str(ms),
            "price_changes": [{"asset_id": t, "side": s, "price": p, "size": z} for t, s, p, z in items]}


def trade(ms: int, token: str, side: str, price: str, size: str, market: str = "a") -> dict:
    return {"event_type": "last_trade_price", "market": market, "asset_id": token, "timestamp": str(ms), "side": side, "price": price, "size": size}


def day(start: int = HOUR, market: str = "a", step: int = 1) -> list[tuple[float, object]]:
    """A whole market: two pictures, a change each second, a trade and a picture at the end that is equal."""
    at = start * 1000
    rows = [(start - 1, [picture(UP, at - 1000, {"0.40": "10", "0.39": "5"}, {"0.42": "7"}, market),
                         picture(DOWN, at - 1000, {"0.58": "7"}, {"0.60": "10", "0.61": "5"}, market)])]
    for s in range(0, 299, step):
        rows.append((start + s + 0.02, change(at + s * 1000, (UP, "BUY", "0.38", str(s + 1)), (DOWN, "SELL", "0.62", str(s + 1)), market=market)))
    rows.append((start + 298.5, trade(at + 298400, UP, "BUY", "0.42", "3", market)))
    rows.append((start + 298.5, change(at + 298400, (UP, "SELL", "0.42", "4"), (DOWN, "BUY", "0.58", "4"), market=market)))
    last = str(range(0, 299, step)[-1] + 1)
    rows.append((start + 299, picture(UP, at + 298900, {"0.4": "10", "0.39": "5", "0.38": last}, {"0.42": "4"}, market)))
    rows.append((start + 299.9, picture(DOWN, at + 299800, {"0.58": "4"}, {"0.60": "10", "0.61": "5", "0.62": last}, market)))
    return rows


class Invented(unittest.TestCase):
    MARKETS = {"a": {"start": HOUR, "tokens": [UP, DOWN], "won": 0}}

    def run_it(self, *hours: list, markets: dict | None = None, workers: int = 2) -> dict:
        """Each list is one hour, with its own piece of gzip, as in the dataset."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "day.jsonl.gz"
            with path.open("wb") as f:
                for rows in hours:
                    text = "".join(json.dumps({"recv_ts": t, "event": m if isinstance(m, str) else None,
                                               "raw": None if isinstance(m, str) else json.dumps(m)}) + "\n" for t, m in rows)
                    f.write(gzip.compress(text.encode()))
            self.assertEqual(len(members(path)), len(hours))
            return study(path, markets or self.MARKETS, workers)[0]

    def test_a_good_market(self):
        r = self.run_it(day())
        self.assertEqual((r["answer"], r["good"], r["why_not"]), ("Enough", 1, {}))
        self.assertEqual((r["pictures"], r["pictures_equal"]), (2, 2))
        self.assertEqual((r["trades"], r["trades_seen"]), (1, 1))
        self.assertEqual(r["cheap_pairs_before_fee"]["times"], 0)

    def test_a_lost_change_is_noticed(self):
        rows = [r for r in day() if not (isinstance(r[1], dict) and r[1]["event_type"] == "price_change" and r[0] > HOUR + 298)]
        r = self.run_it(rows)
        self.assertEqual((r["good"], r["why_not"], r["pictures_equal"]), (0, {"book is not equal": 1}, 0))
        self.assertEqual(r["trades_seen"], 0)

    def test_a_silence(self):
        rows = [r for r in day() if not HOUR + 100 < r[0] < HOUR + 106.5]
        self.assertEqual(self.run_it(rows)["why_not"], {"cut": 1})
        self.assertEqual(self.run_it(day(step=4))["why_not"], {})

    def test_a_fall_of_the_connection(self):
        rows = sorted([*day(), (HOUR + 50.5, "disconnect")], key=lambda r: r[0])
        self.assertEqual(self.run_it(rows)["why_not"], {"cut": 1})

    def test_one_that_starts_late(self):
        rows = [r if i else (HOUR + 2, [dict(m, timestamp=str(HOUR * 1000 + 2000)) for m in r[1]]) for i, r in enumerate(day())]
        r = self.run_it(sorted(rows, key=lambda r: r[0]))
        self.assertIn("starts late", r["why_not"])
        self.assertEqual((r["good"], r["good_from_whole"], r["whole_after_ms"]["median"]), (0, 1, 2000))

    def test_a_recorder_that_connects_again_in_each_market(self):
        """As the real one does: a fall at the start, and nothing after it."""
        start = [(HOUR + 3.0, "disconnect"), (HOUR + 4.4, "connect")]
        pictures = [(HOUR + 5, [dict(m, timestamp=str(HOUR * 1000 + 5000)) for m in day()[0][1]])]
        r = self.run_it(start + pictures + [x for x in day() if x[0] > HOUR + 5.5])
        self.assertEqual((r["good"], r["good_from_whole"], r["why_not_from_whole"]), (0, 1, {}))
        self.assertEqual((r["answer"], r["answer_from_whole"]), ("Not enough", "Enough"))
        # Even if it takes more than 5 seconds to come back
        slow = [(HOUR + 3.0, "disconnect"), (HOUR + 9.4, "connect"), (HOUR + 10, [dict(m, timestamp=str(HOUR * 1000 + 10000)) for m in day()[0][1]])]
        self.assertEqual(self.run_it(slow + [x for x in day() if x[0] > HOUR + 10.5])["good_from_whole"], 1)
        again = sorted([*start, *pictures, *[x for x in day() if x[0] > HOUR + 5.5], (HOUR + 90.5, "disconnect")], key=lambda x: x[0])
        self.assertEqual(self.run_it(again)["why_not_from_whole"], {"cut": 1})
        hole = [x for x in [*start, *pictures, *day()] if x[0] < HOUR + 5.1 and x[0] >= HOUR + 3 and not isinstance(x[1], dict) or HOUR + 5.5 < x[0] < HOUR + 90 or x[0] > HOUR + 97]
        self.assertEqual(self.run_it(hole)["why_not_from_whole"], {"cut": 1})

    def test_a_picture_that_arrives_late(self):
        """It was taken before the last change and comes after it. The book is right, and the change is not lost."""
        for ms, almost in ((298940, 1), (298951, 0)):
            rows, at = day(), HOUR * 1000
            now = {"0.4": "10", "0.39": "5", "0.38": "299"}
            rows[-1:-1] = [(HOUR + 299.2, change(at + 298950, (UP, "BUY", "0.37", "1"))),
                           (HOUR + 299.3, picture(UP, at + ms, now, {"0.42": "4"})),
                           (HOUR + 299.4, picture(UP, at + 299400, now | ({"0.37": "1"} if almost else {}), {"0.42": "4"}))]
            r = self.run_it(rows)
            # The third is equal only if the change is still there, or if it was right to forget it
            self.assertEqual((r["pictures"], r["pictures_equal"], r["pictures_equal_at_their_time"]), (4, 3, almost))

    def test_how_far_back_a_picture_can_go(self):
        b = Book()
        b.replace(picture(UP, 0, {"0.40": "10"}, {"0.50": "1"}))
        for ms, price in ((100, 4100), (120, 4200)):
            b.remember(ms, "BUY", price, b.change("BUY", price, 2.0), 2.0)
        before = {"0.40": "10"}
        self.assertEqual(b.back_to(picture(UP, 100, before, {"0.50": "1"})), 2)
        # It says that it is newer than the first change, and it does not have it: it is wrong
        self.assertIsNone(b.back_to(picture(UP, 110, before, {"0.50": "1"})))

    def test_the_changes_that_are_newer_stay_even_if_the_picture_is_wrong(self):
        b = Book()
        b.replace(picture(UP, 0, {"0.40": "10"}, {"0.50": "1"}))
        for ms, price, size in ((90, 4100, 2.0), (110, 4200, 3.0)):
            b.remember(ms, "BUY", price, b.change("BUY", price, size), size)
        late = picture(UP, 100, {"0.40": "7"}, {"0.50": "1"})
        self.assertIsNone(b.back_to(late))
        b.correct(late, None)
        self.assertEqual(b.bids, {4000: 7, 4200: 3})

    def test_an_impossible_book(self):
        rows = day()
        rows.insert(50, (HOUR + 48.5, change(HOUR * 1000 + 48500, (UP, "BUY", "0.45", "1"))))
        rows.insert(60, (HOUR + 57.5, change(HOUR * 1000 + 57500, (UP, "BUY", "0.45", "0"))))
        self.assertEqual(self.run_it(rows)["why_not"], {"impossible": 1})

    def test_a_cheap_pair_and_how_long_it_lasts(self):
        # Down goes on sale at 0.50 for 250 ms. 0.42 + 0.50 = 0.92, and the fee is 0.05 x (0.2436 + 0.25) = 0.02468
        rows = day()
        at = HOUR * 1000
        rows.insert(50, (HOUR + 48.3, change(at + 48300, (DOWN, "BUY", "0.58", "0"), (DOWN, "SELL", "0.50", "9"))))
        rows.insert(51, (HOUR + 48.55, change(at + 48550, (DOWN, "SELL", "0.50", "0"), (DOWN, "BUY", "0.58", "7"))))
        r = self.run_it(rows)
        self.assertEqual((r["cheap_pairs_before_fee"]["times"], r["cheap_pairs_before_fee"]["median_ms"]), (1, 250))
        self.assertAlmostEqual(r["cheap_pairs_before_fee"]["best_gap"], 0.08)
        self.assertAlmostEqual(r["cheap_pairs_after_fee"]["best_gap"], 0.08 - 0.02468)

    def test_the_clock(self):
        r = self.run_it(day())
        self.assertEqual((r["clock_ms"]["median"], r["clock_ms"]["can_decide"]), (20, True))
        late = [(t + (0.2 if i % 3 == 0 and i else 0), m) for i, (t, m) in enumerate(day())]
        self.assertFalse(self.run_it(late)["clock_ms"]["can_decide"])

    def test_the_hours_can_be_read_apart(self):
        """The second market starts with the second hour, and its first pictures are in the first one."""
        nxt = HOUR + 3600
        early, *rest = day(nxt, "b")
        markets = self.MARKETS | {"b": {"start": nxt, "tokens": [UP, DOWN], "won": 0}}
        fill = [(float(t), change(t * 1000, market="other")) for t in range(HOUR + 300, nxt)]
        hours = ([*day(), *fill, early], rest)
        apart, one = self.run_it(*hours, markets=markets), self.run_it(*hours, markets=markets, workers=1)
        self.assertEqual((apart["good"], apart["markets"]), (2, 2))
        self.assertEqual(apart, one)

    def test_a_market_that_is_not_there_counts(self):
        markets = self.MARKETS | {"b": {"start": HOUR + 300, "tokens": ["3", "4"], "won": 0}}
        r = self.run_it(day(), markets=markets)
        self.assertEqual((r["good"], r["why_not"], r["answer"]), (1, {"no messages": 1}, "Enough for a part"))


    def test_a_picture_with_another_size_or_price(self):
        b = Book()
        b.replace(picture(UP, 0, {"0.40": "10"}, {"0.50": "1"}))
        self.assertTrue(b.equals(picture(UP, 0, {"0.4": "10.0", "0.39": "0"}, {"0.50": "1"})))
        self.assertFalse(b.equals(picture(UP, 0, {"0.40": "11"}, {"0.50": "1"})))
        self.assertFalse(b.equals(picture(UP, 0, {"0.40": "10", "0.39": "5"}, {"0.50": "1"})))
        self.assertFalse(b.equals(picture(UP, 0, {}, {"0.50": "1"})))

    def test_a_pair_that_costs_exactly_one_is_not_cheap(self):
        rows = day()
        rows.insert(50, (HOUR + 48.3, change(HOUR * 1000 + 48300, (DOWN, "BUY", "0.58", "0"), (DOWN, "SELL", "0.58", "9"))))
        rows.insert(51, (HOUR + 48.5, change(HOUR * 1000 + 48500, (DOWN, "SELL", "0.58", "0"), (DOWN, "BUY", "0.58", "7"))))
        r = self.run_it(rows)
        self.assertEqual((r["good"], r["cheap_pairs_before_fee"]["times"]), (1, 0))

    def test_a_cheap_pair_when_the_time_goes_back(self):
        rows, at = day(), HOUR * 1000
        rows.insert(50, (HOUR + 48.3, change(at + 48300, (DOWN, "BUY", "0.58", "0"), (DOWN, "SELL", "0.50", "9"))))
        rows.insert(51, (HOUR + 48.4, change(at + 48250, (DOWN, "SELL", "0.50", "0"), (DOWN, "BUY", "0.58", "7"))))
        found = self.run_it(rows)["cheap_pairs_before_fee"]
        self.assertEqual((found["times"], found["median_ms"]), (1, 0))

    def test_a_cheap_pair_that_moves_is_only_one(self):
        rows, at = day(), HOUR * 1000
        rows.insert(50, (HOUR + 48.3, change(at + 48300, (DOWN, "BUY", "0.58", "0"), (DOWN, "SELL", "0.50", "9"))))
        rows.insert(51, (HOUR + 48.4, change(at + 48400, (DOWN, "SELL", "0.50", "0"), (DOWN, "SELL", "0.55", "9"))))
        rows.insert(52, (HOUR + 48.5, change(at + 48500, (DOWN, "SELL", "0.55", "0"), (DOWN, "BUY", "0.58", "7"))))
        found = self.run_it(rows)["cheap_pairs_before_fee"]
        self.assertEqual((found["times"], found["median_ms"], found["best_gap"]), (1, 200, 0.08))

    def test_a_trade_that_the_book_does_not_show(self):
        # The level only loses 3
        other_size = [(t, dict(m, size="4")) if isinstance(m, dict) and m["event_type"] == "last_trade_price" else (t, m) for t, m in day()]
        self.assertEqual(self.run_it(other_size)["trades_seen"], 0)
        other_price = [(t, dict(m, price="0.43")) if isinstance(m, dict) and m["event_type"] == "last_trade_price" else (t, m) for t, m in day()]
        self.assertEqual(self.run_it(other_price)["trades_seen"], 0)
        too_soon = [(t, dict(m, timestamp=str(int(m["timestamp"]) - 200))) if isinstance(m, dict) and m["event_type"] == "last_trade_price" else (t, m) for t, m in day()]
        self.assertEqual(self.run_it(too_soon)["trades_seen"], 0)

    def test_a_trade_does_not_use_another_change(self):
        at, base = HOUR * 1000, day()[:200]
        # Too late: the level goes down, and the trade is 100 ms after
        late = [(HOUR + 200, change(at + 200000, (UP, "SELL", "0.42", "4"))), (HOUR + 200.2, trade(at + 200200, UP, "BUY", "0.42", "3"))]
        self.assertEqual(self.run_it(base + late)["trades_seen"], 0)
        # Another price: the level that goes down is 0.43
        other = [(HOUR + 200, change(at + 200000, (UP, "SELL", "0.43", "9"))), (HOUR + 201, trade(at + 201000, UP, "BUY", "0.42", "3")),
                 (HOUR + 201, change(at + 201000, (UP, "SELL", "0.43", "6")))]
        self.assertEqual(self.run_it(base + other)["trades_seen"], 0)

    def test_what_comes_before_the_market_does_not_count(self):
        early = (HOUR - 0.5, trade(HOUR * 1000 - 500, UP, "BUY", "0.42", "1"))
        first, *rest = day()
        r = self.run_it([first, early, *rest])
        self.assertEqual((r["trades"], r["pictures"]), (1, 2))

    def test_a_file_that_is_cut_a_bit_early(self):
        """The last half second is in the file of the next hour. The market belongs to the one that saw it start."""
        rows = day(HOUR + 3300)
        filler = [(float(t), change(t * 1000, market="other")) for t in range(HOUR + 3600, HOUR + 3700)]
        cut = [r for r in rows if r[0] < HOUR + 3599.5], [r for r in rows if r[0] >= HOUR + 3599.5] + filler
        r = self.run_it(*cut, markets={"a": {"start": HOUR + 3300, "tokens": [UP, DOWN], "won": 0}})
        self.assertEqual((r["good"], r["why_not"]), (1, {}))


    def test_the_best_prices_follow_the_changes(self):
        """Against looking at the whole book after each change."""
        import random
        dice, b = random.Random(7), Book()
        b.replace(picture(UP, 0, {"0.40": "10", "0.39": "1"}, {"0.50": "1"}))
        for _ in range(3000):
            b.change(dice.choice(("BUY", "SELL")), dice.randrange(1, 20), dice.choice((0, 0, 3.5)))
            self.assertEqual((b.bid, b.ask), (max(b.bids, default=None), min(b.asks, default=None)))

    def test_several_trades_in_one_change(self):
        """The level loses 3, and it was three trades. The change can come after them or before."""
        one = next(r for r in day() if isinstance(r[1], dict) and r[1]["event_type"] == "last_trade_price")
        three = [(one[0], dict(one[1], size="1"))] * 3
        rest = [r for r in day() if r is not one and r != one]
        at = next(i for i, r in enumerate(rest) if r[0] == one[0])
        for place in (at, at + 1):
            r = self.run_it(rest[:place] + three + rest[place:])
            self.assertEqual((r["trades"], r["trades_seen"]), (3, 3))
            r = self.run_it(rest[:place] + three + three[:1] + rest[place:])
            self.assertEqual((r["trades"], r["trades_seen"]), (4, 3))


class Rules(unittest.TestCase):
    GOOD = {"equal_at_their_time": 0, "silence_after": 0, "falls_after": 0, "whole_after_ms": 0, "pictures": 100, "equal": 99, "messages": 1000, "impossible": 1, "silence": 5.0, "falls": 0}

    def test_the_limits(self):
        self.assertEqual(fails(self.GOOD), [])
        for name, bad in (("whole_after_ms", 1000), ("whole_after_ms", None), ("equal", 98), ("pictures", 0), ("impossible", 2), ("silence", 5.1), ("falls", 1)):
            with self.subTest(name=name):
                self.assertEqual(len(fails(copy.copy(self.GOOD) | {name: bad})), 1)

    def test_the_limits_of_the_proposal(self):
        ok = self.GOOD | {"whole_after_ms": 14999, "equal": 90, "equal_at_their_time": 9, "falls": 1, "silence": 9}
        self.assertEqual(fails_from_whole(ok), [])
        for name, bad in (("whole_after_ms", 15000), ("whole_after_ms", None), ("equal", 89), ("impossible", 2), ("silence_after", 5.1), ("falls_after", 1)):
            with self.subTest(name=name):
                self.assertEqual(len(fails_from_whole(ok | {name: bad})), 1)

    def test_the_day(self):
        self.assertEqual([verdict(n, 100) for n in (90, 89, 50, 49)], ["Enough", "Enough for a part", "Enough for a part", "Not enough"])

    def test_percentile(self):
        self.assertEqual([percentile(Counter({1: 5, 2: 90, 9: 5}), q) for q in (0.05, 0.5, 0.99)], [1, 2, 9])

    def test_a_level_of_zero_is_gone(self):
        b = Book()
        b.replace(picture(UP, 0, {"0.40": "10"}, {"0.50": "1"}))
        self.assertEqual((b.change("BUY", 4000, 0), b.bid, b.ask), (10, None, 5000))


class Saved(unittest.TestCase):
    def test_the_answer_is_the_one_of_the_rule(self):
        saved = json.loads((ROOT / "results" / "phase-2.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["answer"], verdict(saved["good"], saved["markets"]))
        self.assertEqual(sum(saved["left_out_by_hour"].values()), saved["markets"] - saved["good"])


if __name__ == "__main__":
    unittest.main()
