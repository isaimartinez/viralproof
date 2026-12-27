"""The simulator, with small markets whose answer is made by hand."""

import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import controls  # noqa: E402
from simulator import Engine, Player, Strategy, View, fee  # noqa: E402
from tape import ASK, BID, Message, Recorder, Tape, Trade  # noqa: E402

START = 1_795_500_000
T0 = START * 1000
UP, DOWN = 0, 1


def book(bids: dict, asks: dict, at: int = 0) -> dict:
    side = lambda levels: [{"price": str(p), "size": str(s)} for p, s in levels.items()]  # noqa: E731
    return {"bids": side(bids), "asks": side(asks), "timestamp": str(T0 + at)}


def market(*events: Message | Trade, won: int = UP, lag: float = 0, up: tuple = ({0.40: 100}, {0.42: 50, 0.44: 100})) -> Tape:
    """Up is bought at 0.40 and sold at 0.42. Down is its mirror. Times are ms from the start."""
    mirror = tuple({round(1 - p, 4): s for p, s in side.items()} for side in reversed(up))
    tape = Tape("x", START, won)
    tape.messages = [Message(T0, T0 + lag, token=t, picture=book(*b)) for t, b in ((UP, up), (DOWN, mirror))]
    for e in events:
        (tape.trades if isinstance(e, Trade) else tape.messages).append(e)
    tape.messages.sort(key=lambda m: m.seen)
    return tape


def change(at: float, token: int, side: str, price: float, size: float, lag: float = 0) -> Message:
    return Message(T0 + at, T0 + at + lag, [(token, side, round(price * 10000), size)])


def trade(at: float, token: int, price: float, size: float) -> Trade:
    return Trade(T0 + at, token, round(price * 10000), size)


class Script(Strategy):
    """Does what it is told, at the times that it is told."""

    def __init__(self, *steps: tuple) -> None:
        self.steps = steps

    def begin(self, view: View) -> None:
        for at, what in self.steps:
            view.later(T0 + at, what)


def play(tape: Tape, *steps: tuple, **options: object) -> Player:
    settings = {"extra_ms": 0, "rate": 0.05} | options
    player = Player("x", Script(*steps), **settings)
    Engine(tape, [player]).run()
    return player


def got(player: Player) -> list[tuple]:
    return [(round(f.at - T0), f.token, f.price, round(f.shares, 6), f.fee, f.waited) for f in player.fills]


