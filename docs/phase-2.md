# Phase 2: is the data enough?

**Not enough, by [the rule](phase-2-rule.md) written before seeing it.** None of the 288 markets of 2026-11-24 passes, and all fail for the same cause: the recorder connects again in each market and loses its first seconds.

**Without those seconds, the data is good.** 275 of 288 markets, 95%, pass all the other limits since their recording is whole. Using them asks for a change of the rule, and that is for the owner.

| | |
| --- | --- |
| Size | 5.12 GB, that would be 53 GB unpacked. 59,945,348 rows, and none broken |
| Markets that pass the rule | **0 of 288** |
| Why | All start late and have a cut, both from connecting again. 100 also have less than 99% of pictures that are equal when they arrive |
| When the recording of a market is whole | From 1.3 to 11.2 seconds after its start. The median is 6.4 |
| Full pictures equal to the rebuilt book | 859,859 of 867,000 when they arrive, and 5,377 more at the time that they say. **99.8%** |
| Impossible books | 19,139 messages of about 58.6 million, 0.03% |
| Longest silence | 7.2 seconds |
| Trades that the book shows | 342,133 of 433,725, 79% |

## The proposal

**Approved by the owner on 2026-12-27.** It is now in [the rule of phase 3](phase-3-rule.md#which-markets-are-good). The answer of this day does not change.

The same limits, with two changes. They were written **after** seeing this day, so this day cannot approve them. The eight days of phase 3 can, because nobody has seen them.

1. A market counts **since its recording is whole,** if that happens in its first 15 seconds. After that, the connection cannot fall.
2. A picture is compared with the book **at the time that the picture says.** Some arrive up to 20 ms after changes that are newer.

| With the proposal | |
| --- | --- |
| Good markets | 275 of 288 |
| Left out | 12 with another cut, and 1 with too many impossible books |

**What it costs:** nothing can be said about the first seconds of a market. 810 and 541 dollars a day buy from the start, so their simulation would begin up to 15 seconds late. The other cases act later.

**If the answer is no,** phase 3 cannot use this dataset, and the cases that need it are "cannot be checked".

## Up plus Down under 1 dollar

In the whole day it happened **5 times, and each one lasted 0 ms.** Four of them would leave something after the fee. The five are in markets with another cut, so they may be only an error of the recording. **In the 275 good markets it never happened.** The case of 134.60 needs it to happen, and to last. But that post is about markets of 15 minutes, these are of 5, and it is one day.

## The clocks

`scripts/clocks.py`, asked for by the owner before any simulation with more than one source.

| Check | Result |
| --- | --- |
| Two invented series, one with a clock 0.01% faster | At 10 minutes it finds 60 ms, as it should |
| The book of November 24 against its recorder | It arrives 122 ms late at the start, 133 in the middle and 144 at the end. It grows 22 ms in 24 hours, less than its own noise, 45 ms |
| Binance against Polymarket, 100 seconds recorded here on 2026-12-27 | 0 ms apart, and it does not grow. Too short to see a slow clock |

- **Half of the messages arrive 140 ms late or more.** The lag moves 99 ms between its 5% and its 95%, more than the 50 of the rule. So the time of the recorder says when something arrived there, and does not measure anything else.
- One receiver cannot separate a clock that is ahead from a road that is shorter. It only sees if the difference grows.
- The public files of Binance do not say when they were received, so for the case on paper the clocks are not enough on the days of phase 3.

## How to repeat it

The file is `data/2026-11-24/BTC_clob.jsonl.gz` of the dataset, and goes in `data/books/2026-11-24/`. Its 24 pieces, one for each hour, pass their own checksum. The one that the dataset publishes is hidden, so it was not compared.

```bash
python3 scripts/rebuild.py --markets 2026-11-24 data/books/2026-11-24/markets.json
python3 scripts/rebuild.py data/books/2026-11-24/BTC_clob.jsonl.gz data/books/2026-11-24/markets.json --save
python3 scripts/clocks.py book=data/books/2026-11-24/BTC_clob.jsonl.gz
```

It takes about 5 minutes with 8 processes.
