"""Do the clocks of two sources agree, and does an advantage survive a delay?

    python3 scripts/clocks.py NAME=FILE.jsonl.gz [NAME=FILE.jsonl.gz ...]

Every piece of data keeps two times apart: the one that its source says, and
the one when it was received, if it exists. They are never mixed in one field.

Two sources are compared through the only thing that they share, the clock of
who received both. The lag of each one is received minus source. The difference
between the two lags has two parts that one receiver cannot tell apart: how far
the clocks are, and that one road is longer. But if it grows, a clock is running
faster. With no time of reception there is nothing to compare, and it says so.
"""

import json
import re
import sys
from bisect import bisect_left
from collections import Counter
from collections.abc import Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from statistics import median

DELAYS = (0, 50, 250, 1000)
SMALL = 250
STEADY = 50
SEEN = 0.9
PIECES = 60
SHORTEST = 10_000.0  # a price comes about once in each second, and a piece needs several
FAST = 0.05

NO = "Does not survive"
UNKNOWN = "Cannot be checked"


@dataclass(frozen=True)
class Seen:
    """One piece of data. `received_ms` is None when nobody wrote down when it came."""

    source_ms: float
    received_ms: float | None = None


def arrival(seen: Seen, assumed_ms: float, extra_ms: float = 0) -> tuple[float, bool]:
    """When a strategy could use it, and if that is known. If it is not, a delay is assumed."""
    known = seen.received_ms is not None
    return (seen.received_ms if known else seen.source_ms + assumed_ms) + extra_ms, known


class Available:
    """Data in the order in which it arrived. It never gives anything from the future."""

    def __init__(self, items: Iterable[tuple[Seen, object]], assumed_ms: float, extra_ms: float = 0) -> None:
        came = sorted(((*arrival(seen, assumed_ms, extra_ms), i, value) for i, (seen, value) in enumerate(items)), key=lambda x: (x[0], x[2]))
        self.times = [c[0] for c in came]
        self.values = [c[3] for c in came]
        self.assumed = sum(not c[1] for c in came)

    def last(self, now_ms: float) -> object | None:
        """The last thing that had arrived before `now_ms`. The same instant is too late."""
        i = bisect_left(self.times, now_ms)
        return self.values[i - 1] if i else None


Lags = dict[int, Counter]


