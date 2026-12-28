---
name: trampas-de-backtest
description: The traps that make a losing strategy look like a winner (wrong fee, limit orders that take, clocks, orders that always fill, best period, many versions, dead wallets). Read it before giving ANY verdict about a case in this repository - "does not survive", "survives", "only works if you are faster", "cannot be checked" - and before writing a report, a results document, a post or a summary with a result.
---

# Backtest traps

Read this before any verdict. A verdict without its list of traps is not finished.

## How to use it

1. Go through **every** trap below, for the case at hand.
2. Give each one a state in `traps/cases.toml`, with a note that says how it is known:
   - **checked:** somebody looked, with a number, a test or a document. Say if the case falls in it.
   - **does not apply:** and why.
   - **could not be checked:** and what is missing.
3. Run `python3 scripts/traps.py`. It fails if a case has a trap without a state.
4. The final report lists all of them, with its state. **Never say "no problems" if something was not checked.** Say what was not.

Rules:

- A trap without a case of ours says **No case yet.** Never invent an example.
- A trap that code can detect has a test in `tests/test_traps.py`: a false strategy that falls in it. It has to look like a winner with the trap, and fail without it.
- When a new case shows another trap, add it at the end with its date, its five lines and its test, and give it a state in every case.

## The traps

### fixed-fee: a fixed fee, and not the one of the market

Added on 2026-12-27.

- **The error:** taking one fee for everything, or the one that somebody says, and not the one of that market on that day.
- **Why it fools:** the fee grows with the shares and is highest near 0.50. A trade that earns before the fee can lose after it.
- **How it is detected:** calculate each fee again with the rate of its day, from `docs/sources.md`. Test: `FixedFee`.
- **How it is fixed:** shares x rate x price x (1 - price), for each fill. Never the rate of the API for an old market: it answered 0.01 when it was 0.07.
- **Our case:** 134.60 net. It says 2.60 of fee, and it is 84.76 with 0.05. 52.44 dollars are left, and not 134.60.

### always-maker: a limit order that is always taken as one that waits

Added on 2026-12-27.

- **The error:** giving zero fee to every limit order, because "limit orders wait".
- **Why it fools:** a limit order that arrives at a price that is already for sale takes, and pays. With a delay it happens more.
- **How it is detected:** look at the book when the order arrives, and not when it was sent. Test: `AlwaysMaker`.
- **How it is fixed:** if it crosses when it arrives, it pays the fee and waits the delay of whoever takes. Only what rests in the queue is free.
- **Our case:** 2,500 a day at 99 cents. The post does not say if it takes or waits. Whoever assumes that it waits misses the 66,360 dollars of fees that its account paid.

### clocks: clocks that do not agree

Added on 2026-12-27.

- **The error:** joining two sources by the time that each one says, as if both had arrived at that moment.
- **Why it fools:** a few milliseconds of difference let the strategy see a price before anybody could. It looks like a prediction.
- **How it is detected:** `scripts/clocks.py` at the start, the middle and the end, and the profit with 0, 50, 250 and 1,000 ms more. Test: `Clocks`.
- **How it is fixed:** two times for each piece of data, and only what had arrived is used. If the clocks are not enough, the answer is "cannot be checked".
- **Our case:** 10,000 on paper. It needs the price of Binance, and its public files do not say when anybody received them.

### always-filled: orders that always fill

Added on 2026-12-27.

- **The error:** counting each order as filled, whole, at the price that was seen.
- **Why it fools:** the good offers go away before the order arrives, and the bad ones stay. The trades that are missed are the winners.
- **How it is detected:** compare what was sent with what was filled, and the result of both groups. Test: `AlwaysFilled`.
- **How it is fixed:** fill only with what the book has when the order arrives. For the ones that wait, try the best and the worst place in the queue.
- **Our case:** 10,000 on paper. With real money it says that 54% was filled, that most of the missed ones were winners, and that those days lost.

### best-period: only the best period

Added on 2026-12-27.

- **The error:** showing the best days, or an average that hides that the good ones are over.
- **Why it fools:** with enough days there is always a good month. It does not say what happens now.
- **How it is detected:** profit by day and by month, without the best one, and after the post. Test: `BestPeriod`.
- **How it is fixed:** the days are chosen by date before seeing them, and it has to earn without its best day too.
- **Our case:** 810 a day. It is true as an average of 342 days, 892. In the 48 days after the post it earned 185 a day.

### many-versions: many versions, and only the winner is shown

Added on 2026-12-27.

- **The error:** trying many versions with the same data and showing the best one, without saying how many there were.
- **Why it fools:** among hundreds of versions that only toss a coin, some pass any limit by luck.
- **How it is detected:** ask how many were tried. All of them are judged, and not only one. Test: `ManyVersions`.
- **How it is fixed:** the versions are written before the test, all are shown, and one that wins alone is not enough. The winner needs new days.
- **Our case:** No case yet.

