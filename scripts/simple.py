"""The simple options, the size of the sample and what each case left out.

    python3 scripts/simple.py run data/books/2026-12-11 0.05 [--workers=3] [--hours=12]
    python3 scripts/simple.py answers [--save]

The rule is in docs/more-traps-rule.md, written before. `run` leaves simple.json next
to the day, with one line for each market. `answers` joins the days in
results/phase-3-simple.json.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from cases import CENT, DAYS, FEW, ROOT, Almost, Follow, Ladder, interval, rounded
from simulator import ONE, Engine, Player, Strategy, View
from tape import hours, tapes

SAVED = ROOT / "results" / "phase-3-simple.json"
SLOW, WAITS = 500, (0, 100, 500)
BEST = 3
MIDDLE, END = "in the middle", "30 s before the end"
FAVORITE = {MIDDLE: 150, END: 270}
WHEN = {"810 a day": MIDDLE, "541 a day": MIDDLE, "10,000 on paper": MIDDLE, "2,500 at 99 cents": END}
PAPER = "10,000 on paper"
# The way of each case that earns most with 500 ms, as in the report
BEST_WAY = {
    "810 a day": ("best queue", Ladder),
    "541 a day": ("2 cents under, best queue", lambda: Follow(2)),
    "2,500 at 99 cents": ("60 s, 1000 dollars, best queue", lambda: Almost(60, 1000, False)),
}


class Favorite(Strategy):
    """Buys the side that is worth more, once, without thinking."""

    def __init__(self, second: int, dollars: float = 100) -> None:
        self.second, self.dollars = second, dollars

    def begin(self, view: View) -> None:
        view.later(view.end - 300_000 + self.second * 1000, self.choose)

    def choose(self, view: View) -> None:
        bids = [view.bid(t) or 0 for t in (0, 1)]
        if bids[0] == bids[1]:
            return
        token = bids.index(max(bids))
        ask = view.ask(token)
        if ask is not None:
            view.buy(token, min(ask + 2 * CENT, ONE - 10), "take", dollars=self.dollars)


def hour(path: str, span: tuple[int, int], markets: dict, rate: float) -> list[list]:
    found = []
    for tape in tapes(Path(path), [span], dict(markets)):
        players = {("favorite", when, d): Player(when, Favorite(s), d, rate) for when, s in FAVORITE.items() for d in WAITS}
        players |= {(case, way, SLOW): Player(way, make(), SLOW, rate) for case, (way, make) in BEST_WAY.items()}
        Engine(tape, list(players.values())).run()
        for key, p in players.items():
            r = p.result(tape.won)
            found.append([tape.start, *key, r["orders"], len({f.order for f in p.fills}), round(r["cost"], 4), round(r["profit"], 4)])
    return found


def run(folder: Path, rate: float, options: dict) -> list[list]:
    path = folder / "BTC_clob.jsonl.gz"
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

def favorite(lines: list[tuple[int, float, float]], days: int) -> dict:
    """The simple option: (start, cost, profit) of each market. Its interval is of the profit for each 100 dollars."""
    cost, profit = sum(c for _, c, _ in lines), sum(p for *_, p in lines)
    by_hour: dict[int, float] = {}
    for start, _, p in lines:
        by_hour[start // 3600] = by_hour.get(start // 3600, 0.0) + p
    low, high = interval(list(by_hour.values()), days)
    of_100 = lambda x: x / cost * 100 if cost else 0.0  # noqa: E731
    bought = [p for _, c, p in lines if c > 0]
    return {"markets": len(bought), "won": sum(p > 0 for p in bought), "cost": cost, "profit": profit, "of_100": of_100(profit), "low": of_100(low * days), "high": of_100(high * days)}


def beats(of_100: float, simple: dict) -> bool | None:
    """If it earns more than not trading and than the favorite. None is not known."""
    if of_100 <= 0 or of_100 < simple["low"]:
        return False
    return True if of_100 > simple["high"] else None


def compared(found: list[bool | None]) -> str:
    """The answer of all the ways with the two rates."""
    if found and not any(x is not False for x in found):
        return "does not beat them"
    return "beats them" if found and all(x is True for x in found) else "not known"


def sample(profits: list[float]) -> dict:
    """How many operations, and what is left without the best ones."""
    best = sorted(profits, reverse=True)
    total, rest = sum(best), sum(best[BEST:])
    return {"operations": len(best), "profit": total, f"without_best_{BEST}": rest, "small": len(best) < FEW or total > 0 >= rest}


def knew_the_end(days: list[str], cutoff: str | None, live: bool) -> bool:
    """If a language model decides: only a live test, with all its days after the date where its knowledge ends, counts."""
    return not live or cutoff is None or not days or min(days) <= cutoff


def answers(by_day: dict[str, list[list]], bets: dict[str, list[list]], book: dict) -> dict:
    found: dict = {"favorite": {}, "cases": {}}
    for rate, days in DAYS.items():
        lines = [x for d in days for x in by_day[d]]
        found["favorite"][str(rate)] = {when: {str(d): favorite([(x[0], x[6], x[7]) for x in lines if x[1:4] == ["favorite", when, d]], len(days)) for d in WAITS} for when in FAVORITE}
    for case, when in WHEN.items():
        ways, verdicts = {}, []
        for rate in map(str, DAYS):
            simple = found["favorite"][rate][when][str(SLOW)]
            ways[rate] = {}
            for way, x in book[rate]["cases"][case].items():
                x = x["delays"][str(SLOW)]
                value = x["profit"] / x["cost"] * 100 if x["cost"] else 0.0
                verdicts.append(beats(value, simple))
                ways[rate][way] = {"of_100": value, "beats": verdicts[-1]}
        if case == PAPER:
            mine = [x for lines in bets.values() for x in lines if x[2] == PAPER and x[4] == SLOW]
            seen = sum(len({x[0] for x in lines}) for lines in by_day.values())
            rows = [(x[5], int(bool(x[8])), x[6], x[7]) for x in mine]
            way = "the values of its code"
        else:
            mine = [x for lines in by_day.values() for x in lines if x[1] == case]
            seen, way = len(mine), BEST_WAY[case][0]
            rows = [tuple(x[4:8]) for x in mine]
        bought = [r for r in rows if r[2] > 0]
        found["cases"][case] = {
            "favorite": when,
            "by_way": ways,
            "answer": compared(verdicts),
            "way": way,
            "sample": sample([r[3] for r in bought]),
            "left_out": {"markets": seen, "without_an_order": seen - sum(r[0] > 0 for r in rows), "without_a_purchase": seen - len(bought), "orders": sum(r[0] for r in rows), "orders_not_filled": sum(r[0] - r[1] for r in rows)},
        }
    return found


def main(arguments: list[str]) -> int:
    names = [a for a in arguments if not a.startswith("--")]
    options = dict(a[2:].split("=") for a in arguments if "=" in a)
    if len(names) == 3 and names[0] == "run":
        folder = ROOT / "data" / "books" / Path(names[1]).name
        lines = run(folder, float(names[2]), options)
        (folder / ("simple-part.json" if "hours" in options else "simple.json")).write_text(json.dumps(lines), encoding="utf-8")
        print(folder.name, len(lines), "lines")
        return 0
    if names == ["answers"]:
        read = lambda name: {d: json.loads((ROOT / "data" / "books" / d / name).read_text(encoding="utf-8")) for d in sum(DAYS.values(), [])}  # noqa: E731
        book = json.loads((ROOT / "results" / "phase-3.json").read_text(encoding="utf-8"))
        text = json.dumps(rounded(answers(read("simple.json"), read("bets.json"), book)), indent=1)
        print(text if "--save" not in arguments else f"saved in {SAVED.relative_to(ROOT)}")
        if "--save" in arguments:
            SAVED.write_text(text + "\n", encoding="utf-8")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
