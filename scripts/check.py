"""The arithmetic of each card, with no past data. Phase 1.

    python3 scripts/check.py            every card
    python3 scripts/check.py ID         only one
    python3 scripts/check.py --save     also write results/phase-1.json

The rule that decides the answer is in docs/phase-1-rule.md. It was written
first. Numbers come from the approved cards, and from inputs/ for what a card
only has in its notes and for the ranges of what the post leaves out.
"""

import json
import math
import sys
import tomllib
from decimal import Decimal
from pathlib import Path

from cards import CARDS, ROOT, missing, problems
from pair import pair

INPUTS = ROOT / "inputs"
SAVED = ROOT / "results" / "phase-1.json"
HALF = 0.5
DIFFERENT = 0.05
MARKETS_A_DAY = {"5m": 288, "15m": 96}

NO = "Does not survive"
YES = "Passes the arithmetic"
UNKNOWN = "Cannot be checked yet"


def answer(kept: tuple[float, float] | None) -> str:
    """The rule. `kept` is the worst and the best part of the claim that is left."""
    if kept is None:
        return UNKNOWN
    worst, best = min(kept), max(kept)
    return NO if best < HALF else YES if worst >= HALF else UNKNOWN


def differ(said: float, calculated: float) -> bool:
    return abs(calculated - said) > DIFFERENT * abs(said)


def fee_a_share(price: float, rate: float) -> float:
    return rate * price * (1 - price)


def break_even(price: float, rate: float) -> float:
    """How often a share bought at `price` has to win, if it waits for the result."""
    return price + fee_a_share(price, rate)


def wins_for_a_loss(price: float, rate: float) -> float:
    """How many wins pay for one loss of the same size."""
    cost = break_even(price, rate)
    return cost / (1 - cost)


def growth(leverage: float, move: float, fee: float, slippage: float) -> float:
    """What the whole balance is multiplied by. All in % of the price, and two sides."""
    return 1 + leverage * (move - 2 * fee - 2 * slippage) / 100


class Case:
    """What came out of one card."""

    def __init__(self) -> None:
        self.kept: tuple[float, float] | None = None
        self.rows: list[dict] = []
        self.conflicts: list[dict] = []

    def row(self, group: str, what: str, value: float | list[float], unit: str) -> None:
        clean = [round(v, 4) for v in value] if isinstance(value, (list, tuple)) else round(value, 4)
        self.rows.append({"group": group, "what": what, "value": clean, "unit": unit})

    def compare(self, what: str, said: float, calculated: float, unit: str) -> None:
        if differ(said, calculated):
            self.conflicts.append({"what": what, "said": said, "calculated": round(calculated, 4), "unit": unit})


def value(card: dict, name: str):
    return card.get(name, {}).get("value")


def two_sided(card: dict, post: dict, ranges: dict) -> Case:
    case = Case()
    shares, up, down = (Decimal(str(value(card, n))) for n in ("size", "price", "second_price"))
    claim, rates = value(card, "claimed_profit"), ranges["rate"]
    left = [pair(shares, up, down, Decimal(str(rate))) for rate in rates]
    case.kept = tuple(float(r["left"]) / claim for r in left)
    case.row("After fees", "profit before the fee", float(left[0]["before"]), "USD")
    for rate, r in zip(rates, left):
        case.row("After fees", f"fee with the rate of {rate}", float(r["fee"]), "USD")
        case.row("After fees", f"what is left with the rate of {rate}", float(r["left"]), "USD")
    case.row("Break-even", "the two prices have to add up to less than", [float(1 - r["fee"] / shares) for r in left], "USD")
    if "claimed_fee" in post:
        case.compare("the fee", post["claimed_fee"], float(left[0]["fee"]), "USD")
    if "failed" in post:
        ratio = post["closed"] / post["failed"]
        case.row("What the claim asks for", "profit in each closed pair, for the total of 6 hours", post["claimed_in_6_hours"] / post["closed"], "USD")
        case.row("One bad in every N", "one fails in every", (post["closed"] + post["failed"]) / post["failed"], "pairs")
        case.row("One bad in every N", "all the profit goes if each failed one loses", [float(r["left"]) * ratio for r in left], "USD")
        case.row("One bad in every N", "that is, for each share", [float(r["left"] / shares) * ratio * 100 for r in left], "cents")
    return case


