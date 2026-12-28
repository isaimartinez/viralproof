"""The report: report/index.html, one page for each case, and report/summary.json.

    python3 scripts/report.py            write it
    python3 scripts/report.py --check    fail if what is written is not what comes out today

It opens without a connection: no scripts, no fonts and nothing from outside. It
calculates nothing new. Every number comes from results/, from a card or from a
constant of the simulator, and the words are in report/words.toml, with no digits.
"""

import html
import json
import re
import sys
import tomllib
from datetime import date, timedelta
from pathlib import Path

import fees
import traps
from cards import CARDS, FIELDS, ROOT
from cases import BINANCE_LATE, DAYS, DECIDES, DELAYS
from sure import REAL

OUT = ROOT / "report"
WORDS = OUT / "words.toml"
NEW, OLD = "0.05", "0.07"
RATES = {NEW: "Fee rate 0.05, since 2026-11-20", OLD: "Fee rate 0.07, before"}
NO, UNKNOWN = "Does not survive", "Cannot be checked"
SURVIVES = "Survives in the simulation"
ORDER = ["134-net-in-one-trade", "bot-810-a-day", "541-a-day-small-trades", "paper-10k-to-50k", "2500-a-day-at-99-cents", "68-to-5249-in-11-trades"]
BOOK = {
    "134-net-in-one-trade": "134.60 net",
    "bot-810-a-day": "810 a day",
    "541-a-day-small-trades": "541 a day",
    "paper-10k-to-50k": "10,000 on paper",
    "2500-a-day-at-99-cents": "2,500 at 99 cents",
}
PERIODS = {"before": OLD, "after": NEW}
HALF = 0.5  # under this part of the claim, it does not survive: docs/phase-1-rule.md
SLOW = 500  # the delay of the staircase: the slowest one that decides
WARNING = "This is not investment advice. It judges the method that a post tells, and not who wrote it."


def read(name: str) -> object:
    return json.loads((ROOT / "results" / name).read_text(encoding="utf-8"))


def n(value: float, digits: int = 0) -> str:
    """A number for people, and never a minus zero."""
    text = f"{value:,.{digits}f}"
    return text[1:] if text.startswith("-") and not text.strip("-0.,") else text


def final(arithmetic: str, book: dict[str, str] | None, knew_the_end: bool = False) -> str:
    """One of the three answers. The arithmetic can say no alone, and never yes. A model that knew the end proves nothing."""
    if arithmetic == NO:
        return NO
    if knew_the_end:
        return UNKNOWN
    found = set((book or {}).values())
    return found.pop() if len(found) == 1 else UNKNOWN


# The staircases

def step(name: str, change: float | None, kind: str = "change") -> dict:
    return {"name": name, "value": change, "kind": kind}


def climb(steps: list[dict]) -> list[dict]:
    """Where each bar begins and ends. The totals begin at zero, and the last one has to be the sum of the others."""
    at, done = 0.0, []
    for s in steps:
        if s["kind"] == "total":
            if done and abs(s["value"] - at) > 0.02:
                raise ValueError(f"the staircase gives {at}, and not {s['value']}")
            at = s["value"]
            done.append(s | {"from": 0.0, "to": at})
        elif s["value"] is None:
            done.append(s | {"from": at, "to": at})
        else:
            done.append(s | {"from": at, "to": at + s["value"]})
            at += s["value"]
    return done


def best_way(cases: dict, case: str) -> str:
    """The way that earns most with the slow delay, with the days of the two rates together. In favour of the post."""
    ways = [w for w in cases[NEW]["cases"][case] if w.endswith("best queue")]
    return max(ways, key=lambda w: sum(cases[r]["cases"][case][w]["delays"][str(SLOW)]["profit"] for r in RATES))


def queue_steps(found: dict, way: str) -> list[dict]:
    first, last = found[way]["delays"], found[way.replace("best queue", "worst queue")]["delays"]
    days = first["0"]["profit"] / first["0"]["profit_a_day"]
    quick, slow, end = (x["profit"] / days for x in (first["0"], first[str(SLOW)], last[str(SLOW)]))
    fee = first["0"]["fee"] / days
    return [
        step("In the best place, with no fee and no extra delay", quick + fee, "total"),
        step("The fee", -fee),
        step(f"{SLOW} ms of delay", slow - quick),
        step("Being the last of the queue, with fewer orders filled", end - slow),
        step("What is left", end, "total"),
    ]


def stairs(case: str, cases: dict, sums: dict) -> dict[str, list[dict]]:
    rows = {r["what"]: r["value"] for r in sums["rows"]}
    if case == "134-net-in-one-trade":
        said = sums["conflicts"][0]["said"]
        return {r: climb([
            step("The post says", rows["profit before the fee"] - said, "total"),
            step("The rest of the real fee", said - rows[f"fee with the rate of {r}"]),
            step("The delay", None),
            step("The orders that fail", None),
            step("What is left", rows[f"what is left with the rate of {r}"], "total"),
        ]) for r in RATES}
    if case == "68-to-5249-in-11-trades":
        balance, after = rows["final balance, most expensive"], rows["balance after the next signal, which lost"][1]
        end = card(case)["claimed_profit"]["value"] + start_68()
        return {"": climb([
            step("The post says", end, "total"),
            step("Its fees and the slippage that it leaves out", balance - end),
            step("The next signal, which lost", after - balance),
            step("What is left", after, "total"),
        ])}
    name = BOOK[case]
    if name == "10,000 on paper":
        found = {}
        for r in RATES:
            d = next(iter(cases[r]["cases"][name].values()))["delays"]
            fee, quick, slow = d["0"]["fee"] / d["0"]["cost"] * 100, d["0"]["profit"] / d["0"]["cost"] * 100, d[str(SLOW)]["profit"] / d[str(SLOW)]["cost"] * 100
            found[r] = climb([
                step("With no fee and no extra delay", quick + fee, "total"),
                step("The fee", -fee),
                step(f"{SLOW} ms of delay, and the offers that are gone by then", slow - quick),
                step("What is left", slow, "total"),
            ])
        return found
    way = best_way(cases, name)
    return {r: climb(queue_steps(cases[r]["cases"][name], way)) for r in RATES}


