"""The five cases, in small markets whose answer is made by hand."""

import json
import math
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cases  # noqa: E402
from cases import DECIDES, DELAYS, NAMES, Almost, Bitcoin, Follow, Ladder, Pair, Paper, answers, chance, claim, interval, judge, numbers, ways, whole  # noqa: E402
from simulator import Engine, Player  # noqa: E402
from tape import ASK, BID  # noqa: E402
from test_simulator import DOWN, START, T0, UP, change, market, trade  # noqa: E402

END = 300_000


def play(tape, strategy, **options):
    player = Player("x", strategy, **({"extra_ms": 0, "rate": 0.05} | options))
    Engine(tape, [player]).run()
    return player


def got(player):
    return [(round(f.at - T0), f.token, f.price, round(f.shares, 4)) for f in player.fills]


def cheap(up=0.43, down=0.53, size=4000, at=1000, until=2000):
    """Up and Down for sale at other prices for one second."""
    return [change(t, token, ASK, price, s) for t, s in ((at, size), (until, 0)) for token, price in ((UP, up), (DOWN, down))]


class OfThePair(unittest.TestCase):
    TAPE = ({0.40: 100}, {0.60: 9000})

    def test_the_trade_of_the_post(self):
        """3,430 at 0.43 and 0.53: 137.20 before the fee, and 52.44 after it with 0.05."""
        p = play(market(*cheap(), up=self.TAPE), Pair(False))
        self.assertEqual(got(p), [(1150, UP, 4300, 3430), (1150, DOWN, 5300, 3430)])
        for won in (UP, DOWN):
            self.assertAlmostEqual(p.result(won)["profit"], 52.44, 2)

    def test_when_it_buys(self):
        # 0.44 and 0.53 is 0.97: too much for the first way. 0.0245 of fee leaves something for the second
        self.assertEqual(play(market(*cheap(up=0.44), up=self.TAPE), Pair(False)).orders, 0)
        self.assertEqual(play(market(*cheap(up=0.44), up=self.TAPE), Pair(True)).orders, 2)
        # 0.98: the fee takes everything
        self.assertEqual(play(market(*cheap(up=0.45), up=self.TAPE), Pair(True)).orders, 0)
        # Not enough for sale
        self.assertEqual(play(market(*cheap(size=3000), up=self.TAPE), Pair(False)).orders, 0)

    def test_it_sees_that_the_size_grows(self):
        more = change(1500, UP, ASK, 0.43, 4000), change(1500, DOWN, ASK, 0.53, 4000)
        p = play(market(*cheap(size=3000), *more, up=self.TAPE), Pair(False))
        self.assertEqual([round(f.at - T0) for f in p.fills], [1660, 1660])

    def test_only_one_side(self):
        """Down goes away before the order arrives. It sells Up, that is, it buys Down at 0.60."""
        tape = market(*cheap(), change(1100, DOWN, ASK, 0.53, 0), up=({0.40: 9000}, {0.60: 9000}))
        p = play(tape, Pair(False))
        self.assertEqual(got(p), [(1150, UP, 4300, 3430), (1300, DOWN, 6000, 3430)])
        self.assertAlmostEqual(p.result(UP)["profit"], p.result(DOWN)["profit"])
        self.assertLess(p.result(UP)["profit"], -100)

    def test_all_or_nothing(self):
        """Down has only 100 when the order arrives, so it gets none of them. Then it sells Up."""
        tape = market(*cheap(), change(1100, DOWN, ASK, 0.53, 100), up=({0.40: 9000}, {0.60: 9000}))
        self.assertEqual([x[:3] for x in got(play(tape, Pair(False)))], [(1150, UP, 4300), (1300, DOWN, 5300), (1300, DOWN, 6000)])

    def test_it_waits_for_the_answer(self):
        tape = market(*cheap(), change(1050, UP, ASK, 0.42, 10), up=self.TAPE)
        self.assertEqual([p for _, _, p, _ in got(play(tape, Pair(False)))][:3], [4200, 4300, 5300])
        self.assertEqual(play(tape, Pair(False)).orders, 2)

    def test_late(self):
        self.assertEqual(play(market(*cheap(), up=self.TAPE), Pair(False), extra_ms=1000).fills, [])


