"""The public history of the accounts that the posts link. Phase 1.5.

    python3 scripts/history.py --pull    download today's history into data/
    python3 scripts/history.py           calculate with what was downloaded
    python3 scripts/history.py --save    also write results/phase-1.5.json

The rule is in docs/phase-1.5-rule.md, and was written first. It only adds up:
nothing about who is behind an account is read, printed or saved. The addresses
are in private/accounts.json and the days in data/, and neither goes in git.
"""

import json
import sys
import tomllib
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta

from cards import CARDS, ROOT

ACCOUNTS = ROOT / "private" / "accounts.json"
DATA = ROOT / "data" / "history"
SAVED = ROOT / "results" / "phase-1.5.json"
API = "https://data-api.polymarket.com/v2/user-pnl?user={}&interval=max&fidelity=1d"
ENOUGH = 0.95
HALF = 0.5
SHORTEST = 7
DAY = timedelta(days=1)
PARTS = {"profit": "economic_pnl", "income": "wallet_income", "fees": "fees_paid", "volume": "volume_usdc", "trades": "trade_count"}

BACKED = "The history backs the claim"
SOME = "Only in some days"
NOT_BACKED = "The history does not back it"

Days = dict[date, dict[str, float]]


def pull() -> None:
    DATA.mkdir(parents=True, exist_ok=True)

    def one(item: tuple[str, str]) -> None:
        name, wallet = item
        request = urllib.request.Request(API.format(wallet), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=40) as answer:
            points = json.load(answer)["data"]["points"]
        kept = [{"timestamp": p["timestamp"]} | {ours: p[theirs] for ours, theirs in PARTS.items()} for p in points]
        (DATA / f"{name}.json").write_text(json.dumps(kept), encoding="utf-8")
        print(f"{name}: {len(kept)} points")

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one, json.loads(ACCOUNTS.read_text(encoding="utf-8")).items()))


def by_day(points: list[dict]) -> tuple[Days, date | None]:
    """What each day added, and the day that has not finished.

    A point at midnight closes the day before. The first day starts from zero.
    A day is missing if its total, or the one of the day before, is missing.
    """
    days: Days = {}
    unfinished, before, last = None, dict.fromkeys(PARTS, 0.0), None
    for p in sorted(points, key=lambda p: p["timestamp"]):
        when = datetime.fromtimestamp(p["timestamp"], UTC)
        midnight = when.hour == when.minute == when.second == 0
        day = when.date() - DAY if midnight else when.date()
        if p["profit"] is None:
            continue
        if last is None or day == last + DAY:
            days[day] = {k: (p[k] or 0) - before[k] for k in PARTS}
            unfinished = None if midnight else day
        before, last = {k: p[k] or 0 for k in PARTS}, day
    return days, unfinished


def average(values: list[float]) -> float:
    return sum(values) / len(values)


def losing_streak(profits: list[tuple[date, float]]) -> dict:
    """The most losing days in a row. A missing day breaks the streak."""
    best: list[tuple[date, float]] = []
    now: list[tuple[date, float]] = []
    for day, profit in profits:
        if profit >= 0:
            now = []
            continue
        now = [*now, (day, profit)] if now and now[-1][0] == day - DAY else [(day, profit)]
        if len(now) > len(best):
            best = now
    return {"days": len(best), "from": str(best[0][0]) if best else None, "lost": round(-sum(p for _, p in best), 2)}


def biggest_fall(profits: list[tuple[date, float]]) -> dict:
    """From a high of the total to the next low. The total starts at zero."""
    total = high = 0.0
    high_day = profits[0][0] - DAY
    worst = {"lost": 0.0, "days": 0, "from": None, "to": None, "high": 0.0}
    for day, profit in profits:
        total += profit
        if total > high:
            high, high_day = total, day
        if high - total > worst["lost"]:
            worst = {"lost": high - total, "days": (day - high_day).days, "from": str(high_day), "to": str(day), "high": high}
    return worst | {"lost": round(worst["lost"], 2), "high": round(worst["high"], 2)}


def by_month(days: Days) -> list[dict]:
    months: dict[str, list[dict]] = {}
    for day, d in days.items():
        months.setdefault(f"{day:%Y-%m}", []).append(d)
    return [
        {"month": m, "days": len(ds), "winning_days": sum(d["profit"] > 0 for d in ds)}
        | {k: round(sum(d[k] for d in ds), 2) for k in PARTS}
        | {"a_day": round(average([d["profit"] for d in ds]), 2)}
        for m, ds in months.items()
    ]


def one_good_month(days: Days) -> dict:
    """What the average is without the best month. With no profit there is nothing to explain."""
    months = by_month(days)
    if len(months) < 2:
        return {"month": None, "without_it": None, "answer": None}
    best = max(months, key=lambda m: m["profit"])["month"]
    rest = average([d["profit"] for day, d in days.items() if f"{day:%Y-%m}" != best])
    whole = average([d["profit"] for d in days.values()])
    return {"month": best, "without_it": round(rest, 2), "answer": rest < HALF * whole if whole > 0 else None}


def back(days: Days, post: date, claim: float, said_days: int | None) -> dict:
    """The rule. How much of the claim the history gives."""
    known = sorted(day for day in days if day <= post)
    if said_days:
        used = [day for day in known if day > post - said_days * DAY]
    else:
        used = known
    mean = average([days[d]["profit"] for d in used])
    result = {"from": str(used[0]), "to": str(used[-1]), "days": len(used), "a_day": round(mean, 2), "of_the_claim": round(mean / claim, 4)}
    if mean >= ENOUGH * claim:
        return result | {"answer": BACKED, "last_days_that_do": None}
    windows = [n for n in range(SHORTEST, len(known) + 1)
               if known[-n] == post - (n - 1) * DAY and average([days[d]["profit"] for d in known[-n:]]) >= ENOUGH * claim]
    return result | {"answer": SOME if windows else NOT_BACKED, "last_days_that_do": [min(windows), max(windows)] if windows else None}


