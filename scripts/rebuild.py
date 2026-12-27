"""Rebuild the order book of one day from its changes, and say if the day is good. Phase 2.

    python3 scripts/rebuild.py FILE.jsonl.gz MARKETS.json [--save] [--workers=8]
    python3 scripts/rebuild.py --markets 2026-11-24 MARKETS.json

The first one reads the file as it is, without unpacking it to disk. The second
asks the public API which markets that day had. The rule that decides is in
docs/phase-2-rule.md, and was written before having any file.

Prices are whole numbers of 0.0001 dollars, so 0.5 and 0.50 are the same level.
"""

import json
import mmap
import os
import sys
import time
import zlib
from collections import Counter, defaultdict, deque
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import UTC, date, datetime
from functools import cache
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from cards import ROOT

SAVED = ROOT / "results" / "phase-2.json"
GAMMA = "https://gamma-api.polymarket.com/markets?"
WINDOW = 300
ONE = 10_000
EQUAL, POSSIBLE, SILENCE, WHOLE_BY = 0.99, 0.999, 5.0, 1000
ENOUGH, A_PART = 0.90, 0.50
CLOCK = 50
RATE = 0.05
SEEN_MS = 100
LATEST = 15_000
OLD_MS = 100


@cache
def cents(price: str) -> int:
    return round(float(price) * ONE)


class Book:
    """One token. Its size at each price, on both sides."""

    def __init__(self) -> None:
        self.bids: dict[int, float] = {}
        self.asks: dict[int, float] = {}
        self.whole = False
        self.bid: int | None = None
        self.ask: int | None = None
        self.recent: deque[tuple[int, str, int, float, float]] = deque()

    @staticmethod
    def picture(message: dict) -> tuple[dict[int, float], dict[int, float]]:
        return tuple({cents(x["price"]): float(x["size"]) for x in message[side] if float(x["size"])} for side in ("bids", "asks"))

    def replace(self, message: dict) -> None:
        self.bids, self.asks = self.picture(message)
        self.bid, self.ask = max(self.bids, default=None), min(self.asks, default=None)
        self.whole = True

    def remember(self, ms: int, side: str, price: int, before: float, after: float) -> None:
        """The last changes, because a picture can arrive after changes that are newer than it."""
        while self.recent and self.recent[0][0] < ms - OLD_MS:
            self.recent.popleft()
        self.recent.append((ms, side, price, before, after))

    def back_to(self, message: dict) -> int | None:
        """How many of the last changes are newer than this picture, if without them the book is equal to it."""
        ms, old = int(message["timestamp"]), Book()
        old.bids, old.asks = dict(self.bids), dict(self.asks)
        for n, (at, side, price, before, _) in enumerate(reversed(self.recent), 1):
            if at < ms:
                return None
            old.change(side, price, before)
            if old.equals(message):
                return n
        return None

    def correct(self, message: dict, newer: int | None) -> None:
        """Take the picture, and put back the changes that are newer than it."""
        ms = int(message["timestamp"])
        again = list(self.recent)[-newer:] if newer else [c for c in self.recent if c[0] > ms]
        self.replace(message)
        for _, side, price, _, after in again:
            self.change(side, price, after)

    def change(self, side: str, price: int, size: float) -> float:
        """Returns the size that was there before."""
        buy = side == "BUY"
        levels = self.bids if buy else self.asks
        before = levels.get(price, 0.0)
        if size:
            levels[price] = size
            if buy and (self.bid is None or price > self.bid):
                self.bid = price
            elif not buy and (self.ask is None or price < self.ask):
                self.ask = price
        elif before:
            del levels[price]
            if buy and price == self.bid:
                self.bid = max(levels, default=None)
            elif not buy and price == self.ask:
                self.ask = min(levels, default=None)
        return before

    def equals(self, message: dict) -> bool:
        for mine, theirs in zip((self.bids, self.asks), self.picture(message)):
            if mine.keys() != theirs.keys() or any(abs(mine[p] - theirs[p]) > 1e-6 for p in mine):
                return False
        return True