def leveraged(card: dict, post: dict, ranges: dict) -> Case:
    case = Case()
    times, capital, trades = value(card, "leverage"), value(card, "capital"), value(card, "trades")
    target, stop, claim = value(card, "target"), value(card, "stop"), value(card, "claimed_profit")
    fees, slips = ranges["fee_pct"], ranges["slippage_pct"]
    ends = {"cheapest": (min(fees), min(slips)), "most expensive": (max(fees), max(slips))}
    kept, needed, typical, after = [], [], [], []
    for name, (fee, slip) in ends.items():
        win, loss = growth(times, target, fee, slip), growth(times, -stop, fee, slip)
        final = capital * win**trades
        kept.append((final - capital) / claim)
        after.append(final * loss)
        cost = 2 * fee + 2 * slip
        needed.append(100 * (stop + cost) / (target + stop))
        typical.append(100 * -math.log(loss) / (math.log(win) - math.log(loss)))
        case.row("After fees", f"final balance, {name}", final, "USD")
        case.row("One bad in every N", f"one loss takes this part of the balance, {name}", 100 * (1 - loss), "%")
    case.kept = tuple(kept)
    case.row("One bad in every N", "balance after the next signal, which lost", after, "USD")
    fee, slip = ends["most expensive"]
    win, loss = growth(times, target, fee, slip), growth(times, -stop, fee, slip)
    for bad in (1, 2, 4, 6):
        case.row("One bad in every N", f"final balance if {bad} of the {trades} had lost, most expensive", capital * win ** (trades - bad) * loss**bad, "USD")
    case.row("Break-even", "has to be right, if every trade had the same size", needed, "% of the times")
    case.row("Break-even", "has to be right, for the balance not to shrink when it goes all in", typical, "% of the times")
    for right in (40, 50, 60, 70, 80):
        case.row("The streak", f"{trades} in a row, if it is right {right}% of the times: one in", 1 / (right / 100) ** trades, "tries")
    if "final" in post:
        step = (post["final"] / capital) ** (1 / trades)
        path = [capital * step**i for i in range(trades + 1)]
        known = post["balances"]
        for i, said in enumerate(known):
            case.compare(f"balance after trade {i}", said, path[i], "USD")
        case.compare("profit of the first five", post["first_five"], path[5] - path[0], "USD")
        case.compare("profit of the last five", post["last_five"], path[-1] - path[-6], "USD")
        moved = 2 * times * sum(path[:-1])
        case.row("After fees", "fee that its own total gives", 100 * post["claimed_fees"] / moved, "% of each side")
        size = post["example_coins"] * post["example_price"]
        case.row("After fees", "fee that its example gives", 100 * (size * target / 100 - post["example_profit"]) / (2 * size), "% of each side")
        low, high = (moved * f / 100 for f in (min(fees), max(fees)))
        if not low <= post["claimed_fees"] <= high:
            nearest = low if post["claimed_fees"] < low else high
            case.compare("the fees", post["claimed_fees"], nearest, "USD")
    return case


