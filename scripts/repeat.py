"""Repeat everything from the files of the days, and fail if anything is different.

    python3 scripts/repeat.py [--workers=5] [--days=2026-12-11]

For each day: the quality of its markets, the five cases, the list of purchases,
the simple options and the sure profit. Then it joins the days and compares with what is saved in results/. It saves nothing
there. With all the days it takes more than an hour. With `--days` it only compares those
days with what they gave before, and does not join them.
"""

import json
import subprocess
import sys
from pathlib import Path

from cases import DAYS, ROOT

BOOKS = ROOT / "data" / "books"
MADE = ("each.json", "cases.json", "bets.json", "simple.json", "sure.json")
SAVED = {"cases.py": "phase-3.json", "bets.py": "phase-3-bets.json", "simple.py": "phase-3-simple.json", "sure.py": "sure-profit.json"}


def script(*arguments: str) -> str:
    done = subprocess.run([sys.executable, "-B", *arguments], cwd=ROOT, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{' '.join(arguments)} failed:\n{done.stderr[-2000:]}")
    return done.stdout


def read(folder: Path) -> dict[str, object]:
    return {name: json.loads((folder / name).read_text(encoding="utf-8")) for name in MADE if (folder / name).exists()}


def different(before: dict[str, object], after: dict[str, object]) -> list[str]:
    """What is new, is missing or has changed."""
    return [name for name in MADE if before.get(name) != after.get(name)]


def main(arguments: list[str]) -> int:
    options = dict(a[2:].split("=") for a in arguments)
    workers = f"--workers={options.get('workers', 5)}"
    rates = {day: rate for rate, days in DAYS.items() for day in days}
    wanted = options["days"].split(",") if "days" in options else list(rates)
    wrong = []
    for day in wanted:
        folder = BOOKS / day
        if not (folder / "BTC_clob.jsonl.gz").exists():
            raise SystemExit(f"the file of {day} is missing: docs/phase-3.md says how to get it")
        before = read(folder)
        script("scripts/rebuild.py", str(folder / "BTC_clob.jsonl.gz"), str(folder / "markets.json"), workers)
        script("scripts/cases.py", "run", str(folder), str(rates[day]), workers)
        script("scripts/bets.py", "run", str(folder), str(rates[day]), workers)
        script("scripts/simple.py", "run", str(folder), str(rates[day]), workers)
        script("scripts/sure.py", "run", str(folder), workers)
        bad = different(before, read(folder))
        wrong += [f"{day} {name}" for name in bad]
        print(day, f"different: {', '.join(bad)}" if bad else "the same", flush=True)
    if "days" not in options:
        for name, saved in SAVED.items():
            same = json.loads(script(f"scripts/{name}", "answers")) == json.loads((ROOT / "results" / saved).read_text(encoding="utf-8"))
            wrong += [] if same else [saved]
            print(saved, "the same" if same else "different", flush=True)
    print("everything is the same" if not wrong else f"different: {wrong}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