class Market:
    """Everything that is counted in one market of 5 minutes."""

    def __init__(self, start: int, tokens: list[str]) -> None:
        self.start, self.tokens = start, tokens
        self.books = {token: Book() for token in tokens}
        self.whole_at: int | None = None
        self.pictures = self.equal = self.almost = self.messages = self.impossible = 0
        self.trades = self.trades_seen = 0
        self.waiting: dict[tuple, list] = {}
        self.drops: dict[tuple, list] = {}
        self.cheap = {"before": [], "after": []}
        self.open: dict[str, list | None] = {"before": None, "after": None}

    def inside(self, ms: int) -> bool:
        return self.start * 1000 <= ms < (self.start + WINDOW) * 1000

    def take(self, message: dict) -> None:
        ms = int(message["timestamp"])
        kind = message.get("event_type")
        if kind == "book":
            self.picture(message, ms)
        elif kind == "price_change":
            for c in message["price_changes"]:
                book = self.books.get(c["asset_id"])
                if book and book.whole:
                    price, size = cents(c["price"]), float(c["size"])
                    before = book.change(c["side"], price, size)
                    book.remember(ms, c["side"], price, before, size)
                    if size < before and self.inside(ms):
                        self.dropped(ms, c["asset_id"], c["side"], price, before - size)
        elif kind == "last_trade_price" and self.inside(ms):
            self.traded(ms, message)
        if self.whole_at is not None and self.inside(ms) and kind in ("book", "price_change"):
            self.look(ms)

    def picture(self, message: dict, ms: int) -> None:
        book = self.books.get(message["asset_id"])
        if not book:
            return
        if not book.whole:
            book.replace(message)
        elif book.equals(message):
            self.pictures += self.inside(ms)
            self.equal += self.inside(ms)
        else:
            newer = book.back_to(message)
            self.pictures += self.inside(ms)
            self.almost += newer is not None and self.inside(ms)
            book.correct(message, newer)
        if self.whole_at is None and all(b.whole for b in self.books.values()):
            self.whole_at = ms

    def look(self, ms: int) -> None:
        self.messages += 1
        asks = []
        crossed = False
        for book in self.books.values():
            bid, ask = book.bid, book.ask
            crossed |= bid is not None and ask is not None and bid >= ask
            asks.append(ask)
        self.impossible += crossed
        both = None not in asks and not crossed
        before = sum(asks) / ONE if both else 2.0
        after = before + sum(RATE * a / ONE * (1 - a / ONE) for a in asks) if both else 2.0
        for name, total in (("before", before), ("after", after)):
            now = self.open[name]
            if total < 1 - 1e-9:
                self.open[name] = [now[0], min(now[1], total)] if now else [ms, total]
            elif now:
                # The time of the market goes back sometimes, and nothing lasts less than zero
                self.cheap[name].append((max(0, ms - now[0]), round(1 - now[1], 6)))
                self.open[name] = None

    def traded(self, ms: int, message: dict) -> None:
        """A trade has to take its size out of the level that it hit. The change can come before or after."""
        self.trades += 1
        side = "SELL" if message["side"] == "BUY" else "BUY"
        key, size = (message["asset_id"], side, cents(message["price"])), float(message["size"])
        drop = self.drops.get(key)
        if drop and drop[0] >= ms - SEEN_MS and drop[1] >= size - 1e-4:
            drop[1] -= size
            self.trades_seen += 1
        else:
            self.waiting.setdefault(key, []).append((ms, size))

    def dropped(self, ms: int, token: str, side: str, price: int, size: float) -> None:
        """One change can hold several trades of the same level."""
        key = (token, side, price)
        for at, traded in self.waiting.pop(key, ()):
            if at >= ms - SEEN_MS and traded <= size + 1e-4:
                size -= traded
                self.trades_seen += 1
        self.drops[key] = [ms, size]

    def finish(self, silence: float, falls: int, silence_after: float, falls_after: int) -> dict:
        end = (self.start + WINDOW) * 1000
        for name, now in self.open.items():
            if now:
                self.cheap[name].append((end - now[0], round(1 - now[1], 6)))
        r = {
            "start": self.start,
            "messages": self.messages,
            "whole_after_ms": None if self.whole_at is None else max(0, self.whole_at - self.start * 1000),
            "pictures": self.pictures,
            "equal": self.equal,
            "equal_at_their_time": self.almost,
            "impossible": self.impossible,
            "silence": round(silence, 3),
            "falls": falls,
            "silence_after": round(silence_after, 3),
            "falls_after": falls_after,
            "trades": self.trades,
            "trades_seen": self.trades_seen,
            "cheap": self.cheap,
        }
        return r | {"fails": fails(r), "fails_from_whole": fails_from_whole(r)}


