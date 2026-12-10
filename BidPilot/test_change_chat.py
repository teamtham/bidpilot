"""Client change chat on the proposal page, and the engine pricing the change."""
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import change_chat
import server
import test_http


class ChangeChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = patch.dict(os.environ, {"GEMINI_API_KEY": ""})
        cls.env.start()
        cls.tmp = tempfile.mkdtemp(prefix="bidpilot-change-chat-")
        cls.db_path = str(Path(cls.tmp) / "test.db")
        cls.srv, cls.owner = server.make_server(cls.db_path, port=0)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.env.stop()

    post = classmethod(test_http.HttpTests.post.__func__)
    get = classmethod(test_http.HttpTests.get.__func__)
    import_inquiry = classmethod(test_http.HttpTests.import_inquiry.__func__)
    flow = classmethod(test_http.HttpTests.flow.__func__)
    state = test_http.HttpTests.state
    deal_state = test_http.HttpTests.deal_state

    def chat(self, f, text):
        status, raw = self.post(f["url"] + "/change-chat", {"text": text}, token=False)
        self.assertEqual(status, 200, raw)
        return json.loads(raw)

    def test_page_has_chat_not_library(self):
        f = self.flow("cc-page")
        status, page = self.get(f["url"], token=False)
        self.assertEqual(status, 200)
        self.assertIn('id="cc-form"', page)
        self.assertIn("Want something changed?", page)
        self.assertNotIn("Explore studio work", page)
        self.assertIn('id="rc-count"', page)          # the form stays as a fallback

    def test_presenter_shortcut_only_for_the_owner(self):
        f = self.flow("cc-presenter")
        _, client = self.get(f["url"], token=False)
        self.assertNotIn("more videos, so", client)
        self.assertNotIn("ctrlKey", client)
        _, owner = self.get(f["url"], token=True)
        self.assertIn("ctrlKey", owner)
        self.assertIn("Can you add 6 more videos, so 9 in total? Same date, max budget S$4,300, no captions for the whole project.", owner)
        with patch.dict(os.environ, {"BIDPILOT_PRESENTER_CHANGE": "Could we add a third video? </script> S$2,500 is fine."}):
            _, custom = self.get(f["url"], token=True)
        self.assertIn("S$2,500 is fine", custom)
        self.assertNotIn("</script> S$2,500", custom)

    def test_chat_fills_terms_and_change_is_priced(self):
        f = self.flow("cc-flow")
        first = self.chat(f, "Can we add a fourth video and get them by 4 Dec? We're opening earlier.")
        self.assertEqual(first["terms"]["count"], 4)
        self.assertEqual(first["terms"]["deadline"], "2026-12-04")
        self.assertIn("captions", first["turns"][-1]["text"].lower())
        second = self.chat(f, "Yes, captions on all of them")
        self.assertEqual(second["terms"]["captions"], 4)
        third = self.chat(f, "Up to about S$3,000")
        self.assertEqual(third["terms"]["budget"], 3000.0)
        self.assertEqual(sorted(third["changed"]), ["budget", "captions", "count", "deadline"])
        for turn in third["turns"]:
            if turn["sender"] == "assistant":
                self.assertNotRegex(turn["text"], r"(?i)booked|approved|we agree")
        # The page reloads with the same chat and card.
        _, page = self.get(f["url"], token=False)
        self.assertIn("Up to about S$3,000", page)
        self.assertIn("<del>3</del> <ins>4</ins>", page)
        # Send to Alex = the existing change request with the confirmed terms.
        t = third["terms"]
        status, raw = self.post(f["url"] + "/request-change", {
            "body": third["client_words"], "request_id": "cc-send-1",
            "terms": {"count": t["count"], "captions": t["captions"],
                      "deadline": t["deadline"], "budget": t["budget"]}}, token=False)
        self.assertEqual(status, 200, raw)
        offer_id = json.loads(raw)["offer_id"]
        # The engine priced the change straight away.
        deal = self.deal_state(f["deal_id"])
        latest = max(deal["versions"], key=lambda v: v["version_no"])
        self.assertEqual(latest["offer_id"], offer_id)
        self.assertIn(latest["verdict"], ("accept", "accept_with_approval", "counter", "decline"))
        self.assertTrue(latest["comparison"]["is_revision"])
        changed = {c["field"] for c in latest["comparison"]["changed_fields"]}
        self.assertTrue({"deliverables", "deadline", "budget_sgd"} <= changed)
        _, dash = self.get("/dashboard")
        self.assertIn("function changePanel", dash)
        # The client page now says the change is with Alex, with no chat box.
        _, page = self.get(f["url"], token=False)
        self.assertIn("Your change request is with Alex", page)
        self.assertNotIn('id="cc-form"', page)
        # More chat on the same link is refused once nothing is live to change.
        status, _ = self.post(f["url"] + "/change-chat", {"text": "one more video"}, token=False)
        self.assertIn(status, (200, 404))

    def test_reset_and_bad_input(self):
        f = self.flow("cc-reset")
        self.chat(f, "one more video please")
        status, raw = self.post(f["url"] + "/change-chat", {"reset": True}, token=False)
        self.assertEqual(json.loads(raw)["changed"], [])
        status, _ = self.post(f["url"] + "/change-chat", {"text": ""}, token=False)
        self.assertEqual(status, 400)
        status, _ = self.post(f["url"] + "/change-chat", {"text": "x" * 2000}, token=False)
        self.assertEqual(status, 400)
        status, _ = self.post("/p/not-a-token/change-chat", {"text": "hi"}, token=False)
        self.assertEqual(status, 404)
        status, _ = self.post(f["url"] + "/change-chat", {"text": "hi"}, token=False, origin=False)
        self.assertEqual(status, 403)

    def test_parser_and_reply_guard(self):
        from datetime import date
        draft = {"count": 3, "captions": 3, "deadline": "2026-12-11", "budget": 2700.0}
        as_of = date(2026, 11, 23)
        self.assertEqual(change_chat.parse("Keep the date but make it three videos", draft, as_of), {"count": 3})
        self.assertEqual(change_chat.parse("no captions", draft, as_of), {"captions": 0})
        self.assertEqual(change_chat.parse("budget 3200", draft, as_of), {"budget": 3200.0})
        self.assertEqual(change_chat.parse("by 1 Nov", draft, as_of), {"deadline": "2027-11-01"})
        self.assertIsNone(change_chat._safe_reply("Great, you're booked!", draft))
        self.assertIsNone(change_chat._safe_reply("That would be S$3,350.", draft))
        self.assertEqual(change_chat._safe_reply("Noted, your budget is S$2,700.", draft),
                         "Noted, your budget is S$2,700.")


