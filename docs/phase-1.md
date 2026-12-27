# Phase 1: the arithmetic

On 2026-12-27, with no past data. [The rule](phase-1-rule.md) was committed before the code. `python3 scripts/check.py` repeats it, and every number here is in `results/phase-1.json`.

| Case | Answer | Kept of the claim | Why |
| --- | --- | --- | --- |
| 134.60 net in one trade | **Does not survive** | 14 to 39% | The real fee is 84.76 dollars, and not 2.60 |
| From 68 to 5,249 | **Passes the arithmetic** | 83 to 106% | Its numbers agree with each other. The problem is the streak |
| 541 a day | **Passes the arithmetic** | 80 to 100% | Without rebates, 433 a day are left. The margin is very thin |
| 810 a day | **Cannot be checked yet** | | The days, how many trades, and the rebates |
| 10,000 to 50,016 on paper | **Cannot be checked yet** | | How many trades, and how many win |
| 2,500 a day at 99 cents | **Cannot be checked yet** | | If it waits or takes, the size, how many trades, and how many win |

"Passes the arithmetic" does not mean that it earns. It means that the numbers of the post can be true at the same time.

## 134.60 net in one trade

- **Left: 52.44 dollars,** or 18.54 if it was before November 20.
- **Break-even:** the two sides have to cost less than 0.975 dollars together. At 0.96 there are only 1.5 cents left for each pair.
- **When one fails:** it says that 11 of 66 did. With the real fee, all the profit goes if each of those loses 262 dollars, 7.6 cents in each share.
- **It contradicts itself** in the fee: 2.60 against 84.76.

## From 68 to 5,249 dollars

- **The numbers agree.** The balances, the total and the fees fit with 11 wins of 2.5% at 20x. Its total of fees and its example give the same fee, 0.04% of each side.
- **It ends right before the loss.** The next signal takes 31 to 34% of the balance, and leaves 2,896 to 3,855.
- **With only one loss among the 11,** the most expensive case ends in 1,984, and with four, in 183.
- **Break-even:** going all in, it has to be right 48 to 52% of the times for the balance not to shrink.
- **The streak:** being right 60% of the times, 11 in a row come out once in 276 tries. With 50%, once in 2,048.

## 541 dollars a day

- **Rebates are 20% of the profit.** Without them, 26,420 dollars are left, 433 a day.
- **It earns 0.98 cents in each trade** of 2.80 dollars, without rebates.
- **With each share 0.1 cents worse,** 7,570 to 13,853 dollars are left of those 26,420. With 0.14 to 0.21 cents, nothing.
- **It contradicts itself** in the profit of each market: it says 0.7%, and its total gives 0.44% of what it buys. It may be measuring something else.

## 810 dollars a day

- It needs 0.94 dollars in each of the 864 markets of each day.
- With trades of 3 dollars that leave 1%, that is 27,000 trades a day.
- At 0.90 it has to be right 90% of the times, and 9 wins pay for one loss.

## 10,000 to 50,016 on paper

- **Break-even:** at 0.50 it has to be right 51.25% of the times today, and 51.75% with the fee of October.
- With one bet in each market, 4,032 at most, and 100 dollars fixed, each one had to leave 9.9%. With 3% of the balance, 1.3%.
- **The orders that it misses decide.** If the signal is right 60% of the times and 54% are filled, but the missed ones win 70%, the filled ones are right 51.5%. That is almost the break-even. The 60 and the 70 are examples, and not from the post.

## 2,500 dollars a day at 99 cents

- **One loss takes 99 wins** at 0.99, and 104 if it pays the fee. At 0.999, about 1,000.
- **One loss of the size of its example,** 28,946 dollars, takes 11.6 days of the claimed profit.
- If it takes orders at once in Bitcoin, the fee takes 5% of each win at 0.99.
- 38% of the profit that the author could assign comes from bets under 0.10. So the other 62%, 1,550 a day, needs at least 153,450 dollars going through each day.

## What was assumed

| Case | Assumed | Why |
| --- | --- | --- |
| 134.60 | Rate of 0.05 to 0.07 | The log does not say its day |
| 68 to 5,249 | Fee of 0.02 to 0.05% and slippage of 0 to 0.05%, in each side | The exchange is missing, and the post does not count the slippage |
| 541 | Average price of 0.40 to 0.60 | It buys both sides, and they add up to about 1 |
| 10,000 on paper | Price of 0.30 to 0.70, and rate of 0.05 to 0.07 | The price is missing. The rate changed after the paper |
| 2,500 | Rate of 0 to 0.05 | It does not say if it waits or takes |

## What this cannot say

- If the trades existed. Only the public history can, in phase 1.5.
- Who sold to the ones that wait, and if the price had already moved. That is phase 3.
