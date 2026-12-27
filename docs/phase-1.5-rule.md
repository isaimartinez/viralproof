# The rule of phase 1.5

Written on 2026-12-27, before downloading the profit of any of the three accounts. It does not change after seeing the results.

## What is measured

- **The profit of a day** is what the total of the account grew from the last point of one UTC day to the last point of the next. The total is `economic_pnl` of the public API: positions, open ones too, plus rebates and other income, after fees.
- **A month** is the sum of its days. The first and the last can be incomplete, and it is said.
- **A day without data is missing,** and not zero.
- **Up to the day of the post** is what the post could know. What came after is shown apart.

## What each account answers

| Answer | When |
| --- | --- |
| **The history backs the claim** | The post says its days, and the average of those days is at least 95% of the claim. If it does not say them, the average of all the days up to the post is |
| **Only in some days** | That fails, but there are 7 days in a row or more, ending on the day of the post, with 95% of the claim. It is said how many |
| **The history does not back it** | None of those |

The 95% is the same 5% that phase 1 uses for a contradiction.

## What is always shown

- **The worst streak,** in two ways: the most losing days in a row, and the biggest fall from a high to the next low, in dollars and in days.
- **One good month:** the average comes from one if, without the best month, the average of the rest is less than half.
- **Without rebates,** and with them.

## What this cannot say

- How much money the account had, so there is no return in percentage.
- If anybody else could repeat it.
- That the strategy of the post is the only thing that the account did.