def directional(card: dict, post: dict, ranges: dict) -> Case:
    case = Case()
    prices = value(card, "price") or ranges["price"]
    prices = prices if isinstance(prices, list) else [prices]
    rates, claim = ranges["rate"], value(card, "claimed_profit")
    for price in dict.fromkeys((prices[0], (prices[0] + prices[-1]) / 2, prices[-1])):
        at = f"at {round(price, 4)}"
        case.row("Break-even", f"has to be right, {at}", [100 * break_even(price, r) for r in rates], "% of the times")
        case.row("One bad in every N", f"wins that pay for one loss, {at}", [wins_for_a_loss(price, r) for r in rates], "wins")
    right, size, trades = (value(card, n) for n in ("win_rate", "size", "trades"))
    if all(isinstance(v, (int, float)) for v in (right, size, trades)):
        profits = [trades * size * (right / 100 / break_even(p, r) - 1) for p in prices for r in rates]
        case.kept = (min(profits) / claim, max(profits) / claim)
        case.row("After fees", "profit", [min(profits), max(profits)], "USD")
    if "example_cost" in post:
        cost, gain = post["example_cost"], post["example_profit"]
        case.compare("the profit of its example", gain, cost / prices[0] - cost, "USD")
        case.row("One bad in every N", "days of the claimed profit that one loss of the size of its example takes", cost / claim, "days")
        case.row("What the claim asks for", "trades like its example in each day, with no loss", claim / gain, "trades")
        sure = claim * (1 - post["cheap_profit_pct"] / 100)
        case.row("What the claim asks for", "profit of each day that comes from 0.99 or more", sure, "USD")
        case.row("What the claim asks for", "money that goes through 0.99 or more in each day, with no loss",
                 [sure * p / (1 - break_even(p, r)) for p, r in ((prices[0], min(rates)), (prices[-1], max(rates)))], "USD")
        for r in rates[1:]:
            case.row("After fees", f"part of a win at {prices[0]} that a fee of {r} takes", 100 * fee_a_share(prices[0], r) / (1 - prices[0]), "%")
    if "days_at_most" in post:
        most = post["days_at_most"] * MARKETS_A_DAY["5m"]
        case.row("What the claim asks for", "bets at most, one in each market", most, "bets")
        case.row("What the claim asks for", "profit in each bet at least, with 100 USD fixed", claim / most, "% of the bet")
        start = value(card, "capital")
        case.row("What the claim asks for", "profit in each bet at least, with 3% of the balance", 100 * math.log(1 + claim / start) / (0.03 * most), "% of the bet, about")
        case.row("Real money", "profit of its best days, on its budget", 100 * post["live_profit"] / post["live_budget"], "%")
        filled = value(card, "fill_rate") / 100
        for lost in (60, 70, 80):
            case.row("Real money", f"right in the filled ones, if the signal is right 60% and the missed ones {lost}%", 100 * (0.60 - (1 - filled) * lost / 100) / filled, "% of the times")
    return case


def market_maker(card: dict, post: dict, ranges: dict) -> Case:
    case = Case()
    claim, size = value(card, "claimed_profit"), value(card, "size")
    case.row("After fees", "fee, because it waits in the queue", 0, "USD")
    if "coins" in post:
        markets = post["coins"] * MARKETS_A_DAY["5m"]
        case.row("What the claim asks for", "markets in each day", markets, "markets")
        case.row("What the claim asks for", "profit in each market", claim / markets, "USD")
        for pct in (0.5, 1, 3):
            case.row("What the claim asks for", f"trades of {size} USD in each day, if each one leaves {pct}%", claim / (size * pct / 100), "trades")
        case.row("Break-even", f"has to be right, at {post['high_price']}", 100 * break_even(post["high_price"], 0), "% of the times")
        case.row("One bad in every N", f"wins that pay for one loss, at {post['high_price']}", wins_for_a_loss(post["high_price"], 0), "wins")
        case.row("Its own numbers", f"what a win at {post['high_price']} pays", 100 * (1 / post["high_price"] - 1), "%")
        case.row("Its own numbers", f"price where a win pays {post['high_return_pct'][0]} to {post['high_return_pct'][1]}%", [1 / (1 + pct / 100) for pct in post["high_return_pct"]], "USD")
        case.row("Its own numbers", f"price where a win pays {post['low_pays_times'][0]} to {post['low_pays_times'][1]} times", [1 / t for t in post["low_pays_times"]], "USD")
    if "trading" in post:
        rebates, days, volume = value(card, "rebates"), post["days"], post["volume"]
        parts = post["trading"] + rebates - post["fees"] - post["open_positions"]
        alone = parts - rebates
        case.kept = (alone / claim, parts / claim)
        case.row("After fees", "profit without the rebates", alone, "USD")
        case.row("After fees", "that is, in each day", alone / days, "USD")
        case.row("After fees", "part of the profit that is rebates", 100 * rebates / claim, "%")
        trades = volume / size
        case.row("What the claim asks for", "profit in each trade, with rebates and without", [100 * parts / trades, 100 * alone / trades], "cents")
        case.row("What the claim asks for", "trades in each day, from its volume", trades / days, "trades")
        shares = [volume / p for p in ranges["average_price"]]
        case.row("A little worse", "what is left without rebates, if each share costs 0.1 cents more", [alone - s * 0.001 for s in shares], "USD")
        case.row("A little worse", "the profit without rebates goes if each share costs this much more", [100 * alone / s for s in shares], "cents")
        case.compare("the total", claim, parts, "USD")
        case.compare("the profit of each day", post["claimed_a_day"], claim / days, "USD")
        case.compare("what the prices won and lost", post["trading"], post["won_from_40"] - post["lost_under_40"], "USD")
        case.compare("the profit of each market", post["per_market_pct"], 100 * claim / volume, "% of what it buys")
    return case


