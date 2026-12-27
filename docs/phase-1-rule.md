# The rule of phase 1

Written on 2026-12-27, before `scripts/check.py` existed. It does not change after seeing the results. One thing was known already: the trade of 134.60 leaves 52.44, from [the first look](case-134-net.md).

## What counts

**Kept** is the part of the claimed profit that is left after recalculating it with the numbers of the post and the costs of its day. Each cost that the post does not say is tried at both ends of its range, and that gives a best and a worst case.

| Answer | When |
| --- | --- |
| **Does not survive** | Even the best case keeps less than half of what the post claims |
| **Passes the arithmetic** | Even the worst case keeps half or more |
| **Cannot be checked yet** | One end keeps half and the other does not, or a necessary number is missing. The answer says which one |

- **Half** is a choice. "Earns much less than it says" needs a number, and this one was fixed before the results.
- **"Passes the arithmetic" is not "survives".** That needs the real book, in phase 3. Here it only means that the numbers of the post can be true at the same time.
- For whoever waits in the queue the fee is zero, so what is taken out is the rebate: the platform can change it any day.

## What is shown and does not decide

- **The break-even:** how often it has to be right, or what difference of price it needs.
- **What the claim asks for:** profit in each trade, and trades in each day.
- **One bad trade in every N.**
- **A little worse:** for whoever waits, 0.1 cents worse in each share.

## When two numbers contradict each other

When a number of the post can be calculated from others of the same post, and the two differ by more than 5%. It is reported and does not decide, because the post may be measuring something else.
