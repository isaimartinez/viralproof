"""The format of the cards. Each rule is seen failing with a card that breaks it.

    python3 -m unittest discover -s tests
"""

import copy
import sys
import tomllib
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from cards import FIELDS, NEEDED, OPTIONAL, missing, problems  # noqa: E402

# Invented, and complete.
GOOD = {
    "id": "example",
    "title": "An invented strategy",
    "kind": "two_sided",
    "platform": "polymarket",
    "status": "approved",
    "approved_on": date(2026, 12, 27),
    "post_read": True,
    "post_date": date(2026, 12, 1),
    **{name: {"origin": "said", "value": 1} for name in FIELDS},
}
DRAFT = GOOD | {"status": "draft"}


def changed(base: dict = GOOD, **fields: object) -> dict:
    return copy.deepcopy(base) | fields


class Format(unittest.TestCase):
    def fails(self, card: dict, words: str) -> None:
        found = problems(card)
        self.assertEqual(len(found), 1, found)
        self.assertIn(words, found[0])

    def test_a_good_card_passes(self):
        self.assertEqual(problems(GOOD), [])

    def test_a_field_cannot_be_left_out(self):
        card = changed()
        del card["price"]
        self.fails(card, "price: not in the card")

    def test_the_head_is_complete_and_clear(self):
        card = changed()
        del card["title"]
        self.fails(card, "title: not in the card")
        self.fails(changed(status="done"), "status: must be draft or approved")
        self.fails(changed(DRAFT, post_read="yes", **{n: {"origin": "missing"} for n in FIELDS}), "post_read: must be")

    def test_only_what_does_not_apply_can_be_left_out(self):
        card = changed()
        del card["leverage"]
        self.assertEqual(problems(card), [])
        self.fails(card | {"kind": "leveraged"}, "leverage: not in the card")

    def test_unknown_names(self):
        self.fails(changed(prize={"origin": "missing"}), "prize: unknown field")
        self.fails(changed(price={"origin": "said", "value": 1, "source": "x"}), "unknown key source")
        self.fails(changed(price={"origin": "guessed", "value": 1}), "origin must be")
        self.fails(changed(kind="martingale"), "kind: must be one of")

    def test_said_needs_a_value(self):
        self.fails(changed(price={"origin": "said"}), "it has no value")

    def test_said_needs_a_post_that_was_read(self):
        found = problems(changed(DRAFT, post_read=False))
        self.assertEqual(len(found), len(FIELDS))
        self.assertTrue(all("nobody has read the post" in problem for problem in found))

    def test_assumed_needs_a_value_and_why(self):
        self.fails(changed(price={"origin": "assumed", "value": 0.5}), "and why")
        self.fails(changed(price={"origin": "assumed", "why": "usual"}), "and why")
        self.assertEqual(problems(changed(price={"origin": "assumed", "range": [0.4, 0.5], "why": "usual"})), [])

    def test_a_range_goes_from_low_to_high(self):
        for limits in ([0.5, 0.4], [0.5], ["a", "b"], 0.5):
            self.fails(changed(price={"origin": "assumed", "range": limits, "why": "usual"}), "from low to high")

    def test_missing_has_no_value(self):
        self.fails(changed(price={"origin": "missing", "value": 0.5}), "but it has a value")

    def test_memory_is_not_a_source(self):
        self.fails(changed(DRAFT, price={"origin": "said", "value": 1, "remembered": 1}), "only goes in a missing field")
        self.fails(changed(price={"origin": "missing", "remembered": 1}), "depends on memory")
        self.assertEqual(problems(changed(DRAFT, price={"origin": "missing", "remembered": 1})), [])

    def test_approval(self):
        card = changed()
        del card["approved_on"]
        self.fails(card, "needs its date")
        self.assertTrue(any("before its post is read" in p for p in problems(changed(post_read=False))))

    def test_a_post_that_was_read_has_a_date(self):
        card = changed()
        del card["post_date"]
        self.fails(card, "has a date")

    def test_where_it_was_said(self):
        self.assertEqual(problems(changed(price={"origin": "said", "value": 1, "where": "repository"})), [])
        self.fails(changed(price={"origin": "said", "value": 1, "where": "a comment"}), "post or repository")
        self.fails(changed(price={"origin": "missing", "where": "post"}), "post or repository")

    def test_no_links_accounts_or_accusations(self):
        for text, words in (
            ("see https://example.com/1", "a link"),
            ("see x.com/someone", "a link"),
            ("by @someone", "an account"),
            ("this is a scam", "an accusation"),
            ("es una estafa", "an accusation"),
        ):
            self.fails(changed(price={"origin": "said", "value": 1, "note": text}), words)

    def test_a_repeated_post_only_has_its_dates(self):
        r = {"post_date": date(2026, 12, 28), "read_on": date(2026, 12, 28), "same_account": True}
        self.assertEqual(problems(changed(repeats=[r])), [])
        self.fails(changed(repeats=[r | {"claimed_profit": 900}]), "repeats: needs its date")
        self.fails(changed(repeats=[{"post_date": date(2026, 12, 28)}]), "repeats: needs its date")
        self.fails(changed(repeats=[r | {"post_date": date(2026, 12, 1)}]), "newer than the one of the card")
        self.fails(changed(repeats=[r | {"note": "see x.com/someone"}]), "a link")

    def test_a_screen_is_never_a_trade_that_was_checked(self):
        d = {"checked": False, "from": "a video", "side": "Up", "shares": 45, "average": 0.33, "cost": 14.85, "bid": 0.20, "ask": 0.21}
        self.assertEqual(problems(changed(demo=d)), [])
        self.fails(changed(demo=d | {"checked": True}), "checked must be false")
        self.fails(changed(demo=d | {"cost": 15.85}), "not the shares by their average")
        self.fails(changed(demo=d | {"bid": 0.21}), "not under the sale")
        self.fails(changed(demo=d | {"profit": 30}), "demo: needs")

    def test_an_approved_card_can_have_missing_fields(self):
        """Then the answer is that it cannot be checked. It is not an error."""
        card = changed(second_price={"origin": "missing"}, evidence={"origin": "missing"})
        self.assertEqual(problems(card), [])
        self.assertEqual(missing(card), (["second_price"], ["evidence"]))


class Real(unittest.TestCase):
    def test_the_needed_fields_exist(self):
        for names in NEEDED.values():
            self.assertLessEqual(names, FIELDS.keys())
        for kind, names in OPTIONAL.items():
            self.assertFalse(names & NEEDED[kind])

    def test_the_cards_of_this_repository(self):
        files = sorted((ROOT / "cards").glob("*.toml"))
        self.assertEqual(len(files), 6)
        for file in files:
            with self.subTest(file.name):
                card = tomllib.loads(file.read_text(encoding="utf-8"))
                self.assertEqual(card["id"], file.stem)
                self.assertEqual(problems(card), [])


if __name__ == "__main__":
    unittest.main()
