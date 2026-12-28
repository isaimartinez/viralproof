# Phase 3: the five cases with the real book

On 2026-12-27, with 1,863 good markets of Bitcoin of 5 minutes, in seven days. [The rule](phase-3-rule.md) was committed before having any of them, and [the controls](phase-3-controls.md) pass. Every number is in `results/phase-3.json` or `results/phase-3-bets.json`, except the ones that say otherwise.

| Case | With 0.07, three days | With 0.05, four days | Why |
| --- | --- | --- | --- |
| 134.60 net in one trade | **Cannot be checked** | **Cannot be checked** | It almost never happens: 4 orders filled with each rate, and they lost. [The arithmetic](phase-1.md) already said that it does not survive |
| 810 a day | **Does not survive** | **Does not survive** | Loses 6 to 11% of what it buys, with every delay and both queues |
| 541 a day | **Does not survive** | **Does not survive** | Loses 4 to 12% of what it buys, in the six ways |
| 10,000 to 50,016 on paper | **Cannot be checked** | **Cannot be checked** | It earns, but nobody knows when each price of Bitcoin arrived |
| 2,500 a day at 99 cents | **Cannot be checked** | **Cannot be checked** | It depends on the place in the queue, which public data does not show |

**None survives in the simulation, and none "only works if you are faster".** This is about the method as each post tells it, with these days and this size. It is not investment advice.

## Profit of each day, by extra delay

In dollars. When a case is tried in several ways, from the worst to the best.

| Case | Rate | 0 ms | 50 ms | 250 ms | 1,000 ms |
| --- | --- | --- | --- | --- | --- |
| 134.60 net | 0.07 | -309 | -320 | -58 | -165 |
| | 0.05 | -56 to 0 | -58 to 0 | -58 to 0 | -51 to 0 |
| 810 a day | 0.07 | -17,654 to -13,946 | -17,666 to -13,988 | -17,771 to -14,238 | -17,638 to -14,536 |
| | 0.05 | -19,708 to -15,990 | -19,768 to -16,126 | -19,914 to -16,359 | -19,960 to -17,024 |
| 541 a day | 0.07 | -18,421 to -2,502 | -13,928 to -2,313 | -12,986 to -2,907 | -13,530 to -4,953 |
| | 0.05 | -21,310 to -2,630 | -16,735 to -2,255 | -15,562 to -3,051 | -15,545 to -5,507 |
| 10,000 on paper | 0.07 | 1,927 | 1,805 | 1,348 | -89 |
| | 0.05 | 6,859 | 6,280 | 5,201 | 2,154 |
| 2,500 at 99 cents | 0.07 | -144 to 1,273 | -135 to 1,271 | -152 to 1,257 | -80 to 1,261 |
| | 0.05 | -17 to 1,234 | -15 to 1,233 | -11 to 1,230 | -85 to 1,244 |

The delays of 100 and 500 ms are in the results. They change no answer.

## 810 and 541 dollars a day: who sells to them knows more

- **The price moves against them at once.** One second after an order that waited is filled, the middle price is 1.1 to 1.4 cents lower for 810, and 0.5 to 2.5 for 541. It does not come back after 5 or 30 seconds. This is measured in 85 to 89% of the purchases: in the others one side has no price any more.
- **The fee is not the reason.** It is about 0.1% of what 810 buys. No delay saves them.
- **The size of the loss in dollars is a choice of ours,** because the posts do not say how much they have waiting. The percentage says more.
- **It does not agree with their history.** The two accounts did earn, [until their posts](phase-1.5.md). So they did something that the posts do not say, or that changed. What does not survive is the method as it is told.
- **No rebate is counted,** as the rule says. A small account does not receive it since November 20, and before that it is in favour of the posts.
- **They begin late:** 7 seconds in the median market, and 14 in the worst, because the recording begins late.

## 2,500 a day at 99 cents: the place in the queue is everything

