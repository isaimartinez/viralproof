"""A small simulator of orders inside the real book of a market.

The rules are in docs/phase-3-rule.md. The main ideas:

- There are two books. The one of the market moves with the time of the market.
  The one that a strategy sees moves when each message arrives.
- A strategy cannot reach the first one. It only sends orders, and they reach
  the market later: the extra delay, and 150 ms more if they take.
- It never trades. It reads files.
"""

import heapq
from collections.abc import Callable
from dataclasses import dataclass, field

from rebuild import ONE, Book
from tape import BID, Message, Tape, Trade

TAKER_MS = 150
MOVES = (1000, 5000, 30000)


def fee(shares: float, price: int, rate: float) -> float:
    """For whoever takes. The platform rounds to 5 decimals."""
    p = price / ONE
    return round(shares * rate * p * (1 - p), 5)


@dataclass
class Order:
    number: int
    token: int
    price: int
    how: str  # "take" what there is, "all" or nothing, or "wait"
    shares: float | None = None
    dollars: float | None = None
    sent: float = 0.0
    left: float = 0.0


@dataclass
class Fill:
    order: int
    at: float
    token: int
    price: int
    shares: float
    fee: float
    waited: bool
    middle: float | None
    moves: dict[int, float] = field(default_factory=dict)


class View:
    """All that a strategy can touch."""

    def __init__(self, player: "Player", engine: "Engine") -> None:
        self._player, self._engine = player, engine

    @property
    def now(self) -> float:
        return self._engine.now

    @property
    def end(self) -> int:
        return self._engine.tape.end

    def bid(self, token: int) -> int | None:
        return self._engine.seen[token].bid

    def ask(self, token: int) -> int | None:
        return self._engine.seen[token].ask

    def size(self, token: int, side: str, price: int) -> float:
        book = self._engine.seen[token]
        return (book.bids if side == BID else book.asks).get(price, 0.0)

    def cost(self, token: int, shares: float) -> tuple[int, float, float] | None:
        """To buy so many, level by level, in the book that it sees: the last price, the dollars and the fee."""
        left = shares
        dollars = paid = 0.0
        for price, size in sorted(self._engine.seen[token].asks.items()):
            some = min(left, size)
            dollars += some * price / ONE
            paid += fee(some, price, self._player.rate)
            left -= some
            if left <= 1e-9:
                return price, dollars, paid
        return None

    def buy(self, token: int, price: int, how: str, shares: float | None = None, dollars: float | None = None) -> int:
        return self._engine.send(self._player, token, price, how, shares, dollars)

    def cancel(self, number: int) -> None:
        self._engine.cancel(self._player, number)

    def later(self, ms: float, what: Callable[["View"], None]) -> None:
        """A strategy can look at its clock."""
        self._engine.at(max(self.now, ms), lambda: what(self))


class Strategy:
    """`begin` when the book is whole. `see` each time that a best price changes. `answer` for its own orders."""

    def begin(self, view: View) -> None: ...

    def see(self, view: View) -> None: ...

    def answer(self, view: View, number: int, fills: list["Fill"], waiting: float) -> None:
        """What happened with an order: what was filled now, and the shares that keep waiting. It is known at once."""


class Player:
    """One strategy with one delay and one place in the queue. It has its own orders and its own money."""

    def __init__(self, name: str, strategy: Strategy, extra_ms: float, rate: float, first_in_queue: bool = True, taker_ms: float = TAKER_MS) -> None:
        self.name, self.strategy, self.extra_ms, self.rate = name, strategy, extra_ms, rate
        self.first_in_queue, self.taker_ms = first_in_queue, taker_ms
        self.fills: list[Fill] = []
        self.waiting: dict[int, Order] = {}
        self.taken: dict[tuple[int, int], tuple[int, float]] = {}
        self.cancelled: set[int] = set()
        self.orders = 0

    def result(self, won: int) -> dict:
        cost = sum(f.price / ONE * f.shares for f in self.fills)
        paid = sum(f.fee for f in self.fills)
        back = sum(f.shares for f in self.fills if f.token == won)
        return {"profit": back - cost - paid, "cost": cost, "fee": paid, "back": back, "fills": len(self.fills), "orders": self.orders}