class Taking(unittest.TestCase):
    def test_level_by_level_and_with_its_fee(self):
        # 50 at 0.42 and 30 at 0.44. Fee: 50 x 0.05 x 0.2436 = 0.609, and 30 x 0.05 x 0.2464 = 0.3696
        p = play(market(), (1000, lambda v: v.buy(UP, 4400, "take", shares=80)))
        self.assertEqual(got(p), [(1150, UP, 4200, 50, 0.609, False), (1150, UP, 4400, 30, 0.3696, False)])
        # Up wins: 80 - 21 - 13.2 - 0.9786
        self.assertAlmostEqual(p.result(UP)["profit"], 44.8214)
        self.assertAlmostEqual(p.result(DOWN)["profit"], -35.1786)

    def test_it_only_gets_what_there_is(self):
        p = play(market(), (1000, lambda v: v.buy(UP, 4300, "take", shares=80)))
        self.assertEqual([f.shares for f in p.fills], [50])

    def test_all_or_nothing(self):
        self.assertEqual(play(market(), (1000, lambda v: v.buy(UP, 4300, "all", shares=51))).fills, [])
        self.assertEqual(len(play(market(), (1000, lambda v: v.buy(UP, 4300, "all", shares=50))).fills), 1)
        self.assertEqual(play(market(), (1000, lambda v: v.buy(UP, 4200, "all", dollars=21.01))).fills, [])

    def test_with_dollars(self):
        # 21 dollars finish the 50 at 0.42, and 4.4 buy 10 at 0.44
        p = play(market(), (1000, lambda v: v.buy(UP, 9900, "take", dollars=25.4)))
        self.assertEqual([(f.price, round(f.shares, 6)) for f in p.fills], [(4200, 50), (4400, 10)])

    def test_the_book_of_when_it_arrives(self):
        """The offer goes away at 1,100. With 150 ms of the market, an order of 1,000 is late, and one of 900 is not."""
        gone = change(1100, UP, ASK, 0.42, 0)
        self.assertEqual(play(market(gone), (1000, lambda v: v.buy(UP, 4200, "take", shares=1))).fills, [])
        self.assertEqual(len(play(market(gone), (900, lambda v: v.buy(UP, 4200, "take", shares=1))).fills), 1)
        self.assertEqual(play(market(gone), (900, lambda v: v.buy(UP, 4200, "take", shares=1)), extra_ms=50).fills, [])
        self.assertEqual(len(play(market(gone), (1000, lambda v: v.buy(UP, 4200, "take", shares=1)), taker_ms=99).fills), 1)

    def test_nobody_takes_the_same_offer_twice(self):
        twice = [(t, lambda v: v.buy(UP, 4200, "take", shares=40)) for t in (1000, 2000)]
        self.assertEqual([f.shares for f in play(market(), *twice).fills], [40, 10])
        three = [(t, lambda v: v.buy(UP, 4200, "take", shares=20)) for t in (1000, 2000, 3000)]
        self.assertEqual([f.shares for f in play(market(), *three).fills], [20, 20, 10])
        # It grows by 5: there are 5 more
        self.assertEqual([f.shares for f in play(market(change(1500, UP, ASK, 0.42, 55)), *twice).fills], [40, 15])
        # It goes away and somebody puts a new one
        new = change(1500, UP, ASK, 0.42, 0), change(1600, UP, ASK, 0.42, 45)
        self.assertEqual([f.shares for f in play(market(*new), *twice).fills], [40, 40])

    def test_a_picture_corrects_the_market(self):
        """A picture of 1,500 has other offers. The one at 0.42 is the same, and the one at 0.41 is new."""
        other = Message(T0 + 1500, T0 + 1500, token=UP, picture=book({0.40: 100}, {0.41: 7, 0.42: 50}, 1500))
        steps = [(t, lambda v: v.buy(UP, 4200, "take", shares=40)) for t in (1000, 2000)]
        self.assertEqual([(f.price, f.shares) for f in play(market(other), *steps).fills], [(4200, 40), (4100, 7), (4200, 10)])
        # The offer at 0.42 goes away without a notice, and comes back in the next picture: it is another one
        gone, back = (Message(T0 + at, T0 + at, token=UP, picture=book({0.40: 100}, asks, at)) for at, asks in ((1400, {0.44: 1}), (1600, {0.42: 45})))
        self.assertEqual([f.shares for f in play(market(gone, back), *steps).fills], [40, 40])

    def test_after_the_end_there_is_nothing(self):
        self.assertEqual(play(market(), (299900, lambda v: v.buy(UP, 4200, "take", shares=1))).fills, [])


