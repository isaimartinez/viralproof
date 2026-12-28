"""Check the strategy cards, and say what each post leaves out.

    python3 scripts/cards.py           every card
    python3 scripts/cards.py FILE...   only these

A card is a TOML file in cards/. docs/cards.md explains it. This reads and
checks. It calculates no profit: that is phase 1.
"""

import re
import sys
import tomllib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "cards"

# What each field answers. The order is the order of the card.
FIELDS = {
    "market": "which market, coin and length",
    "dates": "which days it ran. The fee depends on them",
    "buys": "what it buys",
    "entry": "when it enters",
    "exit": "when it leaves, or if it waits for the result",
    "order_type": "limit or market",
    "execution": "takes an order that was there, or waits in the queue",
    "price": "price when it enters",
    "second_price": "price of the other side",
    "size": "shares or dollars in each trade",
    "trades": "how many trades in the claimed period",
    "win_rate": "how many trades end well",
    "target": "how far the price goes before it takes the profit",
    "stop": "how far the price goes before it takes the loss",
    "delay": "how long an order takes to arrive",
    "fill_rate": "how many orders are filled",
    "leverage": "times the money that it puts in",
    "capital": "money it starts with",
    "claimed_profit": "what the post says that it earns",
    "claimed_period": "in how much time",
    "claimed_after_fees": "if that is after fees",
    "rebates": "how much of the profit the platform pays",
    "evidence": "real money, simulated, or past data",
}
ORIGINS = {"said", "assumed", "missing"}
HEAD = {"id", "title", "kind", "platform", "status", "post_read", "post_date", "public_history", "approved_on", "repeats", "demo"}
KEYS = {"origin", "value", "range", "unit", "where", "why", "remembered", "note"}
WHERE = {"post", "repository"}
REPEAT = {"post_date", "read_on", "same_account", "note"}
DEMO = {"checked", "from", "side", "shares", "average", "cost", "bid", "ask", "note"}

# Without these the arithmetic of phase 1 has no answer.
ALWAYS = {"market", "dates", "execution", "size", "trades", "claimed_profit", "claimed_period"}
NEEDED = {
    "directional": ALWAYS | {"price", "win_rate", "exit"},
    "two_sided": ALWAYS | {"price", "second_price"},
    "market_maker": ALWAYS | {"price", "rebates"},
    "leveraged": ALWAYS | {"leverage", "capital", "target", "stop"},
    "unknown": ALWAYS | {"price", "buys"},
}
KINDS = NEEDED.keys()

# These have no meaning in that kind, so the card can leave them out.
OPTIONAL = {
    "directional": {"second_price", "leverage", "target", "stop"},
    "two_sided": {"leverage", "target", "stop"},
    "market_maker": {"second_price", "leverage", "target", "stop"},
    "leveraged": {"second_price", "price", "rebates"},
    "unknown": {"leverage"},
}

# A card judges a strategy, so it cannot lead to a person or accuse one.
FORBIDDEN = {
    "a link": re.compile(r"https?://|www\.|\b(?:x|t|github|twitter)\.(?:com|co|me)\b", re.I),
    "an account": re.compile(r"(?<!\w)@\w+"),
    "an accusation": re.compile(r"\b(?:scam\w*|fraud\w*|liars?|estafa\w*|fraude\w*)\b", re.I),
}


def problems(card: dict) -> list[str]:
    """Everything that breaks the format. An empty list means that it is fine."""
    found = []
    for key in ("id", "title", "kind", "platform", "status", "post_read"):
        if key not in card:
            found.append(f"{key}: not in the card")
    for key in card.keys() - HEAD - FIELDS.keys():
        found.append(f"{key}: unknown field")
    if card.get("kind") not in KINDS:
        found.append(f"kind: must be one of {', '.join(sorted(KINDS))}")
    if card.get("status") not in {"draft", "approved"}:
        found.append("status: must be draft or approved")
    read = card.get("post_read")
    if not isinstance(read, bool):
        found.append("post_read: must be true or false")
    if read is True and type(card.get("post_date")) is not date:
        found.append("post_date: a post that was read has a date")
    approved = card.get("status") == "approved"
    if approved and read is not True:
        found.append("status: a card cannot be approved before its post is read")
    if approved and type(card.get("approved_on")) is not date:
        found.append("approved_on: an approved card needs its date")

    for name in FIELDS:
        if name not in card and name in OPTIONAL.get(card.get("kind"), ()):
            continue
        field = card.get(name)
        if not isinstance(field, dict):
            found.append(f"{name}: not in the card. If the post does not say it, it is missing")
            continue
        for key in field.keys() - KEYS:
            found.append(f"{name}: unknown key {key}")
        origin = field.get("origin")
        filled = "value" in field or "range" in field
        if origin not in ORIGINS:
            found.append(f"{name}: origin must be said, assumed or missing")
        if origin == "said" and "value" not in field:
            found.append(f"{name}: said, but it has no value")
        if origin == "said" and read is not True:
            found.append(f"{name}: said, but nobody has read the post")
        if origin == "assumed" and not (filled and field.get("why")):
            found.append(f"{name}: assumed, so it needs a value or a range, and why")
        if origin == "missing" and filled:
            found.append(f"{name}: missing, but it has a value")
        if "remembered" in field and origin != "missing":
            found.append(f"{name}: what is remembered only goes in a missing field")
        if "remembered" in field and approved:
            found.append(f"{name}: approved, but it still depends on memory")
        if "where" in field and (origin != "said" or field["where"] not in WHERE):
            found.append(f"{name}: where goes in a said field, and is post or repository")
        limits = field.get("range")
        if limits is not None and not ordered(limits):
            found.append(f"{name}: range must be two numbers, from low to high")

    found += [f"repeats: {p}" for p in repeat_problems(card)] + [f"demo: {p}" for p in demo_problems(card.get("demo"))]
    for text in strings(card):
        for what, pattern in FORBIDDEN.items():
            if pattern.search(text):
                found.append(f"{what} in the text: {text[:60]!r}")
    return found