def start_68() -> float:
    """The first balance that the post shows. The card only has it in a note."""
    return tomllib.loads((ROOT / "inputs" / "68-to-5249-in-11-trades.toml").read_text(encoding="utf-8"))["post"]["balances"][0]


def card(case: str) -> dict:
    return tomllib.loads((CARDS / f"{case}.toml").read_text(encoding="utf-8"))


# The numbers of the words

def span(values: list[float], digits: int = 0) -> tuple[str, str]:
    return n(min(values), digits), n(max(values), digits)


def simple_facts(case: str, x: dict | None, cases: dict, bets: dict) -> dict[str, str]:
    """The numbers of the sample and of what was left out."""
    f = {}
    if x:
        s, out = x["sample"], x["left_out"]
        change = (s["without_best_3"] - s["profit"]) / abs(s["profit"]) * 100
        f |= {"operations": n(s["operations"]), "sum": n(s["profit"]), "sum_less": n(s["without_best_3"]), "sum_change": ("+" if change > 0 else "") + n(change, 1)}
        f |= {"seen": n(out["markets"]), "no_order": n(out["without_an_order"]), "no_fill": n(out["without_a_purchase"] - out["without_an_order"]), "sent_all": n(out["orders"]), "not_filled": n(out["orders_not_filled"])}
    if case == "134-net-in-one-trade":
        post = tomllib.loads((ROOT / "inputs" / f"{case}.toml").read_text(encoding="utf-8"))["post"]
        real = [cases[r]["cases"][BOOK[case]]["something left after the fee"]["delays"]["50"] for r in RATES]
        f |= {"pairs": n(post["closed"] + post["failed"]), "failed": n(post["failed"]), "sent_all": n(sum(y["orders"] for y in real)), "filled_all": n(sum(y["filled"] for y in real))}
    if case == "paper-10k-to-50k":
        missed = bets["all"][BOOK[case]][str(SLOW)]
        f |= {"missed": n(missed["missed"]), "missed_that_won": n(missed["missed_that_won"])}
    return f


def with_a_tier(claimed: float, left: float, paid: float, day: date) -> dict[str, float] | None:
    """The smallest rebate for whoever takes that would leave half of the claim."""
    volume = fees.first_tier("taker", day, (HALF * claimed - left) / paid)
    if volume is None:
        return None
    part = fees.rebate("taker", day, volume)
    return {"volume": volume, "part": part, "left": left + part * paid}


def real_facts(sure: dict) -> dict[str, str]:
    """The numbers of all the real trades over 0.90."""
    f = {}
    for name, r in (("new", NEW), ("old", OLD)):
        for who, y in sure[r][REAL].items():
            x, short = y["over_0.90"], who.split()[-1]
            f |= {f"{short}_{name}_needs": n(x["needs"], 2), f"{short}_{name}_had": n(x["had"], 2), f"{short}_{name}_of_100": n(abs(x["of_100"]), 2)}
    return f | {"dollars": n(sum(sure[r][REAL]["who took"]["over_0.90"]["dollars"] for r in RATES))}


def cut_facts(case: str, c: dict, sums: dict, account: dict | None, history: dict | None, sure: dict) -> dict[str, str]:
    """The numbers of the change of fees, of the screen of a video and of the repeated posts."""
    f = {}
    if account:
        b, a = account["before"], account["after"]
        f |= {"acc_before": n(b["a_day"]), "acc_after": n(a["a_day"]), "reb_before": n(b["rebates"]), "reb_after": n(a["rebates"]), "reb_share": n(b["rebates"] / b["profit"] * 100), "acc_near": n(b["since_the_first_of_that_month_a_day"]), "other_before": n(b["other_income"])}
        later = history["after_the_post"]
        if fees.after_the_cut(date.fromisoformat(history["post"])):
            f["acc_until_post"] = n((a["profit"] - later["profit"]) / (a["days"] - later["days"]))
    if case == "134-net-in-one-trade":
        rows = {r["what"]: r["value"] for r in sums["rows"]}
        tier = with_a_tier(c["claimed_profit"]["value"], rows[f"what is left with the rate of {NEW}"], rows[f"fee with the rate of {NEW}"], fees.load()["cut"].date() + timedelta(days=1))
        f |= {"tier_part": n(tier["part"] * 100), "tier_volume": n(tier["volume"]), "tier_left": n(tier["left"], 2)}
    ways = [(w, x["over_0.90"]) for r in RATES for w, x in sure[r].get(BOOK.get(case), {}).items() if x["over_0.90"]]
    if ways:
        first = [x for w, x in ways if w.endswith("best queue")]
        f |= dict(zip(("sure_low", "sure_high"), span([x["of_100"] for _, x in ways], 1)))
        f |= {"sure_lost": n(sum(x["markets_that_lost"] for x in first)), "sure_markets": n(sum(x["markets"] for x in first))}
    if case == "bot-810-a-day":
        said = tomllib.loads((ROOT / "inputs" / f"{case}.toml").read_text(encoding="utf-8"))["post"]["high_return_pct"]
        f |= {"said_low": n(said[0], 1), "said_high": n(said[1])}
    if "demo" in c:
        d = c["demo"]
        f |= {"demo_shares": n(d["shares"]), "demo_average": n(d["average"] * 100), "demo_cost": n(d["cost"], 2), "demo_ask": n(d["ask"] * 100), "demo_bid": n(d["bid"] * 100)}
        f |= {"demo_now": n(d["shares"] * d["ask"], 2), "demo_less": n(d["cost"] - d["shares"] * d["ask"], 2), "demo_back": n(d["shares"] * d["bid"], 2)}
    return f


