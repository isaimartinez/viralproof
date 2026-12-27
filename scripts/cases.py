"""The five cases, in the real book of a day.

    python3 scripts/cases.py run data/books/2026-11-26 0.05 [--workers=6] [--hours=12]
    python3 scripts/cases.py answers [--save]

What each one does is in docs/phase-3-rule.md, written before. `run` leaves
`cases.json` next to the day, by hour. `answers` joins the eight days.
"""

import csv
import io
import json
import math
import random
import sys
import zipfile
from bisect import bisect_right
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from clocks import NO, UNKNOWN, by_speed
from controls import Cheater
from rebuild import ONE
from simulator import MOVES, Engine, Fill, Player, Strategy, View
from tape import Tape, hours, tapes

ROOT = Path(__file__).resolve().parent.parent
SAVED = ROOT / "results" / "phase-3.json"
DAYS = {0.07: ["2026-09-15", "2026-10-05", "2026-10-25", "2026-11-14"], 0.05: ["2026-11-26", "2026-12-01", "2026-12-06", "2026-12-11"]}
DELAYS = (0, 50, 100, 250, 500, 1000)
CENT = ONE // 100
SHUFFLES, SEED, FEW = 10_000, 20261227, 100
BINANCE_LATE = 100  # assumed: its files do not say when anybody received them


# The strategies

class Pair(Strategy):
    """134.60: buys both sides at once, all or nothing."""

    def __init__(self, after_fee: bool, shares: float = 3430) -> None:
        self.after_fee, self.shares = after_fee, shares
        self.sent: dict[int, int] = {}
        self.got: list[int] = []
        self.looking = False

    def see(self, view: View) -> None:
        asks = view.ask(0), view.ask(1)
        if self.sent or None in asks or sum(asks) >= ONE:
            return
        costs = [view.cost(t, self.shares) for t in (0, 1)]
        if None not in costs:
            dollars = sum(c[1] for c in costs)
            good = self.shares - dollars - sum(c[2] for c in costs) > 0 if self.after_fee else dollars <= 0.96 * self.shares + 1e-6
            if good:
                self.got = []
                self.sent = {view.buy(t, costs[t][0], "all", shares=self.shares): t for t in (0, 1)}
                return
        # The size can change while the best prices stay
        if not self.looking:
            self.looking = True
            view.later(view.now + 10, self.again)

    def again(self, view: View) -> None:
        self.looking = False
        self.see(view)

    def answer(self, view: View, number: int, fills: list[Fill], waiting: float) -> None:
        if number not in self.sent:
            return
        token = self.sent.pop(number)
        if fills:
            self.got.append(token)
        if not self.sent and len(self.got) == 1:
            # To sell one side is to buy the other: the pair is worth 1
            view.buy(1 - self.got[0], ONE - 1, "take", shares=self.shares)


class Ladder(Strategy):
    """810: 3 dollars at each cent of both sides, again every 5 seconds, and away in the last minute."""

    def __init__(self, dollars: float = 3) -> None:
        self.dollars = dollars
        self.open: dict[tuple[int, int], int] = {}
        self.where: dict[int, tuple[int, int]] = {}

    def begin(self, view: View) -> None:
        self.again(view)

    def again(self, view: View) -> None:
        if view.now >= view.end - 60_000:
            for number in self.open.values():
                view.cancel(number)
            return
        for token in (0, 1):
            ask = view.ask(token)
            for price in range(CENT, ONE if ask is None else ask, CENT):
                if (token, price) not in self.open:
                    number = view.buy(token, price, "wait", dollars=self.dollars)
                    self.open[token, price] = number
                    self.where[number] = token, price
        view.later(min(view.now + 5000, view.end - 60_000), self.again)

    def answer(self, view: View, number: int, fills: list[Fill], waiting: float) -> None:
        if waiting <= 1e-9 and self.open.get(self.where[number]) == number:
            del self.open[self.where[number]]


