"""Every purchase of the cases at 99 cents and on paper, one line for each market.

    python3 scripts/bets.py run data/books/2026-12-11 0.05 [--workers=4]
    python3 scripts/bets.py answers [--save]

It explains the numbers of cases.py, and does not change any answer: it was written
after seeing them. `run` writes bets.json next to the day. `answers` joins the days
in results/phase-3-bets.json.
"""

import json
import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from cases import DAYS, ROOT, Bitcoin, rounded, ways
from simulator import MOVES, Engine, Player
from tape import hours, tapes

SAVED = ROOT / "results" / "phase-3-bets.json"
ALMOST, PAPER = "2,500 at 99 cents", "10,000 on paper"
QUEUES = {("810 a day", "best queue"), ("541 a day", "1 cents under, best queue")}
BEST = 5
LEFT_OUT = ["2026-09-15", "2026-09-16"]  # days that are not enough


def wanted(case: str, way: str) -> tuple[int, ...]:
    """The extra delays that are listed for each way."""
    if case == PAPER:
        return 0, 250, 500
    return (100,) if case == ALMOST or (case, way) in QUEUES else ()


def hour(day: str, span: tuple[int, int], markets: dict, rate: float) -> list[list]:
    starts = [v["start"] for v in markets.values()]
    bitcoin = Bitcoin.read(ROOT / "data" / "binance" / f"BTCUSDT-aggTrades-{day}.zip", (min(starts) - 700) * 1000, (max(starts) + 300) * 1000)
    found = []
    for tape in tapes(ROOT / "data" / "books" / day / "BTC_clob.jsonl.gz", [span], dict(markets)):
        players = {(c, w, d): Player(w, make(), d, rate, first) for (c, w), (make, first) in ways(bitcoin, tape.start).items() for d in wanted(c, w)}
        Engine(tape, list(players.values())).run()
        for (case, way, delay), p in players.items():
            r = p.result(tape.won)
            if (case, way) in QUEUES:
                waited = [f for f in p.fills if f.waited]
                found.append([day, tape.start, case, way, delay, len(waited), sum(len(f.moves) == len(MOVES) for f in waited)])
            elif r["orders"]:
                fills = [[round(f.at - (tape.start + 300) * 1000), f.token == tape.won, f.price, round(f.shares, 2)] for f in p.fills[:400]]
                found.append([day, tape.start, case, way, delay, r["orders"], round(r["cost"], 2), round(r["profit"], 4), fills])
    return found