class Waiting(unittest.TestCase):
    ORDER = (1000, lambda v: v.buy(UP, 4000, "wait", shares=10))

    def test_the_first_and_the_last_of_the_queue(self):
        hit = trade(2000, UP, 0.40, 4)
        self.assertEqual(got(play(market(hit), self.ORDER)), [(2000, UP, 4000, 4, 0.0, True)])
        self.assertEqual(got(play(market(hit), self.ORDER, first_in_queue=False)), [])
        worse = trade(2000, UP, 0.39, 4)
        for first in (True, False):
            self.assertEqual(got(play(market(worse), self.ORDER, first_in_queue=first)), [(2000, UP, 4000, 4, 0.0, True)])

    def test_never_more_than_the_order_or_the_trade(self):
        p = play(market(trade(2000, UP, 0.40, 7), trade(3000, UP, 0.40, 7), trade(4000, UP, 0.40, 7)), self.ORDER)
        self.assertEqual([f.shares for f in p.fills], [7, 3])
        both = [(1000, lambda v: (v.buy(UP, 3900, "wait", shares=10), v.buy(UP, 4000, "wait", shares=10)))]
        p = play(market(trade(2000, UP, 0.39, 14)), *both)
        self.assertEqual([(f.price, f.shares) for f in p.fills], [(4000, 10), (3900, 4)])

    def test_a_trade_of_the_other_side_or_too_early(self):
        self.assertEqual(play(market(trade(2000, DOWN, 0.40, 4)), self.ORDER).fills, [])
        self.assertEqual(play(market(trade(1000, UP, 0.40, 4)), self.ORDER).fills, [])
        self.assertEqual(play(market(trade(1200, UP, 0.40, 4)), self.ORDER, extra_ms=250).fills, [])

    def test_if_it_crosses_it_takes_and_pays(self):
        # 0.42 was the best sale. It takes 50, pays, and the other 10 wait
        order = (1000, lambda v: v.buy(UP, 4200, "wait", shares=60))
        p = play(market(trade(2000, UP, 0.42, 99)), order)
        self.assertEqual(got(p), [(1150, UP, 4200, 50, 0.609, False), (2000, UP, 4200, 10, 0.0, True)])

    def test_a_cancel_also_takes_its_time(self):
        def go(view: View) -> None:
            number = view.buy(UP, 4000, "wait", shares=10)
            view.later(T0 + 2000, lambda v: v.cancel(number))

        hits = trade(2050, UP, 0.40, 1), trade(2200, UP, 0.40, 1)
        self.assertEqual([round(f.at - T0) for f in play(market(*hits), (1000, go), extra_ms=100).fills], [2050])
        self.assertEqual(play(market(*hits), (1000, go)).fills, [])

    def test_a_cancel_reaches_an_order_that_was_going_to_take(self):
        def go(view: View) -> None:
            number = view.buy(UP, 4200, "wait", shares=10)
            view.later(T0 + 1100, lambda v: v.cancel(number))

        self.assertEqual(play(market(), (1000, go)).fills, [])

    def test_the_price_is_the_one_of_before_the_trade(self):
        """The same trade that fills it empties the 0.40, in the same millisecond. That fall is against it."""
        fall = change(2000, UP, BID, 0.40, 0), change(2000, UP, BID, 0.30, 5)
        p = play(market(*fall, trade(2000, UP, 0.40, 1)), self.ORDER)
        self.assertEqual(round(p.fills[0].moves[1000], 4), -0.05)

    def test_the_price_after_the_fill(self):
        """The middle was 0.41. After 1 second it is 0.36, and after 5 it is 0.41 again."""
        fall = change(2500, UP, BID, 0.40, 0), change(2500, UP, BID, 0.30, 5)
        back = change(4000, UP, BID, 0.40, 5)
        p = play(market(trade(2000, UP, 0.40, 1), *fall, back), self.ORDER)
        self.assertEqual({k: round(v, 4) for k, v in p.fills[0].moves.items()}, {1000: -0.05, 5000: 0.0, 30000: 0.0})


