"""The controls of the simulator. No case runs until all of them pass, and each one was seen failing.

    python3 scripts/controls.py data/books/2026-11-24 0.05 [--workers=5] [--hours=12,13] [--save]

They are in docs/phase-3-rule.md. What each purchase should cost is worked out
here again, with another reading of the book, and not asked to the simulator.
The fifth check is not in the rule: without it, nobody would see a result that
is upside down.
"""

import gzip
import json
import random
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import simulator
from pair import fee as exact_fee
from rebuild import ONE, Book
from simulator import Engine, Player, Strategy, View
from tape import Tape, hours, tapes

SAVED = Path(__file__).resolve().parent.parent / "results" / "phase-3-controls.json"
SEED = 20261227
IN_EACH = 200  # random purchases of 1 share in each market
SHUFFLES = 10_000
ENOUGH = 2000


# Strategies

class Both(Strategy):
    """Buys the same of Up and Down when the two cost less than 1 dollar, once."""

    done = False

    def see(self, view: View) -> None:
        asks = [view.ask(t) for t in (0, 1)]
        if self.done or None in asks or sum(asks) >= ONE:
            return
        self.done = True
        shares = min(view.size(t, "SELL", asks[t]) for t in (0, 1))
        for t in (0, 1):
            view.buy(t, asks[t], "all", shares=shares)


class Dice(Strategy):
    """Buys 1 share of any side at any time."""

    def __init__(self, seed: str) -> None:
        self.dice = random.Random(seed)
        self.began = 0.0

    def begin(self, view: View) -> None:
        self.began = view.now
        for _ in range(IN_EACH):
            token = self.dice.randrange(2)
            view.later(self.dice.uniform(view.now, view.end - 1000), lambda v, token=token: v.buy(token, ONE - 1, "take", shares=1))


class Limit(Strategy):
    """The same order each 10 seconds, always "wait": at the price of who sells it crosses, at the one of who buys it does not."""

    def __init__(self, crosses: bool) -> None:
        self.crosses = crosses

    def begin(self, view: View) -> None:
        self.again(view)

    def again(self, view: View) -> None:
        price = view.ask(0) if self.crosses else view.bid(0)
        if price:
            view.buy(0, price, "wait", shares=5)
        view.later(view.now + 10_000, self.again)


class Cheater(Strategy):
    """Knows who wins, and each 5 seconds buys all that is for sale of it up to 0.99."""

    def __init__(self, won: int) -> None:
        self.won = won

    def begin(self, view: View) -> None:
        self.again(view)

    def again(self, view: View) -> None:
        view.buy(self.won, 9900, "take", shares=1e9)
        view.later(view.now + 5000, self.again)


# Ways of breaking it, to see that somebody notices

def at_once():
    send = Engine.send

    def broken(self, player, *order):
        real, player.extra_ms = player.extra_ms, 0
        try:
            return send(self, player, *order)
        finally:
            player.extra_ms = real

    return patch.object(Engine, "send", broken)


def nobody_pays():
    return patch.object(simulator, "fee", lambda *_: 0.0)


def no_distance():
    buy = Engine.buy
    return patch.object(Engine, "buy", lambda self, player, order, price, shares: buy(self, player, order, self.real[order.token].bid or price, shares))


def who_waits_pays():
    fill = Engine.fill

    def broken(self, player, order, price, shares, waited):
        fill(self, player, order, price, shares, waited)
        player.fills[-1].fee = simulator.fee(shares, price, player.rate)

    return patch.object(Engine, "fill", broken)


BREAKS = {"nobody pays the fee": nobody_pays, "it buys at the price of who buys": no_distance, "who waits also pays": who_waits_pays}


# First control: a file like the ones of the dataset, made by hand

def planted(folder: Path) -> Tape:
    """Up at 0.52 and Down at 0.50. At the second 100 both are at 0.45 for one second, with 100 shares."""
    start, market = 1_795_500_000, "0x" + "a" * 64
    path = folder / "planted.jsonl.gz"
    rows = []

    def row(at: int, *messages: dict) -> None:
        ms = start * 1000 + at
        raw = json.dumps([{"market": market, "timestamp": str(ms), **m} for m in messages], separators=(",", ":"))
        rows.append({"recv_ts": ms / 1000, "raw": raw})

    side = lambda price, size: [{"price": price, "size": size}]  # noqa: E731
    row(1000, *({"event_type": "book", "asset_id": t, "bids": side("0.40", "500"), "asks": side(ask, "500")} for t, ask in (("up", "0.52"), ("down", "0.50"))))
    for at, size in ((100_000, "100"), (101_000, "0")):
        row(at, {"event_type": "price_change", "price_changes": [{"asset_id": t, "side": "SELL", "price": "0.45", "size": size} for t in ("up", "down")]})
    path.write_bytes(gzip.compress("".join(json.dumps(r) + "\n" for r in rows).encode()))
    return next(tapes(path, [(0, path.stat().st_size)], {market: {"start": start, "tokens": ["up", "down"], "won": 0}}))


