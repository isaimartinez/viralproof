"""The fee and the rebate of a day, from reference/fee-table.toml.

    python3 scripts/fees.py                show the table
    python3 scripts/fees.py 2026-10-05     what was true at 12:00 UTC of that day

A day without a row is an error. It never takes the nearest one: the API of the
platform does that with old markets, and gives a wrong rate.
"""

import sys
import tomllib
from datetime import UTC, date, datetime, time
from pathlib import Path

TABLE = Path(__file__).resolve().parent.parent / "reference" / "fee-table.toml"
BITCOIN = "crypto-btc-5m-15m"


def load() -> dict:
    return tomllib.loads(TABLE.read_text(encoding="utf-8"))


def moment(when: date | datetime) -> datetime:
    """A day alone is its noon in UTC."""
    if not isinstance(when, datetime):
        return datetime.combine(when, time(12), UTC)
    if when.tzinfo is None:
        raise ValueError("a time without its zone")
    return when


def row(rows: list[dict], when: date | datetime) -> dict:
    at = moment(when)
    found = [r for r in rows if r["from"] <= at and ("until" not in r or at < r["until"])]
    if len(found) != 1:
        raise LookupError(f"{len(found)} rows for {at:%Y-%m-%d %H:%M} UTC")
    return found[0]


def rate(when: date | datetime, market: str = BITCOIN) -> float:
    """What whoever takes pays: shares x rate x price x (1 - price)."""
    return row([r for r in load()["fee"] if r["market"] == market], when)["taker"]


def rebate(who: str, when: date | datetime, volume: float = 0) -> float:
    """The part of the fee that comes back, with that weighted volume in 30 days."""
    tiers = row([r for r in load()["rebate"] if r["who"] == who], when)["tiers"]
    return max((t for t in tiers if t[0] <= volume), key=lambda t: t[0])[1]


def highest(who: str, when: date | datetime) -> float:
    return rebate(who, when, float("inf"))


def first_tier(who: str, when: date | datetime, part: float) -> float | None:
    """The smallest volume that gives back at least that part."""
    tiers = row([r for r in load()["rebate"] if r["who"] == who], when)["tiers"]
    return min((t[0] for t in tiers if t[1] >= part), default=None)


def after_the_cut(day: date) -> bool:
    """Whole days: the one of the cut is before, because the cut is one minute from its end."""
    return day > load()["cut"].date()


def main(arguments: list[str]) -> int:
    table = load()
    if arguments:
        day = date.fromisoformat(arguments[0])
        for name in dict.fromkeys(r["market"] for r in table["fee"]):
            try:
                print(f"{name}: {rate(day, name)}")
            except LookupError:
                print(f"{name}: not known")
        for who in ("maker", "taker"):
            try:
                print(f"rebate for the {who}: {rebate(who, day):.0%} with no volume, {highest(who, day):.0%} at most")
            except LookupError:
                print(f"rebate for the {who}: not known")
        return 0
    for kind in ("fee", "rebate"):
        for r in table[kind]:
            until = f"{r['until']:%Y-%m-%d %H:%M}" if "until" in r else "today"
            value = r["taker"] if kind == "fee" else ", ".join(f"{part:.0%} from {volume:,}" for volume, part in r["tiers"])
            print(f"{kind} {r.get('market', r.get('who'))}: {r['from']:%Y-%m-%d %H:%M} to {until}: {value}  ({r['known_by']}: {', '.join(table['sources'][s] for s in r['sources'])})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