if __name__ == "__main__":
    unittest.main()


class CounterPageTests(unittest.TestCase):
    """The counter page: four cards in a row, shared terms said once, a pick
    bar, next steps, and a chat that starts from the client's own ask."""

    def test_counter_page_layout_and_chat_start(self):
        import core, db, seed_sample_deals as s
        tmp = tempfile.mkdtemp(prefix="bidpilot-counter-")
        path = str(Path(tmp) / "t.db")
        srv, _ = server.make_server(path, port=0)
        srv.server_close()
        conn = db.connect(path)
        core.cap.change_calendar(conn, "hours", {"hours": 30})
        d, o = s.claim(conn, "cp-1", "Juniper Cafe", "site", "Three promo videos by 23 Dec. Budget S$2,700.",
                       s.request("Juniper Cafe", deadline="2026-12-23"))
        s.publish(conn, s.evaluate(conn, d, o))
        change = core.client_change(conn, d, "Can we make it five videos by 18 Dec, same S$2,700?", "cp-1-change")
        v2 = s.evaluate(conn, d, change)
        conn.commit()
        s.publish(conn, v2)
        version = conn.execute("SELECT * FROM proposal_versions WHERE id=?", (v2,)).fetchone()
        page = server.render_client_html(conn, version)
        options = core.offered_options_of(conn, version)
        self.assertGreater(len(options), 1)
        self.assertIn('data-proposal-design="counter"', page)
        self.assertIn('You asked for <b>5 videos by 18 Dec at S$2,700</b>', page)
        self.assertIn('class="optgrid cards c' + str(min(len(options), 4)) + '"', page)
        self.assertEqual(page.count('class="choose"'), len(options))
        self.assertIn('Every option includes 1 shoot day at 1 location and 2 revision rounds.', page)
        self.assertNotIn('<li>2 revision rounds included</li>', page)
        self.assertIn('id="pick-sel"', page)
        self.assertIn('aria-label="Next steps"', page)
        self.assertNotIn('Not quite right?', page)
        self.assertNotIn('class="collapsed', page)
        self.assertIn('Prefer a form?', page)
        self.assertIn('You asked for 5 videos by 18 Dec at S$2,700. What else would you like to change?', page)
        base = change_chat.base_terms(conn, version)
        self.assertEqual((base["count"], base["deadline"], base["budget"]), (5, "2026-12-18", 2700.0))
        conn.close()

    def test_written_sections_sit_below_the_offer(self):
        import core, db, seed_sample_deals as s
        tmp = tempfile.mkdtemp(prefix="bidpilot-initial-")
        path = str(Path(tmp) / "t.db")
        srv, _ = server.make_server(path, port=0)
        srv.server_close()
        conn = db.connect(path)
        core.cap.change_calendar(conn, "hours", {"hours": 30})
        d, o = s.claim(conn, "ip-1", "Bishan Cafe", "site", "Two promos by 25 Dec, no captions. Budget S$2,700.",
                       s.request("Bishan Cafe", deliverables=2, caption_versions=0, deadline="2026-12-25", budget_sgd=2700))
        v = s.evaluate(conn, d, o)
        page = {"headline": "A plan for your launch", "introduction": "Thanks.",
                "sections": [{"title": "What you need", "body": "Short promos."},
                             {"title": "Next step", "body": "Review the option below."}], "portfolio": []}
        conn.execute("UPDATE proposal_versions SET page_json=? WHERE id=?", (json.dumps(page), v))
        version = conn.execute("SELECT * FROM proposal_versions WHERE id=?", (v,)).fetchone()
        html = server.render_client_html(conn, version)
        self.assertLess(html.index('id="accept-btn"'), html.index('What you need'))
        self.assertIn('<div class="sections">', html)
        self.assertNotIn('Review the option below.', html)
        self.assertIn('<li>No captions</li>', html)
        self.assertNotIn('0 captioned versions', html)
        conn.close()