def arbitrage(tape: Tape) -> dict:
    found = {}
    for extra in (0, 1000):
        player = Player("both", Both(), extra, rate=0, taker_ms=0)
        Engine(tape, [player]).run()
        found[f"{extra} ms"] = round(player.result(tape.won)["profit"], 6)
    return {"passes": found == {"0 ms": 10.0, "1000 ms": 0.0}, "found": found}


# The others: the markets of a real day

def prices(tape: Tape, times: list[float]) -> list[tuple]:
    """The best prices of both tokens at some times, with another reading of the tape."""
    books, found, i = [Book(), Book()], [], 0
    messages = sorted(tape.messages, key=lambda m: m.at)
    for now in times:
        while i < len(messages) and messages[i].at <= now:
            m = messages[i]
            if m.picture is not None:
                books[m.token].replace(m.picture)
            for token, side, price, size in m.changes:
                books[token].change(side, price, size)
            i += 1
        found.append(tuple((b.bid, b.ask) for b in books))
    return found


def middle(bid: int | None, ask: int | None) -> float:
    """At the end nobody sells the one that wins, and nobody buys the other. That is 1 and 0, and not a missing price."""
    return ((bid or 0) + (ONE if ask is None else ask)) / 2 / ONE


def dice(tape: Tape, player: Player, rate: float) -> list[float]:
    """[purchases, what it lost, fee that it should pay, distance that it should pay]

    A purchase without a middle price is left out. It happens when the market is
    decided: nobody sells one side, and nobody buys the other, so both are out.
    """
    fills = [f for f in player.fills if f.middle is not None]
    out = [0, 0.0, 0.0, 0.0]
    for f, best in zip(fills, prices(tape, [f.at for f in fills])):
        bid, ask = best[f.token]
        if bid is None or ask is None:
            continue
        out[0] += f.shares
        out[1] += f.shares * f.price / ONE + f.fee - (f.shares if f.token == tape.won else 0)
        out[2] += float(exact_fee(Decimal(str(f.shares)), Decimal(ask) / ONE, Decimal(str(rate))))
        out[3] += f.shares * (ask - bid) / 2 / ONE
    return out


def limits(players: list[Player], rate: float) -> list[int]:
    """[took, took with the exact fee, waited, waited and paid nothing]"""
    out = [0, 0, 0, 0]
    for f in (f for p in players for f in p.fills):
        due = 0 if f.waited else float(exact_fee(Decimal(str(f.shares)), Decimal(f.price) / ONE, Decimal(str(rate))))
        out[2 * f.waited] += 1
        out[2 * f.waited + 1] += abs(f.fee - due) < 1.5e-5
    return out


