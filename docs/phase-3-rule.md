# The rule of phase 3

Written on 2026-12-27, before the simulator exists and before having any file of the dataset. It does not change after seeing the results. If phase 2 finds something that makes a part impossible, it is written below as a change, with its date and why.

**The question:** with the real book of those days, does the strategy of each post still earn after fees, delays and orders that only fill in part?

**Changed on 2026-12-27,** by the owner, before the simulator exists and before any result: [the clocks](#the-clocks-before-any-case) go first, four extra delays are always in a table, and an advantage that only lives with a short delay is not called "survives".

**Changed again on 2026-12-27,** approved by the owner after seeing the day of phase 2, and before having any of the eight days: [which markets are good](#which-markets-are-good).

## Which markets are good

The recorder connects again in each market and loses its first seconds, so [phase 2](phase-2.md) could not accept any. For the eight days, a market is good if:

1. **Its recording is whole in its first 15 seconds:** there is a full picture of Up and of Down.
2. **At least 99% of the pictures** after that are equal to the rebuilt book, at the time that each picture says.
3. **After it is whole, nothing is cut:** the connection does not fall, and there are never more than 5 seconds without a message.
4. **It is possible:** the best purchase is under the best sale in 99.9% of the messages.

A day is enough with the same limits as before: 90% of its 288 markets, or 50% for a part.

**No case does anything before its market is whole.** The ones that begin at the start of a market, 810 and 541 dollars a day, begin late, and the report says how many seconds. November 24 passes this rule with 275 markets, but the rule was made by looking at it, so that proves nothing.

## The clocks, before any case

`scripts/clocks.py`. It runs before any case that uses more than one source.

1. **Two times for each piece of data, never mixed:** the one that the source says, and the one when it was received. If the second does not exist, it is empty, and not a copy of the first.
2. **The sources are compared at the start, the middle and the end.** It reports how far one is from the other, and if it grows.
3. **A strategy only sees what had already arrived.** If nobody knows when something arrived, a delay is assumed, and the report says how much and in how many pieces of data.
4. **The clocks are enough** if both sources have the time of reception in 90% of the time or more, and they do not move more than 50 ms around a line.
5. **If they are not enough, the answer is "cannot be checked",** and never "survives". Only a case that loses with every delay can still get "does not survive", because it loses with any clock.

**What it cannot separate:** one receiver cannot know if a source is 20 ms ahead or if its road is 20 ms shorter. It can know if the difference grows, because roads do not grow and clocks do.

**"No extra delay" is not zero.** The recorder of the dataset receives half of the book 140 ms late or more. That is already inside, and the extra delay goes on top.

**The case on paper** is the one that uses two sources: the book, and the price of Binance. The public files of Binance do not say when anybody received them. So on the eight days its clocks are not enough. It can only end as "does not survive" or "cannot be checked", unless there are days with both sources received by the same recorder.

## The days

**Changed on 2026-12-27,** decided by the owner before opening any result: **seven days, and not eight.** September 15 is not enough, and neither is September 16, the one that takes its place. In both, 0 of 288 markets are good: the recording lost changes of the book, and only about 96.5% of the pictures are equal. Asking for one day after another would be guessing. So the rate of 0.07 has three days, October 5 and 25 and November 14, and its intervals are wider.

Eight, only Bitcoin of 5 minutes, chosen here by date and evenly apart:

| Rate | Days |
| --- | --- |
| 0.07 | 2026-09-15, 2026-10-05, 2026-10-25, 2026-11-14 |
| 0.05 | 2026-11-26, 2026-12-01, 2026-12-06, 2026-12-11 |

- They are 29.4 GB in total. The owner has to say yes to that size.
- Each one goes through [the rule of good markets](#which-markets-are-good). If one is not enough, the next day takes its place, and it is said.
- **The day of phase 2, November 24, does not count.** It is for building.
- Only the good markets are used.

## How an order is filled

1. **No look-ahead.** A decision only uses data that had already arrived, as [the clocks](#the-clocks-before-any-case) say. The same instant is too late.
2. **The extra delay** goes from the moment when the data arrived to the order reaching the market: 0, 50, 100, 250, 500 and 1,000 ms. An order that takes waits 150 ms more, the delay of the market in those days.
3. **An order that takes** gets only what is there when it arrives, level by level, up to its limit. It pays shares x rate x price x (1 - price). If the post says all or nothing, it is all or nothing, and each side is apart: one can fill and the other not.
4. **An order that waits** pays nothing and receives no rebate. It is tried in two ways:
   - **Best:** it is the first of its queue. Any trade at its price fills it, up to the size of the trade.
   - **Worst:** it is the last. Only a trade at a worse price fills it.
5. If an order that should wait crosses the book when it arrives, it takes, and pays.
6. What is bought is kept until the result, unless the post says otherwise. The result is the one that the market published.
7. The orders of the simulator do not change the book that comes after. That is in favour of the strategy.

## What each case does

What the post leaves out is tried in all these ways. None is chosen later.

| Case | What it does | Tried in all these ways | Delay that decides |
| --- | --- | --- | --- |
| 134.60 net | Buys Up and Down, 3,430 of each, all or nothing | When the two cost 0.96 or less, and when anything is left after the fee | 50 ms. It says 36 to sign |
| 810 a day | From the start, an order at every cent on both sides, again every 5 seconds. Takes them away in the last minute | 3 dollars in each order, best and worst queue | 100 and 500 ms |
| 541 a day | After the start, waits on both sides with 2.80 dollars | At the best purchase, 1 cent and 2 cents under it. Best and worst queue | 100 and 500 ms |
| 10,000 on paper | Takes 100 dollars, once in each market, when its chance and the price differ by more than 0.20, with 10 to 290 seconds left, and pays up to 0.02 more | The values of its code, read and written again. The price of Bitcoin comes from the public files of Binance | 500 ms. It says about 300 |
| 2,500 at 99 cents | Buys at 0.99 to 0.999 near the end, and keeps it | In the last 60, 30 and 10 seconds. With 100 and 1,000 dollars. Taking, and waiting in both queues | 100 and 500 ms |

- **134.60** is about markets of 15 minutes, and there is no detailed data of those. The ones of 5 are tried in their place.
- **2,500** also has tiny bets under 0.10 that gave 38% of its profit. It does not say how it chooses them, so they are left out, and it is said.
- **68 to 5,249** is not in Polymarket, and does not enter.

### The details, before the eight days

Added on 2026-12-27, before having any of the eight days and before running any case. They say how each line of the table was understood.

- **134.60:** what 3,430 shares cost is read level by level in the book that it sees. It sends both orders at once, with the last price that it needs. If only one is filled, it sells it at once, as the post says. Selling Up is the same as buying Down, so it buys the other side at any price, and pays that fee too. It can try again after each answer.
- **810:** every 5 seconds it puts 3 dollars at each cent under the best sale where it has nothing waiting. An order stays until it is filled or until the last minute.
- **541:** one order for each side, that follows the best purchase. When it is filled, it puts another. It goes on until the end, because the post does not say when it stops.
- **2,500 taking:** from its second on, it takes any side for sale at 0.99 to 0.999, until its money for that market is used. **Waiting:** its order follows the best purchase of the side that is at 0.99 or more, and leaves if that falls under 0.99.
- **10,000 on paper:** the chance is the one of its code. The result depends on the average price of the last 60 seconds against the 60 before the start, the price moves without a direction, and its speed is the one of the last 10 minutes, times 1.2. The code uses Chainlink with Binance. Here everything comes from Binance, because there is no Chainlink for the days of December. **It is assumed that each price of Binance arrives 100 ms after its time.** The first market of each day is left out, because it needs the minutes before.
- **Its own fills:** a strategy knows them at once. That is in favour of it.
- **Trades filled** are orders with something filled.
- **Fewer than 100 trades filled with no extra delay** is always "cannot be checked", also if they lose. With a delay, fewer trades can be the reason why an advantage ends, so "only works if you are faster" goes before counting them.
- **Each way has its own answer,** the first of the table below that fits. If all the ways of a case agree, that is the answer of the case. If not, it "cannot be checked", and all are shown.
- **An order that waits is only filled by a trade,** as said above. If the sellers come down to its price and nobody trades, it keeps waiting.

## The four controls, before any case

No case runs until the four pass, and until each one has been seen failing with something broken on purpose.

| Control | It passes if |
| --- | --- |
| **A planted arbitrage:** Up and Down at 0.45 each, 100 shares, for one second | With no fee and no delay, it finds exactly 10 dollars. With 1,000 ms of delay, it finds nothing |
| **Random purchases** that take, 2,000 or more, with a fixed seed | What they lose is what they paid in fee and in distance to the middle price, inside the 95% interval |
| **The same limit order,** taking and waiting | It pays the exact fee when it takes, and zero when it waits |
| **A cheater** that knows the result | It is right in every trade, and earns more than any case |

## The answer of each case

**The interval** is the 95% of the profit of each day, shuffling whole hours 10,000 times, with a fixed seed.

| Answer | When |
| --- | --- |
| **Only works if you are faster than X ms** | It earns with no extra delay, and stops earning at 50, 100 or 250 ms. X is the first delay where it stops. This goes before "survives" |
| **Survives in the simulation** | In all the ways that were tried, and with the delay that decides: it earns, the low end of the interval is over zero, it still earns without its best day, and it keeps half or more of the claim if they can be compared |
| **Does not survive** | In all the ways: it loses, or keeps less than half of a claim that can be compared |
| **Cannot be checked** | Some ways survive and others do not, there are fewer than 100 trades filled, the clocks are not enough, or the data does not have what it needs. It says which |

- **When a claim can be compared:** when it is from the same market and the same size. The 810 is of three coins, the 541 includes 15 minutes, and the 2,500 includes other coins, so for them only earning or losing decides. For 134.60, it is 134.60 in each pair: the size is the same, and the profit of a pair does not depend on how long its market lasts. For the one on paper, it is the 9.92% of each bet, from phase 1.
- **The two rates are shown apart.** If a case survives with one and not with the other, that is its answer.

## What is always shown

- **A table with the profit of each case with 0, 50, 250 and 1,000 ms of extra delay,** and the other two delays apart.
- How far the clocks are at the start, the middle and the end, and how many pieces of data have an assumed delay.
- **For each order that waited,** how much the middle price moved 1, 5 and 30 seconds after it was filled. Against it means that whoever sold knew more.
- **How often Up plus Down cost less than 1,** before and after the fee, for how long, and with what size.
- For the one on paper, the part that is filled at about 300 ms, against the 54% that it says it had. If they are far apart, the simulator or the post is wrong, and it is said.
- How many trades, how many markets and the worst day.

## What it will not say

- That a strategy will earn. Only what happened with these days, this size and these rules.
- If the person of the post did what the post says.