def facts(case: str, cases: dict, bets: dict, sums: dict, history: dict | None) -> dict[str, str]:
    """Every number that the words of a case use."""
    c = card(case)
    rows = {r["what"]: r["value"] for r in sums["rows"]}
    f: dict[str, str] = {}
    if history:
        f |= {"claim": n(history["claimed_a_day"]), "until": n(history["history"]["a_day"]), "after": n(history["after_the_post"]["profit"] / history["after_the_post"]["days"])}
        f |= {"after_total": n(-history["after_the_post"]["profit"]), "after_days": n(history["after_the_post"]["days"])}
    ways = {r: cases[r]["cases"][BOOK[case]] for r in RATES} if case in BOOK else {}
    runs = [(w, d, x) for r in ways.values() for w, y in r.items() for d, x in y["delays"].items()]
    if case == "134-net-in-one-trade":
        real = next(iter(d for w, y in ways[NEW].items() if w == "something left after the fee" for k, d in y["delays"].items() if k == "50"))
        used = [bets["days"][d] for days in DAYS.values() for d in days]
        f |= {"claim": n(c["claimed_profit"]["value"], 2), "left": n(rows[f"what is left with the rate of {NEW}"], 2), "left_old": n(rows[f"what is left with the rate of {OLD}"], 2)}
        f |= {"shares": n(c["size"]["value"]), "fee": n(rows[f"fee with the rate of {NEW}"], 2), "said_fee": n(sums["conflicts"][0]["said"], 2)}
        f |= {"days": n(len(used)), "cheap": n(sum(x["cheap_before_fee"] for x in used)), "cheap_s": n(sum(x["cheap_seconds"] for x in used), 3)}
        f |= {"orders": n(real["orders"]), "filled": n(real["filled"]), "lost": n(-real["profit"])}
    if case in ("bot-810-a-day", "541-a-day-small-trades"):
        loss = [-x["profit"] / x["cost"] * 100 for *_, x in runs]
        moved = [-x["moved_1000"] * 100 for *_, x in runs]
        f |= dict(zip(("pct_best", "pct_worst"), span(loss))) | dict(zip(("move_low", "move_high"), span(moved, 1)))
        f |= {"size": n(c["size"]["value"], 0 if c["size"]["value"] == int(c["size"]["value"]) else 2), "ways": n(len(ways[NEW]))}
    if case in ("541-a-day-small-trades", "2500-a-day-at-99-cents"):
        f["way"] = label(best_way(cases, BOOK[case]).removesuffix(", best queue")).lower()
    if case == "paper-10k-to-50k":
        end = {r: next(iter(ways[r].values()))["delays"][str(SLOW)] for r in RATES}
        old, both = bets[OLD][BOOK[case]][str(SLOW)], bets["all"][BOOK[case]]
        fast = min(int(d) for d in both if int(d))
        f |= {"claim_pct": n(rows["profit in each bet at least, with 100 USD fixed"], 1), "start": n(c["capital"]["value"]), "end": n(c["capital"]["value"] + c["claimed_profit"]["value"])}
        f |= {"decides": n(SLOW), "pct_new": n(end[NEW]["profit"] / end[NEW]["cost"] * 100, 1), "pct_old": n(end[OLD]["profit"] / end[OLD]["cost"] * 100, 1)}
        f |= {"lucky_all": n(old["profit"]), "lucky_less": n(-old["without_best_5"]), "lucky_n": n(old["filled"]), "fast": n(fast), "late": n(BINANCE_LATE), "fill_said": n(c["fill_rate"]["value"])}
        f |= {"fill_fast": n(both[str(fast)]["filled"] / both[str(fast)]["sent"] * 100), "fill_slow": n(both[str(SLOW)]["filled"] / both[str(SLOW)]["sent"] * 100)}
        f |= {"missed_won": n(both[str(SLOW)]["missed_that_won"] / both[str(SLOW)]["missed"] * 100), "filled_won": n(both[str(SLOW)]["won"] / both[str(SLOW)]["filled"] * 100)}
    if case == "2500-a-day-at-99-cents":
        first, last = ([x["profit_a_day"] for w, _, x in runs if w.endswith(q)] for q in ("best queue", "worst queue"))
        f |= dict(zip(("first_low", "first_high"), span(first))) | dict(zip(("last_low", "last_high"), span(last)))
        f["most"] = n(max(x["profit_a_day"] for *_, x in runs))
        one, take = (bets["all"][BOOK[case]][way] for way in ("60 s, 1000 dollars, best queue", "30 s, 1000 dollars, taking"))
        f |= {"lost_first": n(one["lost"]), "bets_first": n(one["bets"]), "lost_take": n(take["lost"]), "bets_take": n(take["bets"])}
        f |= {"could": n(take["could_be_losing"] * 100, 2), "can": n(take["can_lose"] * 100, 2)}
    if case == "68-to-5249-in-11-trades":
        f |= {"cheapest": n(rows["final balance, cheapest"]), "loss_low": n(rows["one loss takes this part of the balance, cheapest"]), "loss_high": n(rows["one loss takes this part of the balance, most expensive"])}
        f |= {"trades": n(c["trades"]["value"]), "one_loss": n(rows["final balance if 1 of the 11 had lost, most expensive"]), "four_losses": n(rows["final balance if 4 of the 11 had lost, most expensive"])}
        f["streak"] = n(rows["11 in a row, if it is right 50% of the times: one in"])
    return f


def claim(case: str, c: dict, history: dict | None) -> str:
    if history:
        return f"{n(history['claimed_a_day'])} dollars a day"
    if case == "134-net-in-one-trade":
        return f"{n(c['claimed_profit']['value'], 2)} dollars net in one trade"
    first = c["capital"]["value"] if case in BOOK else start_68()
    cents = 0 if case in BOOK else 2
    return f"{n(first, cents)} dollars become {n(first + c['claimed_profit']['value'], cents)}" + (" on paper" if case in BOOK else "")


# All together