- **First in the queue, it earns in all the ways,** 57 to 1,273 dollars a day. **Last, almost nothing is left,** -152 to 82.
- **Being first is the best that can happen, and not the normal.** Nobody can see its place with public data.
- **The losses are few and big.** In the last 60 seconds, being first: 3 purchases lost of 1,856. In the last 30: none of 1,771.
- **Taking, without waiting, cannot be known.** In the last 30 seconds with 1,000 dollars, none of 265 lost. That still allows 1.12% of losses in the long run, and it stops earning at 1.07%.
- **No way gets to 2,500.** The most is 1,273, only with Bitcoin of 5 minutes. The post uses other coins too, so it cannot be compared.
- The movement of the price after each purchase is **not shown** for this case. When it is winning, nobody sells that side any more and there is no middle price. The few that can be measured, 0 to 70 of each way, are the ones that turned around.

## 10,000 on paper: it earns too much to be believed

- **In the four days of December and November 26 it earns 92% of each bet** with 500 ms, nine times what the post says. With 0.07 it is 8.9%, almost the 9.92% of the post. **We do not know why they are so different.**
- **The clocks cannot say it.** Binance does not publish when anybody received its prices, and here 100 ms are assumed. In a quick look at six hours, which is not saved as a result, the book goes 0.25 to 1 second behind Bitcoin. It can be a real advantage or a clock that is off, and with this data nobody can tell.
- **With 0.07 it is a few lucky purchases.** 1,378 dollars with 500 ms, and -2,439 without the 5 best of 198. Its interval goes from -968 to 2,057 a day.
- **The simulator fills more than reality.** 70% with 250 ms and 58% with 500, and the post says that it had 54% with real money.
- **The ones that are missed are a bit better:** 51% of them won, and 45% of the ones that were filled, with 500 ms. The post says the same.

## 134.60 net: it almost never appears

- **Up plus Down cost less than 1 dollar 58 times in seven days,** before the fee, and 46 after it. All together they last 0.016 seconds.
- In its looser way, it sent 6 orders with each rate, 4 were filled with 50 ms, and it lost with both. That is too little to answer.
- **They are markets of 5 minutes, and the post is about 15.** There is no detailed data of those.

## Before believing it

- **The cheater,** that knows the result, earns 22 and 62 million, far more than any case. With that the fourth control is complete.
- **The same command gave the same result, byte by byte,** in the day that was repeated, December 11.
- **All the purchases of 2,500 and of paper were added up apart,** one by one, and give the same as the results in the 42 numbers compared.
- **Two traps were new,** and are now in [the skill](../.claude/skills/trampas-de-backtest/SKILL.md): a loss that has not come yet, and a few lucky purchases. They were found after seeing the results, so they explain them and change no answer.
- `python3 scripts/traps.py` lists all the traps in each case, also the ones that could not be checked. Three came later: [the simple options and the small sample](more-traps.md).

## The days

| Day | Rate | Good markets of 288 |
| --- | --- | --- |
| 2026-09-15 and 16 | 0.07 | 0. The recording lost changes of the book |
| 2026-10-05 | 0.07 | 214 |
| 2026-10-25 | 0.07 | 268 |
| 2026-11-14 | 0.07 | 257 |
| 2026-11-26 | 0.05 | 285 |
| 2026-12-01 | 0.05 | 284 |
| 2026-12-06 | 0.05 | 280 |
| 2026-12-11 | 0.05 | 275 |

The plan had eight days. The owner chose to go on with seven, before opening any result.

## What could not be checked

- The place in the queue, so everything that waits has two answers and not one.
- When each price of Binance arrived.
- Other coins, and markets of 15 minutes.
- What our orders would do to the others. The simulator says nothing about it, and that is in favour of the strategies.
- The tiny bets under 0.10 of the 2,500, which gave 38% of its profit.

## How to repeat it

The files of each day are downloaded by hand, because the dataset asks for an account. Each one goes in `data/books/<day>/BTC_clob.jsonl.gz`. Then, one command does everything again, compares it with what is saved, and fails if anything is different:

```bash
python3 scripts/repeat.py
```

Repeated on 2026-12-27, all the seven days: the files of each day and the two results were the same. The simple options came later, and only October 5 was repeated. The sure profit too, and only October 25.

`cases.py answers --save` and `bets.py answers --save` write the results again, and `report.py` the report.