def fails(r: dict) -> list[str]:
    """The rule of a market. An empty list is a good one."""
    why = []
    if r["whole_after_ms"] is None or r["whole_after_ms"] >= WHOLE_BY:
        why.append("starts late")
    if not r["pictures"] or r["equal"] < EQUAL * r["pictures"]:
        why.append("book is not equal")
    if r["falls"] or r["silence"] > SILENCE:
        why.append("cut")
    if not r["messages"] or r["impossible"] > (1 - POSSIBLE) * r["messages"]:
        why.append("impossible")
    return why


def fails_from_whole(r: dict) -> list[str]:
    """The rule of phase 3: the same limits, but only since the recording of the market is whole.

    It was written after seeing the day of phase 2, so that day keeps the other one.
    """
    late = r["whole_after_ms"] is None or r["whole_after_ms"] >= LATEST
    changed = {"whole_after_ms": WHOLE_BY if late else 0, "equal": r["equal"] + r["equal_at_their_time"], "silence": r["silence_after"], "falls": r["falls_after"]}
    return fails(r | changed)


def verdict(good: int, markets: int) -> str:
    share = good / markets
    return "Enough" if share >= ENOUGH else "Enough for a part" if share >= A_PART else "Not enough"


def members(path: Path) -> list[int]:
    """Where each file of one hour starts, inside the file of the day."""
    found = []
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        at = data.find(b"\x1f\x8b\x08")
        while at >= 0:
            try:
                if zlib.decompressobj(31).decompress(data[at : at + 4096], 64).startswith(b'{"'):
                    found.append(at)
            except zlib.error:
                pass
            at = data.find(b"\x1f\x8b\x08", at + 1)
    return found


def lines(path: Path, start: int, end: int) -> Iterator[bytes]:
    """The lines of the file of one hour. A cut end gives what there is."""
    with path.open("rb") as f:
        f.seek(start)
        left, tail, reader = end - start, b"", zlib.decompressobj(31)
        while left > 0 and not reader.eof:
            block = f.read(min(1 << 20, left))
            if not block:
                break
            left -= len(block)
            *full, tail = (tail + reader.decompress(block)).split(b"\n")
            yield from full
        if tail:
            yield tail


