# Phase 2: is the data enough?

**It cannot be answered yet.** The day of Bitcoin is not here: the dataset only gives its files to an account that accepts its conditions, and that is for the owner. Everything else is ready, and this page says what was tried without it.

## What is missing

One file: Bitcoin of 2026-11-24, 5.12 GB, saved as `data/books/2026-11-24/BTC_clob.jsonl.gz`. Then:

```bash
python3 scripts/rebuild.py data/books/2026-11-24/BTC_clob.jsonl.gz data/books/2026-11-24/markets.json --save
```

The list of the 288 markets of that day, with their results, is already downloaded.

## What is ready

- [The rule of phase 2](phase-2-rule.md), committed before having any file.
- `scripts/rebuild.py`: it reads the day without unpacking it, rebuilds the book from its changes, compares it with each full picture and says which markets are good.
- [The rule of phase 3](phase-3-rule.md), with its eight days, its four controls and what each case does.

## A rehearsal with real messages

On 2026-12-27, from 21:02 to 21:16 UTC, 14 minutes of the same public channel were recorded, with no account. It is not the dataset, and **it does not count for the answer.** It is to know if the code understands real messages.

| | |
| --- | --- |
| Markets seen whole | 2, and both are good. The other 2 were cut by the start and the end of the recording |
| Full pictures equal to the rebuilt book | 10,952 of 10,954. The two that differ are in the market that was already open |
| Impossible books | None |
| Trades that the book shows | 11,949 of 11,959 |
| Up plus Down under 1 dollar | Never, not even before the fee, in those two markets |
| Time to read it | 9 seconds, for 17 MB |

What it leaves:

- **The time of the recorder can lie.** Its median was 92 ms after the market, but 5% of the messages came more than 7 seconds late, because this recorder could not keep up. The rules only use the time of the market.
- **A whole day may take some minutes.** At the same pace, 5 GB are about 45 minutes of work, shared between 8 processes.
- The format of today has things that November did not, such as a number in each change. So this does not prove that the day of November will be good.
