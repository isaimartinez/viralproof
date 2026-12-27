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