def run(folder: Path, rate: float, workers: int) -> list[list]:
    markets = json.loads((folder / "markets.json").read_text(encoding="utf-8"))
    each = json.loads((folder / "each.json").read_text(encoding="utf-8"))
    good = {r["market"] for r in each if not r["fails_from_whole"]}
    jobs = []
    for h, span in enumerate(hours(folder / "BTC_clob.jsonl.gz")):
        mine = {k: v for k, v in markets.items() if k in good and v["start"] // 3600 % 24 == h}
        if mine:
            jobs.append((folder.name, span, mine, rate))
    with ProcessPoolExecutor(workers) as pool:
        return [line for lines in pool.map(hour, *zip(*jobs)) for line in lines]


# The two questions

def most_lost(bets: int, lost: int) -> float:
    """The highest part of bets that could be lost in the long run and still show so few losses, with 95%."""
    def chance(p: float) -> float:
        term = total = (1 - p) ** bets
        for k in range(lost):
            term *= (bets - k) / (k + 1) * p / (1 - p)
            total += term
        return total

    low, high = 0.0, 1 - 1e-9
    if lost >= bets:
        return 1.0
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if chance(middle) > 0.05 else (low, middle)
    return high


def losses(bets: list[tuple[float, float, float]]) -> dict:
    """If the losses that were seen are enough to know that it earns. Each bet is what it cost with its fee, its shares and its profit."""
    lost = sum(profit < 0 for _, _, profit in bets)
    can_lose = 1 - sum(cost for cost, _, _ in bets) / sum(shares for _, shares, _ in bets)
    most = most_lost(len(bets), lost)
    return {"bets": len(bets), "lost": lost, "profit": sum(p for *_, p in bets), "can_lose": can_lose, "could_be_losing": most, "known_to_earn": most < can_lose}


def lucky(profits: list[float]) -> dict:
    """What is left without the best purchases."""
    best = sorted(profits, reverse=True)
    return {"filled": len(best), "won": sum(p > 0 for p in best), "profit": sum(best), f"without_best_{BEST}": sum(best[BEST:])}


def answers(lines: list[list], late: list[float]) -> dict:
    found: dict = {"begins_late_s": {"median": median(late), "worst": max(late)}, "moves_measured": {}, ALMOST: {}, PAPER: {}}
    for case, way in sorted(QUEUES):
        mine = [x for x in lines if (x[2], x[3]) == (case, way)]
        found["moves_measured"][case] = sum(x[6] for x in mine) / max(1, sum(x[5] for x in mine))
    bought = [x for x in lines if len(x) == 9 and x[6] > 0]
    for way in dict.fromkeys(x[3] for x in bought if x[2] == ALMOST):
        found[ALMOST][way] = losses([(sum(f[1] * f[3] for f in x[8]) - x[7], sum(f[3] for f in x[8]), x[7]) for x in bought if x[3] == way])
    on_paper = {d: {(x[0], x[1]): x for x in bought if x[2] == PAPER and x[4] == d} for d in wanted(PAPER, "")}
    sent = {d: sum(x[2] == PAPER and x[4] == d for x in lines) for d in on_paper}
    for d, mine in on_paper.items():
        missed = [x[7] > 0 for k, x in on_paper[0].items() if k not in mine]
        paid = sum(x[6] for x in mine.values()) / sum(f[3] for x in mine.values() for f in x[8])
        found[PAPER][str(d)] = {"sent": sent[d], **lucky([x[7] for x in mine.values()]), "mean_price": paid, "missed": len(missed), "missed_that_won": sum(missed)}
    return found


def quality(day: str) -> dict:
    """How good the recording of a day is, and how often Up plus Down cost less than 1. From day.json, that rebuild.py writes."""
    x = json.loads((ROOT / "data" / "books" / day / "day.json").read_text(encoding="utf-8"))
    before, after = x["cheap_pairs_before_fee"], x["cheap_pairs_after_fee"]
    return {"good": x["good_from_whole"], "markets": x["markets"], "cheap_before_fee": before["times"], "cheap_after_fee": after["times"], "cheap_seconds": before["seconds"]}


def main(arguments: list[str]) -> int:
    names = [a for a in arguments if not a.startswith("--")]
    options = dict(a[2:].split("=") for a in arguments if "=" in a)
    if len(names) == 3 and names[0] == "run":
        folder = ROOT / "data" / "books" / Path(names[1]).name
        lines = run(folder, float(names[2]), int(options.get("workers", 4)))
        (folder / "bets.json").write_text(json.dumps(lines), encoding="utf-8")
        print(folder.name, len(lines), "lines")
        return 0
    if names == ["answers"]:
        read: Callable = lambda day, name: json.loads((ROOT / "data" / "books" / day / name).read_text(encoding="utf-8"))  # noqa: E731
        found = {}
        for key, days in {**{str(rate): days for rate, days in DAYS.items()}, "all": sum(DAYS.values(), [])}.items():
            late = [x["whole_after_ms"] / 1000 for d in days for x in read(d, "each.json") if not x["fails_from_whole"]]
            found[key] = answers([x for d in days for x in read(d, "bets.json")], late)
        found["days"] = {day: quality(day) for day in sorted(LEFT_OUT + sum(DAYS.values(), []))}
        text = json.dumps(rounded(found), indent=1)
        print(text if "--save" not in arguments else f"saved in {SAVED.relative_to(ROOT)}")
        if "--save" in arguments:
            SAVED.write_text(text + "\n", encoding="utf-8")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
