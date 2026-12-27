"""Are the books of Up and Down one single book, seen from two sides?

    python3 scripts/books.py [SECONDS]     30 by default

Reads both books of the open crypto markets, again and again. If they are one,
each offer to sell Up at p is an offer to buy Down at 1 - p, with the same
size. It also counts how often the two best offers add up to less than 1.
This is a look at a few seconds of today. The real measure is phase 3.
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from urllib.request import Request, urlopen

from read_fees import COINS, GAMMA, WINDOWS, get

BOOKS = "https://clob.polymarket.com/books"


def levels(side: list[dict]) -> dict[Decimal, Decimal]:
    return {Decimal(level["price"]): Decimal(level["size"]) for level in side}


def compare(up: dict, down: dict) -> dict:
    asks, other = levels(up["asks"]), levels(down["asks"])
    seen_back = {1 - price: size for price, size in levels(down["bids"]).items()}
    return {
        "same_clock": up["timestamp"] == down["timestamp"],
        "one_book": asks == seen_back,
        "sum": min(asks) + min(other) if asks and other else None,
    }


def read(tokens: list[str]) -> dict:
    body = json.dumps([{"token_id": token} for token in tokens]).encode()
    headers = {"User-Agent": "public-market-reader/1", "Content-Type": "application/json"}
    with urlopen(Request(BOOKS, body, headers), timeout=20) as answer:
        books = {book["asset_id"]: book for book in json.load(answer)}
    return compare(books[tokens[0]], books[tokens[1]])


def main(arguments: list[str]) -> int:
    seconds, now = float(arguments[0]) if arguments else 30, int(time.time())
    slugs = [f"{c}-updown-{w}-{now // s * s}" for c in COINS for w, s in WINDOWS.items()]
    markets = [json.loads(get(GAMMA + slug)[0]["clobTokenIds"]) for slug in slugs]
    found, end = [], time.time() + seconds
    with ThreadPoolExecutor(4) as pool:
        while time.time() < end:
            found += pool.map(read, markets)
            time.sleep(1)
    same = [f for f in found if f["same_clock"]]
    sums = [f["sum"] for f in found if f["sum"] is not None]
    print(f"{len(found)} pairs of books, {len(same)} read at the same moment")
    print(f"one single book in {sum(f['one_book'] for f in same)} of those {len(same)}")
    print(f"best Up plus best Down: {min(sums)} at least, under 1 in {sum(s < 1 for s in sums)} of {len(sums)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
