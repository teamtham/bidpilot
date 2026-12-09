"""Counter options agree with the header numbers (hours, minimum) of the same engine run."""
import subprocess
import unittest

import change_chat
import core
import founder_ui


def six_videos_request():
    # 9 Dec Juniper Cafe change: 4 more videos, S$4,000, same date, no captions,
    # with no usable past jobs (so the engine adds its biggest time buffer).
    return {"as_of": "2026-11-23", "comparable_ids": [], "offer": {
        "client": "Juniper Cafe", "format": "product_promo", "production_mode": "one_shoot_day",
        "shoot_days": 1, "locations": 1, "interviewees": 0, "scripting": "light",
        "deliverables": 6, "editing_level": "standard", "graphics": "basic_titles",
        "revision_rounds": 2, "caption_versions": 0, "deadline": "2026-12-18",
        "budget_sgd": 4000, "direct_costs_sgd": 0}}


class CounterNumbersAgree(unittest.TestCase):
    def setUp(self):
        self.result = core.engine.evaluate(six_videos_request(), core.engine.load_data())
        self.est = self.result["estimate"]
        self.opts = {o["kind"]: o for o in self.result["options"]}

    def test_header_says_it_fits_the_date_and_only_money_is_short(self):
        self.assertLessEqual(self.est["planning_hours"], self.est["capacity_hours"])
        self.assertLess(self.est["list_sgd"], self.est["floor_sgd"])
        self.assertEqual(self.result["verdict"], "counter")

    def test_keep_the_date_offers_all_six_at_the_minimum_shown(self):
        keep = self.opts["hold_date"]
        self.assertEqual(keep["deliverables"], 6)
        self.assertEqual(keep["deadline"], "2026-12-18")
        self.assertEqual(keep["price_sgd"], self.est["floor_sgd"])

    def test_keep_the_budget_is_offered_and_never_under_its_own_minimum(self):
        keep = self.opts["hold_budget"]
        self.assertEqual(keep["deliverables"], 5)
        self.assertLessEqual(keep["price_sgd"], 4000)
        for kind, option in self.opts.items():
            m = self.result["option_metrics"][kind]
            self.assertGreaterEqual(option["price_sgd"], m["floor_sgd"], kind)
            self.assertLessEqual(m["planning_hours"], m["capacity_hours"], kind)

    def test_engine_copies_stay_identical(self):
        from pathlib import Path
        here = Path(__file__).parent
        self.assertEqual((here / "bidpilot-engine/engine.py").read_text(),
                         (here.parent / "bidpilot-build-guide/bidpilot-engine/engine.py").read_text())


class ClientWordsQuotedOnce(unittest.TestCase):
    def test_change_chat_strips_quotes_the_client_typed(self):
        said = change_chat._sentence('"Can you add 4 more videos? Max budget S$4,000, same date, no captions."')
        self.assertEqual(said, "Can you add 4 more videos? Max budget S$4,000, same date, no captions.")
        self.assertEqual(change_chat._sentence("“Add one more”"), "Add one more.")
        self.assertEqual(change_chat._sentence('"a" and "b"'), '"a" and "b".')

    def test_dashboard_strips_quotes_already_saved(self):
        line = next(l for l in founder_ui.JS.splitlines() if l.startswith("function unquote"))
        js = line + "\nconsole.log(JSON.stringify([unquote('\"Hi there.\".'),unquote('“Hi”'),unquote('\"a\" and \"b\"')]))"
        try:
            out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
        except FileNotFoundError:
            self.skipTest("node not installed")
        self.assertEqual(out.strip(), '["Hi there.","Hi","\\"a\\" and \\"b\\""]')


if __name__ == "__main__":
    unittest.main()