KINDS = {"two_sided": two_sided, "leveraged": leveraged, "directional": directional, "market_maker": market_maker}


def check(card: dict, inputs: dict) -> dict:
    if problems(card) or card["status"] != "approved":
        raise ValueError(f"{card.get('id')}: only an approved card, with no problems, can be checked")
    ranges = {name: r["range"] for name, r in inputs.get("assumed", {}).items()}
    case = KINDS[card["kind"]](card, inputs.get("post", {}), ranges)
    covered = {"price": "price", "rate": "dates", "fee_pct": "execution"}
    known = {covered[name] for name in ranges if name in covered}
    found = answer(case.kept)
    return {
        "id": card["id"],
        "title": card["title"],
        "answer": found,
        "kept": [round(k, 4) for k in sorted(case.kept)] if case.kept else None,
        "missing": [n for n in missing(card)[0] if n not in known] if found == UNKNOWN else [],
        "assumed": {name: f"{r['range'][0]} to {r['range'][1]}. {r['why']}" for name, r in inputs.get("assumed", {}).items()},
        "rows": case.rows,
        "conflicts": case.conflicts,
    }


def load(name: str) -> tuple[dict, dict]:
    return tuple(tomllib.loads((folder / f"{name}.toml").read_text(encoding="utf-8")) for folder in (CARDS, INPUTS))


def number(v: float) -> str:
    return f"{v:,.0f}" if abs(v) >= 1000 else f"{v:.2f}" if abs(v) >= 1 else f"{v:.3g}"


def show(r: dict) -> None:
    kept = " to ".join(f"{100 * k:.0f}%" for k in dict.fromkeys(r["kept"])) if r["kept"] else ""
    print(f"\n{'=' * 78}\n{r['title']}\n  {r['answer'].upper()}" + (f": keeps {kept} of the claim" if kept else ""))
    if r["missing"]:
        print(f"  Missing: {', '.join(r['missing'])}")
    group = None
    order = list(dict.fromkeys(row["group"] for row in r["rows"]))
    for row in sorted(r["rows"], key=lambda row: order.index(row["group"])):
        if row["group"] != group:
            group = row["group"]
            print(f"  {group}")
        v = row["value"]
        text = " to ".join(dict.fromkeys(map(number, v))) if isinstance(v, list) else number(v)
        print(f"    {row['what']}: {text} {row['unit']}")
    for c in r["conflicts"]:
        print(f"  CONTRADICTION in {c['what']}: it says {number(c['said'])}, and its numbers give {number(c['calculated'])} {c['unit']}")
    for name, why in r["assumed"].items():
        print(f"  Assumed {name}: {why}")


def main(arguments: list[str]) -> int:
    names = [a for a in arguments if not a.startswith("--")]
    results = [check(*load(name)) for name in names or sorted(p.stem for p in CARDS.glob("*.toml"))]
    for r in results:
        show(r)
    if "--save" in arguments and not names:
        SAVED.parent.mkdir(exist_ok=True)
        SAVED.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nSaved in {SAVED.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
