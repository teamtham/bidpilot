"""Mark finished: a booked job's real hours join the past jobs the engine learns from."""
import os
import tempfile
import unittest

import core
import db
import estimating
import finished_jobs
import seed_sample_deals as samples


def brief(as_of):
    return {"as_of": as_of, "comparable_ids": ["P-036", "P-041"], "offer": {
        "client": "Next Client", "format": "product_promo", "production_mode": "one_shoot_day",
        "shoot_days": 1, "locations": 1, "interviewees": 0, "scripting": "light", "deliverables": 2,
        "editing_level": "standard", "graphics": "basic_titles", "revision_rounds": 2,
        "caption_versions": 0, "deadline": "2027-01-08", "budget_sgd": 1950, "direct_costs_sgd": 0}}


class MarkFinished(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = db.connect(os.path.join(self.tmp.name, "t.db"))
        if not self.conn.execute("SELECT COUNT(*) FROM seed_past_projects").fetchone()[0]:
            core.load_seed(self.conn)
        core.cap.change_calendar(self.conn, "hours", {"hours": 30})
        self.deal = samples.book(self.conn, "kopi", "Kopi Lane Roasters", "Two promo videos.",
                                 deliverables=2, caption_versions=0, deadline="2026-12-11", budget_sgd=1950)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_finished_job_feeds_later_briefs_only(self):
        self.assertIsNone(finished_jobs.summary(self.conn, self.deal))
        before = estimating.evaluate(self.conn, brief("2026-12-10"), core.seed_data())["estimate"]
        out = finished_jobs.mark_finished(self.conn, {"deal_id": self.deal, "actual_hours": 25, "end": "2026-12-09"})
        self.assertTrue(out["learns"])
        self.assertEqual(out["hours_per_video"], 8.5)
        later = estimating.evaluate(self.conn, brief("2026-12-10"), core.seed_data())
        self.assertEqual(len(later["comparables"]["used"]), 3)
        self.assertLess(later["estimate"]["buffer_pct"], before["buffer_pct"])
        same_day = estimating.evaluate(self.conn, brief("2026-12-09"), core.seed_data())["estimate"]
        self.assertEqual(same_day["buffer_pct"], before["buffer_pct"])

    def test_portfolio_page_lists_the_finished_job(self):
        import portfolio
        finished_jobs.mark_finished(self.conn, {"deal_id": self.deal, "actual_hours": 25, "end": "2026-12-09"})
        self.assertIn("Kopi Lane Roasters", portfolio.library_page(self.conn))

    def test_rejects_bad_input_and_repeats(self):
        for bad in ({"deal_id": self.deal, "actual_hours": 0}, {"deal_id": self.deal, "actual_hours": "x"},
                    {"deal_id": self.deal, "actual_hours": 5, "end": "2999-01-01"}, {"deal_id": "nope", "actual_hours": 5}):
            with self.assertRaises(ValueError):
                finished_jobs.mark_finished(self.conn, bad)
        finished_jobs.mark_finished(self.conn, {"deal_id": self.deal, "actual_hours": 20})
        with self.assertRaisesRegex(ValueError, "already marked finished"):
            finished_jobs.mark_finished(self.conn, {"deal_id": self.deal, "actual_hours": 20})


if __name__ == "__main__":
    unittest.main()
