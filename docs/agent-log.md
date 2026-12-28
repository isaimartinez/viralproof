# Agent log

What went wrong while making this, how it was noticed, and the rule that it left.

## Phase 0: cards

### The API rewrites the past

The plan was to read the rate from each market, and never from a table. For a market of October, the API gives 0.01. The market was last updated in October, so it looked right.

**Noticed** because the request mentioned a copy of October with 0.07. Copies of the documentation from September, October and November say the same.
**Rule:** the rate of an old market comes from what was published in its day. Two sources that disagree are a result, and not noise.

### Zero seconds of delay is not zero delay

The field `secondsDelay` is empty or 0 in these markets, and it looked like there was no delay. There is another field, `itode`, for a shorter one, and only the changelog says how long it is.

**Noticed** by searching the whole documentation for the word "delay", and not only the page of the field.
**Rule:** an empty field does not prove that something does not exist.

### Three rules with no test

All the tests passed. Then each rule of the cards was removed, one by one, in a copy. With three of them, no test failed.

**Rule:** break each rule before trusting the tests.

### A summary leaves out what decides

The first summary of the posts said that almost all these bots wait in the queue and pay no fee. In the posts, only two of the five say so. The code of another one takes orders at once. And the one that buys at 99 cents makes 38% of its profit with something else.

**Noticed** by reading the posts and the code, and not only the summary.
**Rule:** a field is `said` only after reading it where it was said.

### An empty account, or an empty search?

The account of the first case had no trades in the days before the post. That could also be a bad search.

**Noticed** by asking for all its history: hundreds of thousands of trades did come, and the last one is more than eight days before the post.
**Rule:** the control of `moundfinder`. First something that has to be found, and then the empty one.

## Phase 1: the arithmetic

### Saved results that defend themselves

A test compares the saved results with new ones, so any broken formula made it fail. It looked like everything was covered. But after saving the results again with the broken formula, 10 of 25 went by with no complaint.

**Noticed** by breaking each formula and saving the results before running the tests.
**Rule:** comparing with a saved result says that something changed, and not that it was right. Each number that is told to people has its own calculation by hand.

## Phase 1.5: the public history

### Cash is not profit

To check the series, all the money in and out of one day was added up. One account seemed to earn 18,502 dollars in a day when the series said -155. It had collected old bets that day.

**Noticed** because the two numbers did not match.
**Rule:** the profit of a day is compared market by market, and with enough days after it to collect.

### 61 days were not 61 days in a row

The card assumed that the 61 days of a post were the last 61. They were the days with trades, in 71. The assumption was marked, so it was easy to correct.

**Rule:** a number of days in a post can leave out the ones without trades. Both averages are shown.

## Phase 2: the data

### Right with invented data, and useless with a real day

The first version passed its tests, and with 14 real minutes it took 47 seconds. A day would have been hours. It also found only 70% of the trades in the book, because one change can hold several trades.

**Noticed** by recording some minutes of the real channel before asking for 5 GB.
**Rule:** the code is tried with a bit of real data, and timed, before asking the owner for a big download.

### A late picture broke the book

Some full pictures arrive up to 20 ms after changes that are newer. The code took them as the truth and forgot those changes, so the next pictures did not match either. 132 markets seemed bad, and after the correction only 100 fail that limit when the picture arrives, and none at the time that the picture says.

First it was explained as "the same millisecond", with a table that grouped from 0 to 9 ms. A measure of exactly the same millisecond found 9 pictures, and not thousands.

**Rule:** before blaming the data, look at some failures one by one. And a group of 0 to 9 is not a 0.

### The recorder was never looked at

The rule asked for a market that is whole in its first second. The recorder connects again in every market, so no market could pass. The description of the dataset did not say it.

**Rule:** a limit about how something was recorded needs a look at how it is recorded, with a day that does not count.

## Phase 3: the simulator

### A check that was upside down, and not the data

The check of the last price said that 0 of 24 results were right. At the end nobody sells the side that wins, and that missing price was counted as 0. The results were right.

**Rule:** when a check says that everything is wrong, the check is the first suspect. It is looked at in the data before changing anything.

### Passing with too little

With two hours, the random purchases passed the control, and they also passed without paying any fee. A control that cannot fail says nothing.

**Rule:** a control needs enough data to notice the smallest error that matters, and it is seen with the broken version.

### A sample that was too small to say yes

Ten minutes of September 16 gave 254 equal pictures of 254. The whole day gave 96.7%, and no good market.

**Rule:** a sample can say that something is wrong. To say that it is right, all of it has to be looked at.

### An average of the ones that could be measured

For the 2,500, the price seemed to fall 57 cents after each purchase, and the case still earned. Only 22 of 930 orders had that number: the ones that won have no price of sale any more.

**Rule:** next to each average goes how many it comes from. If it is a few of many, find out why the others are missing.

### A count that joined two ways of the same thing

The first text of 134.60 said 12 purchases, and they were 8: the strict way buys some of the same ones as the loose way. The state of the trap, written by hand, said 8, and the two did not agree.

**Rule:** the ways of a case are never added up. Only the days are.

### A rule that was true only today

Decision 7 said that a small account gets nothing for waiting. That is true since November 20. Before, everybody got 20% of the fee, and it was in the same copies that were read for the rate.

**Rule:** a condition of the platform has two dates, from and until. Without them it does not go in the code.

### A result against what was expected

The sure profit was expected to lose. Whoever waited over 0.90 earned, with the fee of today. Before writing it, one hour was added up apart from the notices as they came, and the two sides were added up in each day. It was right, and the report says it.

**Rule:** a result that nobody expected is checked in another way, and then it is told the same as the others.
