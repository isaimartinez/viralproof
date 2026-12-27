# First look: 134.60 dollars net in one trade

Looked at on 2026-12-27. [The card](../cards/134-net-in-one-trade.toml) was approved by the owner that day. This is not the final answer: that needs phase 3.

**The trade does not add up, and it is not in the account that the post links.** With the fee of these markets it leaves 52.44 dollars and not 134.60, if it could be made at all.

## 1. The fee

3,430 shares of each side, at 0.43 and 0.53, all taken at once. `python3 scripts/pair.py 3430 0.43 0.53`

| | Rate | Before the fee | Fee | Left |
| --- | --- | --- | --- | --- |
| What the post says | | 137.20 | 2.60 | 134.60 |
| **Since 2026-11-20** | **0.05** | 137.20 | **84.76** | **52.44** |
| Before that day | 0.07 | 137.20 | 118.66 | 18.54 |

- **Confirmed: 84.76 and 52.44,** if the trade is of the days before the post. The 60 markets of those 30 hours that were read had a rate of 0.05.
- The log does not say its day. If it is from before November 20, even less is left.
- **No published rate gives 2.60.** It would have to be 0.0015. The highest discount for big accounts, 60%, would leave a fee of 33.90.

## 2. The price

- **It is one single book.** In 124 of 124 pairs of books read at the same moment, each offer to sell Up was the offer to buy Down seen backwards, with the same size. `python3 scripts/books.py`
- The post says that there are two separate books. The [documentation](https://docs.polymarket.com/concepts/prices-orderbook) says that orders of the two sides match each other when their prices add up to 1.
- So whoever sells Up at 0.43 and whoever sells Down at 0.53 should meet each other before a third one arrives. In 128 looks at today's books, the two best offers added up to 1.01 or more.
- **That it never happens is not proven.** Those were 25 seconds. How often and for how long is for phase 3.

## 3. The time

- **These markets do hold whoever takes an order.** The market of 01:00 UTC of December 27 has `itode: true`. That says that the delay exists, and not how long it is.
- 250 and 50 ms were both true, on different days. Since September 4 it is 150, and 100 was announced for December 18: see [sources](sources.md#the-delay-of-the-market).
- The 36 ms do not fit with that if they include the answer of the market. The post says that they are for signing the orders, so this does not decide anything.

## 4. The public account

It exists, and its total profit is 134,092 dollars, near the "more than 140,000" of the post. But:

| What was looked for | What there is |
| --- | --- |
| Any trade in the 8 days before the post | **None.** The last one is of December 18, 13:46 UTC, and its profit does not move after December 20 |
| Joining 3,430 pairs, in all its history | **None.** It has joined pairs 5 times in total, and never in a market of 15 minutes. The post claims 55 in 6 hours |
| A purchase of 3,400 to 3,460 shares, in what could be read | None. Its typical purchase is of 10 shares |

**And in any other account?** The time of the log, 01:01:50, is always 1 minute and 50 seconds after a market opens, in any time zone of whole or half hours. In the 60 markets that fit, over the 30 hours before the post, there are 53,957 trades. Nobody bought close to 3,430 of a side at that moment, and nobody bought 1,000 or more of both.

## What could not be checked

- The purchases of all its history. The service cut 14 of 40 weeks. The list of joined pairs did come whole.
- If the log is of another account, or of a day before those 30 hours.
- The video of the post. Only the text was read.
