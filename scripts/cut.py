"""The public accounts before and after the change of fees, and what came from rebates.

    python3 scripts/cut.py --pull    download what the platform paid each day for waiting, into data/
    python3 scripts/cut.py [--save]  calculate, and write results/before-and-after.json

The rule is in docs/before-and-after-rule.md. The profit is the one of history.py, without
downloading it again. The rebates come from another public list of the platform, by the day
when they were earned. They are paid the day after, inside the profit. Only sums are saved.
"""

import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import fees
from history import ACCOUNTS, DATA, DAY, ROOT, Days, by_day

REBATES = DATA / "rebates"
SAVED = ROOT / "results" / "before-and-after.json"
API = "https://clob.polymarket.com/rebates/current?date={}&maker_address={}"


def read(name: str) -> Days:
    return by_day(json.loads((DATA / f"{name}.json").read_text(encoding="utf-8")))[0]


def pull() -> None:
    REBATES.mkdir(parents=True, exist_ok=True)

    def one(day: date, wallet: str) -> float:
        request = urllib.request.Request(API.format(day, wallet), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=40) as answer:
            return sum(float(x["rebated_fees_usdc"]) for x in json.load(answer) or [])

    for name, wallet in json.loads(ACCOUNTS.read_text(encoding="utf-8")).items():
        days = sorted(read(name))
        with ThreadPoolExecutor(4) as pool:
            found = dict(zip(map(str, days), pool.map(one, days, [wallet] * len(days))))
        (REBATES / f"{name}.json").write_text(json.dumps(found), encoding="utf-8")
        print(f"{name}: {len(found)} days")


def split(days: Days, earned: dict[date, float]) -> dict:
    """The two parts. A rebate goes with the day when it was earned, and not with the one when it was paid.

    What the last day earned is not paid yet, so it is not in the profit and does not count.
    """
    last, cut = max(days), fees.load()["cut"].date()
    paid_later = earned.get(cut, 0.0) if cut in days and cut + DAY in days else 0.0
    found = {}
    for name, mine, moved in (("before", [d for d in days if not fees.after_the_cut(d)], paid_later), ("after", [d for d in days if fees.after_the_cut(d)], -paid_later)):
        if not mine:
            continue
        profit = sum(days[d]["profit"] for d in mine) + moved
        rebates = sum(earned.get(d, 0.0) for d in mine if d < last)
        other = sum(days[d]["income"] for d in mine) + moved - rebates
        found[name] = {"from": str(min(mine)), "to": str(max(mine)), "days": len(mine), "profit": profit, "a_day": profit / len(mine), "rebates": rebates, "other_income": other, "without_rebates": profit - rebates, "without_rebates_a_day": (profit - rebates) / len(mine), "fees": -sum(days[d]["fees"] for d in mine)}
        if name == "before":
            near = [d for d in mine if d >= cut.replace(day=1)]
            found[name]["since_the_first_of_that_month_a_day"] = (sum(days[d]["profit"] for d in near) + moved) / len(near) if near else None
    return found


def rounded(x: object) -> object:
    return {k: rounded(v) for k, v in x.items()} if isinstance(x, dict) else round(x, 2) if isinstance(x, float) else x


def main(arguments: list[str]) -> int:
    if "--pull" in arguments:
        pull()
    found = {}
    for file in sorted(REBATES.glob("*.json")):
        earned = {date.fromisoformat(d): x for d, x in json.loads(file.read_text(encoding="utf-8")).items()}
        found[file.stem] = rounded(split(read(file.stem), earned))
        for name, x in found[file.stem].items():
            print(f"{file.stem}, {name}: {x['a_day']:,.0f} a day in {x['days']} days, {x['profit']:,.0f} in total; {x['rebates']:,.0f} of rebates, {x['other_income']:,.0f} of other income, {x['without_rebates_a_day']:,.0f} a day without rebates")
    if not found:
        print("There is no data. Run it first with --pull")
        return 1
    if "--save" in arguments:
        SAVED.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