### dead-wallets: wallets that are already gone

Added on 2026-12-27.

- **The error:** judging a method by the accounts that can be seen today.
- **Why it fools:** the ones that lost everything closed, or nobody writes about them. Only the survivors are left to look at.
- **How it is detected:** it needs a list of accounts made in the past, with all of them followed until the end. **No code of ours can see an account that is not there, so it has no test.**
- **How it is fixed:** start from everybody who traded on an old day, and not from the ones of a post. Without that, say that it could not be checked.
- **Our case:** No case yet.

### rare-loss: a loss that has not come yet

Added on 2026-12-27.

- **The error:** taking many small profits without a loss as a proof, when one loss takes back a hundred of them.
- **Why it fools:** the days look steady, and the interval is narrow. Shuffling the hours cannot show a loss that is not in the data.
- **How it is detected:** count the losses, and compare the most that could be hidden, with 95%, with what the price allows. `scripts/bets.py` does it. Test: `RareLoss`.
- **How it is fixed:** enough purchases to exclude it. At 0.99 without a loss, about 300. At 0.995, about 600.
- **Our case:** 2,500 a day at 99 cents. Taking in the last 30 seconds, 265 purchases of 1,000 dollars and none lost. That still allows 1.12% of losses, and it stops earning at 1.07%.

### lucky-few: a few lucky purchases make all the profit

Added on 2026-12-27.

- **The error:** looking only at the total, when a few cheap purchases that won are more than all of it.
- **Why it fools:** the total is over zero, and buying at 0.10 gives ten times the money when it wins.
- **How it is detected:** the interval of the days, and the profit without the 5 best purchases. `scripts/bets.py` does it. Test: `LuckyFew`.
- **How it is fixed:** the low end of the interval has to be over zero, and the report shows what is left without the best ones.
- **Our case:** 10,000 on paper. In three days with 0.07 it earns 1,378 dollars, and loses 2,439 without its 5 best purchases of 198.

### knew-the-end: the model already knew the end

Added on 2026-12-27.

- **The error:** a language model decides, and the test uses days from before its knowledge ends.
- **Why it fools:** it has read what happened. It looks as if it predicts, and it remembers. No delay and no fee shows it.
- **How it is detected:** ask if a model decides, which one, and until when it knows. Compare that date with the first day of the test. Test: `KnewTheEnd`.
- **How it is fixed:** the answer is "cannot be checked". Only what was tested live, after that date, counts. If the date is not known, it does not count either.
- **Our case:** No case yet.

### less-than-nothing: it earned, but less than doing nothing

Added on 2026-12-27.

- **The error:** showing a profit alone, without what a simple option gives with the same days.
- **Why it fools:** if the favorite wins a lot in those days, almost anything that buys it earns. The strategy adds nothing, or takes away.
- **How it is detected:** the same markets, fee and delay for two options: not trading, and always buying the favorite. `scripts/simple.py` does it. Test: `LessThanNothing`.
- **How it is fixed:** next to each profit goes the one of the simple options, for each 100 dollars bought. It has to beat both.
- **Our case:** 810 a day. At best it loses 7 dollars of each 100 that it buys, in the simulation. Not trading loses nothing, and the favorite loses 1 to 6.

### small-sample: a small sample

Added on 2026-12-27.

- **The error:** giving a result without how many operations it comes from.
- **Why it fools:** with a few operations, two or three decide everything. A percentage of 11 trades looks the same as one of 1,100.
- **How it is detected:** count the operations, one for each market, and take out the 3 best. `scripts/simple.py` does it. Test: `SmallSample`.
- **How it is fixed:** at least 100 operations, and a profit that is still a profit without the 3 best. The report always says both numbers.
- **Our case:** 68 to 5,249. It is 11 trades with the whole balance, and it does not give the profit of each one.

### sure-profit: the sure profit

Added on 2026-12-28.

- **The error:** taking a purchase over 0.90 for almost free money, because it is right almost always.
- **Why it fools:** 9 of each 10 are right, and at 0.95 it needs more than 95 of each 100. One loss takes what 19 purchases earned, and it comes late.
- **How it is detected:** over 0.90, (dollars + fee) / shares is what it needs, and shares that won / shares is what it had. `scripts/sure.py` does it. Test: `SureProfit`.
- **How it is fixed:** the two numbers go together, with the 95% interval and how many markets lost. With fewer than 10 losses it is not known.
- **Our case:** 810 a day. It says that from 0.90 up it earns 1.5 to 3%. In the simulation it is -1.1 to 1.4%, and the interval goes through zero in its four results.
