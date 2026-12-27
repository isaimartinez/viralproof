# The rule of phase 2

Written on 2026-12-27, before having any file of the dataset. It does not change after seeing the results.

**The question:** is the dataset good enough to repeat a trade of a post inside the real book?

## The day

**2026-11-24, a Tuesday, only Bitcoin.** It was chosen by its rules and not by its content: the rate is 0.05, the delay of the market is 150 ms, the engine is the one before December 14, and it still has the price that decides each market. That leaves November 21 to 29, and this is the first normal working day that is not next to a weekend or a holiday.

It is only for building and adjusting. **It never counts for an answer in phase 3.**

## When a market of 5 minutes is good

All of these, inside its 5 minutes:

1. **It starts whole.** There is a full picture of Up and of Down before its first second ends.
2. **The rebuilt book is the real one.** At least 99% of the full pictures that come later are equal to the book rebuilt from the changes, level by level.
3. **Nothing is cut.** The connection does not fall, and there are never more than 5 seconds without a message.
4. **It is possible.** The best purchase is under the best sale in at least 99.9% of the messages.

## When the day is enough

| Answer | When |
| --- | --- |
| **Enough** | 90% or more of the 288 markets are good |
| **Enough for a part** | 50 to 90%. Phase 3 only uses the good ones, and says how many were left out and at what hours |
| **Not enough** | Under 50% |

## The clock

The delays of phase 3 start at 50 ms. The difference between the time of the market and the time of the recorder is measured. If it moves more than 50 ms between its 5% and its 95%, the time of the recorder is not used to decide anything. Only the one of the market is.

## What is reported and does not decide

- Size, messages, and time to read the day.
- How often Up plus Down cost less than 1, before the fee and after it.
- How many trades can be seen in the book: the size of their level goes down by what was traded.

These limits are choices, made before seeing anything.