def before_and_after(case: str, account: dict | None, sure: dict, cases: dict, sums: dict) -> dict:
    """What was earned on each side of the change of fees, and how much of it is rebates."""
    found = {}
    if account:
        found["public_account"] = {p: {k: x[k] for k in ("from", "to", "days", "profit", "a_day", "rebates", "other_income", "without_rebates_a_day")} for p, x in account.items()}
    if case == "134-net-in-one-trade":
        rows = {r["what"]: r["value"] for r in sums["rows"]}
        found["one_trade"] = {p: {"left": rows[f"what is left with the rate of {r}"], "fee": rows[f"fee with the rate of {r}"]} for p, r in PERIODS.items()}
    elif case in BOOK:
        way = next(iter(sure[NEW][BOOK[case]]))
        found["simulation"] = {"way": way} | {p: {"days": len(cases[r]["days"]), "a_day": x["profit_a_day"], "waits": x["volume_in_30_days"] > 0, "rebate_part": x["part"], "rebate_a_day_not_added": x["a_day"]} for p, r in PERIODS.items() for x in [sure[r][BOOK[case]][way]["rebates"]]}
    return found


def together() -> dict:
    """Everything that the pages show. This is summary.json."""
    cases, bets, simple = read("phase-3.json"), read("phase-3-bets.json"), read("phase-3-simple.json")
    sure, accounts = read("sure-profit.json"), read("before-and-after.json")
    sums = {x["id"]: x for x in read("phase-1.json")}
    history = {x["id"]: x for x in read("phase-1.5.json")}
    words = tomllib.loads(WORDS.read_text(encoding="utf-8"))
    known = traps.traps(traps.SKILL.read_text(encoding="utf-8"))
    states = tomllib.loads(traps.STATES.read_text(encoding="utf-8"))
    found = []
    for case in ORDER:
        c, w, h = card(case), words[case], history.get(case)
        easy = simple["cases"].get(BOOK.get(case))
        f = facts(case, cases, bets, sums[case], h) | simple_facts(case, easy, cases, bets) | cut_facts(case, c, sums[case], accounts.get(case), h, sure)
        say = lambda text: text.format(**f)  # noqa: B023, E731
        book = {r: cases[r]["answers"][BOOK[case]] for r in RATES} if case in BOOK else None
        claimed = float(f["claim_pct"]) if "claim_pct" in f else None
        found.append({
            "id": case,
            "page": f"{case}.html",
            "title": c["title"],
            "claim": claim(case, c, h),
            "answer": final(sums[case]["answer"], book, bool(states[case]["knew-the-end"].get("falls"))),
            "first_line": say(w["line"]),
            "in_short": say(w["short"]),
            "method": w["method"],
            "answer_of_the_arithmetic": sums[case]["answer"],
            "answer_of_the_real_book": book,
            "why": [say(x) for x in w["why"]],
            "staircase": {"title": say(w["chart"]), "note": say(w["compare"]), "claim_line": claimed, "by_rate": stairs(case, cases, sums[case])},
            "profit_a_day_by_delay": {r: {way: {"answer": x["answer"], **{d: round(x["delays"][d]["profit_a_day"], 2) for d in map(str, DELAYS)}} for way, x in cases[r]["cases"][BOOK[case]].items()} for r in RATES} if book else None,
            "delays_that_decide_ms": list(DECIDES[BOOK[case]]) if book else None,
            "against_doing_nothing": {"note": say(w["simple"]), "answer": easy["answer"] if easy else None, "compared_with": easy["favorite"] if easy else None, "of_each_100_dollars": {r: {"Not trading": 0.0} | {f"Always the favorite, {when}": {k: simple["favorite"][r][when][str(SLOW)][k] for k in ("of_100", "low", "high", "markets")} for when in simple["favorite"][r]} | {way: v["of_100"] for way, v in easy["by_way"][r].items()} for r in RATES} if easy else None},
            "sample": {"note": say(w["sample"]), **(easy["sample"] | {"way": easy["way"]} if easy else {})},
            "left_out_by_the_strategy": {"notes": [say(x) for x in w["dropped"]], **(easy["left_out"] if easy else {})},
            "before_and_after_the_change_of_fees": {"note": [say(x) for x in w["cut"]], **before_and_after(case, accounts.get(case), sure, cases, sums[case])},
            "over_0.90": {"note": say(w["sure"]), "by_rate": {r: {way: x["over_0.90"] for way, x in sure[r][BOOK[case]].items() if x["over_0.90"]} for r in RATES} if "sure_low" in f else None},
            "who_filled_the_order": [say(x) for x in w.get("filled", [])],
            "repeated_posts": [{"post_date": str(x["post_date"]), "same_account": x["same_account"]} for x in c.get("repeats", [])],
            "public_history": {"claimed_a_day": h["claimed_a_day"], "days_until_the_post": h["until_the_post"]["days"], "a_day_until_the_post": h["history"]["a_day"], "answer": h["history"]["answer"], "days_after_the_post": h["after_the_post"]["days"], "profit_after_the_post": h["after_the_post"]["profit"]} if h else None,
            "assumed": [say(x) for x in w["assumed"]] + [f"{k.removesuffix('_pct').replace('_', ' ').capitalize()}: {v}" for k, v in sums[case]["assumed"].items()],
            "left_out_by_the_post": [f"{FIELDS_SAID[k]}{'. ' + v['note'] if 'note' in v else ''}" for k, v in c.items() if isinstance(v, dict) and v.get("origin") == "missing"],
            "not_checked": [say(x) for x in w["unknown"]],
            "traps_in_short": traps.headline(list(known), states[case]),
            "traps": [{"name": k, "title": t["title"], "state": states[case][k]["state"], "falls": states[case][k].get("falls"), "note": states[case][k]["note"]} for k, t in known.items()],
        })
    answers = [x["answer"] for x in found]
    return {
        "warning": WARNING,
        "answers": {a: answers.count(a) for a in (NO, SURVIVES, UNKNOWN)} | {"Only works if you are faster": sum(a.startswith("Only works") for a in answers)},
        "markets": sum(cases[r]["markets"] for r in RATES),
        "days": {d: {"rate": next((float(r) for r in RATES if d in cases[r]["days"]), None), "used": any(d in cases[r]["days"] for r in RATES), "good": x["good"], "markets": x["markets"]} for d, x in bets["days"].items()},
        "change_of_fees": f"{fees.load()['cut']:%Y-%m-%d %H:%M} UTC",
        "sure_profit": {"note": words["index"]["sure"].format(**real_facts(sure)), "by_rate": {r: sure[r][REAL] for r in RATES}},
        "repeated_posts_that_do_not_count": sum(len(x["repeated_posts"]) for x in found),
        "cases": found,
    }


