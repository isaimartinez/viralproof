# Phase 3: the simulator and its controls

**The four controls pass, and each one was seen failing** with something broken on purpose. No case has run yet: that needs [the eight days](phase-3-rule.md#the-days).

This says that the simulator counts well. It says nothing about any strategy.

Measured with 275 good markets of 2026-11-24, the day for building, and the rate of that day, 0.05.

| Control | Right | Broken on purpose |
| --- | --- | --- |
| **A planted arbitrage,** 100 shares at 0.45 and 0.45 for one second | Finds 10.00 dollars, and nothing with 1,000 ms of delay | If the order arrives at once, it still finds 10.00 with 1,000 ms |
| **42,416 random purchases** of 1 share | They lose 602.63. The fee and the distance to the middle price say 621.78. The difference is -0.0005 in each one, inside its 95%: from -0.0035 to 0.0027 | Without the fee, -0.0087. Buying at the price of who buys, -0.0133. Both are outside of theirs |
| **The same limit order** | 6,693 took and paid the exact fee. 8,922 waited and paid nothing | Without the fee, 0 of 6,693 are right. If who waits also pays, 11 of 8,922 |
| **A cheater** that knows the result | Right in 102,768 of 102,768 trades, and earns in all the markets | If it pays the one that lost, it loses money |
| **The last price against the result.** It is not in the rule | They agree in 275 of 275 | With the result upside down, 0 of 275 |

- **What each random purchase should cost** is worked out apart, with another reading of the book. Purchases without a middle price are left out: the market is decided, and nobody sells one side or buys the other.
- **The fifth check** was added because the other four cannot see a result that is upside down.
- **Half of the fourth control is left.** The cheater has to earn more than any case, and there are no cases yet. It is compared again when they run.
- **Buying all that is for sale,** the cheater earns 13 million in a day. It is a ceiling, not something that anybody could do.

## How it works

`scripts/tape.py` turns the recording into one tape for each market. `scripts/simulator.py` plays it.

- **There are two books.** The one of the market moves at the time of the market. The one that a strategy sees moves when each message arrives. A strategy cannot reach the first.
- **At the same instant,** first goes the market, then the orders, and last what arrives. So an order is late for what left at its same instant.
- **It begins when the two first pictures have arrived.** In 267 of 275 markets that is the time that phase 2 measured. In the other 8 it is up to 1.1 seconds later, because the picture says an older time than the one of its arrival. It is never before.
- **Nobody takes the same offer twice.** What a strategy already took is gone for it, until somebody puts a new offer. It is a bit harder than rule 7, that only says that the book does not change.
- **An order that waits and crosses** also waits the 150 ms of who takes.
- **The price after a fill** is compared with the one of just before the trade, so the hit of the trade itself counts.

## How to repeat it

```bash
python3 scripts/controls.py data/books/2026-11-24 0.05 --workers=6 --save
```

It took 12 minutes, with the computer busy. With `--hours=12,20` it takes about two, but two hours are not enough to notice a fee that is missing.
