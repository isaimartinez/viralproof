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
