# The simple options, the size of the sample and what was left out

Done on 2026-12-27, with [the rule](more-traps-rule.md) written before calculating. The numbers are in `results/phase-3-simple.json`, and each page of [the report](../report/index.html) shows its own. **No answer changes.**

## Against doing nothing

Profit for each 100 dollars bought, with 500 ms of delay and the same fee. Between brackets, the 95% interval.

| Option | Rate 0.07 | Rate 0.05 |
| --- | --- | --- |
| Not trading | 0 | 0 |
| Always the favorite, in the middle | -5.9 (-10.1 to -1.8) | -0.7 (-3.9 to 2.4) |
| Always the favorite, 30 s before the end | 2.3 (-4.6 to 8.8) | -5.3 (-12.3 to 1.2) |
| 810 a day, first and last of the queue | -7.0 and -10.8 | -6.8 and -10.2 |
| 541 a day, its best and worst way | -5.8 and -11.6 | -6.3 and -10.6 |
| 2,500 a day, its best and worst way | 1.3 and -0.4 | 1.5 and -0.3 |
| 10,000 on paper | 8.9 | 92.2 |

- **810 and 541 fall in it.** Not trading is better than any of their ways.
- **2,500 is not known.** What it earns is smaller than what the favorite moves by luck.
- **The one on paper beats both, and that proves nothing,** because nobody knows when each price of Bitcoin arrived.
- **Buying the favorite is not a way to earn either.** With no moment and no rate its interval is all over zero.
- **Near the end the favorite is a small and strange sample.** Only 216 of 1,863 markets had somebody selling it. The clearest ones have no seller, so it buys the doubtful ones.

## The size of the sample

| Case | Operations | Profit | Without the 3 best |
| --- | --- | --- | --- |
| 134.60 net | 8 filled purchases | | Too few |
| 810 a day | 1,863 | -110,420 | -120,065 |
| 541 a day | 1,863 | -32,719 | -35,166 |
| 10,000 on paper | 462 | 17,061 | 12,881 |
| 2,500 a day | 1,856 | 8,706 | 8,569 |
| 68 to 5,249 | 11 trades of the post | | It does not give each one |

An operation is one market. It is the way that earns most, with 500 ms and the seven days.

## The model already knew the end

No case has a language model that decides, as far as the posts and the code that was read say. The report already gives "cannot be checked" to one that does, unless it was tested live after the date where its knowledge ends.

## What could not be checked

- What each author left out before writing the post. None gives a list. The 134.60 says that 11 of its 66 pairs failed.
- The favorite with other moments than the two of the rule.
