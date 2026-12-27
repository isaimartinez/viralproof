"""The state of each backtest trap in each case, and that none is missing.

    python3 scripts/traps.py

The traps are in .claude/skills/trampas-de-backtest/SKILL.md, and the states in
traps/cases.toml. It fails if a case leaves one out: a report has to list all.
"""

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / ".claude" / "skills" / "trampas-de-backtest" / "SKILL.md"
STATES = ROOT / "traps" / "cases.toml"
CHECKED, NOT_APPLY, UNCHECKED = "checked", "does not apply", "could not be checked"
LINES = ("The error", "Why it fools", "How it is detected", "How it is fixed", "Our case")
NO_CASE = "No case yet."


def traps(text: str) -> dict[str, dict[str, str]]:
    """Each trap of the skill, with its title, its date and its five lines."""
    found = {}
    for part in re.split(r"^### ", text, flags=re.M)[1:]:
        name, title = part.splitlines()[0].split(": ", 1)
        date = re.search(r"^Added on (\d{4}-\d{2}-\d{2})\.$", part, re.M)
        lines = dict(re.findall(r"^- \*\*([^*:]+):\*\* (.+)$", part, re.M))
        if name in found or tuple(lines) != LINES or not date:
            raise ValueError(f"the trap {name} is repeated, or without its date or its five lines")
        found[name] = {"title": title, "date": date[1], **lines}
    return found


def check(names: list[str], states: dict[str, dict]) -> None:
    """A case has one state for each trap, with a reason, and nothing else."""
    if set(names) != set(states):
        raise ValueError(f"without a state: {sorted(set(names) - set(states))}, and unknown: {sorted(set(states) - set(names))}")
    for name, x in states.items():
        if x.get("state") not in (CHECKED, NOT_APPLY, UNCHECKED) or not x.get("note", "").strip():
            raise ValueError(f"{name} needs one of the three states and a note")
        if (x["state"] == CHECKED) != isinstance(x.get("falls"), bool):
            raise ValueError(f"{name}: `falls` says if the case falls in the trap, and only goes with '{CHECKED}'")


def headline(names: list[str], states: dict[str, dict]) -> str:
    """The first line of the list. It never says that all is well if something was not looked at."""
    check(names, states)
    falls = [n for n in names if states[n].get("falls")]
    unchecked = [n for n in names if states[n]["state"] == UNCHECKED]
    if not any(x["state"] == CHECKED for x in states.values()):
        return f"No trap was checked. Could not be checked: {', '.join(unchecked) or 'none'}."
    first = f"Falls in: {', '.join(falls)}." if falls else "It falls in none of the traps that were checked."
    return first + (f" Could not be checked: {', '.join(unchecked)}." if unchecked else " All were checked or do not apply.")


def table(found: dict[str, dict], states: dict[str, dict]) -> str:
    """All the traps of a case, in Markdown."""
    rows = [headline(list(found), states), "", "| Trap | State | How it is known |", "| --- | --- | --- |"]
    for name, trap in found.items():
        x = states[name]
        state = x["state"] + (", **and it falls in it**" if x.get("falls") else "")
        rows.append(f"| {trap['title']} | {state} | {x['note']} |")
    return "\n".join(rows)


def main() -> int:
    found = traps(SKILL.read_text(encoding="utf-8"))
    cases = tomllib.loads(STATES.read_text(encoding="utf-8"))
    missing = {p.stem for p in (ROOT / "cards").glob("*.toml")} - cases.keys()
    if missing:
        print(f"without a list of traps: {sorted(missing)}", file=sys.stderr)
    for case, states in cases.items():
        print(f"\n## {case}\n\n{table(found, states)}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