def part(path: str, spans: list[tuple[int, int, bool]], markets: dict[str, dict]) -> dict:
    """Some hours in a row. The first span can be only a warm-up, for books that start before the hour."""
    alive: dict[str, Market] = {}
    clock: Counter = Counter()
    kinds: Counter = Counter()
    gaps: list[tuple[float, float]] = []
    falls: list[float] = []
    last, rows, broken = None, 0, 0
    first = None
    for start, end, own in spans:
        for line in lines(Path(path), start, end):
            try:
                row = json.loads(line)
            except ValueError:
                broken += own
                continue
            now = row["recv_ts"]
            if own:
                rows += 1
                first = first or now
                if last is not None and now - last > 1:
                    gaps.append((last, now))
                if row.get("event") in ("disconnect", "reconnect"):
                    falls.append(now)
            last = now
            raw = row.get("raw")
            if not raw or raw[0] not in "[{":
                continue
            message = json.loads(raw)
            for m in message if isinstance(message, list) else [message]:
                key = m.get("market")
                if key not in markets:
                    continue
                if own:
                    kinds[m["event_type"]] += 1
                    clock[round(now * 1000 - int(m["timestamp"]))] += m["event_type"] != "book"
                if key not in alive:
                    alive[key] = Market(markets[key]["start"], markets[key]["tokens"])
                alive[key].take(m)
    done = {}
    for key, market in alive.items():
        a, b = market.start, market.start + WINDOW
        if first is None or b <= first or a >= last:
            continue
        inside = [min(y, b) - max(x, a) for x, y in gaps if x < b and y > a]
        edges = [max(0.0, first - a) if first > a + 1 else 0.0, max(0.0, b - last)]
        whole = (market.whole_at or 0) / 1000
        after = [min(y, b) - max(x, a) for x, y in gaps if x < b and y > a and x >= whole]
        done[key] = (a, first, last, market.finish(max(inside + edges, default=0.0), sum(a <= f < b for f in falls),
                                                   max([*after, edges[1]]), sum(max(a, whole) <= f < b for f in falls)))
    return {"markets": done, "clock": clock, "kinds": kinds, "rows": rows, "broken": broken}


def percentile(counts: Counter, share: float) -> int | None:
    goal, seen = share * sum(counts.values()), 0
    for value in sorted(counts):
        seen += counts[value]
        if seen >= goal and seen:
            return value
    return None


def lasting(items: list[tuple[int, float]]) -> dict:
    times = sorted(ms for ms, _ in items)
    pick = lambda q: times[min(len(times) - 1, int(q * len(times)))] if times else None  # noqa: E731
    return {"times": len(items), "seconds": round(sum(times) / 1000, 3), "median_ms": pick(0.5), "p95_ms": pick(0.95),
            "best_gap": max((gap for _, gap in items), default=None)}


