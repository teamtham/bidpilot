"""Removing a booked job frees its hours and closes the deal."""
import shutil
import tempfile
import unittest
from pathlib import Path

import core
import db
import seed_sample_deals as seed
import server


class ReleaseBookingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="bidpilot-release-"))
        srv, _ = server.make_server(str(self.tmp / "t.db"), port=0)
        srv.server_close()
        self.conn = db.connect(self.tmp / "t.db")
        core.cap.change_calendar(self.conn, "hours", {"hours": 30})

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_release_frees_hours_and_closes_deal(self):
        deal = seed.book(self.conn, "rel", "Lumiere Florist", "Two promo videos by 31 Dec.",
                         deliverables=2, caption_versions=2, deadline="2026-12-31", budget_sgd=2100)
        before = server.state(self.conn)["capacity"]
        self.assertTrue(any(j["deal_id"] == deal for j in before["jobs"]))
        core.cap.change_calendar(self.conn, "release", {"deal_id": deal})
        after = server.state(self.conn)
        self.assertFalse(any(j["deal_id"] == deal for j in after["capacity"]["jobs"]))
        self.assertGreater(sum(w["remaining_hours"] for w in after["capacity"]["weeks"]),
                           sum(w["remaining_hours"] for w in before["weeks"]))
        row = [d for d in after["deals"] if d["deal_id"] == deal][0]
        self.assertEqual(row["phase"], "closed")
        self.assertIn("release_booking", [s["step_key"] for s in row["steps"]])
        with self.assertRaises(ValueError):
            core.cap.change_calendar(self.conn, "release", {"deal_id": deal})


if __name__ == "__main__":
    unittest.main()
