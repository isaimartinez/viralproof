# Cards

A card is what a post claims, in our own words, in a TOML file in `cards/`. `scripts/cards.py` checks it.

## Where each fact comes from

| Origin | When | It needs |
| --- | --- | --- |
| `said` | The post says it | `value`, and `post_read = true` with its `post_date`. If it comes from the code that the post shares, `where = "repository"` |
| `assumed` | The post does not say it, and a reasonable value exists | `value` or `range`, and `why` |
| `missing` | Nobody knows | Nothing. It can have `remembered` |

`remembered` is what the owner recalls of a post that is not at hand. It is never used to calculate, and a card that still has it cannot be approved.

```toml
[price]
origin = "assumed"
range = [0.40, 0.48]
why = "The post only says that it buys cheap"
```

## Fields

| Field | What it answers |
| --- | --- |
| `market` | Which market, coin and length |
| `dates` | Which days it ran. The fee depends on them |
| `buys` | What it buys |
| `entry`, `exit` | When it enters, and when it leaves or if it waits for the result |
| `order_type` | Limit or market |
| `execution` | If it takes an order that was there, or waits in the queue. **This decides the fee, and the type of order does not** |
| `price`, `second_price` | The price when it enters, and that of the other side |
| `size` | Shares or dollars in each trade |
| `trades` | How many trades in the claimed period |
| `win_rate` | How many trades end well |
| `target`, `stop` | How far the price goes before it takes the profit or the loss |
| `delay`, `fill_rate` | How long an order takes, and how many are filled |
| `leverage`, `capital` | Times the money that it puts in, and the money it starts with |
| `claimed_profit`, `claimed_period` | What the post says that it earns, and in how much time |
| `claimed_after_fees`, `rebates` | If that is after fees, and how much of it the platform pays |
| `evidence` | Real money, simulated, or past data |

## Kinds

The kind says which fields the arithmetic cannot do without. All need `market`, `dates`, `execution`, `size`, `trades`, `claimed_profit` and `claimed_period`.

| Kind | What it is | It also needs |
| --- | --- | --- |
| `directional` | Buys one side and hopes to be right | `price`, `win_rate`, `exit` |
| `two_sided` | Buys both sides at once for less than 1 dollar | `price`, `second_price` |
| `market_maker` | Leaves orders on both sides and waits | `price`, `rebates` |
| `leveraged` | Uses more money than it has | `leverage`, `capital`, `target`, `stop` |
| `unknown` | Not known yet | `price`, `buys` |

A card can be approved with missing fields. Then the answer may be "cannot be checked".

## The same claim, told again

A newer post with the same claim goes in the card of the first one, in `[[repeats]]`: its date, when it was read and if it shows the same account. **It is not a new case and not more evidence.** It has no numbers, and `scripts/cards.py` does not accept them.

## The screen of a video

`[demo]` has what a screen shows, always with `checked = false`. It explains an idea. No result comes from it.

## From a post to a card

1. The post goes in `private/`, which git ignores.
2. Claude Code reads it and fills the card. What is not there stays `missing`.
3. The owner reads the card next to the post, and approves it with `status = "approved"` and `approved_on`.

A card with a link, an account or an accusation does not pass the check.