class Engine:
    def __init__(self, tape: Tape, players: list[Player]) -> None:
        self.tape, self.players = tape, players
        self.real, self.seen = [Book(), Book()], [Book(), Book()]
        self.born: list[dict[int, int]] = [{}, {}]
        self.now = 0.0
        self.todo: list[tuple[float, int, Callable[[], None]]] = []
        self.count = 0
        self.began = False

    def at(self, ms: float, what: Callable[[], None]) -> None:
        self.count += 1
        heapq.heappush(self.todo, (ms, self.count, what))

    def run(self) -> None:
        """At the same instant: first the market, then orders and clocks, and last what arrives.

        So an order is late for what left at its same instant, and nobody sees
        what is arriving just then. A trade goes before the changes of its
        millisecond, to measure the price from before it.
        """
        real: list = sorted([*self.tape.trades, *self.tape.messages], key=lambda e: e.at)
        seen = self.tape.messages
        i = j = 0
        endless = float("inf")
        while True:
            a = real[i].at if i < len(real) else endless
            b = seen[j].seen if j < len(seen) else endless
            c = self.todo[0][0] if self.todo else endless
            self.now = min(a, b, c)
            if self.now >= self.tape.end:
                return
            if a <= b and a <= c:
                event = real[i]
                i += 1
                self.trade(event) if isinstance(event, Trade) else self.happen(event)
            elif b < c:
                self.arrive(seen[j])
                j += 1
            else:
                heapq.heappop(self.todo)[2]()

    # What happens in the market

    def happen(self, m: Message) -> None:
        self.count += 1
        if m.picture is not None:
            book, born = self.real[m.token], self.born[m.token]
            if not book.whole or not book.equals(m.picture):
                before = book.asks
                book.replace(m.picture)
                for price in book.asks.keys() - before.keys():
                    born[price] = self.count
            return
        for token, side, price, size in m.changes:
            if not self.real[token].change(side, price, size) and side != BID:
                self.born[token][price] = self.count

    def trade(self, t: Trade) -> None:
        for player in self.players:
            if not player.waiting:
                continue
            left = t.size
            hit = [o for o in player.waiting.values() if o.token == t.token and (o.price > t.price or player.first_in_queue and o.price == t.price)]
            for order in sorted(hit, key=lambda o: (-o.price, o.number)):
                shares = min(left, order.left)
                self.fill(player, order, order.price, shares, waited=True)
                left -= shares
                if order.left <= 1e-9:
                    del player.waiting[order.number]
                self.tell(player, order, 1, order.left)
                if left <= 1e-9:
                    break

    # What a strategy sees

    def arrive(self, m: Message) -> None:
        before = [(b.bid, b.ask) for b in self.seen]
        if m.picture is not None:
            book = self.seen[m.token]
            if not book.whole:
                book.replace(m.picture)
            elif not book.equals(m.picture):
                book.correct(m.picture, book.back_to(m.picture))
        else:
            for token, side, price, size in m.changes:
                book = self.seen[token]
                book.remember(m.at, side, price, book.change(side, price, size), size)
        if not self.began:
            if all(b.whole for b in self.seen) and self.now >= self.tape.start * 1000:
                self.began = True
                for player in self.players:
                    player.strategy.begin(View(player, self))
                    player.strategy.see(View(player, self))
        elif before != [(b.bid, b.ask) for b in self.seen]:
            for player in self.players:
                player.strategy.see(View(player, self))

    # Orders

    def send(self, player: Player, token: int, price: int, how: str, shares: float | None, dollars: float | None) -> int:
        if (shares is None) == (dollars is None) or how not in ("take", "all", "wait") or not 0 < price < ONE:
            raise ValueError(f"an order that makes no sense: {price} {how} {shares} {dollars}")
        player.orders += 1
        order = Order(player.orders, token, price, how, shares, dollars, self.now)
        if how == "wait":
            order.left = shares if shares is not None else dollars / (price / ONE)
            self.at(self.now + player.extra_ms, lambda: self.wait(player, order))
        else:
            self.at(self.now + player.extra_ms + player.taker_ms, lambda: self.take(player, order))
        return order.number

    def cancel(self, player: Player, number: int) -> None:
        def reach() -> None:
            player.cancelled.add(number)
            player.waiting.pop(number, None)

        self.at(self.now + player.extra_ms, reach)

    def wait(self, player: Player, order: Order) -> None:
        ask = self.real[order.token].ask
        if ask is not None and order.price >= ask:
            # It crosses, so it takes. It pays, and it waits the delay of who takes
            self.at(self.now + player.taker_ms, lambda: self.cross(player, order))
        else:
            player.waiting[order.number] = order

    def cross(self, player: Player, order: Order) -> None:
        if order.number in player.cancelled:
            return
        before = len(player.fills)
        for price, shares in self.reachable(player, order):
            self.buy(player, order, price, min(shares, order.left))
        if order.left > 1e-9:
            player.waiting[order.number] = order
        if len(player.fills) > before:
            self.tell(player, order, len(player.fills) - before, max(0.0, order.left))

    def reachable(self, player: Player, order: Order) -> list[tuple[int, float]]:
        """What is for sale up to its limit, without what this player already took from the same offer."""
        found = []
        for price in sorted(p for p in self.real[order.token].asks if p <= order.price):
            born, took = player.taken.get((order.token, price), (None, 0.0))
            size = self.real[order.token].asks[price] - (took if born == self.born[order.token].get(price) else 0.0)
            if size > 1e-9:
                found.append((price, size))
        return found

    def tell(self, player: Player, order: Order, new: int, waiting: float) -> None:
        player.strategy.answer(View(player, self), order.number, player.fills[-new:] if new else [], waiting)

    def take(self, player: Player, order: Order) -> None:
        before = len(player.fills)
        self.take_now(player, order)
        self.tell(player, order, len(player.fills) - before, 0.0)

    def take_now(self, player: Player, order: Order) -> None:
        there = self.reachable(player, order)
        if order.shares is not None:
            order.left = order.shares
            if order.how == "all" and sum(size for _, size in there) < order.shares - 1e-9:
                return
            for price, size in there:
                if order.left <= 1e-9:
                    break
                self.buy(player, order, price, min(size, order.left))
            return
        money = order.dollars
        if order.how == "all" and sum(size * price / ONE for price, size in there) < money - 1e-9:
            return
        for price, size in there:
            shares = min(size, money / (price / ONE))
            if shares <= 1e-9:
                break
            order.left = shares
            self.buy(player, order, price, shares)
            money -= shares * price / ONE

    def buy(self, player: Player, order: Order, price: int, shares: float) -> None:
        if shares <= 1e-9:
            return
        now = self.born[order.token].get(price)
        born, took = player.taken.get((order.token, price), (now, 0.0))
        player.taken[order.token, price] = (now, (took if born == now else 0.0) + shares)
        self.fill(player, order, price, shares, waited=False)

    def fill(self, player: Player, order: Order, price: int, shares: float, waited: bool) -> None:
        order.left -= shares
        done = Fill(order.number, self.now, order.token, price, shares, 0.0 if waited else fee(shares, price, player.rate), waited, self.middle(order.token))
        player.fills.append(done)
        if waited and done.middle is not None:
            for ms in MOVES:
                self.at(self.now + ms, lambda ms=ms: self.look(done, ms))

    def look(self, done: Fill, ms: int) -> None:
        """How much the middle price moved after an order that waited was filled. Under zero is against it."""
        middle = self.middle(done.token)
        if middle is not None:
            done.moves[ms] = middle - done.middle

    def middle(self, token: int) -> float | None:
        book = self.real[token]
        return (book.bid + book.ask) / 2 / ONE if book.bid is not None and book.ask is not None else None