class OfTheLadder(unittest.TestCase):
    def test_an_order_at_each_cent_under_the_sale(self):
        # Up is sold at 0.42, and Down at 0.60: 41 and 59 orders
        p = play(market(), Ladder())
        self.assertEqual(p.orders, 100)
        self.assertEqual((p.fills, p.waiting), ([], {}))

    def test_what_is_filled_comes_back_in_the_next_round(self):
        # 3 dollars at 0.40 are 7.5 shares
        p = play(market(trade(2000, UP, 0.40, 50), trade(4000, UP, 0.40, 50), trade(6000, UP, 0.40, 50)), Ladder())
        self.assertEqual([x for x in got(p) if x[0] == 4000], [])
        self.assertEqual([x[3] for x in got(p) if x[2] == 4000], [7.5, 7.5])

    def test_a_trade_that_goes_down_fills_the_best_first(self):
        p = play(market(trade(2000, UP, 0.39, 10)), Ladder())
        self.assertEqual(got(p), [(2000, UP, 4100, round(3 / 0.41, 4)), (2000, UP, 4000, round(10 - 3 / 0.41, 4))])

    def test_the_last_minute(self):
        hits = trade(END - 60_001, UP, 0.41, 1), trade(END - 59_999, UP, 0.41, 1)
        self.assertEqual([x[0] for x in got(play(market(*hits), Ladder()))], [END - 60_001])


class OfTheOneThatFollows(unittest.TestCase):
    def test_it_waits_at_the_best_or_under_it(self):
        # Under 0.40 of Up, and under 0.58 of Down
        for under, price in ((0, 0.40), (1, 0.39), (2, 0.38)):
            p = play(market(trade(2000, UP, price, 50), trade(3000, DOWN, price + 0.18, 50)), Follow(under))
            self.assertEqual([(x[1], x[2]) for x in got(p)], [(UP, round(price * 10000)), (DOWN, round(price * 10000) + 1800)])
            self.assertAlmostEqual(p.fills[0].shares, 2.8 / price)

    def test_it_follows(self):
        up = change(2000, UP, BID, 0.41, 5)
        p = play(market(up, trade(3000, UP, 0.41, 3)), Follow(0))
        self.assertEqual([x[2] for x in got(p)], [4100])
        self.assertEqual(len([o for o in p.waiting.values() if o.token == UP]), 1)
        # Late: the trade finds the order of before, at 0.40, and it needs a price of 0.40 or less
        self.assertEqual(play(market(up, trade(2050, UP, 0.41, 3)), Follow(0), extra_ms=100).fills, [])

    def test_it_keeps_its_place(self):
        """Only Down changes, so the order of Up is the same one."""
        p = play(market(change(2000, DOWN, BID, 0.59, 5)), Follow(0))
        self.assertEqual((p.orders, sorted(p.waiting)), (3, [1, 3]))

    def test_an_order_that_takes_is_also_known(self):
        """The sellers come down to 0.40 before it arrives. It takes 7, puts another, and so on until the 50 are gone."""
        p = play(market(change(50, UP, ASK, 0.40, 50)), Follow(0), extra_ms=100)
        self.assertEqual([round(f.shares, 6) for f in p.fills if not f.waited], [7] * 7 + [1])

    def test_after_a_fill_there_is_another(self):
        p = play(market(trade(2000, UP, 0.40, 50), trade(3000, UP, 0.40, 50)), Follow(0))
        self.assertEqual([x[3] for x in got(p)], [7, 7])