def traded(days: Days) -> dict:
    """Only the days with trades. It does not decide, and it shows how a post may count."""
    profits = [d["profit"] for d in days.values() if d["trades"]]
    return {"days": len(profits), "winning_days": sum(p > 0 for p in profits), "a_day": round(average(profits), 2)}


def study(card: dict, points: list[dict], said_days: int | None) -> dict:
    days, unfinished = by_day(points)
    post = card["post_date"]
    claim = card["claimed_profit"]["value"] / (said_days or 1)
    known = {day: d for day, d in days.items() if day <= post}
    after = {day: d for day, d in days.items() if day > post}
    profits = [(day, d["profit"]) for day, d in days.items()]
    until_post = profits[: len(known)]
    span = (max(days) - min(days)).days + 1
    return {
        "id": card["id"],
        "title": card["title"],
        "claimed_a_day": round(claim, 2),
        "post": str(post),
        "history": back(days, post, claim, said_days),
        "first_day": str(min(days)),
        "last_day": str(max(days)),
        "unfinished_day": str(unfinished) if unfinished else None,
        "read_until": f"{datetime.fromtimestamp(max(p['timestamp'] for p in points), UTC):%Y-%m-%d %H:%M} UTC",
        "missing_days": span - len(days),
        "until_the_post": {
            "days": len(known),
            "winning_days": sum(p > 0 for _, p in until_post),
            "profit": round(sum(p for _, p in until_post), 2),
            "without_rebates": round(sum(d["profit"] - d["income"] for d in known.values()), 2),
            "losing_streak": losing_streak(until_post),
            "biggest_fall": biggest_fall(until_post),
            "one_good_month": one_good_month(known),
            "with_trades": traded(known),
        },
        "after_the_post": {"days": len(after), "profit": round(sum(d["profit"] for d in after.values()), 2)},
        "whole": {
            "days": len(days),
            "winning_days": sum(p > 0 for _, p in profits),
            "profit": round(sum(p for _, p in profits), 2),
            "without_rebates": round(sum(d["profit"] - d["income"] for d in days.values()), 2),
            "losing_streak": losing_streak(profits),
            "biggest_fall": biggest_fall(profits),
            "one_good_month": one_good_month(days),
            "worst_day": min(({"day": str(d), "profit": round(p, 2)} for d, p in profits), key=lambda x: x["profit"]),
            "best_day": max(({"day": str(d), "profit": round(p, 2)} for d, p in profits), key=lambda x: x["profit"]),
        },
        "months": by_month(days),
    }


def load(name: str) -> dict:
    card = tomllib.loads((CARDS / f"{name}.toml").read_text(encoding="utf-8"))
    inputs = tomllib.loads((ROOT / "inputs" / f"{name}.toml").read_text(encoding="utf-8"))
    points = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
    return study(card, points, inputs["post"].get("days"))


def show(r: dict) -> None:
    h = r["history"]
    print(f"\n{'=' * 78}\n{r['title']}\n  {h['answer'].upper()}: {h['a_day']:,.0f} a day in {h['days']} days, {100 * h['of_the_claim']:.0f}% of {r['claimed_a_day']:,.0f}")
    if h["last_days_that_do"]:
        print(f"  Only its last {h['last_days_that_do'][0]} to {h['last_days_that_do'][1]} days reach it (not always all between)")
    print(f"  {'month':8}{'days':>5}{'won':>5}{'profit':>12}{'a day':>9}{'income':>10}{'fees':>10}{'volume':>14}{'trades':>10}")
    for m in r["months"]:
        print(f"  {m['month']:8}{m['days']:>5}{m['winning_days']:>5}{m['profit']:>12,.0f}{m['a_day']:>9,.0f}{m['income']:>10,.0f}{m['fees']:>10,.0f}{m['volume']:>14,.0f}{m['trades']:>10,.0f}")
    for name in ("until_the_post", "whole"):
        p = r[name]
        s, f, g = p["losing_streak"], p["biggest_fall"], p["one_good_month"]
        print(f"  {name}: {p['profit']:,.0f} in {p['days']} days, {p['winning_days']} winning; {p['without_rebates']:,.0f} without rebates")
        print(f"    worst streak: {s['days']} days from {s['from']}, {s['lost']:,.0f} lost. Biggest fall: {f['lost']:,.0f} from {f['from']} to {f['to']}, {f['days']} days, from a high of {f['high']:,.0f}")
        print(f"    without {g['month']}: {g['without_it']} a day. Comes from one good month: {g['answer']}")
    t = r["until_the_post"]["with_trades"]
    print(f"  only the days with trades, until the post: {t['days']}, {t['winning_days']} winning, {t['a_day']:,.0f} a day")
    print(f"  after the post: {r['after_the_post']}  worst day {r['whole']['worst_day']}  best {r['whole']['best_day']}")
    print(f"  missing days: {r['missing_days']}. Not finished: {r['unfinished_day']}. Read until {r['read_until']}")


def main(arguments: list[str]) -> int:
    if "--pull" in arguments:
        pull()
    results = [load(p.stem) for p in sorted(DATA.glob("*.json"))]
    if not results:
        print("There is no data. Run it first with --pull")
        return 1
    for r in results:
        show(r)
    if "--save" in arguments:
        SAVED.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
        print(f"\nSaved in {SAVED.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