def repeat_problems(card: dict) -> list[str]:
    """A post that tells the same again. It only has its dates and if it shows the same account."""
    found = []
    for r in card.get("repeats", []):
        if r.keys() - REPEAT or not {"post_date", "read_on", "same_account"} <= r.keys():
            found.append(f"needs its date, when it was read and if it has the same account, and nothing else than {', '.join(sorted(REPEAT))}")
        elif type(card.get("post_date")) is date and r["post_date"] <= card["post_date"]:
            found.append("a repeated post is newer than the one of the card")
    return found


def demo_problems(demo: dict | None) -> list[str]:
    """What the screen of a video shows. It explains an idea, and is never a result."""
    if demo is None:
        return []
    if demo.keys() - DEMO or not DEMO - {"note"} <= demo.keys():
        return [f"needs {', '.join(sorted(DEMO - {'note'}))}"]
    found = [] if demo["checked"] is False else ["it is a screen, so checked must be false"]
    if abs(demo["shares"] * demo["average"] - demo["cost"]) > 0.005 * demo["shares"]:
        found.append("the cost is not the shares by their average price")
    return found if demo["bid"] < demo["ask"] else [*found, "the purchase is not under the sale"]


def ordered(limits: object) -> bool:
    return (
        isinstance(limits, list)
        and len(limits) == 2
        and all(type(n) in (int, float) for n in limits)
        and limits[0] <= limits[1]
    )


def strings(value: object):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for inner in value.values():
            yield from strings(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from strings(inner)


def missing(card: dict) -> tuple[list[str], list[str]]:
    """The missing fields: the ones that stop the arithmetic, and the rest."""
    needed = NEEDED[card["kind"]]
    empty = [name for name in FIELDS if name in card and card[name]["origin"] == "missing"]
    return [n for n in empty if n in needed], [n for n in empty if n not in needed]


def show(card: dict) -> None:
    origins = [card[name]["origin"] for name in FIELDS if name in card]
    counts = ", ".join(f"{origins.count(o)} {o}" for o in ("said", "assumed", "missing"))
    print(f"\n{card['title']}\n  {card['status']}, {card['kind']}, {counts}")
    for name in FIELDS:
        field = card.get(name, {})
        if field.get("origin") in {"said", "assumed"}:
            told = field.get("value", field.get("range"))
            told = {True: "yes", False: "no"}[told] if isinstance(told, bool) else told
            source = "said in the repository" if field.get("where") == "repository" else field["origin"]
            print(f"    {name:<19}{told} {field.get('unit', '')}".rstrip() + f"  ({source})")
    stops, rest = missing(card)
    for title, names in (("Stops the arithmetic", stops), ("Also missing", rest)):
        if names:
            print(f"  {title}:")
        for name in names:
            memory = card[name].get("remembered")
            hint = f"  [remembered, to confirm: {memory}]" if memory is not None else ""
            print(f"    {name:<19}{FIELDS[name]}{hint}")


def main(paths: list[str]) -> int:
    files = [Path(p) for p in paths] or sorted(CARDS.glob("*.toml"))
    if not files:
        print("There are no cards.")
        return 1
    broken = False
    for file in files:
        try:
            card = tomllib.loads(file.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as error:
            print(f"\n{file.name}: {error}")
            broken = True
            continue
        found = problems(card)
        if card.get("id") != file.stem:
            found.append("id: must be the name of the file")
        if found:
            broken = True
            print(f"\n{file.name}: does not follow the format")
            for problem in found:
                print(f"  {problem}")
        else:
            show(card)
    return int(broken)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