class NoFuture(unittest.TestCase):
    def test_it_sees_a_change_when_it_arrives(self):
        looks = []
        tape = market(change(1000, UP, ASK, 0.41, 5, lag=300), lag=0)
        play(tape, *[(t, lambda v: looks.append((v.ask(UP), v.size(UP, ASK, 4100)))) for t in (1000, 1299, 1300, 1301)])
        self.assertEqual(looks, [(4200, 0), (4200, 0), (4200, 0), (4100, 5)])
        looks.clear()
        play(market(change(1000, UP, BID, 0.41, 5, lag=300)), *[(t, lambda v: looks.append((v.bid(UP), v.size(UP, BID, 4100)))) for t in (1200, 1301)])
        self.assertEqual(looks, [(4000, 0), (4100, 5)])

    def test_a_clock_cannot_go_back(self):
        times = []
        play(market(), (1000, lambda v: v.later(T0 + 500, lambda w: times.append(w.now - T0))))
        self.assertEqual(times, [1000])

    def test_when_a_strategy_is_called(self):
        """At the start, and when a best price changes. Not when only a size does, nor before the market opens."""
        calls = []

        class Calls(Strategy):
            def see(self, view: View) -> None:
                calls.append(view.now - T0)

        Engine(market(change(1000, UP, ASK, 0.42, 7), change(2000, UP, ASK, 0.41, 7)), [Player("x", Calls(), 0, 0.05)]).run()
        self.assertEqual(calls, [0, 2000])
        calls.clear()
        early = market(change(50, UP, ASK, 0.42, 7))
        for m in early.messages[:2]:
            m.at = m.seen = T0 - 9000
        early.messages.insert(2, change(-5000, UP, ASK, 0.41, 7))
        Engine(early, [Player("x", Calls(), 0, 0.05)]).run()
        self.assertEqual(calls, [50])

    def test_a_late_picture_does_not_forget_what_is_newer(self):
        """The picture says 1,000 and arrives after the change of 1,010."""
        asks = []
        late = Message(T0 + 1000, T0 + 1030, token=UP, picture=book({0.40: 100}, {0.42: 60}, 1000))
        play(market(change(1010, UP, ASK, 0.41, 5), late), (2000, lambda v: asks.append((v.ask(UP), v.size(UP, ASK, 4200)))))
        self.assertEqual(asks, [(4100, 60)])

    def test_the_market_is_ahead_of_what_it_sees(self):
        """The offer is gone since 1,000. The strategy still sees it at 1,200, and gets nothing."""
        tape = market(change(1000, UP, ASK, 0.42, 0, lag=300))
        self.assertEqual(play(tape, (1200, lambda v: v.buy(UP, v.ask(UP), "take", shares=1)), taker_ms=0).fills, [])

    def test_another_future_does_not_change_what_was_done(self):
        """Two days that are equal until a moment have the same orders until it."""

        class Nervous(Strategy):
            def __init__(self) -> None:
                self.log = []

            def see(self, view: View) -> None:
                self.log.append((view.now, view.bid(UP), view.ask(UP), view.bid(DOWN), view.ask(DOWN)))
                if len(self.log) % 3 == 0:
                    view.buy(UP, view.ask(UP) or 5000, "take", shares=1)

        def day(seed: int) -> Tape:
            same, other = random.Random(1), random.Random(seed)
            events = []
            for n in range(600):
                dice = same if n < 300 else other
                events.append(change(n * 100, dice.choice((UP, DOWN)), ASK, dice.randrange(60, 99) / 100, dice.choice((0, 5)), lag=dice.randrange(200)))
            tape = market(*events)
            for m in tape.messages:
                m.seen = max(m.seen, m.at)
            return tape

        logs = []
        for seed in (2, 3):
            s = Nervous()
            Engine(day(seed), [Player("x", s, 0, 0.05)]).run()
            logs.append(s.log)
        cut = T0 + 30000
        self.assertEqual(*[[x for x in log if x[0] < cut] for log in logs])
        self.assertNotEqual(*logs)

    def test_it_begins_when_the_two_books_are_whole(self):
        tape = market()
        tape.messages[1].seen = T0 + 5000
        began = []

        class Begin(Strategy):
            def begin(self, view: View) -> None:
                began.append(view.now - T0)

        Engine(tape, [Player("x", Begin(), 0, 0.05)]).run()
        self.assertEqual(began, [5000])

    def test_players_do_not_touch_each_other(self):
        order = (1000, lambda v: v.buy(UP, 4200, "take", shares=50))
        two = [Player(n, Script(order), 0, 0.05) for n in "ab"]
        Engine(market(), two).run()
        self.assertEqual([p.fills[0].shares for p in two], [50, 50])


