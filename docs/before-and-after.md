# Before and after the change of fees, and the sure profit

Done on 2026-12-28, with [the rule](before-and-after-rule.md) written before calculating the sure profit. The numbers are in `results/before-and-after.json` and `results/sure-profit.json`, and each page of [the report](../report/index.html) shows its own. **No answer changes.**

## The public accounts

The change is of 2026-11-20, 23:59 UTC. Dollars, with fees and rebates.

| Account | A day before | A day after | Rebates before | Rebates after |
| --- | --- | --- | --- | --- |
| 810 a day | 889, in 353 days | **8,** in 37 days | 28,991, 9% of the profit | 0 |
| 541 a day | 454, in 37 days | -514, in 37 days | 5,032, 30% of the profit | 2,208 |
| 2,500 a day | 2,622, in 230 days | 659, in 37 days | 12,780, 2% of the profit | 0 |

- **The three earn less after, and that does not prove why.** The one of 810 was already falling: 344 a day in November before the change. The one of 541 still earned 482 a day from the change to its post, and lost everything in the 3 days after it, with other trades.
- **Losing the rebates explains a small part.** Without them, the one of 810 went from 806 a day to 8.
- **What the platform says that it paid and what the accounts received agree.** In 810 only 448 dollars are left without a name, and in 541 about one. In 2,500 they are 7,789, all before the change, and the source does not say of what.

## The simulation

It adds no rebate. This is what it would have, with its own volume, being the first of the queue and with 500 ms:

| Case | Profit a day, before and after | Rebate a day, before and after |
| --- | --- | --- |
| 810 a day | -14,505 and -16,727 | 1,407 and 415 |
| 541 a day | -4,215 and -5,018 | 307 and 45 |
| 2,500 a day | 1,266 and 1,227 | 21 and 0 |

**With the rebate, 810 and 541 still lose.** The two that take, 134.60 and the one on paper, have no rebate for waiting.

**134.60 has a way out, and nobody claims it.** With 25% of the fee back 73.63 dollars are left, more than half of the claim. It asks for 1,000,000 dollars of weighted volume in 30 days. The post does not speak of it, and the account that it links has none.

## The sure profit: buying over 0.90

What it needs is (dollars + fee) / shares, and what it had is shares that won / shares. The profit is for each 100 dollars, with its 95% interval.

| Who, over 0.90 | Rate | Needs | Had | Profit | Markets that lost | Answer |
| --- | --- | --- | --- | --- | --- | --- |
| All who took | 0.07 | 97.05% | 97.65% | 0.62 (-0.23 to 1.40) | 48 of 739 | Not known |
| All who took | 0.05 | 96.92% | 97.21% | 0.30 (-0.58 to 1.12) | 74 of 1,124 | Not known |
| All who waited | 0.07 | 97.43% | 98.14% | 0.73 (-0.36 to 1.58) | 39 of 739 | Not known |
| **All who waited** | 0.05 | 97.83% | 98.82% | **1.01 (0.56 to 1.42)** | 52 of 1,124 | **It earned** |
| 810, first of the queue | 0.07 | 94.94% | 95.24% | 0.31 (-1.53 to 1.99) | 35 of 611 | Not known |
| 810, first of the queue | 0.05 | 95.15% | 96.48% | 1.40 (-0.03 to 2.69) | 51 of 916 | Not known |
| 810, last of the queue | 0.07 | 93.90% | 92.88% | -1.09 (-3.82 to 1.42) | 34 of 552 | Not known |
| 810, last of the queue | 0.05 | 93.99% | 94.36% | 0.39 (-1.80 to 2.37) | 51 of 835 | Not known |
| 2,500, first of the queue | 0.07 | 99.16% | 99.82% | 0.67 (0.28 to 0.88) | 1 of 734 | Not known |
| 2,500, first of the queue | 0.05 | 99.21% | 99.77% | 0.57 (0.21 to 0.81) | 2 of 1,122 | Not known |
| 2,500, last of the queue | 0.07 | 99.17% | 98.74% | -0.44 (-3.13 to 0.99) | 1 of 104 | Not known |
| 2,500, last of the queue | 0.05 | 99.22% | 98.94% | -0.28 (-1.96 to 0.85) | 2 of 203 | Not known |

- **It is not free money, and it is not a lie either.** Who waited earned about 1 dollar for each 100 with the fee of today, all of them together. In each of the seven days they were over zero.
- **Being right 97 of each 100 can be a loss.** That is why the hits alone say nothing.
- **The post of 810 says 1.5 to 3% from 0.90 up.** None of its four results gets to 1.5, and the four intervals go through zero.
- **2,500 has more hits than it needs only if it is the first of the queue,** and with 3 losses in 1,856 markets nobody can say how often they come.
- **Somebody pays for it:** whoever took at 0.90 or less lost in the seven days.

## How it was checked

- What who took and who waited earned adds up to minus the fees, in each of the seven days.
- The purchases of the cases add up to the same profit as in phase 3, in all the ways.
- One hour of real trades was added up apart, from the notices as they came: the same shares, dollars and hits.
- October 25 was calculated twice, and gives the same byte by byte. The other six days, once.

## What could not be checked

- If a new account could be one of those who waited. The real place in the queue is not seen.
- How many accounts are behind those who waited. A few big ones can have most of the profit.
- The rebates of before May 10, and the ones for whoever takes before November 3: the table has no row.
