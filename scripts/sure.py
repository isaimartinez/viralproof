"""The sure profit: buying over 0.90. How many hits it needs, and how many it had.

    python3 scripts/sure.py run data/books/2026-12-11 [--workers=3] [--hours=12]
    python3 scripts/sure.py answers [--save]

The rule is in docs/before-and-after-rule.md, written before. `run` leaves sure.json next
to the day, with one line for each market, buyer and part of the price. `answers` joins
the days in results/sure-profit.json, with the rebate that the simulation would have.
The rate comes from reference/fee-table.toml.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import fees
from cases import DAYS, ROOT, Almost, Bitcoin, Follow, Ladder, Paper, interval, rounded
from rebuild import ONE
from simulator import Engine, Player, fee
from tape import Tape, hours, tapes

SAVED = ROOT / "results" / "sure-profit.json"
SLOW, ENOUGH_LOSSES = 500, 10
LOW, PARTS = "0.90 or less", ("over 0.90 to 0.95", "over 0.95, under 0.99", "0.99 or more")
TOOK, WAITED = "who took", "who waited"
REAL = "all the real trades"
LOST, EARNED, UNKNOWN = "It lost", "It earned", "Not known"
WAYS = {
    ("810 a day", "best queue"): (Ladder, True),
    ("810 a day", "worst queue"): (Ladder, False),
    ("541 a day", "2 cents under, best queue"): (lambda: Follow(2), True),
    ("541 a day", "2 cents under, worst queue"): (lambda: Follow(2), False),
    ("2,500 at 99 cents", "60 s, 1000 dollars, best queue"): (lambda: Almost(60, 1000, False), True),
    ("2,500 at 99 cents", "60 s, 1000 dollars, worst queue"): (lambda: Almost(60, 1000, False), False),
}
PAPER = "10,000 on paper", "the values of its code"


def part(price: int) -> str:
    if price <= 9000:
        return LOW
    return PARTS[0] if price <= 9500 else PARTS[1] if price < 9900 else PARTS[2]


class Sum:
    """What was bought in one part of the price: purchases, shares, dollars, fee, shares that won, and weighted volume of who waited."""

    def __init__(self) -> None:
        self.parts: dict[str, list[float]] = {}

    def add(self, price: int, shares: float, paid: float, won: bool, waited: bool) -> None:
        p = price / ONE
        line = self.parts.setdefault(part(price), [0, 0.0, 0.0, 0.0, 0.0, 0.0])
        for i, x in enumerate((1, shares, shares * p, paid, shares * won, shares * p * (1 - p) * waited)):
            line[i] += x


def real(tape: Tape, rate: float) -> dict[tuple[str, str], Sum]:
    """Each trade has two buyers: who waited for one side, and who took the other. Selling Up is buying Down."""
    found = {(REAL, TOOK): Sum(), (REAL, WAITED): Sum()}
    for t in tape.trades:
        if tape.start * 1000 <= t.at < tape.end:
            other = ONE - t.price
            found[REAL, WAITED].add(t.price, t.size, 0.0, t.token == tape.won, True)
            found[REAL, TOOK].add(other, t.size, fee(t.size, other, rate), t.token != tape.won, False)
    return found


def hour(path: str, span: tuple[int, int], markets: dict, rate: float) -> list[list]:
    folder = Path(path).parent
    starts = [v["start"] for v in markets.values()]
    bitcoin = Bitcoin.read(folder.parent.parent / "binance" / f"BTCUSDT-aggTrades-{folder.name}.zip", (min(starts) - 700) * 1000, (max(starts) + 300) * 1000)
    found = []
    for tape in tapes(Path(path), [span], dict(markets)):
        players = {key: Player(key[1], make(), SLOW, rate, first) for key, (make, first) in WAYS.items()}
        players[PAPER] = Player(PAPER[1], Paper(bitcoin, tape.start), SLOW, rate)
        Engine(tape, list(players.values())).run()
        sums = real(tape, rate)
        for key, p in players.items():
            sums[key] = Sum()
            for f in p.fills:
                sums[key].add(f.price, f.shares, f.fee, f.token == tape.won, f.waited)
        found += [[tape.start, *key, name, *(round(x, 5) for x in line)] for key, s in sums.items() for name, line in s.parts.items()]
    return found


def run(folder: Path, options: dict) -> list[list]:
    path, rate = folder / "BTC_clob.jsonl.gz", fees.rate(date.fromisoformat(folder.name))
    markets = json.loads((folder / "markets.json").read_text(encoding="utf-8"))
    each = json.loads((folder / "each.json").read_text(encoding="utf-8"))
    good = {r["market"] for r in each if not r["fails_from_whole"]}
    wanted = [int(h) for h in options["hours"].split(",")] if "hours" in options else range(24)
    jobs = []
    for h, span in enumerate(hours(path)):
        mine = {k: v for k, v in markets.items() if k in good and v["start"] // 3600 % 24 == h}
        if h in wanted and mine:
            jobs.append((str(path), span, mine, rate))
    with ProcessPoolExecutor(int(options.get("workers", 3))) as pool:
        return sorted(line for lines in pool.map(hour, *zip(*jobs)) for line in lines)


# The answers

def judge(low: float, high: float, lost: int) -> str:
    """The rule. A profit with almost no losses to look at is not known: the one that is missing cannot be seen."""
    if high < 0:
        return LOST
    return EARNED if low > 0 and lost >= ENOUGH_LOSSES else UNKNOWN


def sure(lines: list[tuple], days: int, back: float = 0.0) -> dict | None:
    """What it needs and what it had. Each line is (start, purchases, shares, dollars, fee, shares that won, volume). `back` is the highest rebate."""
    shares = sum(x[2] for x in lines)
    if not shares:
        return None
    dollars, paid, won = (sum(x[i] for x in lines) for i in (3, 4, 5))
    by_market: dict[int, float] = {}
    for x in lines:
        by_market[x[0]] = by_market.get(x[0], 0.0) + x[5] - x[3] - x[4]
    by_hour: dict[int, float] = {}
    for start, p in by_market.items():
        by_hour[start // 3600] = by_hour.get(start // 3600, 0.0) + p
    low, high = interval(list(by_hour.values()), days)
    lost, profit = sum(p < 0 for p in by_market.values()), won - dollars - paid
    of_100 = lambda x: x / dollars * 100  # noqa: E731
    return {
        "purchases": int(sum(x[1] for x in lines)), "markets": len(by_market), "markets_that_lost": lost, "shares": shares, "dollars": dollars, "fee": paid,
        "needs": (dollars + paid) / shares * 100, "had": won / shares * 100, "profit": profit,
        "of_100": of_100(profit), "low": of_100(low * days), "high": of_100(high * days), "answer": judge(low, high, lost), "of_100_with_the_highest_rebate": of_100(profit + back),
    }


def rebates(lines: list[tuple], days: list[str], rate: float) -> dict:
    """What who waits would get back of the fee of the others, with the volume of the simulation itself."""
    volume = sum(x[6] for x in lines) / len(days)
    when = date.fromisoformat(days[0])
    back = fees.rebate("maker", when, volume * 30)
    return {"volume_in_30_days": volume * 30, "part": back, "a_day": volume * rate * back, "fee_a_day": sum(x[4] for x in lines) / len(days), "profit_a_day": sum(x[5] - x[3] - x[4] for x in lines) / len(days)}


def answers(by_day: dict[str, list[list]]) -> dict:
    found: dict = {}
    for rate, days in DAYS.items():
        when = date.fromisoformat(days[0])
        lines = [x for d in days for x in by_day[d]]
        found[str(rate)] = {}
        for key in [(REAL, TOOK), (REAL, WAITED), *WAYS, PAPER]:
            mine = [x for x in lines if (x[1], x[2]) == key]
            cut = lambda names: [(x[0], *x[4:]) for x in mine if x[3] in names]  # noqa: B023, E731
            got = cut(PARTS)
            back = sum(x[4] for x in got) * fees.highest("taker", date(2026, 11, 20) if when <= date(2026, 11, 20) else when) + sum(x[6] for x in got) * rate * fees.highest("maker", when)
            found[str(rate)].setdefault(key[0], {})[key[1]] = {
                "over_0.90": sure(got, len(days), back),
                "by_price": {name: sure(cut([name]), len(days)) for name in PARTS},
                "rebates": rebates(cut([LOW, *PARTS]), days, rate),
            }
    return found


def main(arguments: list[str]) -> int:
    names = [a for a in arguments if not a.startswith("--")]
    options = dict(a[2:].split("=") for a in arguments if "=" in a)
    if len(names) == 2 and names[0] == "run":
        folder = ROOT / "data" / "books" / Path(names[1]).name
        lines = run(folder, options)
        (folder / ("sure-part.json" if "hours" in options else "sure.json")).write_text(json.dumps(lines), encoding="utf-8")
        print(folder.name, len(lines), "lines")
        return 0
    if names == ["answers"]:
        by_day = {d: json.loads((ROOT / "data" / "books" / d / "sure.json").read_text(encoding="utf-8")) for d in sum(DAYS.values(), [])}
        text = json.dumps(rounded(answers(by_day)), indent=1)
        print(text if "--save" not in arguments else f"saved in {SAVED.relative_to(ROOT)}")
        if "--save" in arguments:
            SAVED.write_text(text + "\n", encoding="utf-8")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
