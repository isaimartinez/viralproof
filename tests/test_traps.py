"""One false strategy for each trap that code can detect.

Each one looks like a winner while the trap is there, and fails when it is not.
They go through the same simulator and the same judge as the real cases.
"""

import random
import sys
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bets  # noqa: E402
import cases  # noqa: E402
import simple  # noqa: E402
import simulator  # noqa: E402
import sure  # noqa: E402
import traps  # noqa: E402
from cases import DELAYS, answers, numbers, whole  # noqa: E402
from report import final  # noqa: E402
from simulator import Engine, Player, Strategy  # noqa: E402
from tape import ASK  # noqa: E402
from test_simulator import DOWN, T0, UP, change, market  # noqa: E402

SURVIVES, LOSES, UNKNOWN = "Survives in the simulation", "Does not survive", "Cannot be checked"
HOURS, DAYS = 24, 4


def verdict(make, day, case="810 a day", days=DAYS, rate=0.05):
    """The answer of a strategy, with 5 markets in each hour. `day(d, n)` gives the market n of the day d."""
    found = []
    for d in range(days):
        hours = {}
        for h in range(HOURS):
            total = {delay: [0.0] * 9 for delay in DELAYS}
            for n in range(5):
                tape = day(d, h * 5 + n)
                players = [Player("x", make(), delay, rate) for delay in DELAYS]
                Engine(tape, players).run()
                for p in players:
                    total[p.extra_ms] = [a + b for a, b in zip(total[p.extra_ms], numbers(p, tape.won))]
            hours[str(h)] = {"markets": 5, "ways": [[case, "x", delay, *line] for delay, line in total.items()]}
        found.append({"hours": hours})
    return answers(found)[case]["x"]["answer"]


class Buy(Strategy):
    """Buys 100 shares of Up at the second 1, at the price that it sees."""

    def __init__(self, how="take", token=UP):
        self.how, self.token = how, token

    def begin(self, view):
        view.later(T0 + 1000, lambda v: v.buy(self.token, v.ask(self.token), self.how, shares=100))


BIG = {0.40: 9000}, {0.42: 9000}


def wins(times):
    """Up wins so many of each 5 markets, always the same."""
    return lambda d, n: market(up=BIG, won=UP if n % 5 < times else DOWN)


class Honest(unittest.TestCase):
    def test_a_good_strategy_passes(self):
        """If nothing could pass, a test that fails would say nothing. It pays 0.42 and wins 3 of 5."""
        self.assertEqual(verdict(Buy, wins(3)), SURVIVES)


class FixedFee(unittest.TestCase):
    def test_it_fails(self):
        """Buys both sides at 0.98 in total, and believes that the fee is 2.60, as in the post. It is 84.86."""

        class Both(Strategy):
            def begin(self, view):
                for token in (UP, DOWN):
                    view.buy(token, view.ask(token), "take", shares=3430)

        day = lambda d, n: market(up=({0.46: 9000}, {0.44: 9000}))  # noqa: E731
        with patch.object(simulator, "fee", lambda *_: 1.30):
            self.assertEqual(verdict(Both, day), SURVIVES)
        self.assertEqual(verdict(Both, day), LOSES)


class AlwaysMaker(unittest.TestCase):
    def test_it_fails(self):
        """Limit orders for both sides at 0.495, where somebody already sells. It believes that they wait, and wins 1 cent in each pair."""

        class Both(Strategy):
            def begin(self, view):
                for token in (UP, DOWN):
                    view.buy(token, view.ask(token), "wait", shares=100)

        day = lambda d, n: market(up=({0.505: 9000}, {0.495: 9000}))  # noqa: E731
        self.assertEqual(verdict(Both, day, rate=0), SURVIVES)
        self.assertEqual(verdict(Both, day), LOSES)
        player = Player("x", Both(), 0, 0.05)
        Engine(day(0, 0), [player]).run()
        self.assertEqual([(f.waited, f.fee) for f in player.fills], [(False, 1.24988)] * 2)