FIELDS_SAID = {k: k.replace("_", " ").capitalize() for k in FIELDS}


# The pages

STYLE = """
:root{color-scheme:light;--page:#fff;--soft:#f5f5f4;--line:#dcdcda;--ink:#191919;--ink2:#5e5e5e;--total:#7a7a78;--down:#dc3c3d;--up:#257de0;--link:#1b64be}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--page:#191919;--soft:#232322;--line:#3a3a39;--ink:#efefef;--ink2:#a8a8a6;--total:#8f8f8c;--down:#eb6263;--up:#338ced;--link:#84b9f3}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:920px;margin:0 auto;padding:32px 20px 72px}
h1{font-size:clamp(24px,4.2vw,34px);line-height:1.22;margin:0 0 14px;letter-spacing:-.01em;text-wrap:balance}
h1 .mark{color:var(--down)}h1.unknown .mark{color:var(--ink2)}
h2{font-size:19px;margin:44px 0 10px}h3{font-size:15px;margin:0 0 8px}
p{margin:0 0 12px;max-width:68ch}ul{margin:0;padding-left:20px;max-width:72ch}li{margin:0 0 8px}
a{color:var(--link)}.small{color:var(--ink2);font-size:14px}
.said{font-size:17px}.said b{font-weight:600}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:8px 10px 8px 0;border-bottom:1px solid var(--line);vertical-align:top}
thead th{color:var(--ink2);font-weight:500}tbody th{font-weight:500}
.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;padding-left:12px}
.group th{padding-top:20px;color:var(--ink2)}
.charts{display:grid;gap:28px;margin:16px 0 14px}
.stairs{display:grid;gap:12px}
.step{display:grid;grid-template-columns:minmax(0,15em) minmax(0,1fr) 7em;gap:14px;align-items:center;font-size:14px}
.step.total{font-weight:600}
.track{position:relative;align-self:stretch;min-height:22px}
.track i{position:absolute;top:calc(50% - 9px);height:18px;min-width:2px;border-radius:3px;background:var(--total)}
.down .track i{background:var(--down)}.up .track i{background:var(--up)}
.track u,.track s{position:absolute;top:-6px;bottom:-6px;width:0;border-left:1px solid var(--line)}
.track s{border-left:1.5px dashed var(--ink2)}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--ink2)}
.key span::before{content:"";display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;background:var(--total)}
.key .down::before{background:var(--down)}.key .up::before{background:var(--up)}
.key .claim::before{width:0;height:12px;border-radius:0;background:none;border-left:1.5px dashed var(--ink2);vertical-align:-2px}
.cards{width:100%}.cards td,.cards th{padding:14px 14px 14px 0}
.state{white-space:nowrap}.falls{font-weight:600}
nav{margin:0 0 26px;font-size:14px}
code{background:var(--soft);padding:2px 6px;border-radius:4px;font-size:13px}
pre{background:var(--soft);padding:12px 14px;border-radius:6px;overflow-x:auto;margin:0 0 10px}pre code{padding:0;background:none}
@media (max-width:620px){.num .small{display:block}.step{grid-template-columns:minmax(0,1fr) auto;gap:4px 12px}.step .track{grid-column:1/-1;grid-row:2}
.cards thead{display:none}.cards tr{display:block;padding:14px 0;border-bottom:1px solid var(--line)}.cards td,.cards th{display:block;border:0;padding:2px 0}
.traps thead{display:none}.traps tr{display:block;padding:12px 0;border-bottom:1px solid var(--line)}.traps td,.traps th{display:block;border:0;padding:2px 0}}
@media print{main{max-width:none;padding:0}}
"""
COUNT = ["none", "one", "two", "three", "four", "five", "six"]
MARK = {NO: "✕", UNKNOWN: "?"}


def text(value: str) -> str:
    """Escaped, with **bold**, and with the documents of the repository as links."""
    safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(value, quote=False))
    return re.sub(r"\bdocs/([a-z0-9.-]+\.md)", r'<a href="../docs/\1">docs/\1</a>', safe)


def page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{STYLE}</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""


