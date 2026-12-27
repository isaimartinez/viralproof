"""One market of 5 minutes, as a list of what happened and when each thing arrived.

Each message keeps two times apart: `at`, the one of the market, and `seen`, the
one when the recorder received it. The market lives in the first one, and a
strategy only knows the second.
"""

import json
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from rebuild import ONE, WINDOW, Book, cents, lines, members

TRADE_LATE = 100
BID, ASK = "BUY", "SELL"


@dataclass
class Message:
    """Changes of size, or a full picture of one token."""

    at: int
    seen: float
    changes: list[tuple[int, str, int, float]] = field(default_factory=list)
    token: int | None = None
    picture: dict | None = None


@dataclass
class Trade:
    """What a trade hit, always as a purchase order that was waiting: buying Up at 0.40 hits who waits for Down at 0.60."""

    at: int
    token: int
    price: int
    size: float


@dataclass
class Tape:
    market: str
    start: int
    won: int
    messages: list[Message] = field(default_factory=list)
    trades: list[Trade] = field(default_factory=list)

    @property
    def end(self) -> int:
        return (self.start + WINDOW) * 1000


class Recorder:
    """Turns the messages of one market into its tape."""

    def __init__(self, market: str, info: dict) -> None:
        self.tape = Tape(market, info["start"], info["won"])
        self.index = {token: i for i, token in enumerate(info["tokens"])}
        self.books = [Book(), Book()]
        self.drops: dict[tuple, deque] = {}
        self.last_seen = 0.0

    def take(self, m: dict, received_ms: float) -> None:
        at, kind = int(m["timestamp"]), m["event_type"]
        # Nothing arrives before it happens, nor before what came earlier in the same line
        self.last_seen = seen = max(received_ms, at, self.last_seen)
        if kind == "price_change":
            found = Message(at, seen)
            for c in m["price_changes"]:
                token, price, size = self.index.get(c["asset_id"]), cents(c["price"]), float(c["size"])
                if token is None:
                    continue
                before = self.books[token].change(c["side"], price, size)
                if size < before:
                    self.drops.setdefault((token, c["side"], price), deque(maxlen=20)).append([at, before - size])
                found.changes.append((token, c["side"], price, size))
            self.tape.messages.append(found)
        elif kind == "book" and m["asset_id"] in self.index:
            token = self.index[m["asset_id"]]
            self.books[token].replace(m)
            self.tape.messages.append(Message(at, seen, token=token, picture={k: m[k] for k in ("bids", "asks", "timestamp")}))
        elif kind == "last_trade_price" and m["asset_id"] in self.index:
            self.trade(at, self.index[m["asset_id"]], m["side"], cents(m["price"]), float(m["size"]))

    def trade(self, at: int, token: int, side: str, price: int, size: float) -> None:
        """The notice of a trade comes up to 100 ms after the change that it made. Its time is the one of the change."""
        for drop in reversed(self.drops.get((token, ASK if side == BID else BID, price), ())):
            if at - TRADE_LATE <= drop[0] <= at and drop[1] >= size - 1e-4:
                drop[1] -= size
                at = drop[0]
                break
        self.tape.trades.append(Trade(at, 1 - token, ONE - price, size) if side == BID else Trade(at, token, price, size))


def tapes(path: Path, spans: list[tuple[int, int]], markets: dict[str, dict]) -> Iterator[Tape]:
    """The tapes of some hours in a row, one at a time, and only of the markets that are asked for."""
    alive: dict[str, Recorder] = {}
    for start, end in spans:
        for line in lines(path, start, end):
            row = json.loads(line)
            raw, now = row.get("raw"), row["recv_ts"]
            if not raw or raw[0] not in "[{":
                continue
            for key in [k for k, r in alive.items() if now > r.tape.end / 1000 + 5]:
                yield alive.pop(key).tape
                del markets[key]
            key = raw[raw.find('"market":"') + 10 :][:66]
            if key not in markets:
                continue
            message = json.loads(raw)
            for m in message if isinstance(message, list) else [message]:
                if m.get("market") in markets:
                    alive.setdefault(m["market"], Recorder(m["market"], markets[m["market"]])).take(m, now * 1000)
    yield from (r.tape for r in alive.values())


def hours(path: Path) -> list[tuple[int, int]]:
    starts = members(path)
    return list(zip(starts, [*starts[1:], path.stat().st_size]))