class Clocks(unittest.TestCase):
    """Another source jumps at the second 1, and it arrives 300 ms later. The book moves 400 ms after the jump."""

    def day(self, d, n):
        return market(change(1400, UP, ASK, 0.42, 0), change(1400, UP, ASK, 0.90, 9000), up=BIG)

    def seen(self, late):
        class Jump(Strategy):
            def begin(self, view):
                view.later(T0 + 1000 + late, lambda v: v.buy(UP, 4200, "take", shares=100))

        return Jump

    def test_it_fails(self):
        # With the time of the source it earns, and the delays give it away
        self.assertEqual(verdict(self.seen(0), self.day), "Only works if you are faster than 250 ms")
        # If nobody knows when it arrived, there is no advantage to speak of
        self.assertEqual(verdict(self.seen(0), self.day, case="10,000 on paper"), UNKNOWN)
        # With the time when it arrived, it buys nothing
        player = Player("x", self.seen(300)(), 0, 0.05)
        Engine(self.day(0, 0), [player]).run()
        self.assertEqual(player.fills, [])


class AlwaysFilled(unittest.TestCase):
    def test_it_fails(self):
        """It wins 3 of 5, as the honest one. But when it is going to win, the offer goes away before it arrives."""

        def day(d, n):
            won = UP if n % 5 < 3 else DOWN
            return market(*([change(1100, UP, ASK, 0.42, 0)] if won == UP else []), up=BIG, won=won)

        take = Engine.take
        always = lambda self, player, order: self.fill(player, order, order.price, order.shares, waited=False)  # noqa: E731
        with patch.object(Engine, "take", always):
            self.assertEqual(verdict(Buy, day), SURVIVES)
        self.assertIs(Engine.take, take)
        self.assertEqual(verdict(Buy, day), LOSES)


class BestPeriod(unittest.TestCase):
    def test_it_fails(self):
        """Four good days and four bad ones. Only the good ones are shown."""
        day = lambda d, n: wins(3 if d < 4 else 1)(d, n)  # noqa: E731
        self.assertEqual(verdict(Buy, day), SURVIVES)
        self.assertEqual(verdict(Buy, day, days=8), LOSES)

    def test_one_great_day_is_not_enough(self):
        """All together it still earns, but not without that day."""
        self.assertEqual(verdict(Buy, lambda d, n: wins(5 if d == 0 else 2)(d, n)), UNKNOWN)


class ManyVersions(unittest.TestCase):
    def test_it_fails(self):
        """300 versions that toss a coin in each hour, with a price that is fair and no fee."""
        dice = random.Random(1)
        days = []
        for _ in range(DAYS):
            hours = {}
            for h in range(HOURS):
                lines = []
                for version in range(300):
                    profit = sum(dice.choice((50, -50)) for _ in range(5))
                    lines += [["810 a day", str(version), delay, profit, 5, 5, 250, 0, 0, 0, 0, 0] for delay in DELAYS]
                hours[str(h)] = {"markets": 5, "ways": lines}
            days.append({"hours": hours})
        with patch.object(cases, "SHUFFLES", 400):
            found = [x["answer"] for x in answers(days)["810 a day"].values()]
        # The one that is shown passes everything
        self.assertIn(SURVIVES, found)
        self.assertLess(found.count(SURVIVES), 30)
        # With all of them in sight, there is nothing
        self.assertEqual(whole(found), UNKNOWN)


class RareLoss(unittest.TestCase):
    def test_it_fails(self):
        """Buys at 0.995, and loses 1 of each 60. A loss takes what 200 purchases earn. For 4 days, none came."""
        high = {0.99: 9000}, {0.995: 9000}
        day = lambda d, n: market(up=high, won=DOWN if d >= 4 and n % 60 == 0 else UP)  # noqa: E731
        self.assertEqual(verdict(Buy, day), SURVIVES)
        player = Player("x", Buy(), 0, 0.05)
        Engine(day(0, 0), [player]).run()
        bet = (99.5 + player.fills[0].fee, 100, 0.5 - player.fills[0].fee)
        # 480 purchases without a loss do not say that it earns
        self.assertFalse(bets.losses([bet] * 480)["known_to_earn"])
        # With more days, the loss arrives
        self.assertEqual(verdict(Buy, day, days=8), LOSES)

    def test_enough_purchases_can_say_it(self):
        """If nothing could pass, a test that fails would say nothing."""
        self.assertTrue(bets.losses([(99.5, 100, 0.5)] * 700)["known_to_earn"])


