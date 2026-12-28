# viralproof

A smoke detector for posts on X that share a repository or a method to achieve something. It takes what the post claims and tests it with numbers. It starts with the ones about earning money by trading: does the strategy still earn after fees, delays and orders that only fill in part? Start every session by reading this file and [`docs/STATUS.md`](docs/STATUS.md).

| Where | What |
| --- | --- |
| `docs/STATUS.md` | Current phase, results, what is left and what the owner must decide |
| `docs/cards.md` | The format of a card, and how a post becomes one |
| `docs/phase-1-rule.md`, `docs/phase-1.md` | The rule of the arithmetic, written first, and its results |
| `docs/phase-1.5-rule.md`, `docs/phase-1.5.md` | The same for the public history of three accounts |
| `docs/phase-2-rule.md`, `docs/phase-2.md` | If the data is enough, and what is missing to know it |
| `docs/phase-3-rule.md` | The rule of the simulator, written before it exists |
| `docs/phase-3.md` | The five cases with the real book, and what could not be checked |
| `docs/more-traps-rule.md`, `docs/more-traps.md` | Each case against not trading and against the favorite, the size of the sample, and what was left out |
| `docs/before-and-after-rule.md`, `docs/before-and-after.md` | What was earned before and after November 20, the rebates, and the sure profit |
| `reference/fee-table.toml` | Fees and rebates by market, with dates and official source. All the code uses it |
| `report/` | What the owner shows. `python3 scripts/report.py` writes it, and its words are in `report/words.toml`, with no digits |
| `docs/phase-3-controls.md` | The simulator, and the controls that it passes |
| `.claude/skills/trampas-de-backtest/` | The traps to check before any verdict. `python3 scripts/traps.py` lists them for each case |
| `docs/case-134-net.md` | The first look at the first case |
| `docs/decisions.md` | What was chosen, and why |
| `docs/sources.md` | Fees, delays, data and the open simulator, with link and date |
| `docs/agent-log.md` | What went wrong, and the rule that it left |

## Rules

- **It never trades.** No keys, no wallet, no account and no orders, not even in the test mode of a platform. It only reads public data.
- **It never runs the code of a post.** If a post brings a repository, it is read, and not installed or run. Only the owner can change this: see decision 9.
- **The strategy is judged, not the person.** No report names an account or says "scam". It says what the post claimed and what came out.
- **A missing fact is never invented.** It is marked as missing, or tested with a range, and said.
- **What the owner remembers is not a source.** It goes in `remembered`, until the post is read.
- **Two times, never mixed:** the one of the source and the one when it was received. A strategy only sees what had arrived. If the clocks are not enough, the answer is "cannot be checked".
- **The rule to pass is written before the test,** and does not change after seeing the result.
- **No verdict without its traps.** Read the skill `trampas-de-backtest` before giving one. Each case has a state for each trap in `traps/cases.toml`, and the report lists all. Never say "no problems" if something was not checked.
- **No number is typed in the report.** Each one comes from `results/`, a card or a constant. If a result changes, `tests/test_report.py` says which sentence is not true any more.
- **No LLM in the code.** Claude Code helps to turn a post into a card, and the owner approves it. The calculation always gives the same.
- **Posts never go in git:** no text, link or screenshot. They stay in `private/`. Only the card goes in, in our own words.
- **The rate of an old market never comes from the API.** It answers with a newer one. Use the rate of its day, from `docs/sources.md`.
- **The code of the open simulator is not copied.** Part of it is LGPL-3.0, and this repository is MIT.
- **Ask first** before installing something, downloading more than 1 GB, creating a remote repository or pushing.
- **A public account is only added up.** Its results by month, and nothing about who is behind.
- **Stop at the end of phases 0, 1, 2 and 3,** so the owner can look.
- One commit per phase, with `docs/STATUS.md`, `docs/decisions.md` and `docs/agent-log.md` up to date. Conventional Commits, with no co-author line.
- **English everywhere:** code, docs, cards, reports and commits.
- Say what was measured, what was only read, and what could not be checked.
- A check is not trusted until it has been seen failing.
