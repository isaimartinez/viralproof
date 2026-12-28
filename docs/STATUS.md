# Status

**Now:** all the phases are finished, on 2026-12-27. [The report](../report/index.html), also [published as a page](https://isaimartinez.github.io/viralproof/report/), says it in one line: **none of the six strategies survives. Three do not, and three cannot be checked.** 134.60 net falls with [the arithmetic](phase-1.md), and 810 and 541 a day with [the real book](phase-3.md). [The public history](phase-1.5.md) backs two of the three accounts, so what falls is the method as each post tells it.

**The question:** does what a viral post claims hold up? The first cases are about trading, so there it means: does the strategy still earn after fees, delays and orders that only fill in part?

**The scope:** any post on X that shares a repository or a method to achieve something. Only trading has phases today.

| Phase | Delivers | State |
| --- | --- | --- |
| **0. Cards** | The format, and six cards that say what each post leaves out. **Stop** | Done. [The six cards](#the-six-cases-in-order) |
| **1. The arithmetic** | `check`: profit after fees, break-even, trades that the claim needs, what a bad trade costs, and numbers that contradict each other. No past data. **Stop** | Done. [One does not survive, two pass and three lack facts](phase-1.md) |
| **1.5. The public history** | For the posts that link an account: profit by month, worst streak, and if the average comes from one good month. Only added results, and nothing about who is behind | Done. [Two backed, one not by one point, and the three earn much less now](phase-1.5.md) |
| **2. Is the data enough?** | One day of Bitcoin, the book rebuilt and compared with the full pictures, and the rule of phase 3 in writing. **Stop** | Done. [Not enough by the rule, and a proposal](phase-2.md) |
| **3. The real book** | A small simulator with fees, delays and partial fills, after four controls pass. For each order that waited, how much the price moved 1, 5 and 30 seconds after it was filled. How often and for how long Up plus Down cost less than 1. **Stop** | Done, with seven days. [Two do not survive and three cannot be checked](phase-3.md) |
| **4. The report** | `report/index.html`, with one page for each case, and `summary.json`. Each page lists all [the traps](../.claude/skills/trampas-de-backtest/SKILL.md), also the ones that could not be checked | Done. [Open it](../report/index.html) |
| **More traps** | Each case against not trading and against always buying the favorite, how many operations it has, and what it left out | Done. [810 and 541 are worse than not trading, and no answer changes](more-traps.md) |
| **Before and after** | A table of fees and rebates with dates, what was earned on each side of November 20 and how much is rebates, and the sure profit over 0.90 | Done on 2026-12-28. [The account of 810 went from 889 a day to 8, and no answer changes](before-and-after.md) |

## The six cases, in order

The posts were read on 2026-12-27. Only the text, and not the videos. The 810 was posted again on 2026-12-28: it counts once, and its video was seen.

| Card | What stops the arithmetic | Phases |
| --- | --- | --- |
| [134.60 net in one trade](../cards/134-net-in-one-trade.toml) | The day. [There is already a first look](case-134-net.md) | 1 and 3 |
| [810 dollars a day](../cards/bot-810-a-day.toml) | The days of the average, how many trades, and the rebates | 1, 1.5 and 3 |
| [From 68 to 5,249 in 45 hours](../cards/68-to-5249-in-11-trades.toml) | If it takes orders or waits | 1. Not Polymarket |
| [10,000 to 50,016 on paper](../cards/paper-10k-to-50k.toml) | The price, how many trades and how many win | 1 and 3 |
| [541 a day with trades of 2.80](../cards/541-a-day-small-trades.toml) | The price of each purchase | 1, 1.5 and 3 |
| [2,500 a day at 99 cents](../cards/2500-a-day-at-99-cents.toml) | If it takes orders or waits, the size, how many trades and how many win | 1, 1.5 and 3 |

**Who waits and who takes.** The fee only touches the ones that take.

| | Cases |
| --- | --- |
| Wait in the queue, so the danger is who sells to them | 810 a day, and 541 a day |
| Take at once, so they pay the fee and the delay | 134.60 net, and 10,000 on paper: its code says so |
| The post does not say | 68 to 5,249, and 2,500 a day at 99 cents |

## What was checked, and changes the plan

The details and links are in [`sources.md`](sources.md).

- **The API gives a wrong rate for old markets.** For Bitcoin and Ethereum markets of September to November it answers 0.01. The official documentation of those days said 0.07, seven times more. An old market takes the rate of its day from the documentation.
- **The fee changed on 2026-11-20 at 23:59 UTC,** from 0.07 to 0.05 for Bitcoin of 5 and 15 minutes, and to 0.01 for the rest of crypto. A strategy can fail before that day and survive after it.
- **The market has its own delay for whoever takes an order:** 50 ms, then 150 ms since September 4. A change to 100 ms was announced for December 18, and nothing found confirms it. Phase 3 has to add it to every delay.
- **Waiting in the queue pays no rebate to a small account any more.** Before November 20 it was 20% of the fee for everybody. Since then it is 0% under 200,000 dollars of weighted volume in 30 days. The 0.2 that the API shows is not what an account receives.
- **There is no detailed data for 15 minutes.** The dataset with every change has only markets of 5 minutes. For 15 there is one picture every 10 seconds, from January to March.

## What could not be checked

- The fee really charged in an old trade. The public list of trades does not have it. The receipts of the blockchain should, and that is for phase 2.
- If the delay is 100 or 150 ms today.
- The data of the first dataset, because its files need an account. Only its description was read.

## What the owner must decide

1. If a rebate for whoever takes should count in 134.60. With 25% of the fee back it would keep more than half of its claim. Today it does not count, because the post does not speak of it.
2. If "half of the claim" is a good limit for "does not survive". It was fixed before the results, and it is a choice.
3. If the card of 541 takes its real days, October 15 to December 24. It has October 24 as an assumption, and the approved cards were not touched.
4. Later, with the first case that needs it: if the code of a post can run in an isolated place. Today it cannot.