class OfTheAlmostCertain(unittest.TestCase):
    SURE = ({0.99: 5000}, {0.995: 60, 0.999: 5000})

    def test_taking(self):
        # 60 at 0.995 are 59.70 dollars. The other 40.30 buy 40.3403 at 0.999
        p = play(market(up=self.SURE), Almost(30, 100, True))
        self.assertEqual(got(p), [(END - 29_850, UP, 9950, 60), (END - 29_850, UP, 9990, 40.3403)])

    def test_it_uses_what_is_left(self):
        small = ({0.99: 5000}, {0.995: 60})
        p = play(market(change(END - 20_000, UP, ASK, 0.996, 900), change(END - 20_000, UP, ASK, 0.995, 0), up=small), Almost(30, 100, True))
        self.assertAlmostEqual(sum(f.shares * f.price for f in p.fills) / 10000, 100)

    def test_it_asks_again_after_an_answer(self):
        """The 900 at 0.996 come after its first order, and the best price does not change."""
        more = change(END - 29_800, UP, ASK, 0.996, 900)
        p = play(market(more, up=({0.99: 5000}, {0.995: 60})), Almost(30, 100, True))
        self.assertEqual([(x[0], x[2]) for x in got(p)], [(END - 29_850, 9950), (END - 29_700, 9960)])

    def test_not_over_its_price(self):
        self.assertEqual(play(market(up=({0.99: 5}, {0.9995: 60})), Almost(30, 100, True)).orders, 0)

    def test_not_if_it_is_cheaper(self):
        self.assertEqual(play(market(), Almost(30, 100, True)).orders, 0)
        self.assertEqual(play(market(), Almost(30, 100, False)).orders, 0)

    def test_waiting(self):
        hits = trade(END - 40_000, UP, 0.99, 7), trade(END - 9_000, UP, 0.99, 7), trade(END - 8_000, UP, 0.99, 500)
        p = play(market(*hits, up=self.SURE), Almost(30, 100, False))
        self.assertEqual([x[3] for x in got(p)], [7, round(100 / 0.99 - 7, 4)])
        self.assertEqual(sum(f.fee for f in p.fills), 0)

    def test_it_leaves_if_it_is_not_certain(self):
        falls = change(END - 20_000, UP, BID, 0.99, 0), change(END - 20_000, UP, BID, 0.70, 5)
        self.assertEqual(play(market(*falls, trade(END - 9_000, UP, 0.60, 7), up=self.SURE), Almost(30, 100, False)).fills, [])