class Follow(Strategy):
    """541: one order for each side, at the best purchase or a bit under it."""

    def __init__(self, under: int, dollars: float = 2.8) -> None:
        self.under, self.dollars = under * CENT, dollars
        self.open: dict[int, tuple[int, int]] = {}

    def see(self, view: View) -> None:
        for token in (0, 1):
            bid = view.bid(token)
            price = bid - self.under if bid is not None and bid > self.under else None
            now = self.open.get(token)
            if now and now[1] == price:
                continue
            if now:
                view.cancel(now[0])
                del self.open[token]
            if price:
                self.open[token] = view.buy(token, price, "wait", dollars=self.dollars), price

    def answer(self, view: View, number: int, fills: list[Fill], waiting: float) -> None:
        if waiting <= 1e-9:
            for token in [t for t, (n, _) in self.open.items() if n == number]:
                del self.open[token]
                self.see(view)


class Almost(Strategy):
    """2,500: buys what is almost certain, near the end."""

    LOW, HIGH = 9900, 9990

    def __init__(self, seconds: int, dollars: float, takes: bool) -> None:
        self.seconds, self.left, self.takes = seconds, float(dollars), takes
        self.open: tuple[int, int, int] | None = None
        self.on = False

    def begin(self, view: View) -> None:
        view.later(view.end - self.seconds * 1000, self.start)

    def start(self, view: View) -> None:
        self.on = True
        self.see(view)

    def see(self, view: View) -> None:
        if not self.on or self.left < 0.01:
            return
        if self.takes:
            if self.open is None:
                for token in (0, 1):
                    ask = view.ask(token)
                    if ask is not None and self.LOW <= ask <= self.HIGH:
                        self.open = view.buy(token, self.HIGH, "take", dollars=self.left), token, ask
                        return
            return
        target = next(((t, view.bid(t)) for t in (0, 1) if view.bid(t) is not None and self.LOW <= view.bid(t) <= self.HIGH), None)
        if self.open and self.open[1:] == target:
            return
        if self.open:
            view.cancel(self.open[0])
            self.open = None
        if target:
            self.open = view.buy(*target, "wait", dollars=self.left), *target

    def answer(self, view: View, number: int, fills: list[Fill], waiting: float) -> None:
        self.left -= sum(f.shares * f.price / ONE for f in fills)
        if self.open and self.open[0] == number and waiting <= 1e-9:
            self.open = None
            if fills and self.takes:
                self.see(view)


# The one on paper, with the price of Bitcoin

class Bitcoin:
    """The price of Binance by the time when it would have arrived."""

    def __init__(self, times: list[float], prices: list[float]) -> None:
        self.times, self.prices = times, prices

    @classmethod
    def read(cls, path: Path, first: float, last: float) -> "Bitcoin":
        """Only the changes of price between two times, in ms."""
        times, prices = [], []
        with zipfile.ZipFile(path) as z, z.open(z.namelist()[0]) as f:
            for row in csv.reader(io.TextIOWrapper(f, "ascii")):
                at = int(row[5]) / 1000 + BINANCE_LATE
                if at < first:
                    continue
                if at > last:
                    break
                price = float(row[1])
                if not prices or price != prices[-1]:
                    times.append(at)
                    prices.append(price)
        return cls(times, prices)

    def at(self, ms: float) -> float | None:
        i = bisect_right(self.times, ms)
        return self.prices[i - 1] if i else None

    def mean(self, first_s: int, last_s: int) -> tuple[float, int]:
        """The sum and the count of the last price of each second."""
        found = [p for s in range(first_s, last_s) if (p := self.at(s * 1000 + 999)) is not None]
        return sum(found), len(found)

    def speed(self, now_s: int) -> float | None:
        """How much it moves in one second: the 600 seconds before, in steps of 10."""
        series = [self.at(s * 1000 + 999) for s in range(now_s - 600, now_s, 10)]
        moves = [b - a for a, b in zip(series, series[1:]) if a is not None and b is not None]
        if len(moves) < 6:
            return None
        middle = sum(moves) / len(moves)
        return math.sqrt(sum((m - middle) ** 2 for m in moves) / len(moves) / 10) or None


