# Sources

Read on 2026-12-27. "Declared" means that the source says it, and that it was not measured here.

## Fees by date

`fee = shares × rate × p × (1 − p)`, only for whoever takes an order that was there. Rounded to 5 decimals. [Fees](https://docs.polymarket.com/trading/fees).

| Market created or traded | Bitcoin, 5 and 15 minutes | Rest of crypto | Where it says so |
| --- | --- | --- | --- |
| January to March 2026 | Another curve, with a peak of 1.56% at 0.50 | The same | [Changelog](https://docs.polymarket.com/changelog/predictions), January 5, February 12 and March 1. The formula was not looked for |
| In copies of May 10, September 6, October 28 and November 3 | 0.07 | 0.07 | [Internet Archive](https://web.archive.org/web/20261028115608/https://docs.polymarket.com/trading/fees.md) |
| Since 2026-11-20, 23:59 UTC | **0.05** | **0.01** | [Changelog](https://docs.polymarket.com/changelog/predictions), November 20, and the page of fees |

What the markets answer today is in `reference/fees.jsonl`: 0.05 for Bitcoin and 0.01 for Ethereum, Solana and XRP, with a minimum of 5 shares.

**What the API answers for closed markets.** At 15:00 UTC of each day, in markets of 5 minutes:

| Days | Bitcoin | Ethereum | The documentation of that day |
| --- | --- | --- | --- |
| August 22, September 10, October 1 and 15, November 1 and 15 | 0.01 | 0.01 | 0.07 |
| December 1, 10 and 20 | 0.05 | 0.01 | 0.05 and 0.01 |

The code of one of the cases, from October, also uses 0.07.

It is not known why. The markets before November 20 have the type `crypto_fees_v2`, the same as Ethereum today, so the API may be giving the present rate of that type.

## Rebates

Both change on 2026-11-20 at 23:59 UTC. The table that the code uses, with the dates and the sources of each row, is `reference/fee-table.toml`: `python3 scripts/fees.py` shows it. Read on 2026-12-28.

| Who | Before | Since then |
| --- | --- | --- |
| Whoever waits | 20% of the fee of whoever took its orders, without a minimum volume. [Copy of November 3](https://web.archive.org/web/20261103220858/https://docs.polymarket.com/programs/maker-rebates.md) | By volume in 30 days: 0% under 200,000 dollars, then 3%, 7%, 10% and 15%. [Maker rebates](https://docs.polymarket.com/programs/maker-rebates) |
| Whoever takes | From 3% with 2,000 dollars of volume to 50% with 10 million. [Copy of November 3](https://web.archive.org/web/20261103220740/https://docs.polymarket.com/programs/taker-rebates.md) | 0% under 200,000 dollars, then 10%, 25%, 40%, 50% and 60%. [Taker rebates](https://docs.polymarket.com/programs/taker-rebates) |

- The volume is weighted: shares x price x (1 - price). So 200,000 of it are at least 800,000 shares.
- `rebateRate`, which says 0.2, is of the market and not of the account: [Market details](https://docs.polymarket.com/market-data/market-details).
- **What an account was really paid for waiting** is public, by the day when it was earned: `https://clob.polymarket.com/rebates/current`, in the page of maker rebates. It is paid the day after. In 810 and in 541 a day it explains all the other income but 448 dollars.
- **What an account has today** is public too: [taker tiers](https://docs.polymarket.com/api-reference/rebates/get-taker-tiers-for-addresses) and [maker tiers](https://docs.polymarket.com/api-reference/rebates/get-maker-tiers-for-addresses). On 2026-12-28 none of the four public accounts of the posts gets anything back for taking, and the one of 134.60 had zero volume taking in 30 days.
- **Not found:** the rate between March 30 and May 10, and when the rebate for whoever takes began. The table has no row for those days, and the code fails if it is asked for one.

## The delay of the market

For whoever takes an order, in crypto. From the [changelog](https://docs.polymarket.com/changelog/predictions).

| Since | Delay |
| --- | --- |
| Before 2026-08-17, 11:00 UTC | 250 ms |
| 2026-08-17, 11:00 UTC | 50 ms |
| 2026-09-04, 14:00 UTC | 150 ms |
| 2026-12-18, between 15:00 and 16:00 UTC | 100 ms, **announced and not confirmed** |

**A user mentions 50 ms.** It was true from August 17 to September 4, and the source is the official one. The 20 ms of June 10 are of another product, the perpetual futures.

While it is held, an order cannot be cancelled: [Order lifecycle](https://docs.polymarket.com/concepts/order-lifecycle).

The markets of today have `itode: true`, which says that the delay exists and not how long it is.

## How the winner is decided

Since 2026-08-07, with an average of prices and not with the last one. In 5 minutes it is the average of 60 seconds since August 14, and of 30 before. In 15 minutes it is of 60. [Changelog](https://docs.polymarket.com/changelog/predictions).

## Perpetual futures

0.02% for whoever waits and 0.05% for whoever takes, of a regular account in Binance: [Futures fees](https://www.binance.com/en/support/faq/360033544231). Declared, and read in a search and not in the table of the exchange. The case of 68 to 5,249 does not say its exchange, so it is only a range.

## Public accounts

`https://data-api.polymarket.com/v2/`, with no key. `trades` does not say the fee. `activity` has the trades and the joined pairs. `user-pnl` has the profit by day: `economic_pnl` is positions plus rebates, after fees, and a point at midnight closes the day before. It is documented [here](https://docs.polymarket.com/api-reference/data-api/overview).

It answers with an error 503 when a week has too many trades, so a search must say which weeks it could not read.

## Data

Declared. Nothing of the two datasets was downloaded.

| Dataset | Days | Detail | Terms | Watch out |
| --- | --- | --- | --- | --- |
| [polydata5/polymarket-updown-5m-ws](https://huggingface.co/datasets/polydata5/polymarket-updown-5m-ws) | 2026-08-21 to 2026-12-26, and it grows every day | Every change of the book, with full pictures. Seven coins | CC BY 4.0, and the terms of Polymarket. It asks to accept conditions with an account | 838 GB. **Only 5 minutes.** Bitcoin lacks 5 to 13% of its changes since December 14 |
| [BrockMisner/polymarket-crypto-5m-15m](https://huggingface.co/datasets/BrockMisner/polymarket-crypto-5m-15m) | 2026-01-09 to 2026-03-13 | One picture every 10 seconds, with 10 levels. Four coins | MIT | 1.2 GB. Too slow for arbitrage, and with the old curve of fees |

Other gaps of the first one: the price of the coin is missing from November 30 to December 16, and there are almost no orders on December 14 from 06:05 to 07:55 UTC, when trading stopped.

**Its files,** seen in the public list on 2026-12-27, without opening them. Without an account they answer 401.

- One file each day and coin, in gzip, with every message as it came. Bitcoin is 2 to 6 GB a day.
- There is no file of Bitcoin from August 23 to September 8, nor of October 13. The one of September 9 is almost empty.
- The time of the market is inside each message, apart from the one of the recorder.

**Days of Bitcoin that look useful,** with one single rule each, to decide in phase 2:

| Days | Rate | Delay |
| --- | --- | --- |
| September 10 to November 20 | 0.07 | 150 ms |
| November 21 to December 13 | 0.05 | 150 ms |

## The price of Bitcoin

[Public files of Binance](https://data.binance.vision/), with no account: every trade of one day in 13 to 15 MB. Two days were checked, and they are there. Only the case on paper needs it, because the dataset has no price of Binance before December 16.

## The open simulator

[evan-kolberg/prediction-market-backtesting](https://github.com/evan-kolberg/prediction-market-backtesting), version `c76e77a` of 2026-05-16, which is still the last one. Read, and not installed or run.

- In [`fee_model.py`](https://github.com/evan-kolberg/prediction-market-backtesting/blob/c76e77a/prediction_market_extensions/adapters/polymarket/fee_model.py), every limit order counts as if it had waited in the queue. It pays no fee and receives a rebate of 20% in crypto, even if it was filled at once.
- The file is LGPL-3.0, so nothing is copied from it.
