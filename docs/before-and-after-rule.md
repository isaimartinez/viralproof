# The rule of before and after the change of fees, and of the sure profit

Written on 2026-12-28, before calculating the sure profit. The answers of [phase 3](phase-3.md) were known. The sums of the three public accounts before and after the change **had already been seen** while checking the source, so that part explains and decides nothing. **No answer changes with any of this.**

## Before and after

The cut is the one of the platform: **2026-11-20, 23:59 UTC**. The rates come from `reference/fee-table.toml`, each with its dates and its official source. A day without a row in the table has no rate: it is an error, and not the nearest one.

- **Public accounts.** Whole UTC days: until November 20 is before, and since the 21st is after. That leaves one minute of the 20th on the wrong side.
- **Simulation.** The three days with 0.07 are before, and the four with 0.05 are after. They are other days too, so a difference is not only of the fee.
- **One trade.** What is left with each rate.

## What comes from rebates

- **Public accounts:** what the platform itself says that it paid for waiting, by the day when it was earned. It is paid the day after, so what was paid on the 21st is of before. Any other income is shown apart.
- **Simulation:** nothing is added to the profit, as until now. Apart, what the rebate would be: before, 20% of the fee of whoever took its orders. After, the part of its tier, with the volume that the simulation itself would have in 30 days, buying each day the same as in the average one.
- **Whoever takes** gets back a part that depends on its own volume, and no post says it. So it is not added. If some tier would change the answer of a case, its page says which one and what volume it asks for.

## The sure profit

The claim: buying over 0.90 is almost free money. The test, with every purchase **over 0.90** of the seven days:

- **What it needs:** (dollars + fee) / shares. Each share that wins pays 1, so with fewer hits than that it loses.
- **What it had:** shares that won / shares.
- The two are by shares, because that is what decides if it earns. Next to them, how many markets and how many of them lost.

Who is looked at:

1. **All the real trades** of the good markets, in their five minutes: who took and who waited. Selling Up at 0.05 is the same as buying Down at 0.95, and counts as that.
2. **The purchases of each case** in the simulation, with 500 ms: the way that earns most, and the same one being the last of the queue.

By price: over 0.90 to 0.95, over 0.95 and under 0.99, and 0.99 or more. By rate, never the two together. The interval is of 95%, shuffling whole hours, as in phase 3.

| What comes out | The answer |
| --- | --- |
| The high end of the profit is under zero | **It lost** |
| The low end is over zero, and at least 10 markets lost | **It earned** |
| Anything else | **Not known** |

The 10 markets are there because without losses to look at, the interval cannot see the one that is missing: it is the trap of the rare loss. **All the prices over 0.90 together decide.** The three parts are only shown.

## The repeated posts

A post that tells the same case again goes in the card of the first one, with its date. It is not a new case and **it is not more evidence**: the count of cases, the answer and the numbers stay the same. If it links the same account, the card says so.

## The screen of the video

What a video shows is a demonstration, and not a trade that was checked. It can explain an idea with its numbers. No result comes from it.
