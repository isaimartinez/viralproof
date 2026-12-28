# The rule of the simple options and of the small sample

Written on 2026-12-27, before calculating any of its numbers, and after knowing the answers of [phase 3](phase-3.md). So it explains those answers and **cannot turn a no into a yes**. Only the first part can change an answer, and only to "cannot be checked".

## The model already knew the end

If a language model decides, and the test uses days up to the date where its knowledge ends, the answer is **"cannot be checked"**. The same if that date is not known. Only what was tested live, after that date, counts. An old test with a new date does not: a model can be chosen after seeing which one did well.

The arithmetic can still say no: it does not depend on any day.

## It earned, but less than doing nothing

Each case is compared with two simple options, with the same markets, the same days, the same fee and the same delay:

1. **Not trading:** 0.
2. **Always buying the favorite:** the side with the higher best purchase. Once in each market, taking, 100 dollars, up to 2 cents over the best offer. If nobody sells it, it does not buy.

When it buys: in the middle of the market, at the second 150. For the case that buys near the end, 2,500 a day, 30 seconds before the end. The two moments are shown for all.

What is compared is the profit for each 100 dollars bought, with 500 ms of delay, because the sizes are different. The favorite has a 95% interval, shuffling whole hours, as in phase 3. For each way and each rate:

| The case | Then |
| --- | --- |
| Earns 0 or less, or less than the low end of the favorite | It does not beat them |
| Earns more than 0 and more than the high end of the favorite | It beats them |
| Anything else | It is not known |

It falls in the trap if no way beats them with any rate. It does not fall if all beat them with both. In between, or if the case itself could not be tested, it could not be checked.

## Small sample

An operation is **one market**: all that is bought in it is won or lost with the same result. For the way that earns most, with 500 ms, and with the days of the two rates together:

- how many operations there are,
- the profit, and what is left without the 3 best ones.

It falls if there are fewer than 100 operations, or if a profit becomes a loss without the 3 best. A trade that the post shows counts as one operation.

## What it left out

If there is data: the markets where it bought nothing, the orders that were sent and not filled, and what the post itself says that it dropped. If there is no data, the report says so. It has no answer, only numbers.
