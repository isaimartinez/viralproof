# Decisions

All are from 2026-12-27. The owner decided 1, the name and the scope in 9, and the rules in `CLAUDE.md`, and has not reviewed the rest.

## 1. Everything in English

The first request asked for cards and reports in Spanish. The owner then asked for everything in English. So the folders are `data/`, `private/`, `cards/` and `report/`, and not `datos/` and `reporte/` as in `moundfinder`.

## 2. The structure of moundfinder

Python, `docs/` with the same files, `reference/` for what is kept and `scripts/` for what runs. It adds `cards/`, and `tests/` because this one calculates money. There is no `report/` until phase 4, and no dependencies until one is needed.

## 3. Cards in TOML

A person has to read and approve them. TOML allows comments, and Python reads it with nothing to install.

## 4. Memory is a separate thing

The request has three origins: said, assumed and missing. What the owner remembers is none of them. It is kept inside `missing`, as `remembered`, so the hint is not lost and cannot be used by mistake.

## 5. An old market takes the rate of its day

The rate comes from the market only if it is open. For a closed one, the API answers with a newer rate. `scripts/read_fees.py` refuses closed markets, and the rates by date are in [`sources.md`](sources.md#fees-by-date).

## 6. Two services have to agree

`scripts/read_fees.py` reads the fee from two services of Polymarket and stops if they are different. `makerBaseFee` and `takerBaseFee` are not used: they say 1000 and are not the fee.

## 7. No rebate by default

A small account that waits in the queue pays no fee and receives nothing. A rebate is only added if the card says that the account has the volume for it.

## 8. The posts stay out, links too

The request leaves out the texts and the screenshots. The link leads to the person, so it stays in `private/` too.

## 9. The name, and a wider scope

The owner chose `viralproof`. The project is a smoke detector for any post on X that shares a repository or a method to achieve something, and not only for trading. It starts with trading, and the three cases and the phases stay the same.

Two things are left for the first case that is not about trading:

- **The fields of a card.** The ones of today, such as price and leverage, are only for trading.
- **The code of a post.** To know if a repository does what it promises, it may have to run. The rule is still that it never does. Changing it needs the owner, and an isolated place.

## 10. Private at first

The repository starts private in `isaimartinez`, as `moundfinder` did. The owner decides when it is public.

## 11. Six cases, and the arbitrage first

The owner brought the links. The case of 134.60 goes first, and then the other five in their order. The reserve of five more is in `private/`.

## 12. The code of a post is a second source

The post of the 10,000 on paper shares its code. It was read, and not run. What only the code says is marked with `where = "repository"`, because the values that it brings may not be the ones that were used.

## 13. A kind for whoever waits

`market_maker` is for the strategies that leave orders on both sides. They pay no fee, so phase 3 measures something else for them: how much the price moved 1, 5 and 30 seconds after each order was filled. The owner asked for it, and for phase 1.5.

## 14. A first look before the phases

The owner asked to recalculate the trade of 134.60 and to look for it in the public account before the rest. It is in [`case-134-net.md`](case-134-net.md), and it does not replace phases 1 and 3.

## 15. The rule goes first, in its own commit

[`phase-1-rule.md`](phase-1-rule.md) was committed before the code of phase 1, so its history shows that it did not change to fit the results. The numbers that a card has only in its notes, and the ranges, are in `inputs/`. The approved cards are not touched.

## 16. The profit of the platform, checked by samples

Phase 1.5 uses the daily series of the platform. The three accounts have 4.5 million trades, so only seven days were calculated apart. The results in git are by month, plus the dates of the best and worst days. The addresses and each day stay out.

## 17. Answers by the letter

The case of 2,500 keeps 94.1% and the rule asks for 95%, so the answer is "does not back it", and the report says that it is by one point. The days with trades were added after seeing the data. They are shown, and do not decide.

## 18. The day of building does not count

The day of phase 2, November 24, was chosen by its rules before seeing it. It is for building the simulator, so it cannot also be the exam. Phase 3 has its own eight days, chosen by date in [its rule](phase-3-rule.md).

## 19. Everything ready before the data

The dataset asks for an account of the owner, and one day is 5 GB. So the rule of phase 2, the code that rebuilds the book and the rule of phase 3 were done first. The code was tried with an invented day, and with some minutes of the same public channel, recorded here. That does not replace the day: the format changed on December 14, and a few minutes say nothing about its gaps.

## 20. No library, and no unpacking

The files are gzip with one message in each line, which Python reads alone. The day is read in pieces of some hours at the same time, and is never written unpacked to the disk.

## 21. The clocks go before the simulator

Asked for by the owner. Each piece of data keeps the time of its source and the time when it was received, apart. Without the second one, a delay is assumed and said. An advantage that ends with 250 ms or less is "only works if you are faster than X ms", and one that depends on clocks that nobody could check is "cannot be checked". It changed the rule of phase 3 before the simulator existed, and the change has its date there.

## 22. The rule of phase 2 stays, even if it says no

All the markets failed because of how the recorder works. Changing the limit after seeing it would be choosing the answer. So the answer is "not enough", and the change is a proposal apart, for days that nobody has seen.

## 23. The markets without their first seconds

The owner accepted the proposal of phase 2 on 2026-12-27, before having any of the eight days. The day of November 24 keeps its answer, "not enough".

## 24. The breaks of the controls are in the code

`controls.py` runs each control right and broken, and fails if a broken one passes. So "it was seen failing" can be repeated by anybody, and it is not only a phrase.

## 25. 200 random purchases in each market

The rule asks for 2,000 or more. A missing fee is less than 1 cent in each purchase, so a few thousand hide it. The number and the seed were chosen before the first run, and did not change.

## 26. The traps are a list that cannot be left half done

Asked for by the owner. The skill `trampas-de-backtest` is read before any verdict. Its name is in Spanish because the owner chose it, and the text is in English like the rest. Six of the seven traps have a false strategy that earns with the trap and fails without it, in the same simulator and judge as the cases. The seventh, the wallets that are gone, cannot be seen by any code of ours. `traps.py` fails if a case leaves a trap without a state.

## 27. Seven days, and not eight

September 15 and 16 lost changes of the book, and no market of them is good. The owner preferred to go on with three days for the rate of 0.07 instead of choosing another one by hand. It was decided with two days already calculated and none of them opened.

## 28. The answers do not change after looking inside

After seeing the results, each purchase of two cases was listed. It showed that some ways of the 2,500 "survive" with no loss to look at, and that the case on paper needs a few lucky purchases. The rule did not change, and neither did any answer. They are two new traps, for the cases that come.

## 29. A number that measures the wrong ones is not shown

The movement of the price after a purchase at 99 cents only exists when the purchase starts to lose. So it said that the price fell 57 cents. It is left out of the document for that case, and the reason is given.

## 30. How the arithmetic and the book make one answer

The arithmetic can say no alone, and never yes. If it does not say no, the answer is the one of the real book, and it has to be the same with both rates. Without a book, it cannot be checked. That is why 134.60 "does not survive", and 68 to 5,249 "cannot be checked", although its numbers agree.

## 31. The staircase does not always begin at the claim

The owner asked for the claim, minus the fee, the delay and the orders that are not filled. That is only possible for 134.60 and for 68 to 5,249. The rule already said that 810, 541 and 2,500 a day cannot be compared, because they have other coins or other sizes. So theirs begin at the best place of the simulation, and each page says why. For the one on paper, the claim is a line. The way that is drawn is the one that earns most, in favour of the post. What was not measured says "not measured".

## 32. The report has no scripts

It opens without a connection, in any browser, and the same results always give the same files. A test compares them.

## 33. Three more traps, after knowing the answers

The owner asked for them: a model that already knew the end, a profit smaller than doing nothing, and a small sample. [Their rule](more-traps-rule.md) was written before calculating, but after the answers of phase 3. So they can take away and never give: no "no" becomes a "yes". The first one is in the code that decides the answer. The others explain.

## 34. The simple options are compared by each 100 dollars

The cases buy from 700 dollars to 1.7 million, so the total would only say who buys more. The favorite is bought in the middle of the market, or 30 seconds before the end for the case that buys near the end. Both are shown for all. An operation is one market, because all that is bought in it is decided by the same result.

## 35. A repeated post is not more evidence

The claim of 810 a day appeared again on 2026-12-28, in another language and with the same public account. It goes in the same card, only with its dates. Counting it would make a claim look stronger because more people repeat it. `scripts/cards.py` does not accept numbers in it.

## 36. The screen of a video only explains

The repeated post brings a video with a demonstration: 45 shares of Up at 33 cents on average, when Up is already for sale at 21. It is a good example of who sells to an order that waits, so the page of 810 uses it. The card has it with `checked = false`, and no result comes from it.

## 37. The fees are a table with dates, and a missing day is an error

They were in the documents and inside the code. Now they are in `reference/fee-table.toml`, by market, with the dates and the official source of each row. A test checks that all the code uses the same ones. It corrects decision 7 in one thing: **before November 20 a small account did get something back for waiting,** 20% of the fee. The profit of the simulation still has no rebate, and it is shown apart.

## 38. Before and after are two results, and not one cause

Each page separates what was earned on the two sides of the change, and says how much is rebates. The simulation has different days on each side, and the accounts were already changing. So the pages do not say that the change was the reason.

## 39. The rebate for whoever takes is not added, and is said

It depends on the volume of the account, and no post tells it. With 25% of the fee back, 134.60 would keep more than half of its claim. That asks for a million dollars of weighted volume in 30 days, and the account of the post has none. So the answer stays, and its page says it.
