# Status

**Now:** phase 0, on 2026-12-27. The format of the cards is ready, and the three cards are drafts. **Stopped until the owner brings the posts and approves the cards.**

**The question:** does what a viral post claims hold up? The first cases are about trading, so there it means: does the strategy still earn after fees, delays and orders that only fill in part?

**The scope:** any post on X that shares a repository or a method to achieve something. Only trading has phases today.

| Phase | Delivers | State |
| --- | --- | --- |
| **0. Cards** | The format, and three cards that say what each post leaves out. **Stop** | Waiting for the posts |
| **1. The arithmetic** | `check`: profit after fees, break-even, trades that the claim needs, what a bad trade costs, and numbers that contradict each other. No past data. **Stop** | |
| **2. Is the data enough?** | One day of Bitcoin, the book rebuilt and compared with the full pictures, and the rule of phase 3 in writing. **Stop** | |
| **3. The real book** | A small simulator with fees, delays and partial fills, after four controls pass. **Stop** | |
| **4. The report** | `report/index.html`, with one page for each case, and `summary.json` | |

## Phase 0: what each card lacks

Nobody has read the posts for this project yet, so nothing is `said`. What the owner remembers is in each card as a hint.

| Card | Remembered | What matters the most |
| --- | --- | --- |
| [The bot of 810 dollars a day](../cards/bot-810-a-day.toml) | 810 dollars, one day | What it buys, and if it takes orders or waits. Without that there is not even a kind |
| [The arbitrage of 134.60 net](../cards/arbitrage-134-net.toml) | Bitcoin, 134.60, "net" | The price of each side, the shares, and the date |
| [From 68 to 5,249 in 11 trades](../cards/68-to-5249-in-11-trades.toml) | 68, 5,249, 11 trades, 20x, simulated | The platform, how much of the balance goes in each trade, and the price when it enters and leaves |

## What was checked, and changes the plan

The details and links are in [`sources.md`](sources.md).

- **The API gives a wrong rate for old markets.** For Bitcoin and Ethereum markets of September to November it answers 0.01. The official documentation of those days said 0.07, seven times more. An old market takes the rate of its day from the documentation.
- **The fee changed on 2026-11-20 at 23:59 UTC,** from 0.07 to 0.05 for Bitcoin of 5 and 15 minutes, and to 0.01 for the rest of crypto. A strategy can fail before that day and survive after it.
- **The market has its own delay for whoever takes an order:** 50 ms, then 150 ms since September 4. A change to 100 ms was announced for December 18, and nothing found confirms it. Phase 3 has to add it to every delay.
- **Waiting in the queue pays no rebate to a small account.** Since November 20 it is 0% under 200,000 dollars of weighted volume in 30 days. The 0.2 that the API shows is not what an account receives.
- **There is no detailed data for 15 minutes.** The dataset with every change has only markets of 5 minutes. For 15 there is one picture every 10 seconds, from January to March.

## What could not be checked

- The fee really charged in an old trade. The public list of trades does not have it. The receipts of the blockchain should, and that is for phase 2.
- If the delay is 100 or 150 ms today.
- The data of the first dataset, because its files need an account. Only its description was read.

## What the owner must decide

1. The text or the link of the three posts, and then the approval of the cards.
2. Later, with the first case that needs it: if the code of a post can run in an isolated place. Today it cannot.