class OfTheOneOnPaper(unittest.TestCase):
    def coin(self, *after):
        """60,000 that moves 5 dollars up and down each 10 seconds, and then what is asked."""
        points = [((START - 700 + i) * 1000 + 5, 60000 + 5 * (i // 10 % 2)) for i in range(700)]
        points += [(T0 + at, price) for at, price in after]
        return Bitcoin([p[0] for p in points], [p[1] for p in points])

    def test_the_chance(self):
        # Speed: steps of 5 dollars in 10 seconds are 5 / sqrt(10). 140 seconds left are 100 of them
        self.assertEqual(chance(100, 100, 140, (0, 0), 1), 0.5)
        self.assertAlmostEqual(chance(112, 100, 140, (0, 0), 1), 0.8413, 4)
        self.assertAlmostEqual(chance(88, 100, 140, (0, 0), 1), 0.1587, 4)
        # 30 left, and the 30 seen are 10 dollars over: the average ends 5 over. 1.2 x 30^1.5 / (60 x sqrt(3)) = 1.8974
        self.assertAlmostEqual(chance(100, 100, 30, (30 * 110, 30), 1), 0.5 * (1 + math.erf(5 / 1.8974 / math.sqrt(2))), 4)
        # Only 20 of the 30 were seen: the other 10 are the price of now
        self.assertEqual(chance(100, 100, 30, (20 * 110, 20), 1), chance(100, 100, 30, (20 * 110 + 10 * 100, 30), 1))
        self.assertEqual((chance(200, 100, 140, (0, 0), 1), chance(0, 100, 140, (0, 0), 1)), (0.999, 0.001))

    def test_the_speed(self):
        self.assertAlmostEqual(self.coin().speed(START), math.sqrt(sum((x - 5 / 59) ** 2 for x in [5, -5] * 29 + [5]) / 59 / 10))
        self.assertIsNone(Bitcoin([T0], [1.0]).speed(START))

    def test_it_buys_the_side_that_is_behind(self):
        """Bitcoin jumps 100 dollars at the second 30, and Up is still at 0.42. It buys 100 dollars, and pays up to 0.44."""
        p = play(market(up=({0.40: 900}, {0.42: 100, 0.44: 90, 0.45: 900})), Paper(self.coin((30_000, 60100)), START))
        self.assertEqual(got(p), [(30_150, UP, 4200, 100), (30_150, UP, 4400, 90)])
        p = play(market(up=({0.40: 900}, {0.42: 100})), Paper(self.coin((30_000, 59900), (40_000, 59800)), START))
        self.assertEqual([(x[0], x[1], x[2]) for x in got(p)], [(30_150, DOWN, 6000)])

    def test_when_it_does_nothing(self):
        for coin in (self.coin((15_000, 60001)), self.coin((250_000, 60001)), self.coin((5_000, 60001), (291_000, 60100)), Bitcoin([T0 + 1], [60000.0])):
            self.assertEqual(play(market(), Paper(coin, START)).orders, 0)
        # Half of the minute before is missing
        half = self.coin((30_000, 60100))
        half.times, half.prices = half.times[670:], half.prices[670:]
        self.assertIsNone(Paper(half, START).beat)

    def test_the_price_arrives_late(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.zip"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("x.csv", "".join(f"1,{p},1,1,1,{t}000,True,True\n" for t, p in ((1000, 5), (2000, 5), (3000, 6), (4000, 7))))
            coin = Bitcoin.read(path, 1000, 3500)
            self.assertEqual(Bitcoin.read(path, 1200, 3500).times, [2100, 3100])
        self.assertEqual((coin.times, coin.prices), ([1100, 3100], [5.0, 6.0]))
        self.assertEqual((coin.at(3099), coin.at(3100), coin.at(1000)), (5.0, 6.0, None))


def result(profit, filled=200, interval=(1, 2), without=1, part=None):
    return {"profit": profit, "filled": filled, "interval": interval, "without_best_day": without, "part_of_the_claim": part}


class Answers(unittest.TestCase):
    def ask(self, case="810 a day", **changes):
        base = {d: result(10) for d in DELAYS}
        return judge(case, base | {int(k[1:]): v for k, v in changes.items()})

    def test_each_line_of_the_table(self):
        self.assertEqual(self.ask(), "Survives in the simulation")
        self.assertEqual(judge("810 a day", {d: result(-1) for d in DELAYS}), "Does not survive")
        self.assertEqual(self.ask(d250=result(-1)), "Only works if you are faster than 250 ms")
        self.assertEqual(self.ask(d50=result(0), d250=result(-1)), "Only works if you are faster than 50 ms")

    def test_few_trades(self):
        self.assertEqual(judge("810 a day", {d: result(-1, filled=99) for d in DELAYS}), "Cannot be checked")
        gone = {f"d{d}": result(0, filled=0) for d in (100, 250, 500, 1000)}
        self.assertEqual(self.ask(**gone), "Only works if you are faster than 100 ms")

    def test_what_stops_it_from_surviving(self):
        for bad in (result(10, filled=99), result(10, interval=(-1, 2)), result(10, without=-1)):
            for delay in ("d100", "d500"):
                self.assertEqual(self.ask(**{delay: bad}), "Cannot be checked")
        self.assertEqual(self.ask(d1000=result(10, interval=(-1, 2))), "Survives in the simulation")

    def test_the_claim(self):
        self.assertEqual(self.ask("134.60 net", d50=result(10, part=0.49)), "Does not survive")
        self.assertEqual(self.ask("134.60 net", d50=result(10, part=0.5)), "Survives in the simulation")
        self.assertAlmostEqual(claim("134.60 net", {"filled": 4, "profit": 134.60}), 0.5)
        self.assertAlmostEqual(claim("10,000 on paper", {"cost": 1000, "profit": 99.2}), 1)
        self.assertIsNone(claim("810 a day", {"filled": 4, "cost": 9, "profit": 9}))

    def test_the_one_on_paper_never_survives(self):
        self.assertEqual(self.ask("10,000 on paper"), "Cannot be checked")
        self.assertEqual(judge("10,000 on paper", {d: result(-1) for d in DELAYS}), "Does not survive")

    def test_all_the_ways(self):
        self.assertEqual(whole(["Does not survive"] * 3), "Does not survive")
        self.assertEqual(whole(["Does not survive", "Survives in the simulation"]), "Cannot be checked")
        self.assertEqual(whole([f"Only works if you are faster than {x} ms" for x in (250, 50)]), "Only works if you are faster than 50 ms")

    def test_the_interval(self):
        self.assertEqual(interval([5.0] * 48, 2), (120, 120))
        low, high = interval([10.0, -10.0] * 48, 4)
        self.assertTrue(-60 < low < 0 < high < 60)

    def test_the_days_together(self):
        line = lambda profit: [profit, 60, 70, 100, 1, 4, -0.2, -0.4, 0.8]  # noqa: E731
        days = [{"hours": {str(h): {"markets": 12, "ways": [["810 a day", "x", d, *line(p)] for d in DELAYS]} for h in (0, 1)}} for p in (3, -1)]
        x = answers(days)["810 a day"]["x"]["delays"][100]
        self.assertEqual((x["profit"], x["profit_a_day"], x["by_day"], x["worst_day"], x["without_best_day"], x["filled"]), (4, 2, [6, -2], -2, -2, 240))
        self.assertAlmostEqual(x["moved_1000"], -0.05)

    def test_the_numbers_of_a_player(self):
        p = play(market(trade(2000, UP, 0.40, 3), trade(2500, UP, 0.40, 4)), Follow(0))
        line = dict(zip(NAMES, numbers(p, UP)))
        self.assertAlmostEqual(line["profit"], 7 - 2.8)
        self.assertEqual((line["filled"], line["waited"], line["fee"]), (1, 2, 0))

    def test_all_the_ways_of_the_rule(self):
        found = ways(Bitcoin([1.0], [1.0]), START)
        self.assertEqual({c: sum(k[0] == c for k in found) for c in DECIDES}, {"134.60 net": 2, "810 a day": 2, "541 a day": 6, "10,000 on paper": 1, "2,500 at 99 cents": 18})
        self.assertTrue(all(first == ("worst" not in way) for (_, way), (_, first) in found.items()))



class Saved(unittest.TestCase):
    """The numbers of the report come from results/phase-3.json, and it has to agree with the rule."""

    def setUp(self):
        self.saved = json.loads(cases.SAVED.read_text(encoding="utf-8"))

    def test_each_answer_is_the_one_of_the_rule(self):
        for rate, found in self.saved.items():
            self.assertEqual(found["days"], cases.DAYS[float(rate)])
            for case in cases.DECIDES:
                ways = found["cases"][case]
                for way, x in ways.items():
                    delays = {int(d): v for d, v in x["delays"].items()}
                    self.assertEqual(set(delays), set(cases.DELAYS), way)
                    self.assertEqual(x["answer"], cases.judge(case, delays), way)
                self.assertEqual(found["answers"][case], cases.whole([x["answer"] for x in ways.values()]))

    def test_the_days_add_up(self):
        for found in self.saved.values():
            for ways in found["cases"].values():
                for x in ways.values():
                    for v in x["delays"].values():
                        self.assertAlmostEqual(sum(v["by_day"]), v["profit"], delta=0.001)
                        self.assertAlmostEqual(v["profit"] / len(found["days"]), v["profit_a_day"], delta=0.001)

    def test_the_cheater_earns_more_than_any_case(self):
        for found in self.saved.values():
            best = max(v["profit"] for case in cases.DECIDES for x in found["cases"][case].values() for v in x["delays"].values())
            self.assertGreater(found["cases"]["a cheater"]["knows the result"]["delays"]["0"]["profit"], best)


if __name__ == "__main__":
    unittest.main()