def items(values: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{text(v)}</li>" for v in values) + "</ul>"


def bars(chart: dict, digits: int) -> str:
    """The staircases of a case, all with the same scale."""
    ends = [0.0, *(s[k] for steps in chart["by_rate"].values() for s in steps for k in ("from", "to")), *([chart["claim_line"]] if chart["claim_line"] else [])]
    low, high = min(ends), max(ends)
    place = lambda v: round((v - low) / (high - low) * 100, 3)  # noqa: E731
    found = []
    for rate, steps in chart["by_rate"].items():
        rows = []
        for s in steps:
            if s["value"] is None:
                kind, value, bar = "none", "not measured", ""
            else:
                kind = "total" if s["kind"] == "total" else "up" if s["value"] > 0 else "down"
                value = ("+" if kind == "up" else "") + n(s["value"], digits)
                a, b = sorted((place(s["from"]), place(s["to"])))
                bar = f'<i style="left:{a}%;width:{round(b - a, 3)}%"></i>'
            line = f'<s style="left:{place(chart["claim_line"])}%"></s>' if chart["claim_line"] else ""
            rows.append(f'<div class="step {kind}" role="listitem" title="{html.escape(s["name"])}: {value}"><span>{html.escape(s["name"])}</span><span class="track" aria-hidden="true"><u style="left:{place(0)}%"></u>{bar}{line}</span><span class="num">{value}</span></div>')
        head = f"<h3>{RATES[rate]}</h3>" if rate else ""
        found.append(f'<div>{head}<div class="stairs" role="list">{"".join(rows)}</div></div>')
    changes = {(s["value"] or 0) > 0 for steps in chart["by_rate"].values() for s in steps if s["kind"] == "change" and s["value"]}
    key = "<span>Total</span>" + ('<span class="down">Takes away</span>' if False in changes else "") + ('<span class="up">Adds</span>' if True in changes else "")
    key += f'<span class="claim">What the post needs, {n(chart["claim_line"], 1)}%</span>' if chart["claim_line"] else ""
    return f'<div class="charts">{"".join(found)}</div><div class="key">{key}</div>'


def label(way: str) -> str:
    """The name of a way, for whoever has not read the rule."""
    name = way.replace("best queue", "first of the queue").replace("worst queue", "last of the queue").replace("cents under", "cents under the best price")
    name = re.sub(r"^(\d+) s,", r"last \1 seconds,", name)
    return name[0].upper() + name[1:]


def delays(x: dict) -> str:
    if not x["profit_a_day_by_delay"]:
        return "<p>It is not in Polymarket, so it did not go through the simulator, and there is no profit by delay.</p>"
    head = "".join(f'<th class="num">{n(d)} ms</th>' for d in DELAYS)
    rows = []
    for rate, ways in x["profit_a_day_by_delay"].items():
        rows.append(f'<tr class="group"><th colspan="{len(DELAYS) + 2}">{RATES[rate]}</th></tr>')
        for way, v in ways.items():
            rows.append(f'<tr><th>{html.escape(label(way))}</th>' + "".join(f'<td class="num">{n(v[str(d)])}</td>' for d in DELAYS) + f"<td>{v['answer']}</td></tr>")
    decide = " and ".join(n(d) for d in x["delays_that_decide_ms"])
    return f'<p class="small">Profit of each day, in dollars. The delay goes on top of the one of the market. {decide} ms decide the answer.</p><div class="scroll"><table><thead><tr><th>Way</th>{head}<th>Answer of this way</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def against(x: dict) -> str:
    """What it earns next to the simple options."""
    a = x["against_doing_nothing"]
    if not a["of_each_100_dollars"]:
        return f"<p>{text(a['note'])}</p>"
    by_rate = a["of_each_100_dollars"]
    said = lambda v: f"{n(v['of_100'], 2)} <span class=\"small\">({n(v['low'], 1)} to {n(v['high'], 1)})</span>" if isinstance(v, dict) else n(v, 2)  # noqa: E731
    rows = "".join(f'<tr><th>{html.escape(label(way))}</th>' + "".join(f'<td class="num">{said(by_rate[r][way])}</td>' for r in RATES) + "</tr>" for way in by_rate[NEW])
    head = "".join(f'<th class="num">{RATES[r].split(",")[0]}</th>' for r in RATES)
    return f'<p>{text(a["note"])}</p><p class="small">Profit for each 100 dollars bought, with {SLOW} ms of delay and the same fee. Between brackets, the 95% interval. The case is compared with the favorite {a["compared_with"]}.</p><div class="scroll"><table><thead><tr><th>Option</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def days(found: dict, used: bool = True) -> str:
    rows = "".join(f'<tr><th>{d}</th><td class="num">{x["rate"] or "-"}</td><td class="num">{x["good"]} of {x["markets"]}</td><td>{"Used" if x["used"] else "Left out: the recording lost changes"}</td></tr>' for d, x in found["days"].items())
    return f'<div class="scroll"><table><thead><tr><th>Day</th><th class="num">Fee rate</th><th class="num">Good markets</th><th></th></tr></thead><tbody>{rows}</tbody></table></div>'


def cut_table(x: dict) -> str:
    """What it earned on each side of the change of fees."""
    b = x["before_and_after_the_change_of_fees"]
    rows = []

    def group(title: str, lines: list[tuple[str, list[str]]]) -> None:
        rows.append(f'<tr class="group"><th colspan="3">{html.escape(title)}</th></tr>')
        rows.extend(f'<tr><th>{html.escape(name)}</th>' + "".join(f'<td class="num">{v}</td>' for v in values) + "</tr>" for name, values in lines)

    line = lambda part, key, digits=0: [n(part[p][key], digits) if p in part else "-" for p in PERIODS]  # noqa: E731
    if "public_account" in b:
        a = b["public_account"]
        group("Its public account, in dollars", [
            ("Days", line(a, "days")),
            ("Profit of each day", line(a, "a_day")),
            ("Profit in total", line(a, "profit")),
            ("Of that, from rebates for waiting", line(a, "rebates")),
            ("Of that, other income from the platform", line(a, "other_income")),
            ("Profit of each day without those rebates", line(a, "without_rebates_a_day")),
        ])
    if "simulation" in b:
        s = b["simulation"]
        lines = [("Days", line(s, "days")), ("Profit of each day, with no rebate", line(s, "a_day"))]
        if s["after"]["waits"]:
            lines.append(("The rebate of each day that it would have, apart", [f"{n(s[p]['rebate_a_day_not_added'], 2)} <span class=\"small\">({s[p]['rebate_part']:.0%} of the fee)</span>" for p in PERIODS]))
        group(f"The simulation, in dollars. {label(s['way'])}", lines)
    if "one_trade" in b:
        group("The trade of the post, in dollars", [("The fee", line(b["one_trade"], "fee", 2)), ("What is left, with no rebate", line(b["one_trade"], "left", 2))])
    table = f'<div class="scroll"><table><thead><tr><th></th><th class="num">Before</th><th class="num">After</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>' if rows else ""
    return items(b["note"]) + table


def hits(by_rate: dict[str, dict[str, dict]]) -> str:
    """How many hits each buyer needs over 0.90, and how many it had."""
    rows = []
    for rate, buyers in by_rate.items():
        rows.append(f'<tr class="group"><th colspan="6">{RATES[rate]}</th></tr>')
        for name, v in buyers.items():
            rows.append(f'<tr><th>{html.escape(name)}</th><td class="num">{n(v["needs"], 2)}%</td><td class="num">{n(v["had"], 2)}%</td><td class="num">{n(v["of_100"], 2)} <span class="small">({n(v["low"], 2)} to {n(v["high"], 2)})</span></td><td class="num">{n(v["markets_that_lost"])} of {n(v["markets"])}</td><td>{v["answer"]}</td></tr>')
    return f'<p class="small">Hits by shares. The profit is for each 100 dollars bought, after the fee and with no rebate, with its 95% interval between brackets.</p><div class="scroll"><table><thead><tr><th>Who buys</th><th class="num">Needs</th><th class="num">Had</th><th class="num">Profit</th><th class="num">Markets that lost</th><th>Answer</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def sure_part(x: dict) -> str:
    s = x["over_0.90"]
    return f"<p>{text(s['note'])}</p>" + (hits({r: {label(w): v for w, v in ways.items()} for r, ways in s["by_rate"].items()}) if s["by_rate"] else "")


def repeated(x: dict) -> str:
    if not x["repeated_posts"]:
        return ""
    said = "; ".join(f"{r['post_date']}{', with the same public account' if r['same_account'] else ''}" for r in x["repeated_posts"])
    return f'<p class="small">The same claim was posted again: {said}. It is the same case, and it does not count as more evidence.</p>'


def headline(x: dict) -> str:
    return f'<h1 class="{"no" if x["answer"] == NO else "unknown"}"><span class="mark" aria-hidden="true">{MARK.get(x["answer"], "✓")}</span> {x["answer"]}. {text(x["first_line"])}</h1>'


def case_page(x: dict, found: dict) -> str:
    h = x["public_history"]
    past = f'<h2>Its public account</h2><p>{h["answer"]}. The post says {n(h["claimed_a_day"])} dollars a day. In the {n(h["days_until_the_post"])} days until the post the account earned {n(h["a_day_until_the_post"])} a day, and in the {n(h["days_after_the_post"])} after it, {n(h["profit_after_the_post"])} in total. Only added results: <a href="../docs/phase-1.5.md">month by month</a>.</p>' if h else ""
    book = "".join(f"<li>With the real book and the {RATES[r][0].lower()}{RATES[r][1:]}: {a}.</li>" for r, a in (x["answer_of_the_real_book"] or {}).items()) or "<li>With the real book: not tested.</li>"
    rows = "".join(f'<tr><th>{t["title"][0].upper() + t["title"][1:]}</th><td class="state{" falls" if t["falls"] else ""}">{"✕ Falls in it" if t["falls"] else t["state"].capitalize()}</td><td>{text(t["note"])}</td></tr>' for t in x["traps"])
    used = days(found) if x["answer_of_the_real_book"] else "<p>None. Only the arithmetic of the post.</p>"
    digits = 2 if x["id"].startswith("134") else 1 if x["staircase"]["claim_line"] else 0
    return page(f"{x['title']} · viralproof", f"""{headline(x)}
<nav><a href="index.html">All the cases</a></nav>
<p class="said"><b>The post says:</b> {x["claim"]}.</p>
<p>{text(x["method"])}</p>
{repeated(x)}
<p class="small">{WARNING}</p>
<h2>What is left, step by step</h2>
<p>{text(x["staircase"]["title"])}.</p>
<p class="small">{text(x["staircase"]["note"])}</p>
{bars(x["staircase"], digits)}
<h2>Why</h2>
{items(x["why"])}
{"<h2>Who filled your order?</h2>" + "".join(f"<p>{text(p)}</p>" for p in x["who_filled_the_order"]) if x["who_filled_the_order"] else ""}
<h2>Before and after the change of fees</h2>
{cut_table(x)}
<h2>The sure profit: buying over 0.90</h2>
{sure_part(x)}
<h2>With each delay</h2>
{delays(x)}
<h2>Against doing nothing</h2>
{against(x)}
<h2>How big the sample is</h2>
<p>{text(x["sample"]["note"])}</p>
<h2>What the strategy left out</h2>
{items(x["left_out_by_the_strategy"]["notes"])}
{past}
<h2>The traps, one by one</h2>
<p>{x["traps_in_short"].replace("-", " ")}</p>
<div class="scroll"><table class="traps"><thead><tr><th>Trap</th><th>State</th><th>How it is known</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>What was assumed</h2>
{items(x["assumed"])}
<h2>What the post leaves out</h2>
{items(x["left_out_by_the_post"]) if x["left_out_by_the_post"] else "<p>Nothing that the arithmetic needs.</p>"}
<h2>What could not be checked</h2>
{items(x["not_checked"])}
<h2>The days</h2>
{used}
<h2>Where the answer comes from</h2>
<ul><li>With the arithmetic alone: {x["answer_of_the_arithmetic"]}.</li>{book}</ul>
<p class="small">The arithmetic can say no alone, and never yes. <a href="../docs/phase-1.md">The arithmetic</a>, <a href="../docs/phase-3.md">the real book</a> and <a href="../docs/phase-3-rule.md">the rule, written before</a>.</p>""")


def index_page(found: dict) -> str:
    a = found["answers"]
    alive = a[SURVIVES] + a["Only works if you are faster"]
    first = f"{COUNT[alive].capitalize()} of the {COUNT[len(found['cases'])]} strategies survives. {COUNT[a[NO]].capitalize()} do not, and {COUNT[a[UNKNOWN]]} cannot be checked."
    rows = "".join(f'<tr><th><a href="{x["page"]}">{x["claim"][0].upper() + x["claim"][1:]}</a></th><td class="state">{MARK.get(x["answer"], "✓")} {x["answer"]}</td><td>{text(x["first_line"])}</td></tr>' for x in found["cases"])
    return page("viralproof: does it hold up?", f"""<h1>{first}</h1>
<p>Posts on X that promise money, tested with numbers: what is left after the fee, the delay and the orders that are not filled? Five of them ran against {n(found["markets"])} real markets of Bitcoin.</p>
<p class="small">{WARNING}</p>
<h2>The cases</h2>
<table class="cards"><thead><tr><th>The post says</th><th>Answer</th><th>In one line</th></tr></thead><tbody>{rows}</tbody></table>
{f'<p class="small">{COUNT[found["repeated_posts_that_do_not_count"]].capitalize()} of these posts appeared again with the same account. It counts once.</p>' if found["repeated_posts_that_do_not_count"] else ""}
<h2>How to read it</h2>
<ul><li><strong>Does not survive:</strong> it loses, or keeps less than half of what the post says.</li>
<li><strong>Survives in the simulation:</strong> with this data, these days and this size. It would not be a promise.</li>
<li><strong>Cannot be checked:</strong> something necessary is missing. The page says what.</li></ul>
<h2>The sure profit: buying over 0.90</h2>
<p>{text(found["sure_profit"]["note"])}</p>
{hits({r: {f"{who[0].upper() + who[1:]}, {name}": v for who, y in x.items() for name, v in [("over 0.90", y["over_0.90"]), *y["by_price"].items()]} for r, x in found["sure_profit"]["by_rate"].items()})}
<h2>The days</h2>
{days(found)}
<h2>How it was tested</h2>
<p>The rule was written before having the days, and did not change after seeing the results. The simulator passes <a href="../docs/phase-3-controls.md">its controls</a>, and each one was seen failing with something broken on purpose. It never trades: it only reads public data.</p>
<pre><code>python3 scripts/repeat.py</code></pre>
<p class="small">Repeats the five cases from the files of the days, and fails if anything is different. The same numbers are in <a href="summary.json">summary.json</a>.</p>""")


def picture(x: dict, mode: str) -> str:
    """The staircase of a case with the rate of today, as an image for the README. GitHub picks the one of each mode."""
    light, dark = (dict(re.findall(r"--(\w+):(#\w+)", line)) for line in STYLE.splitlines()[1:3])
    ink = {"light": light, "dark": dark}[mode]
    steps = x["staircase"]["by_rate"][NEW]
    shown = [s for s in steps if s["value"] is not None]
    left_out = [s["name"][0].lower() + s["name"][1:] for s in steps if s["value"] is None]
    top, wide, begin = max(max(s["from"], s["to"]) for s in shown), 330, 200
    title = f"Of {n(steps[0]['value'], 2)} dollars, {n(steps[-1]['value'], 2)} are left"
    rows = []
    for i, s in enumerate(shown):
        y, total = 92 + i * 48, s["kind"] == "total"
        a, b = sorted((s["from"], s["to"]))
        color = ink["total"] if total else ink["up"] if s["value"] > 0 else ink["down"]
        weight = ' font-weight="600"' if total else ""
        rows.append(f'<text x="0" y="{y + 19}"{weight}>{html.escape(s["name"])}</text>'
                    f'<rect x="{begin + a / top * wide:.1f}" y="{y}" width="{(b - a) / top * wide:.1f}" height="28" rx="4" fill="{color}"/>'
                    f'<text x="640" y="{y + 19}" text-anchor="end"{weight}>{n(s["value"], 2)}</text>')
    end = 92 + len(shown) * 48
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {end + 34}" role="img" aria-label="{title}" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="16" fill="{ink["ink"]}">
<title>{title}</title>
<text x="0" y="28" font-size="25" font-weight="700">{title}</text>
<text x="0" y="56" fill="{ink["ink2"]}">{html.escape(x["staircase"]["title"])}. {RATES[NEW]}.</text>
<line x1="{begin}" x2="{begin}" y1="80" y2="{end - 8}" stroke="{ink["line"]}"/>
{chr(10).join(rows)}
<text x="0" y="{end + 20}" fill="{ink["ink2"]}">Not measured here: {" and ".join(left_out)}.</text>
</svg>
"""


def scorecard(found: dict) -> str:
    """All the cases in one image of 1600 x 900, for a post."""
    ink = {"page": "#191919", "ink": "#efefef", "ink2": "#a8a8a6", "line": "#3a3a39", NO: "#eb6263", UNKNOWN: "#a8a8a6", SURVIVES: "#338ced"}
    alive = sum(x["answer"] not in (NO, UNKNOWN) for x in found["cases"])
    title = f"{len(found['cases'])} viral money posts, tested. {alive or 'None'} survive{'s' if alive < 2 else ''}."
    rows = []
    for i, x in enumerate(found["cases"]):
        y = 236 + i * 92
        rows.append(f'<line x1="80" x2="1520" y1="{y + 30}" y2="{y + 30}" stroke="{ink["line"]}"/>'
                    f'<text x="80" y="{y}" font-size="34" font-weight="600">{html.escape(x["claim"][0].upper() + x["claim"][1:])}</text>'
                    f'<text x="780" y="{y}" font-size="34" font-weight="700" fill="{ink.get(x["answer"], ink[SURVIVES])}">{MARK.get(x["answer"], "✓")}</text>'
                    f'<text x="828" y="{y}" font-size="32">{html.escape(x["in_short"])}</text>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" width="1600" height="900" role="img" aria-label="{title}" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif" fill="{ink["ink"]}">
<title>{title}</title>
<rect width="1600" height="900" fill="{ink["page"]}"/>
<text x="80" y="120" font-size="60" font-weight="700">{title}</text>
{chr(10).join(rows)}
<text x="80" y="800" font-size="27" fill="{ink["ink2"]}">✕ does not survive · ? cannot be checked · {COUNT[sum(x["answer_of_the_real_book"] is not None for x in found["cases"])].capitalize()} ran on {n(found["markets"])} real Bitcoin markets, with fees and delays.</text>
<text x="80" y="846" font-size="27" fill="{ink["ink2"]}">isaimartinez.github.io/viralproof/report · Not investment advice</text>
</svg>
"""


def files() -> dict[str, str]:
    found = together()
    made = {"index.html": index_page(found), "summary.json": json.dumps(found, indent=1, ensure_ascii=False) + "\n"}
    made |= {f"readme-{mode}.svg": picture(found["cases"][0], mode) for mode in ("light", "dark")}
    made["scorecard.svg"] = scorecard(found)
    return made | {x["page"]: case_page(x, found) for x in found["cases"]}


def main(arguments: list[str]) -> int:
    made = files()
    if "--check" in arguments:
        old = [name for name, body in made.items() if not (OUT / name).exists() or (OUT / name).read_text(encoding="utf-8") != body]
        print(f"different: {old}" if old else "the report is the one of today")
        return 1 if old else 0
    for name, body in made.items():
        (OUT / name).write_text(body, encoding="utf-8")
    print(f"{len(made)} files in {OUT.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