class TheTape(unittest.TestCase):
    INFO = {"start": START, "tokens": ["u", "d"], "won": 0}

    def test_what_a_trade_hits(self):
        """Who buys Up at 0.42 hits who waits for Down at 0.58. Who sells Up at 0.40 hits who waits for Up at 0.40."""
        r = Recorder("x", self.INFO)
        base = {"event_type": "last_trade_price", "timestamp": str(T0), "size": "3"}
        r.take(base | {"asset_id": "u", "side": "BUY", "price": "0.42"}, T0)
        r.take(base | {"asset_id": "u", "side": "SELL", "price": "0.40"}, T0)
        r.take(base | {"asset_id": "d", "side": "BUY", "price": "0.60"}, T0)
        self.assertEqual([(t.token, t.price) for t in r.tape.trades], [(DOWN, 5800), (UP, 4000), (UP, 4000)])

    def test_the_time_of_a_trade_is_the_one_of_its_change(self):
        r = Recorder("x", self.INFO)
        r.take({"event_type": "book", "asset_id": "u", **book({0.40: 10}, {0.42: 10})}, T0)
        r.take({"event_type": "price_change", "timestamp": str(T0 + 500), "price_changes": [{"asset_id": "u", "side": "SELL", "price": "0.42", "size": "0"}]}, T0 + 600)
        for at, size in ((560, "4"), (570, "7"), (601, "2")):
            r.take({"event_type": "last_trade_price", "timestamp": str(T0 + at), "size": size, "asset_id": "u", "side": "BUY", "price": "0.42"}, T0 + at)
        self.assertEqual([t.at - T0 for t in r.tape.trades], [500, 570, 601])

    def test_nothing_arrives_before_it_happens(self):
        r = Recorder("x", self.INFO)
        for at, received in ((100, 50), (90, 95), (300, 400)):
            r.take({"event_type": "price_change", "timestamp": str(T0 + at), "price_changes": []}, T0 + received)
        self.assertEqual([m.seen - T0 for m in r.tape.messages], [100, 100, 400])


class Fee(unittest.TestCase):
    def test_by_hand(self):
        self.assertEqual(fee(100, 5000, 0.07), 1.75)
        self.assertEqual(fee(3430, 4300, 0.05), 42.03465)

    def test_orders_that_make_no_sense(self):
        for wrong in ({"shares": 1, "dollars": 1}, {}):
            with self.assertRaises(ValueError):
                play(market(), (1000, lambda v, wrong=wrong: v.buy(UP, 4200, "take", **wrong)))


class Controls(unittest.TestCase):
    def test_the_planted_arbitrage(self):
        with tempfile.TemporaryDirectory() as folder:
            tape = controls.planted(Path(folder))
        self.assertEqual(controls.arbitrage(tape), {"passes": True, "found": {"0 ms": 10.0, "1000 ms": 0.0}})
        with controls.at_once():
            self.assertFalse(controls.arbitrage(tape)["passes"])

    def test_the_price_of_a_decided_market(self):
        self.assertEqual([controls.middle(*x) for x in ((9900, None), (None, 100), (4000, 4200))], [0.995, 0.005, 0.41])

    def test_the_saved_ones(self):
        saved = json.loads(controls.SAVED.read_text(encoding="utf-8"))
        self.assertTrue(saved["all_pass"] and saved["all_seen_failing"])
        for c in saved["controls"].values():
            self.assertTrue(c["right"]["passes"] and c["broken"] and not any(b["passes"] for b in c["broken"].values()))
        self.assertGreaterEqual(saved["controls"]["random purchases"]["right"]["purchases"], controls.ENOUGH)


if __name__ == "__main__":
    unittest.main()