def one(tape: Tape, rate: float) -> dict:
    """All the controls of a market, right and broken."""
    result = {"market": tape.market, "hour": tape.start // 3600 % 24}
    for name, broken in {"": nullcontext, **BREAKS}.items():
        players = {
            "dice": Player("dice", Dice(f"{SEED}:{tape.market}"), 0, rate),
            "crosses": Player("crosses", Limit(True), 0, rate),
            "waits": Player("waits", Limit(False), 0, rate),
        }
        if not name:
            players["cheater"] = Player("cheater", Cheater(tape.won), 0, rate)
        with broken():
            Engine(tape, list(players.values())).run()
        found = {"dice": dice(tape, players["dice"], rate), "limits": limits([players["crosses"], players["waits"]], rate)}
        if not name:
            p = players["cheater"]
            found["cheater"] = {"fills": len(p.fills), "right": sum(f.token == tape.won for f in p.fills), "profit": p.result(tape.won)["profit"], "upside_down": p.result(1 - tape.won)["profit"]}
            found["last"] = middle(*prices(tape, [tape.end - 1000])[0][tape.won])
            result["began_ms"] = players["dice"].strategy.began - tape.start * 1000
        result[name] = found
    return result


def hour(path: str, span: tuple[int, int], markets: dict, rate: float) -> list[dict]:
    return [one(tape, rate) for tape in tapes(Path(path), [span], dict(markets))]


# The answers

def interval(by_hour: list[list[float]]) -> tuple[float, float]:
    """The 95% of (what it lost - what it should pay) in each purchase, shuffling whole hours."""
    shuffle = random.Random(SEED)
    found = []
    for _ in range(SHUFFLES):
        some = shuffle.choices(by_hour, k=len(by_hour))
        found.append(sum(h[1] - h[2] - h[3] for h in some) / sum(h[0] for h in some))
    found.sort()
    return found[int(SHUFFLES * 0.025)], found[int(SHUFFLES * 0.975)]


def judge_dice(results: list[dict], name: str) -> dict:
    by_hour = defaultdict(lambda: [0, 0.0, 0.0, 0.0])
    for r in results:
        by_hour[r["hour"]] = [a + b for a, b in zip(by_hour[r["hour"]], r[name]["dice"])]
    total = [sum(h[i] for h in by_hour.values()) for i in range(4)]
    low, high = interval(list(by_hour.values()))
    return {
        "passes": total[0] >= ENOUGH and low <= 0 <= high,
        "purchases": round(total[0]),
        "lost": round(total[1], 2),
        "fee": round(total[2], 2),
        "distance": round(total[3], 2),
        "left_over_in_each": round((total[1] - total[2] - total[3]) / total[0], 5),
        "interval": [round(low, 5), round(high, 5)],
    }


def judge_limits(results: list[dict], name: str) -> dict:
    took, exact, waited, free = (sum(r[name]["limits"][i] for r in results) for i in range(4))
    return {"passes": min(took, waited) >= 100 and took == exact and waited == free, "took": took, "paid_exactly": exact, "waited": waited, "paid_nothing": free}


def judge_cheater(results: list[dict], profit: str) -> dict:
    c = [r[""]["cheater"] for r in results if r[""]["cheater"]["fills"]]
    fills, right = sum(x["fills"] for x in c), sum(x["right"] for x in c)
    return {"passes": bool(c) and fills == right and min(x[profit] for x in c) > 0, "trades": fills, "right": right, "markets": len(c), "worst_market": round(min(x[profit] for x in c), 2), "profit": round(sum(x[profit] for x in c), 2)}


def judge_last(results: list[dict], upside_down: bool) -> dict:
    last = [r[""]["last"] for r in results]
    agree = sum((x < 0.5) if upside_down else (x > 0.5) for x in last)
    return {"passes": agree >= 0.95 * len(last), "markets": len(last), "agree": agree}


def main(arguments: list[str]) -> int:
    names = [a for a in arguments if not a.startswith("--")]
    options = dict(a[2:].split("=") for a in arguments if "=" in a)
    if len(names) != 2:
        print(__doc__)
        return 2
    folder, rate = Path(names[0]), float(names[1])
    path = folder / "BTC_clob.jsonl.gz"
    markets = json.loads((folder / "markets.json").read_text(encoding="utf-8"))
    each = json.loads((folder / "each.json").read_text(encoding="utf-8"))
    good = {r["market"]: r["whole_after_ms"] for r in each if not r["fails_from_whole"]}
    wanted = [int(h) for h in options["hours"].split(",")] if "hours" in options else range(24)
    jobs = []
    for h, span in enumerate(hours(path)):
        mine = {k: v for k, v in markets.items() if k in good and v["start"] // 3600 % 24 == h}
        if h in wanted and mine:
            jobs.append((str(path), span, mine, rate))
    with ProcessPoolExecutor(int(options.get("workers", 5))) as pool:
        results = [r for part in pool.map(hour, *zip(*jobs)) for r in part]
    with tempfile.TemporaryDirectory() as temporary:
        tape = planted(Path(temporary))
        right = arbitrage(tape)
        with at_once():
            broken = arbitrage(tape)
    fees, bids, waits = BREAKS
    controls = {
        "a planted arbitrage": {"right": right, "broken": {"the order arrives at once": broken}},
        "random purchases": {"right": judge_dice(results, ""), "broken": {n: judge_dice(results, n) for n in (fees, bids)}},
        "the same limit order": {"right": judge_limits(results, ""), "broken": {n: judge_limits(results, n) for n in (fees, waits)}},
        "a cheater": {"right": judge_cheater(results, "profit"), "broken": {"it pays the one that lost": judge_cheater(results, "upside_down")}},
        "the last price agrees with the result": {"right": judge_last(results, False), "broken": {"the result is upside down": judge_last(results, True)}},
    }
    answer = {
        "day": folder.name,
        "rate": rate,
        "markets": len(results),
        "begin_when_whole": sum(abs(r["began_ms"] - max(0, good[r["market"]])) < 500 for r in results),
        "all_pass": all(c["right"]["passes"] for c in controls.values()),
        "all_seen_failing": all(not b["passes"] for c in controls.values() for b in c["broken"].values()),
        "controls": controls,
    }
    print(json.dumps(answer, indent=1))
    if "--save" in arguments:
        SAVED.write_text(json.dumps(answer, indent=1) + "\n", encoding="utf-8")
    return 0 if answer["all_pass"] and answer["all_seen_failing"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
