"""Read the fee, the delay and the smallest order of the markets open right now.

    python3 scripts/read_fees.py          show them
    python3 scripts/read_fees.py --save   also add them to reference/fees.jsonl

Only public pages, with no key and no account. Two services of Polymarket have
to agree on the fee. If they do not, nothing is saved.

It refuses a closed market on purpose. For an old market the service answers
with a newer rate, not with the one of its day: see docs/sources.md.
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
SAVED = ROOT / "reference" / "fees.jsonl"
GAMMA = "https://gamma-api.polymarket.com/markets?slug="
CLOB = "https://clob.polymarket.com/clob-markets/"
COINS = ("btc", "eth", "sol", "xrp")
WINDOWS = {"5m": 300, "15m": 900}


def get(url: str) -> object:
    request = Request(url, headers={"User-Agent": "public-market-reader/1"})
    with urlopen(request, timeout=20) as answer:
        return json.load(answer)


def rules(gamma: dict, clob: dict) -> dict:
    """What a trade pays and waits in this market. Fails if anything is unclear."""
    if gamma.get("closed") is not False:
        raise ValueError("the market is not open, so its rate may not be the one of its day")
    fee, other = gamma["feeSchedule"], clob["fd"]
    if (fee["rate"], fee["exponent"], fee["takerOnly"]) != (other["r"], other["e"], other["to"]):
        raise ValueError(f"the two services disagree: {fee} and {other}")
    return {
        "market": gamma["slug"],
        "fee_type": gamma["feeType"],
        "rate": fee["rate"],
        "exponent": fee["exponent"],
        "taker_only": fee["takerOnly"],
        "rebate_rate": fee["rebateRate"],
        "min_shares": gamma["orderMinSize"],
        "tick": gamma["orderPriceMinTickSize"],
        # True means a short delay before taking an order. It does not say how long.
        # None means that the service said nothing.
        "taker_delay": clob.get("itode"),
    }


def read(coin: str, window: str, now: int) -> dict:
    start = now // WINDOWS[window] * WINDOWS[window]
    slug = f"{coin}-updown-{window}-{start}"
    found = get(GAMMA + slug)
    if not found:
        raise ValueError(f"{slug}: not found")
    return rules(found[0], get(CLOB + found[0]["conditionId"]))


def main(arguments: list[str]) -> int:
    now = int(time.time())
    pairs = [(coin, window) for coin in COINS for window in WINDOWS]
    with ThreadPoolExecutor(4) as pool:
        markets = list(pool.map(lambda pair: read(*pair, now), pairs))
    for m in markets:
        top = 100 * m["rate"] * 0.25 ** m["exponent"]
        delay = {True: "with a taker delay", False: "no taker delay"}.get(m["taker_delay"], "delay unknown")
        print(f"{m['market']:<30} rate {m['rate']:<5} {top:.2f} USD for 100 shares at 0.50, {delay}")
    if "--save" in arguments:
        line = {"read_at": datetime.fromtimestamp(now, UTC).isoformat(), "markets": markets}
        with SAVED.open("a", encoding="utf-8") as file:
            file.write(json.dumps(line) + "\n")
        print(f"Added to {SAVED.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