class LuckyFew(unittest.TestCase):
    def test_it_fails(self):
        """Buys at 0.02, and 8 of 480 win: the total is good only because of 4 that came in one hour."""
        low = {0.01: 9000}, {0.02: 9000}
        wins = {(0, n) for n in range(4)} | {(1, 0), (1, 60), (2, 0), (2, 60), (3, 0), (3, 60), (3, 100), (2, 100)}
        day = lambda d, n: market(up=low, won=UP if (d, n) in wins else DOWN)  # noqa: E731
        profits = [98.0] * len(wins) + [-2.0] * (480 - len(wins))
        found = bets.lucky(profits)
        self.assertGreater(found["profit"], 0)
        self.assertLess(found["without_best_5"], 0)
        self.assertEqual(verdict(Buy, day, rate=0), UNKNOWN)


class KnewTheEnd(unittest.TestCase):
    """A model that remembers who won until the day 4, and after it always buys Up."""

    CUTOFF, DAYS = "2026-06-04", [f"2026-06-{d:02}" for d in range(1, 9)]

    def play(self, first):
        remembers = {}

        def day(d, n):
            won = UP if n % 5 < 2 else DOWN
            remembers["token"] = won if self.DAYS[first + d] <= self.CUTOFF else UP
            return market(up=BIG, won=won)

        return verdict(lambda: Buy(token=remembers["token"]), day)

    def test_it_fails(self):
        self.assertEqual(self.play(0), SURVIVES)
        known = simple.knew_the_end(self.DAYS[:4], self.CUTOFF, live=False)
        self.assertEqual(final("Passes the arithmetic", {"0.05": SURVIVES}, known), UNKNOWN)
        # With days that it could not have read, there is nothing
        self.assertEqual(self.play(4), LOSES)

    def test_only_live_and_after_the_date_counts(self):
        self.assertFalse(simple.knew_the_end(self.DAYS[4:], self.CUTOFF, live=True))
        for days, cutoff, live in ((self.DAYS[4:], self.CUTOFF, False), (self.DAYS[3:], self.CUTOFF, True), (self.DAYS[4:], None, True), ([], self.CUTOFF, True)):
            self.assertTrue(simple.knew_the_end(days, cutoff, live))
        # The arithmetic does not depend on any day
        self.assertEqual(final(LOSES, {"0.05": SURVIVES}, True), LOSES)