def together(parts: list[dict], markets: dict[str, dict], size: int) -> tuple[dict, list[dict]]:
    clock: Counter = sum((p["clock"] for p in parts), Counter())
    kinds: Counter = sum((p["kinds"] for p in parts), Counter())
    best: dict[str, dict] = {}
    for p in parts:
        for key, (start, first, _, r) in p["markets"].items():
            # A market on the edge of two parts belongs to the one that saw it start
            if key not in best or first <= start:
                best[key] = r
    missing = [m["start"] for key, m in markets.items() if key not in best]
    results = sorted((r | {"market": key} for key, r in best.items()), key=lambda r: r["start"])
    good = [r for r in results if not r["fails"]]
    hours: dict[str, int] = defaultdict(int)
    for start in [r["start"] for r in results if r["fails"]] + missing:
        hours[f"{datetime.fromtimestamp(start, UTC):%H}"] += 1
    low, high = percentile(clock, 0.05), percentile(clock, 0.95)
    late = sorted(r["whole_after_ms"] for r in results if r["whole_after_ms"] is not None)
    total = lambda name: sum(r[name] for r in results)  # noqa: E731
    return {
        "answer": verdict(len(good), len(markets)),
        "markets": len(markets),
        "good": len(good),
        "good_from_whole": sum(not r["fails_from_whole"] for r in results),
        "answer_from_whole": verdict(sum(not r["fails_from_whole"] for r in results), len(markets)),
        "why_not_from_whole": dict(Counter(why for r in results for why in r["fails_from_whole"])),
        "whole_after_ms": {"first": min(late, default=None), "median": late[len(late) // 2] if late else None, "last": max(late, default=None)},
        "why_not": dict(Counter(why for r in results for why in r["fails"]) + Counter({"no messages": len(missing)})),
        "left_out_by_hour": dict(sorted(hours.items())),
        "bytes": size,
        "rows": sum(p["rows"] for p in parts),
        "broken_rows": sum(p["broken"] for p in parts),
        "kinds": dict(kinds),
        "pictures": total("pictures"),
        "pictures_equal": total("equal"),
        "pictures_equal_at_their_time": total("equal_at_their_time"),
        "impossible": total("impossible"),
        "trades": total("trades"),
        "trades_seen": total("trades_seen"),
        "longest_silence": max((r["silence"] for r in results), default=None),
        "clock_ms": {"p5": low, "median": percentile(clock, 0.5), "p95": high, "p99": percentile(clock, 0.99),
                     "can_decide": low is not None and high - low <= CLOCK},
        "cheap_pairs_before_fee": lasting([x for r in results for x in r["cheap"]["before"]]),
        "cheap_pairs_after_fee": lasting([x for r in results for x in r["cheap"]["after"]]),
    }, results


def study(path: Path, markets: dict[str, dict], workers: int = 6) -> tuple[dict, list[dict]]:
    starts = members(path)
    ends = [*starts[1:], path.stat().st_size]
    spans = list(zip(starts, ends))
    each = max(1, -(-len(spans) // workers))
    jobs = []
    for i in range(0, len(spans), each):
        warm = [(*spans[i - 1], False)] if i else []
        jobs.append(warm + [(*s, True) for s in spans[i : i + each]])
    if len(jobs) == 1:
        return together([part(str(path), jobs[0], markets)], markets, path.stat().st_size)
    with ProcessPoolExecutor(min(workers, len(jobs))) as pool:
        parts = list(pool.map(part, [str(path)] * len(jobs), jobs, [markets] * len(jobs)))
    return together(parts, markets, path.stat().st_size)


def find_markets(day: str) -> dict[str, dict]:
    first = int(datetime.combine(date.fromisoformat(day), datetime.min.time(), UTC).timestamp())

    def one(start: int) -> tuple[str, dict] | None:
        for closed in ("true", "false"):
            query = urlencode({"slug": f"btc-updown-5m-{start}", "closed": closed})
            for wait in (0, 1, 3):
                time.sleep(wait)
                try:
                    with urlopen(Request(GAMMA + query, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as answer:
                        found = json.load(answer)
                    break
                except OSError:
                    found = []
            if found:
                m = found[0]
                prices = json.loads(m["outcomePrices"])
                return m["conditionId"], {"start": start, "tokens": json.loads(m["clobTokenIds"]), "won": prices.index("1") if "1" in prices else None}
        return None

    with ThreadPoolExecutor(6) as pool:
        return dict(x for x in pool.map(one, range(first, first + 86400, WINDOW)) if x)


def main(arguments: list[str]) -> int:
    names = [a for a in arguments if not a.startswith("--")]
    if len(names) != 2:
        print(__doc__)
        return 2
    if "--markets" in arguments:
        found = find_markets(names[0])
        Path(names[1]).parent.mkdir(parents=True, exist_ok=True)
        Path(names[1]).write_text(json.dumps(found), encoding="utf-8")
        print(f"{len(found)} markets of 288")
        return 0
    began = time.time()
    result, each = study(Path(names[0]), json.loads(Path(names[1]).read_text(encoding="utf-8")), next((int(a[10:]) for a in arguments if a.startswith("--workers=")), os.cpu_count() - 2))
    print(json.dumps(result, indent=1))
    print(f"Read in {time.time() - began:.0f} seconds", file=sys.stderr)
    # Next to the day: what came out, and one line for each market. Phase 3 only uses the good ones
    Path(names[0]).with_name("day.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    Path(names[0]).with_name("each.json").write_text(json.dumps(each), encoding="utf-8")
    print(f"For phase 3: {result['answer_from_whole']}, {result['good_from_whole']} of {result['markets']}", file=sys.stderr)
    if "--save" in arguments:  # only for the day of phase 2
        SAVED.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
