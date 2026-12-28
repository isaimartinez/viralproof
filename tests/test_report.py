import json
import re
import sys
import tomllib
import unittest
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import fees as fee_table  # noqa: E402
import repeat  # noqa: E402
import report  # noqa: E402
from cards import FORBIDDEN  # noqa: E402
from report import BOOK, NO, OUT, RATES, SURVIVES, UNKNOWN, card, climb, files, final, label, n, step, together  # noqa: E402
from traps import SKILL, traps  # noqa: E402


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.links, self.words = [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.links += [v for k, v in attrs if k in ("href", "src")]

    def handle_data(self, data):
        self.words.append(data)


def parsed(body):
    p = Links()
    p.feed(body)
    return p


class ThePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made, cls.found = files(), together()
        cls.pages = {k: v for k, v in cls.made.items() if k.endswith(".html")}

    def test_what_is_saved_is_the_one_of_today(self):
        for name, body in self.made.items():
            self.assertEqual((OUT / name).read_text(encoding="utf-8"), body, f"{name}: run scripts/report.py")

    def test_no_number_is_typed_in_the_words(self):
        for case, words in tomllib.loads(report.WORDS.read_text(encoding="utf-8")).items():
            for value in words.values():
                for text in value if isinstance(value, list) else [value]:
                    self.assertNotRegex(re.sub(r"\{\w+\}", "", text), r"\d", case)

    def test_it_opens_without_a_connection(self):
        for name, body in self.pages.items():
            p = parsed(body)
            self.assertFalse({"script", "link", "img", "iframe", "object"} & set(p.tags), name)
            self.assertNotRegex(body, r"https?:|//[a-z]|url\(|@import", name)
            for link in p.links:
                self.assertTrue((OUT / link).resolve().exists(), f"{name}: {link}")

    def test_the_answer_is_the_first_line(self):
        for x in self.found["cases"]:
            words = "".join(parsed(self.pages[x["page"]].split("<main>")[1]).words).strip()
            self.assertRegex(words.splitlines()[0], rf"^\S {re.escape(x['answer'])}\. ")
        self.assertIn("None of the six strategies survives", self.pages["index.html"])

    def test_each_page_has_all_its_parts(self):
        known = traps(SKILL.read_text(encoding="utf-8"))
        for x in self.found["cases"]:
            body = self.pages[x["page"]]
            self.assertIn(report.WARNING, body)
            self.assertEqual([t["name"] for t in x["traps"]], list(known))
            for t in x["traps"]:
                self.assertIn(t["title"][1:], body)
            for part in ("What is left, step by step", "With each delay", "Against doing nothing", "How big the sample is", "What the strategy left out", "Before and after the change of fees", "The sure profit: buying over 0.90", "What was assumed", "What the post leaves out", "What could not be checked", "The days"):
                self.assertIn(f"<h2>{part}</h2>", body)
            self.assertIn(x["page"], self.pages["index.html"])

    def test_the_answers_are_the_ones_of_the_results(self):
        sums = {x["id"]: x["answer"] for x in report.read("phase-1.json")}
        book = report.read("phase-3.json")
        for x in self.found["cases"]:
            real = {r: book[r]["answers"][BOOK[x["id"]]] for r in RATES} if x["id"] in BOOK else None
            self.assertEqual(x["answer"], final(sums[x["id"]], real))
            if real:
                for rate, ways in x["profit_a_day_by_delay"].items():
                    for way, v in ways.items():
                        for d in report.DELAYS:
                            self.assertAlmostEqual(v[str(d)], book[rate]["cases"][BOOK[x["id"]]][way]["delays"][str(d)]["profit_a_day"], places=2)
        self.assertEqual({x["id"] for x in self.found["cases"]}, set(sums))

    def test_nobody_is_named(self):
        for name, whole in self.made.items():
            body = re.sub(r"<style>.*?</style>", "", whole, flags=re.S).replace('xmlns="http://www.w3.org/2000/svg"', "")
            for what, pattern in FORBIDDEN.items():
                self.assertIsNone(re.search(pattern, body), f"{name}: {what}")
            self.assertNotRegex(body.lower(), r"\bscam|\bfraud|0x[0-9a-f]{6}|@[a-z]")


def states_of(x):
    return {t["name"]: t["state"] for t in x["traps"]}


class TheWordsAreStillTrue(unittest.TestCase):
    """The words were written looking at these results. If a result changes, a sentence can stop being true."""

    @classmethod
    def setUpClass(cls):
        cls.book, cls.bets = report.read("phase-3.json"), report.read("phase-3-bets.json")
        cls.cases = {x["id"]: x for x in together()["cases"]}

    def runs(self, name):
        return [(way, int(d), x) for r in RATES for way, y in self.book[r]["cases"][name].items() for d, x in y["delays"].items()]

    def test_810_and_541_lose_before_the_fee_and_the_delay(self):
        for name in ("810 a day", "541 a day"):
            for way, d, x in self.runs(name):
                self.assertLess(x["profit"] + x["fee"], 0, (name, way, d))
                self.assertLess(x["moved_1000"], 0)
        self.assertTrue(all(x["moved_30000"] < -0.01 for *_, x in self.runs("810 a day")))

    def test_2500_depends_on_the_queue_and_does_not_get_to_its_claim(self):
        found = self.runs("2,500 at 99 cents")
        self.assertTrue(all(x["profit"] > 0 for way, _, x in found if "best queue" in way))
        self.assertTrue(all(x["profit_a_day"] < 100 for way, _, x in found if "worst queue" in way))
        self.assertLess(max(x["profit_a_day"] for *_, x in found), 2500)
        take = self.bets["all"]["2,500 at 99 cents"]["30 s, 1000 dollars, taking"]
        self.assertGreater(take["could_be_losing"], take["can_lose"])

    def test_the_one_on_paper(self):
        new, old = (next(iter(self.book[r]["cases"]["10,000 on paper"].values()))["delays"]["500"] for r in RATES)
        self.assertGreater(new["profit"] / new["cost"], 5 * old["profit"] / old["cost"])
        self.assertLess(self.bets["0.07"]["10,000 on paper"]["500"]["without_best_5"], 0)
        x = self.bets["all"]["10,000 on paper"]["500"]
        self.assertGreater(x["missed_that_won"] / x["missed"], x["won"] / x["filled"])
        self.assertGreater(x["filled"] / x["sent"] * 100, card("paper-10k-to-50k")["fill_rate"]["value"])

    def test_the_last_of_the_queue_loses_less_because_it_buys_less(self):
        ways = self.book["0.05"]["cases"]["541 a day"]
        first, last = (ways[f"2 cents under, {q}"]["delays"]["500"] for q in ("best queue", "worst queue"))
        self.assertLess(last["cost"], first["cost"])
        self.assertLess(last["profit"] / last["cost"], first["profit"] / first["cost"])

    def test_the_new_traps_agree_with_the_results(self):
        found = report.read("phase-3-simple.json")["cases"]
        for case, x in self.cases.items():
            states = {t["name"]: t for t in x["traps"]}
            if case not in BOOK or BOOK[case] not in found:
                continue
            easy = found[BOOK[case]]
            self.assertEqual(states["small-sample"]["falls"], easy["sample"]["small"], case)
            self.assertEqual(states["less-than-nothing"]["falls"] is True, easy["answer"] == "does not beat them", case)
        # It beats both, but without its clocks that is not an answer
        self.assertEqual(states_of(self.cases["paper-10k-to-50k"])["less-than-nothing"], "could not be checked")
        self.assertIn("**8 purchases in all the days,** of 12 orders", self.cases["134-net-in-one-trade"]["sample"]["note"])

    def test_the_favorite_does_not_earn(self):
        for rate in report.read("phase-3-simple.json")["favorite"].values():
            for when in rate.values():
                self.assertTrue(all(x["low"] < 0 for x in when.values()))

    def test_it_is_the_same_as_the_cases(self):
        """Two scripts that buy the same have to give the same total."""
        for name, x in report.read("phase-3-simple.json")["cases"].items():
            total = sum(self.book[r]["cases"][name][x["way"]]["delays"]["500"]["profit"] for r in RATES)
            self.assertAlmostEqual(x["sample"]["profit"], total, delta=0.05)

    def test_before_and_after_agree_with_the_history(self):
        """The two sides together are the whole account."""
        history = {x["id"]: x for x in report.read("phase-1.5.json")}
        for name, x in report.read("before-and-after.json").items():
            self.assertEqual(x["before"]["days"] + x["after"]["days"], history[name]["whole"]["days"])
            self.assertAlmostEqual(x["before"]["profit"] + x["after"]["profit"], history[name]["whole"]["profit"], delta=0.02)
            income = sum(x[p][k] for p in x for k in ("rebates", "other_income"))
            self.assertAlmostEqual(income, history[name]["whole"]["profit"] - history[name]["whole"]["without_rebates"], delta=0.05)

    def test_the_words_of_the_change_of_fees(self):
        found = report.read("before-and-after.json")
        for name in ("bot-810-a-day", "2500-a-day-at-99-cents"):
            self.assertEqual(round(found[name]["after"]["rebates"]), 0)
            self.assertGreater(found[name]["before"]["a_day"], 3 * found[name]["after"]["a_day"])
        x = found["bot-810-a-day"]["before"]
        self.assertLess(x["rebates"], 0.15 * x["profit"])
        self.assertLess(x["since_the_first_of_that_month_a_day"], 0.5 * x["a_day"])
        self.assertGreater(date(2026, 12, 28), fee_table.load()["cut"].date())
        # The loss of 541 after the change is all of the days after its post
        after, later = found["541-a-day-small-trades"]["after"], next(x for x in report.read("phase-1.5.json") if x["id"].startswith("541"))["after_the_post"]
        self.assertGreater(after["profit"] - later["profit"], 0)
        self.assertGreater(after["rebates"], 0)

    def test_the_rebate_changes_no_side_of_the_simulation(self):
        for rate, buyers in report.read("sure-profit.json").items():
            for case in ("810 a day", "541 a day"):
                for x in buyers[case].values():
                    self.assertLess(x["rebates"]["profit_a_day"] + x["rebates"]["a_day"], 0, (rate, case))

    def test_the_sure_profit_buys_the_same_as_the_cases(self):
        """Two scripts that buy the same have to give the same total."""
        found = report.read("sure-profit.json")
        for rate, buyers in found.items():
            for case, ways in buyers.items():
                if case == report.REAL:
                    continue
                for way, x in ways.items():
                    self.assertAlmostEqual(x["rebates"]["profit_a_day"], self.book[rate]["cases"][case][way]["delays"]["500"]["profit_a_day"], delta=0.05, msg=(rate, case, way))

    def test_the_words_of_the_sure_profit(self):
        found = report.read("sure-profit.json")
        real = {(r, who): x["over_0.90"]["answer"] for r in RATES for who, x in found[r][report.REAL].items()}
        self.assertEqual(real, {("0.05", "who took"): "Not known", ("0.05", "who waited"): "It earned", ("0.07", "who took"): "Not known", ("0.07", "who waited"): "Not known"})
        for case in ("810 a day", "541 a day"):
            for r in RATES:
                for x in found[r][case].values():
                    self.assertTrue(x["over_0.90"]["low"] < 0 < x["over_0.90"]["high"], case)
                    self.assertLess(x["over_0.90"]["of_100"], 1.5)
        for r in RATES:
            for way, x in found[r]["2,500 at 99 cents"].items():
                x = x["over_0.90"]
                self.assertEqual(x["had"] > x["needs"], "best queue" in way)
                self.assertLess(x["markets_that_lost"], 10)
            self.assertTrue(all(x["over_0.90"] is None for x in found[r]["10,000 on paper"].values()))
        for case, x in self.cases.items():
            answers = {v["answer"] for ways in (x["over_0.90"]["by_rate"] or {}).values() for v in ways.values()}
            self.assertEqual(states_of(x)["sure-profit"], "could not be checked" if answers == {"Not known"} else "does not apply", case)

    def test_the_134_needs_a_tier_to_keep_half(self):
        words = " ".join(self.cases["134-net-in-one-trade"]["before_and_after_the_change_of_fees"]["note"])
        # 52.44 + 25% of 84.76. With 10% it would be 60.92, under the 67.30 that is half
        for value in ("25%", "1,000,000", "73.63"):
            self.assertIn(value, words)
        self.assertIsNone(report.with_a_tier(1000, 52.44, 84.76, date(2026, 12, 1)))

    def test_the_screen_and_the_repeated_post(self):
        x = self.cases["bot-810-a-day"]
        words = " ".join(x["who_filled_the_order"])
        # 45 x 0.33 = 14.85.  45 x 0.21 = 9.45.  45 x 0.20 = 9.00
        for value in ("45 shares", "14.85", "9.45", "5.40 less", "9.00 back", "a demonstration, and not a trade that was checked"):
            self.assertIn(value, words)
        self.assertEqual(x["repeated_posts"], [{"post_date": "2026-12-28", "same_account": True}])
        whole = together()
        self.assertEqual((len(whole["cases"]), sum(whole["answers"].values()), whole["repeated_posts_that_do_not_count"]), (6, 6, 1))

    def test_nothing_survives(self):
        self.assertEqual({x["answer"] for x in self.cases.values()}, {NO, UNKNOWN})


class TheStaircase(unittest.TestCase):
    def test_it_has_to_add_up(self):
        good = climb([step("a", 10, "total"), step("b", -4), step("c", None), step("d", 6, "total")])
        self.assertEqual([(s["from"], s["to"]) for s in good], [(0, 10), (10, 6), (6, 6), (0, 6)])
        with self.assertRaises(ValueError):
            climb([step("a", 10, "total"), step("b", -4), step("d", 7, "total")])

    def test_the_134_leaves_what_the_arithmetic_says(self):
        steps = next(x for x in together()["cases"] if x["id"].startswith("134"))["staircase"]["by_rate"]["0.05"]
        self.assertEqual((steps[0]["value"], steps[2]["value"], steps[3]["value"]), (134.6, None, None))
        self.assertAlmostEqual(steps[-1]["value"], 52.4447, places=4)


class ThePicture(unittest.TestCase):
    """The image of the README: the same staircase, and the same numbers in its words."""

    def test_its_bars_are_the_ones_of_the_results(self):
        steps = [s for s in together()["cases"][0]["staircase"]["by_rate"]["0.05"] if s["value"] is not None]
        for mode in ("light", "dark"):
            root = ElementTree.fromstring(files()[f"readme-{mode}.svg"])
            bars = [float(r.get("width")) for r in root.iter("{http://www.w3.org/2000/svg}rect")]
            self.assertEqual(len(bars), len(steps))
            for bar, s in zip(bars, steps):
                self.assertAlmostEqual(bar / bars[0], abs(s["value"]) / steps[0]["value"], places=2)
            words = " ".join(t.text for t in root.iter("{http://www.w3.org/2000/svg}text"))
            for s in steps:
                self.assertIn(n(s["value"], 2), words)
            self.assertIn("Not measured here: the delay and the orders that fail.", words)

    def test_the_readme_shows_it_with_the_same_numbers(self):
        body = (ROOT / "README.md").read_text(encoding="utf-8")
        steps = together()["cases"][0]["staircase"]["by_rate"]["0.05"]
        alt = re.search(r'<img [^>]*alt="([^"]+)"', body).group(1)
        for value in (steps[0]["value"], -steps[1]["value"], steps[-1]["value"]):
            self.assertIn(n(value, 2), alt)
        for link in re.findall(r'(?:src|srcset)="([^"]+)"', body):
            self.assertTrue((ROOT / link).exists(), link)


class TheScorecard(unittest.TestCase):
    def test_it_has_every_case(self):
        found = together()
        root = ElementTree.fromstring(files()["scorecard.svg"])
        words = " ".join(t.text for t in root.iter("{http://www.w3.org/2000/svg}text"))
        self.assertIn("6 viral money posts, tested. None survives.", words)
        for x in found["cases"]:
            self.assertIn(x["in_short"], words)
            self.assertIn(x["claim"][1:], words)
        self.assertEqual((words.count("✕"), words.count("?")), (found["answers"][NO] + 1, found["answers"][UNKNOWN] + 1))


class TheAnswer(unittest.TestCase):
    def test_the_arithmetic_can_only_say_no(self):
        self.assertEqual(final(NO, {"a": UNKNOWN}), NO)
        self.assertEqual(final("Passes the arithmetic", None), UNKNOWN)
        self.assertEqual(final("Passes the arithmetic", {"a": NO, "b": NO}), NO)
        self.assertEqual(final("Passes the arithmetic", {"a": SURVIVES, "b": SURVIVES}), SURVIVES)
        # With one rate yes and with the other no, it cannot be one answer
        self.assertEqual(final("Passes the arithmetic", {"a": SURVIVES, "b": NO}), UNKNOWN)

    def test_numbers_for_people(self):
        self.assertEqual([n(-0.2), n(1234.5, 1), n(-3.456, 2)], ["0", "1,234.5", "-3.46"])

    def test_labels(self):
        self.assertEqual(label("30 s, 100 dollars, worst queue"), "Last 30 seconds, 100 dollars, last of the queue")
        self.assertEqual(json.loads(json.dumps(label("best queue"))), "First of the queue")


class Repeating(unittest.TestCase):
    def test_it_sees_what_is_different(self):
        before = {"each.json": [1], "cases.json": {"a": 1.0}, "bets.json": [], "simple.json": [], "sure.json": []}
        self.assertEqual(repeat.different(before, dict(before)), [])
        self.assertEqual(repeat.different(before, before | {"cases.json": {"a": 1.1}}), ["cases.json"])
        self.assertEqual(repeat.different({}, before), ["each.json", "cases.json", "bets.json", "simple.json", "sure.json"])
        self.assertEqual(len(repeat.SAVED), 4)


if __name__ == "__main__":
    unittest.main()