class LessThanNothing(unittest.TestCase):
    """Up costs 0.60 and wins 4 of 5. Buying it is easy, and the strategy also buys some of the other side."""

    class Both(Strategy):
        def begin(self, view):
            view.later(T0 + 1000, lambda v: [v.buy(t, v.ask(t), "take", shares=s) for t, s in ((UP, 100), (DOWN, 40))])

    def day(self, d, n):
        return market(up=({0.58: 9000}, {0.60: 9000}), won=UP if n % 5 < 4 else DOWN)

    def of_100(self, make):
        found = []
        for n in range(120):
            tape = self.day(0, n)
            p = Player("x", make(), 500, 0.05)
            Engine(tape, [p]).run()
            r = p.result(tape.won)
            found.append((n * 720, r["cost"], r["profit"]))
        return simple.favorite(found, 1)

    def test_it_fails(self):
        self.assertEqual(verdict(self.Both, self.day), SURVIVES)
        mine, easy = self.of_100(self.Both), self.of_100(lambda: simple.Favorite(150))
        self.assertEqual((easy["markets"], easy["won"]), (120, 96))
        self.assertGreater(mine["of_100"], 0)
        self.assertLess(mine["of_100"], easy["low"])
        self.assertEqual(simple.compared([simple.beats(mine["of_100"], easy)]), "does not beat them")

    def test_the_interval_is_of_the_same_100_dollars(self):
        """Two days, and the same in every hour: the interval has no width, and it is the profit of 100 dollars."""
        found = simple.favorite([(h * 3600, 50, 2) for h in range(48)], 2)
        self.assertEqual([round(found[k], 9) for k in ("of_100", "low", "high")], [4, 4, 4])

    def test_the_three_answers(self):
        easy = {"low": 2, "high": 5}
        self.assertEqual([simple.beats(x, easy) for x in (-1, 0, 1, 3, 6)], [False, False, False, None, True])
        # With a favorite that loses, not trading is still better than losing less
        self.assertFalse(simple.beats(-1, {"low": -9, "high": -5}))
        self.assertEqual([simple.compared(x) for x in ([False] * 2, [True] * 2, [True, False], [None, True], [])], ["does not beat them", "beats them", "not known", "not known", "not known"])

    def test_the_favorite(self):
        """It buys the side that is worth more, once, and nothing if the two are the same."""
        for up, token in ((0.60, UP), (0.42, DOWN), (0.51, None)):
            p = Player("x", simple.Favorite(150), 0, 0.05)
            Engine(market(up=({round(up - 0.02, 2): 9000}, {up: 9000})), [p]).run()
            self.assertEqual([f.token for f in p.fills], [] if token is None else [token])


class SmallSample(unittest.TestCase):
    def profits(self, markets, winners):
        """Buys 100 shares at 0.02, and only the first ones win."""
        found = []
        for n in range(markets):
            tape = market(up=({0.01: 9000}, {0.02: 9000}), won=UP if n < winners else DOWN)
            p = Player("x", Buy(), 0, 0)
            Engine(tape, [p]).run()
            found.append(p.result(tape.won)["profit"])
        return found

    def test_it_fails(self):
        """150 purchases and 4 that win: the profit is all of 3 of them."""
        found = simple.sample(self.profits(150, 4))
        self.assertAlmostEqual(found["profit"], 100)
        self.assertAlmostEqual(found["without_best_3"], -194)
        self.assertTrue(found["small"])

    def test_a_few_that_all_won(self):
        found = simple.sample(self.profits(11, 11))
        self.assertGreater(found["without_best_3"], 0)
        self.assertTrue(found["small"])

    def test_a_big_one_passes(self):
        self.assertFalse(simple.sample([58.0] * 60 + [-42.0] * 60)["small"])
        # A loss does not need its best ones to be a loss
        self.assertFalse(simple.sample([-1.0] * 200)["small"])


class SureProfit(unittest.TestCase):
    """Buying over 0.90, judged as scripts/sure.py does it."""

    def judged(self, asks, days, loses, rate=0.05):
        """100 shares at the second 1 in 288 markets a day. `loses(d, n)` says which ones."""
        lines = []
        for d in range(days):
            for n in range(288):
                tape = market(up=asks, won=DOWN if loses(d, n) else UP)
                p = Player("x", Buy(), 0, rate)
                Engine(tape, [p]).run()
                s = sure.Sum()
                for f in p.fills:
                    s.add(f.price, f.shares, f.fee, f.token == tape.won, f.waited)
                lines += [(d * 86400 + n * 300, *x) for name, x in s.parts.items() if name in sure.PARTS]
        return sure.sure(lines, days)

    def test_it_fails(self):
        """It is right 9 of each 10 times, and it looks almost free. At 0.95 it needs 95.24."""
        found = self.judged(({0.94: 9000}, {0.95: 9000}), 2, lambda d, n: n % 10 == 0)
        self.assertGreater(found["had"], 89)
        self.assertAlmostEqual(found["needs"], 95.2375, places=4)
        self.assertLess(found["had"], found["needs"])
        self.assertEqual(found["answer"], sure.LOST)

    def test_without_a_loss_it_is_not_known(self):
        """All win, and that is not a proof: the loss that is missing cannot be seen."""
        found = self.judged(({0.94: 9000}, {0.95: 9000}), 1, lambda d, n: False)
        self.assertEqual((found["had"], found["markets_that_lost"], found["answer"]), (100, 0, sure.UNKNOWN))

    def test_a_good_one_passes(self):
        """If nothing could pass, a test that fails would say nothing. It pays 0.92, and wins 23 of each 24."""
        found = self.judged(({0.91: 9000}, {0.92: 9000}), 2, lambda d, n: n % 24 == 0)
        self.assertEqual((found["markets_that_lost"], found["answer"]), (24, sure.EARNED))


