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
