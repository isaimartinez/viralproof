# viralproof

A smoke detector for posts on X that share a repository or a method to achieve something. It takes what the post claims and answers with numbers: **does it hold up?**

It starts with money. For a post such as "my bot earns 810 dollars a day", the question is if the strategy still earns after fees, delays and orders that only fill in part.

**What it found so far,** with the arithmetic of six posts and no past data:

- **One does not survive.** A trade of "134.60 dollars net" leaves 52.44 with the real fee, and it is not in the public account that its post links. [The first look](docs/case-134-net.md).
- **Two pass the arithmetic.** Their numbers can be true, which does not mean that the strategy earns.
- **Three cannot be checked yet,** because the post leaves out something necessary.

**The three public accounts earned what the posts say, or almost, and much less now.** One went from 32,512 dollars of profit to a loss, three days after its post. [Month by month](docs/phase-1.5.md).

[All the arithmetic](docs/phase-1.md). None is a final answer: that needs the real order book. The simulator that uses it is ready and [passes its controls](docs/phase-3-controls.md), but no strategy has run in it yet.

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

See what is left of buying both sides at once:

```bash
python3 scripts/pair.py 3430 0.43 0.53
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
| `reference/` | The fees, each one with its date |
| `scripts/` | The checks |
| `tests/` | The tests, with no network |
| `data/`, `private/` | Downloads and posts. Never in git |

## License

The code and the text are under the [MIT license](LICENSE). The data keeps its own terms: see [`docs/sources.md`](docs/sources.md).