def lags(seen: Iterable[Seen], piece_ms: float) -> Lags:
    """For each piece of time, how many times each lag was seen, in whole ms."""
    found: Lags = {}
    for s in seen:
        if s.received_ms is not None:
            found.setdefault(int(s.received_ms // piece_ms), Counter())[round(s.received_ms - s.source_ms)] += 1
    return found


def low(counts: Counter) -> int:
    """The lag of the fast ones. A slow message says something about the road, and not about the clock."""
    goal, seen = FAST * sum(counts.values()), 0
    for value in sorted(counts):
        seen += counts[value]
        if seen >= goal:
            return value
    raise ValueError("an empty piece")


def line(points: list[tuple[float, float]]) -> tuple[float, float]:
    """The line through most of the points: the median of the slopes. A few bad ones do not move it."""
    slopes = [(y2 - y1) / (x2 - x1) for i, (x1, y1) in enumerate(points) for x2, y2 in points[i + 1 :] if x2 != x1]
    slope = median(slopes) if slopes else 0.0
    return slope, median(y - slope * x for x, y in points)


def compare(a: Lags, b: Lags | None, piece_ms: float) -> dict:
    """How far `b` is from `a` at the start, the middle and the end. Without `b`, against the receiver."""
    keys = sorted(a.keys() & b.keys()) if b is not None else sorted(a)
    every = a.keys() | (b.keys() if b is not None else set())
    if len(keys) < 3:
        return {"enough": False, "why": "there are not enough pieces of time with both, with the time of reception"}
    # The lag goes up when the clock of the source is behind, so the sign is changed: more is ahead
    points = [((k + 0.5) * piece_ms, float(low(a[k]) - low(b[k]) if b is not None else -low(a[k]))) for k in keys]
    step = max(1, len(points) // 200)
    slope, base = line(points[::step])
    begin, end = keys[0] * piece_ms, (keys[-1] + 1) * piece_ms
    at = {name: round(base + slope * t, 1) for name, t in (("start", begin), ("middle", (begin + end) / 2), ("end", end))}
    off = sorted(abs(y - base - slope * x) for x, y in points)
    noise = off[int(0.95 * (len(off) - 1))]
    share = len(keys) / (max(every) - min(every) + 1)
    grown = slope * (end - begin)
    why = [w for bad, w in ((noise > STEADY, f"it moves {noise:.0f} ms around its line, more than {STEADY}"),
                            (share < SEEN, f"only {100 * share:.0f}% of the time has both")) if bad]
    return {
        "enough": not why,
        "why": "; ".join(why) or None,
        "minutes": round((end - begin) / 60000, 1),
        "ahead_ms": at,
        "grows_ms": round(grown, 1),
        "clock_faster_pct": round(100 * slope, 5),
        "growing": abs(grown) > max(5.0, 2 * noise),
        "around_the_line_ms": round(noise, 1),
        "worst_piece_ms": round(off[-1], 1),
    }


def compare_seen(a: list[Seen], b: list[Seen]) -> dict:
    """The same, for short series that fit in memory."""
    came = [s.received_ms for s in (*a, *b) if s.received_ms is not None]
    if not came or all(s.received_ms is None for s in a) or all(s.received_ms is None for s in b):
        return {"enough": False, "why": "one of the two does not say when it was received"}
    first = min(came)
    piece = max(SHORTEST, (max(came) - first) / PIECES)
    moved = [[Seen(s.source_ms - first, s.received_ms - first) for s in side if s.received_ms is not None] for side in (a, b)]
    return compare(lags(moved[0], piece), lags(moved[1], piece), piece)


def by_speed(profits: dict[int, float], clocks_enough: bool) -> str | None:
    """What the delays say about a case. None if they have nothing against it.

    A loss with every delay is a loss with any clock. But an advantage that
    depends on clocks that nobody could check is not an advantage.
    """
    missing = set(DELAYS) - profits.keys()
    if missing:
        raise ValueError(f"the delays of {sorted(missing)} ms are missing")
    if max(profits.values()) <= 0:
        return NO
    if not clocks_enough:
        return UNKNOWN
    if profits[0] <= 0:
        # It only earns by being late. That is luck or an error, and not speed
        return UNKNOWN
    stops = min((d for d in sorted(profits) if profits[d] <= 0), default=None)
    return f"Only works if you are faster than {stops} ms" if stops is not None and stops <= SMALL else None


def table(rows: dict[str, dict[int, float]]) -> str:
    """The profit of each case with each delay, in Markdown."""
    head = "| Case | " + " | ".join(f"+{d:,} ms" for d in DELAYS) + " |\n| --- |" + " ---: |" * len(DELAYS)
    return "\n".join([head, *(f"| {name} | " + " | ".join(f"{p[d]:,.2f}" for d in DELAYS) + " |" for name, p in rows.items())])


RECEIVED = re.compile(rb'"recv_ts": ?([0-9.]+)')
BOOK = re.compile(rb'\\"timestamp\\": ?\\"([0-9]{13})\\"')


def read(raw: Iterable[bytes]) -> Iterator[Seen]:
    """The two times of each row of the dataset. The full pictures are left out: they can be old on purpose.

    A price has the time of the price inside `payload`, and outside the one when it was sent.
    """
    for row in raw:
        came = RECEIVED.search(row, 0, 200)
        if not came or b'event_type\\": \\"book' in row or b'event_type\\":\\"book' in row:
            continue
        times = BOOK.findall(row)
        if times:
            yield Seen(int(times[-1]), float(came[1]) * 1000)
            continue
        try:
            message = json.loads(json.loads(row).get("raw") or "null")
            source = message["payload"]["timestamp"]
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        yield Seen(source, float(came[1]) * 1000)


def _hour(path: str, start: int, end: int, piece_ms: float) -> Lags:
    from rebuild import lines

    return lags(read(lines(Path(path), start, end)), piece_ms)


def day(path: Path, piece_ms: float = 60000.0) -> Lags:
    from rebuild import members

    starts = members(path)
    ends = [*starts[1:], path.stat().st_size]
    total: Lags = {}
    with ProcessPoolExecutor(8) as pool:
        for one in pool.map(_hour, [str(path)] * len(starts), starts, ends, [piece_ms] * len(starts)):
            for piece, counts in one.items():
                total.setdefault(piece, Counter()).update(counts)
    return total


def main(arguments: list[str]) -> int:
    if not arguments or any("=" not in a for a in arguments):
        print(__doc__)
        return 2
    sources = {name: day(Path(path)) for name, path in (a.split("=", 1) for a in arguments)}
    names = list(sources)
    result = {f"{n} against the receiver": compare(sources[n], None, 60000.0) for n in names}
    result |= {f"{b} against {a}": compare(sources[a], sources[b], 60000.0) for i, a in enumerate(names) for b in names[i + 1 :]}
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