GOOD = """### one: a title

Added on 2026-12-27.

- **The error:** a
- **Why it fools:** b
- **How it is detected:** c
- **How it is fixed:** d
- **Our case:** No case yet.
"""


class TheList(unittest.TestCase):
    CLEAN = {"state": "checked", "falls": False, "note": "x"}

    def test_the_skill(self):
        found = traps.traps(traps.SKILL.read_text(encoding="utf-8"))
        self.assertEqual(list(found)[:7], ["fixed-fee", "always-maker", "clocks", "always-filled", "best-period", "many-versions", "dead-wallets"])
        for name, trap in found.items():
            # Each one has its test here, or says that it cannot
            test = "".join(w.title() for w in name.split("-"))
            if "has no test" in trap["How it is detected"]:
                self.assertNotIn(test, globals(), name)
            else:
                self.assertIn(f"Test: `{test}`.", trap["How it is detected"])
                self.assertTrue(issubclass(globals()[test], unittest.TestCase))

    def test_a_trap_is_whole(self):
        self.assertEqual(traps.traps(GOOD)["one"]["Our case"], traps.NO_CASE)
        for wrong in (GOOD.replace("- **How it is fixed:** d\n", ""), GOOD.replace("Added on 2026-12-27.", ""), GOOD * 2):
            with self.assertRaises(ValueError):
                traps.traps(wrong)

    def test_the_saved_states(self):
        found = traps.traps(traps.SKILL.read_text(encoding="utf-8"))
        saved = tomllib.loads(traps.STATES.read_text(encoding="utf-8"))
        self.assertEqual(set(saved), {p.stem for p in (ROOT / "cards").glob("*.toml")})
        for states in saved.values():
            self.assertEqual(len(traps.table(found, states).splitlines()), len(found) + 4)

    def test_none_can_be_left_out(self):
        for wrong in ({"a": self.CLEAN}, {"a": self.CLEAN, "b": self.CLEAN, "c": self.CLEAN}, {"a": self.CLEAN, "b": {"state": "fine", "note": "x"}}, {"a": self.CLEAN, "b": {"state": "does not apply", "note": " "}}, {"a": self.CLEAN, "b": {"state": "checked", "note": "x"}}):
            with self.assertRaises(ValueError):
                traps.headline(["a", "b"], wrong)

    def test_it_never_says_that_all_is_well_without_looking(self):
        missing = {"state": "could not be checked", "note": "x"}
        fell = {"state": "checked", "falls": True, "note": "x"}
        names = ["a", "b"]
        self.assertEqual(traps.headline(names, {"a": self.CLEAN, "b": missing}), "It falls in none of the traps that were checked. Could not be checked: b.")
        self.assertEqual(traps.headline(names, {"a": fell, "b": missing}), "Falls in: a. Could not be checked: b.")
        self.assertEqual(traps.headline(names, {"a": self.CLEAN, "b": {"state": "does not apply", "note": "x"}}), "It falls in none of the traps that were checked. All were checked or do not apply.")

    def test_nothing_was_checked(self):
        missing = {"state": "could not be checked", "note": "x"}
        self.assertEqual(traps.headline(["a"], {"a": missing}), "No trap was checked. Could not be checked: a.")

    def test_the_table_has_all(self):
        found = {n: {"title": n.upper()} for n in "abc"}
        text = traps.table(found, {n: self.CLEAN for n in "abc"})
        self.assertTrue(all(f"| {n} | checked | x |" in text for n in "ABC"))


if __name__ == "__main__":
    unittest.main()