def chance(price: float, beat: float, left: float, seen: tuple[float, int], speed: float) -> float:
    """That the average of the last 60 seconds ends over the one of before the start."""
    speed *= 1.2
    if left >= 60:
        middle, wide = price, speed * math.sqrt(left - 40)
    else:
        total, count = seen
        total += max(0.0, 60 - left - count) * price
        middle, wide = (total + left * price) / 60, speed * left**1.5 / (60 * math.sqrt(3))
    z = (middle - beat) / wide if wide > 1e-9 else math.copysign(50, middle - beat)
    return min(0.999, max(0.001, 0.5 * (1 + math.erf(z / math.sqrt(2)))))


class Paper(Strategy):
    """10,000 on paper: once in each market, when its chance and the price are far apart."""

    def __init__(self, bitcoin: Bitcoin, start: int) -> None:
        self.bitcoin, self.start = bitcoin, start
        total, count = bitcoin.mean(start - 60, start)
        self.beat = total / 60 if count == 60 else None
        self.done = self.beat is None
        self.second, self.speed, self.seen = 0, None, (0.0, 0)

    def begin(self, view: View) -> None:
        self.next(view)

    def next(self, view: View) -> None:
        """Each change of Bitcoin is a moment to look."""
        self.see(view)
        i = bisect_right(self.bitcoin.times, view.now)
        if not self.done and i < len(self.bitcoin.times) and self.bitcoin.times[i] < view.end:
            view.later(self.bitcoin.times[i], self.next)

    def see(self, view: View) -> None:
        left = (view.end - view.now) / 1000
        best = [view.bid(0), view.ask(0), view.bid(1), view.ask(1)]
        if self.done or not 10 <= left <= 290 or None in best:
            return
        second = int(view.now // 1000)
        if second != self.second:
            self.second, self.speed = second, self.bitcoin.speed(second)
            self.seen = self.bitcoin.mean(self.start + 240, second) if left < 60 else (0.0, 0)
        price = self.bitcoin.at(view.now)
        if self.speed is None or price is None:
            return
        gap = chance(price, self.beat, left, self.seen, self.speed) - (best[0] + best[1]) / 2 / ONE
        if abs(gap) > 0.20:
            self.done = True
            token = 0 if gap > 0 else 1
            view.buy(token, min(best[1 + 2 * token] + 2 * CENT, ONE - 10), "take", dollars=100)


# The ways of each case: name, delays that decide, claim of each trade, and how to make it

def ways(bitcoin: Bitcoin | None, start: int) -> dict[tuple[str, str], tuple]:
    found = {("134.60 net", n): (lambda a=a: Pair(a), True) for n, a in (("0.96 or less", False), ("something left after the fee", True))}
    for first, queue in ((True, "best queue"), (False, "worst queue")):
        found["810 a day", queue] = Ladder, first
        for under in (0, 1, 2):
            found["541 a day", f"{under} cents under, {queue}"] = lambda u=under: Follow(u), first
    if bitcoin:
        found["10,000 on paper", "the values of its code"] = lambda: Paper(bitcoin, start), True
    for seconds in (60, 30, 10):
        for dollars in (100, 1000):
            for how, takes, first in (("taking", True, True), ("best queue", False, True), ("worst queue", False, False)):
                found["2,500 at 99 cents", f"{seconds} s, {dollars} dollars, {how}"] = lambda s=seconds, d=dollars, t=takes: Almost(s, d, t), first
    return found


DECIDES = {"134.60 net": (50,), "810 a day": (100, 500), "541 a day": (100, 500), "10,000 on paper": (500,), "2,500 at 99 cents": (100, 500)}
NAMES = ("profit", "filled", "orders", "cost", "fee", "waited", *(f"moved_{ms}" for ms in MOVES))


def numbers(player: Player, won: int) -> list[float]:
    """One line of numbers, in the order of NAMES. They can be added up."""
    r = player.result(won)
    waited = [f for f in player.fills if f.waited and len(f.moves) == len(MOVES)]
    return [r["profit"], len({f.order for f in player.fills}), r["orders"], r["cost"], r["fee"], len(waited), *(sum(f.moves[ms] for f in waited) for ms in MOVES)]


def one(tape: Tape, rate: float, bitcoin: Bitcoin | None) -> dict:
    players = {(case, way, d): Player(way, make(), d, rate, first) for (case, way), (make, first) in ways(bitcoin, tape.start).items() for d in DELAYS}
    players["a cheater", "knows the result", 0] = Player("cheater", Cheater(tape.won), 0, rate)
    engine = Engine(tape, list(players.values()))
    engine.run()
    return {key: numbers(p, tape.won) for key, p in players.items()}


def hour(path: str, span: tuple[int, int], markets: dict, rate: float) -> dict:
    folder = Path(path).parent
    starts = [v["start"] for v in markets.values()]
    zipped = folder.parent.parent / "binance" / f"BTCUSDT-aggTrades-{folder.name}.zip"
    bitcoin = Bitcoin.read(zipped, (min(starts) - 700) * 1000, (max(starts) + 300) * 1000) if zipped.exists() else None
    total: dict = defaultdict(lambda: [0.0] * len(NAMES))
    count = 0
    for tape in tapes(Path(path), [span], dict(markets)):
        count += 1
        for key, line in one(tape, rate, bitcoin).items():
            total[key] = [a + b for a, b in zip(total[key], line)]
    return {"markets": count, "ways": [[*key, *(round(x, 5) for x in line)] for key, line in total.items()]}


def run(folder: Path, rate: float, options: dict) -> dict:
    path = folder / "BTC_clob.jsonl.gz"
    markets = json.loads((folder / "markets.json").read_text(encoding="utf-8"))
    each = json.loads((folder / "each.json").read_text(encoding="utf-8"))
    good = {r["market"] for r in each if not r["fails_from_whole"]}
    wanted = [int(h) for h in options["hours"].split(",")] if "hours" in options else range(24)
    jobs = {}
    for h, span in enumerate(hours(path)):
        mine = {k: v for k, v in markets.items() if k in good and v["start"] // 3600 % 24 == h}
        if h in wanted and mine:
            jobs[h] = (str(path), span, mine, rate)
    with ProcessPoolExecutor(int(options.get("workers", 5))) as pool:
        done = dict(zip(jobs, pool.map(hour, *zip(*jobs.values()))))
    return {"day": folder.name, "rate": rate, "columns": ["case", "way", "delay", *NAMES], "hours": done}


# The answers

def interval(by_hour: list[float], days: int) -> tuple[float, float]:
    """The 95% of the profit of one day, shuffling whole hours."""
    dice = random.Random(SEED)
    found = sorted(sum(dice.choices(by_hour, k=len(by_hour))) / days for _ in range(SHUFFLES))
    return found[int(SHUFFLES * 0.025)], found[int(SHUFFLES * 0.975)]


def judge(case: str, delays: dict[int, dict]) -> str:
    """The answer of one way, with one rate: the first line of the table of the rule that fits."""
    profits = {d: x["profit"] for d, x in delays.items()}
    if delays[0]["filled"] < FEW:
        return UNKNOWN
    # An advantage that ends because nothing is filled any more also ends: few trades with a delay do not hide it
    speed = by_speed(profits, clocks_enough=case != "10,000 on paper")
    if speed:
        return speed
    decide = [delays[d] for d in DECIDES[case]]
    if min(x["filled"] for x in decide) < FEW:
        return UNKNOWN
    if all(x["profit"] <= 0 or x["part_of_the_claim"] is not None and x["part_of_the_claim"] < 0.5 for x in decide):
        return NO
    if all(x["profit"] > 0 and x["interval"][0] > 0 and x["without_best_day"] > 0 and (x["part_of_the_claim"] is None or x["part_of_the_claim"] >= 0.5) for x in decide):
        return "Survives in the simulation"
    return UNKNOWN


def claim(case: str, x: dict) -> float | None:
    """What part of the claim is left, only when they can be compared."""
    if case == "134.60 net" and x["filled"]:
        return x["profit"] / (x["filled"] / 2) / 134.60
    if case == "10,000 on paper" and x["cost"]:
        return x["profit"] / x["cost"] / 0.0992
    return None


def answers(days: list[dict]) -> dict:
    """All the days of one rate."""
    lines: dict = defaultdict(lambda: defaultdict(dict))
    for n, day in enumerate(days):
        for h, found in day["hours"].items():
            for case, way, delay, *line in found["ways"]:
                lines[case, way][delay][n, int(h)] = line
    out: dict = defaultdict(dict)
    for (case, way), by_delay in lines.items():
        found = {}
        for delay, by_hour in by_delay.items():
            x = dict(zip(NAMES, (sum(v) for v in zip(*by_hour.values()))))
            by_day = [sum(line[0] for (n, _), line in by_hour.items() if n == d) for d in range(len(days))]
            x |= {"profit_a_day": x["profit"] / len(days), "worst_day": min(by_day), "without_best_day": x["profit"] - max(by_day), "by_day": by_day}
            x["interval"] = interval([line[0] for line in by_hour.values()], len(days)) if delay in DECIDES.get(case, ()) else None
            x["part_of_the_claim"] = claim(case, x)
            waited = x["waited"]
            for ms in MOVES:
                x[f"moved_{ms}"] = x[f"moved_{ms}"] / waited if waited else None
            found[delay] = x
        out[case][way] = {"answer": judge(case, found) if case in DECIDES else None, "delays": found}
    return out


def whole(ways_of_it: list[str]) -> str:
    """The answer of a case: the one of all its ways, or none."""
    speeds = sorted((a for a in ways_of_it if a.startswith("Only works")), key=lambda a: int(a.split()[-2]))
    if len(speeds) == len(ways_of_it):
        return speeds[0]
    return ways_of_it[0] if len(set(ways_of_it)) == 1 else UNKNOWN


def rounded(x: object) -> object:
    if isinstance(x, float):
        return round(x, 5)
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    return [rounded(v) for v in x] if isinstance(x, (list, tuple)) else x


def main(arguments: list[str]) -> int:
    names = [a for a in arguments if not a.startswith("--")]
    options = dict(a[2:].split("=") for a in arguments if "=" in a)
    if len(names) == 3 and names[0] == "run":
        result = run(Path(names[1]), float(names[2]), options)
        name = "cases-part.json" if "hours" in options else "cases.json"
        (Path(names[1]) / name).write_text(json.dumps(result) + "\n", encoding="utf-8")
        print(names[1], {h: x["markets"] for h, x in result["hours"].items()})
        return 0
    if names == ["answers"]:
        found = {}
        for rate, days in DAYS.items():
            read = [json.loads((ROOT / "data" / "books" / d / "cases.json").read_text(encoding="utf-8")) for d in days]
            by_way = answers(read)
            found[str(rate)] = {
                "days": days,
                "markets": sum(h["markets"] for r in read for h in r["hours"].values()),
                "answers": {c: whole([w["answer"] for w in by_way[c].values()]) for c in DECIDES},
                "cases": by_way,
            }
        text = json.dumps(rounded(found), indent=1)
        print(text if "--save" not in arguments else f"saved in {SAVED.relative_to(ROOT)}")
        if "--save" in arguments:
            SAVED.write_text(text + "\n", encoding="utf-8")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
