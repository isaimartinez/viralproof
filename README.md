# viralproof

A smoke detector for posts on X that share a repository or a method to achieve something. It takes what the post claims and answers with numbers: **does it hold up?**

It starts with money. For a post such as "my bot earns 810 dollars a day", the question is if the strategy still earns after fees, delays and orders that only fill in part.

**None of the six strategies survives.** Three do not, and three cannot be checked. **[Read the report](https://isaimartinez.github.io/viralproof/report/)**, with one page for each case. It also opens without a connection, from [`report/index.html`](report/index.html).

<a href="https://isaimartinez.github.io/viralproof/report/134-net-in-one-trade.html">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="report/readme-dark.svg">
    <img src="report/readme-light.svg" width="720" alt="One of the six cases. The post says 134.60 dollars net in one trade. The rest of the real fee takes away 82.16, and 52.44 are left.">
  </picture>
</a>

**What it found,** with six posts and 1,863 real markets of Bitcoin in seven days:

| The post says | Answer |
| --- | --- |
| 134.60 dollars net in one trade | **Does not survive the arithmetic.** With the real fee 52.44 are left. In the real book the chance almost never appears |
| 810 dollars a day | **Does not survive.** The method loses 6 to 11% of what it buys |
| 541 dollars a day | **Does not survive.** The method loses 4 to 12% of what it buys |
| 10,000 to 50,016 on paper | **Cannot be checked.** Nobody knows when each price arrived |
| 2,500 dollars a day at 99 cents | **Cannot be checked.** It earns if it is first in the queue, and almost nothing if it is last |
| 68 to 5,249 dollars in 45 hours | **Cannot be checked.** Its numbers agree with each other, but it ends right before a loss, and it was not tested with real prices |

**810 and 541 are worse than not trading at all,** and always buying the favorite does not earn either. [The simple options](docs/more-traps.md).

**Is buying over 90 cents a sure profit?** It is right almost always, and it needs to be. In the real trades, whoever took needed 96.92% of hits and had 97.21%, so it is not known. Whoever waited did earn, about 1 dollar for each 100. No case could confirm it. [Needed and had](docs/before-and-after.md).

More: [the real book](docs/phase-3.md), [the arithmetic](docs/phase-1.md) and [the traps of each case](.claude/skills/trampas-de-backtest/SKILL.md).

**Three posts link a public account, and those did earn what the posts say, or almost.** They earn much less since the change of fees of November 20, and one went from 32,512 dollars of profit to a loss, three days after its post. [Month by month](docs/phase-1.5.md). So the accounts did something that the posts do not tell, or that changed.

**This is not investment advice.** It never trades. It has no keys, no wallet and no account, and it only reads public data.

## The three answers

| Answer | What it means |
| --- | --- |
| **Does not survive** | It loses, or earns much less than it says, with the assumptions in sight |
| **Survives in the simulation** | With this data, these dates and this size. It is not a promise of profit |
| **Cannot be checked** | The post leaves out something necessary, and the report says what |

These are the answers for trading, the only kind of post that it covers today. It starts with Polymarket, in the crypto markets of 5 and 15 minutes. The phases and what is left are in [`docs/STATUS.md`](docs/STATUS.md).

## What this is not

- It does not judge people. No card or report names an account.
- It does not run the code that comes with a post.
- It has no LLM inside. The same card gives the same result.

## Run it

It needs only Python 3.11 or newer.

Check the cards, and see what each post leaves out:

```bash
python3 scripts/cards.py
```

Read the fees of the markets that are open right now. This one needs a connection:

```bash
python3 scripts/read_fees.py
```

Do the arithmetic of the six cases:

```bash
python3 scripts/check.py
```

Add up the public history of the accounts. The addresses are not in the repository:

```bash
python3 scripts/history.py
```

See the fees and the rebates, with their dates and sources:

```bash
python3 scripts/fees.py
```

See what is left of buying both sides at once:

```bash
python3 scripts/pair.py 3430 0.43 0.53
```

Repeat the five cases from the files of the seven days, and fail if anything is different. The files are downloaded by hand: [how](docs/phase-3.md#how-to-repeat-it):

```bash
python3 scripts/repeat.py
```

Write the report again:

```bash
python3 scripts/report.py
```

List the backtest traps of each case:

```bash
python3 scripts/traps.py
```

Run the tests:

```bash
python3 -m unittest discover -s tests
```

## Folders

| Where | What |
| --- | --- |
| `cards/` | One card for each post, in our own words |
| `docs/` | Status, the format of the cards, decisions, sources and what went wrong |
| `inputs/` | The numbers and the ranges that each calculation uses, with why |
| `results/` | What came out |
| `traps/` | The state of each backtest trap in each case |
| `report/` | The report, `summary.json` with the same numbers, and its words |
| `reference/` | The fees, each one with its date |
| `scripts/` | The checks |
| `tests/` | The tests, with no network |
| `data/`, `private/` | Downloads and posts. Never in git |

## License

The code and the text are under the [MIT license](LICENSE). The data keeps its own terms: see [`docs/sources.md`](docs/sources.md).
