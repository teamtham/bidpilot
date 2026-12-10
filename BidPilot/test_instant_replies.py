"""Instant replies: a saved real run answers the same words again with no network."""
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import change_chat
import conversation
import db
import instant_replies
import qwenwork_runtime as runtime
import server
import studio_assistant
import test_http
from test_http import INQUIRY
from test_qwenwork_pipeline import PipelineCase, SessionClient


class NoNetwork(SessionClient):
    """Any QwenWork call fails the test: the network is gone."""

    def __init__(self):
        super().__init__([])

    def api(self, *args, **kwargs):
        raise AssertionError('QwenWork was called')


def no_model(*args, **kwargs):
    raise AssertionError('Gemini was called')


class QwenWorkReplayTests(PipelineCase):
    BRIEF = {'offer_request': {k: v for k, v in INQUIRY.items() if k != 'pricing_mode'},
             'comparable_ids': [{'id': 'P-041', 'why': 'cafe launch promo'}],
             'similar_work_asset_id': 'cafe'}
    PAGE = {'page': {'headline': 'Your cafe launch', 'introduction': 'A warm launch film.',
                     'sections': [{'title': 'What we film', 'body': 'Your new menu, in your cafe.'}],
                     'portfolio': [{'title': 'Opening morning', 'description': 'Warm cafe launch style.',
                                    'asset_id': 'cafe'}],
                     'email': {'subject': 'Your cafe launch proposal',
                               'body': 'Thanks! Your proposal is ready.\nYour proposal: [proposal link]\nAlex'}}}

    def submit(self):
        inquiry = self.inquiry()
        runtime.discover(self.c)
        row = self.c.execute("SELECT * FROM qwenwork_work WHERE kind='chat' AND inquiry_id=?", (inquiry,)).fetchone()
        runtime.apply(self.c, row, {'reply': 'What should the finished film show?', 'fact_changes': []})
        with self.c:
            self.c.execute("UPDATE qwenwork_work SET status='done' WHERE key=?", (row['key'],))
        rev = self.c.execute('SELECT revision,processed_seq FROM inquiries WHERE id=?', (inquiry,)).fetchone()
        studio_assistant.submit_brief(self.c, inquiry, rev['revision'], rev['processed_seq'])
        return inquiry

    def run_jobs(self, client, n=6):
        for _ in range(n):
            with self.c:
                self.c.execute('UPDATE qwenwork_work SET due=0')
            runtime.tick(client, self.c)

    def jobs(self, inquiry):
        return {r['kind']: r['status'] for r in self.c.execute(
            "SELECT kind,status FROM qwenwork_work WHERE inquiry_id=? AND kind!='chat'", (inquiry,))}

    def page_of(self, inquiry):
        deal = self.c.execute('SELECT deal_id FROM inquiries WHERE id=?', (inquiry,)).fetchone()['deal_id']
        return self.c.execute('SELECT page_json FROM proposal_versions WHERE deal_id=? ORDER BY version_no DESC',
                              (deal,)).fetchone()['page_json']

    def test_saved_run_replays_brief_and_proposal_without_qwenwork(self):
        first = self.submit()
        self.run_jobs(SessionClient([json.dumps(self.BRIEF), json.dumps(self.PAGE)]))
        self.assertEqual(self.jobs(first), {'brief': 'done', 'compose': 'done'})
        saved = instant_replies.status(self.c)['saved']
        self.assertEqual((saved['brief'], saved['compose']), (1, 1))

        instant_replies.set_enabled(self.c, True)
        second = self.submit()
        self.run_jobs(NoNetwork(), n=2)
        self.assertEqual(self.jobs(second), {'brief': 'done', 'compose': 'done'})
        self.assertIn('Your cafe launch', self.page_of(second))
        # Priced by the engine for this deal, with the saved comparables.
        deal = self.c.execute('SELECT deal_id FROM inquiries WHERE id=?', (second,)).fetchone()['deal_id']
        offer = self.c.execute('SELECT comparable_ids_json FROM offers WHERE deal_id=?', (deal,)).fetchone()
        self.assertEqual(json.loads(offer['comparable_ids_json']), ['P-041'])

    def test_off_means_live(self):
        self.submit()
        self.run_jobs(SessionClient([json.dumps(self.BRIEF), json.dumps(self.PAGE)]))
        second = self.submit()
        live = SessionClient([json.dumps(self.BRIEF), json.dumps(self.PAGE)])
        self.run_jobs(live)
        self.assertEqual(self.jobs(second), {'brief': 'done', 'compose': 'done'})
        self.assertEqual(live.answers, [])  # both answers came from QwenWork

    def test_different_brief_goes_live(self):
        self.submit()
        self.run_jobs(SessionClient([json.dumps(self.BRIEF), json.dumps(self.PAGE)]))
        instant_replies.set_enabled(self.c, True)
        other = conversation.create_inquiry(self.c, {'text': 'A different brief altogether.', 'request_id': 'start'},
                                            provider='qwenwork')['inquiry_id']
        runtime.discover(self.c)
        row = self.c.execute("SELECT * FROM qwenwork_work WHERE kind='chat' AND inquiry_id=?", (other,)).fetchone()
        runtime.apply(self.c, row, {'reply': 'What should the finished film show?', 'fact_changes': []})
        with self.c:
            self.c.execute("UPDATE qwenwork_work SET status='done' WHERE key=?", (row['key'],))
        rev = self.c.execute('SELECT revision,processed_seq FROM inquiries WHERE id=?', (other,)).fetchone()
        studio_assistant.submit_brief(self.c, other, rev['revision'], rev['processed_seq'])
        with self.assertRaises(AssertionError):
            # tick() would reach QwenWork; NoNetwork proves no saved answer was used.
            with self.c:
                self.c.execute('UPDATE qwenwork_work SET due=0')
            runtime.tick(NoNetwork(), self.c)


class QuoteChatReplayTests(unittest.TestCase):
    FIRST = 'Hi, we need a product promo video for our cafe launch.'
    SECOND = 'Actually make it a social reel instead.'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.c = db.connect(Path(self.tmp.name) / 'app.db')
        self.c.executescript(conversation.SCHEMA)
        self.c.executescript(studio_assistant.SCHEMA)
        env = patch.dict(os.environ, {'BIDPILOT_STUDIO_ASSISTANT': 'gemini'})
        env.start()
        self.addCleanup(env.stop)

    def tearDown(self):
        self.c.close()
        self.tmp.cleanup()

    def say(self, inquiry, text, n):
        conversation.add_message(self.c, inquiry, {'text': text, 'request_id': 'm' + str(n)})
        studio_assistant.route(self.c, inquiry)
        return studio_assistant.respond(self.c, inquiry)

    def conversation(self, model):
        with patch.object(studio_assistant, 'generate', model):
            inquiry = conversation.create_inquiry(self.c, {'text': self.FIRST, 'request_id': 'start'},
                                                  provider='gemini')['inquiry_id']
            studio_assistant.route(self.c, inquiry)
            self.assertEqual(studio_assistant.respond(self.c, inquiry)['assistant_status'], 'complete')
            self.assertEqual(self.say(inquiry, self.SECOND, 2)['assistant_status'], 'complete')
        return inquiry

    def facts(self, inquiry):
        return [dict(r) for r in self.c.execute(
            'SELECT id,subject,value_json,supersedes FROM inquiry_facts WHERE inquiry_id=? ORDER BY rowid', (inquiry,))]

    def replies(self, inquiry):
        return [r[0] for r in self.c.execute(
            "SELECT body FROM inquiry_turns WHERE inquiry_id=? AND sender='assistant' ORDER BY seq", (inquiry,))]

    def test_same_words_get_saved_replies_and_fact_ids_follow(self):
        c = self.c

        def model(parts):
            data = json.loads(parts[0]['text'])
            if len([t for t in data['turns'] if t['sender'] == 'buyer']) == 1:
                return {'reply': 'Lovely! When do you need the finished video?',
                        'fact_changes': [{'subject': 'production.video_format', 'value': 'product promo video',
                                          'status': 'confirmed'}]}
            old = c.execute("SELECT id FROM inquiry_facts WHERE subject='production.video_format' "
                            "ORDER BY rowid DESC LIMIT 1").fetchone()[0]
            return {'reply': 'Got it, a social reel. When do you need it?',
                    'fact_changes': [{'subject': 'production.video_format', 'value': 'social reel',
                                      'status': 'confirmed', 'supersedes': old}]}

        first = self.conversation(model)
        self.assertEqual(instant_replies.status(c)['saved']['chat'], 2)
        instant_replies.set_enabled(c, True)
        second = self.conversation(no_model)
        self.assertEqual(self.replies(second), self.replies(first))
        facts = self.facts(second)
        self.assertEqual([f['value_json'] for f in facts], ['"product promo video"', '"social reel"'])
        self.assertEqual(facts[1]['supersedes'], facts[0]['id'])  # this chat's own fact, not the first run's

    def test_saved_answer_that_no_longer_fits_asks_the_model(self):
        calls = []

        def model(parts):
            calls.append(1)
            return {'reply': 'Lovely! When do you need the finished video?', 'fact_changes': []}

        with patch.object(studio_assistant, 'generate', model):
            inquiry = conversation.create_inquiry(self.c, {'text': self.FIRST, 'request_id': 'start'},
                                                  provider='gemini')['inquiry_id']
            studio_assistant.route(self.c, inquiry)
            studio_assistant.respond(self.c, inquiry)
        # Corrupt the saved answer: a confirmed fact the words don't support.
        with self.c:
            self.c.execute("UPDATE instant_replies SET answer_json=? WHERE kind='chat'", (json.dumps(
                {'reply': 'Noted.', 'fact_changes': [{'subject': 'production.video_format',
                                                      'value': 'feature film', 'status': 'confirmed'}]}),))
        instant_replies.set_enabled(self.c, True)
        with patch.object(studio_assistant, 'generate', model):
            inquiry = conversation.create_inquiry(self.c, {'text': self.FIRST, 'request_id': 'start'},
                                                  provider='gemini')['inquiry_id']
            studio_assistant.route(self.c, inquiry)
            self.assertEqual(studio_assistant.respond(self.c, inquiry)['assistant_status'], 'complete')
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.replies(inquiry), ['Lovely! When do you need the finished video?'])


class ReferenceCueMappingTests(unittest.TestCase):
    setUp = QuoteChatReplayTests.setUp
    tearDown = QuoteChatReplayTests.tearDown

    def test_clip_cues_follow_this_runs_observations(self):
        c = self.c
        for run, oid in (('run-a', 'obs-a'), ('run-b', 'obs-b')):
            c.execute("INSERT INTO reference_observations VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                      (oid, run, 37.5, 38.0, 'frame', 'Representative frame', 'FFmpeg sampled frame', 'Sample only', None, None, 0))
        c.commit()
        answer = {'reply': 'Love that pour.', 'fact_changes': [],
                  'production_cues': [{'observation_id': 'obs-a', 'body': 'Top-down pour', 'uncertainty': 'One frame'}]}
        portable = instant_replies.chat_portable(c, answer, 'run-a')
        self.assertEqual(portable['production_cues'][0]['observation_id'], '@obs:frame:37.50')
        inquiry = conversation.create_inquiry(c, {'text': 'hi', 'request_id': 'start'}, provider='gemini')['inquiry_id']
        resolved = instant_replies.chat_resolve(c, inquiry, portable, 'run-b')
        self.assertEqual(resolved['production_cues'][0]['observation_id'], 'obs-b')
        self.assertIsNone(instant_replies.chat_resolve(c, inquiry, portable, 'run-missing'))


class ClipReadingReuseTests(unittest.TestCase):
    setUp = QuoteChatReplayTests.setUp
    tearDown = QuoteChatReplayTests.tearDown

    def upload(self):
        import base64
        inquiry = conversation.create_inquiry(self.c, {'text': 'hi', 'request_id': 'start'}, provider='gemini')['inquiry_id']
        return conversation.upload(self.c, inquiry, {'filename': 'clip.mp4', 'mime': 'video/mp4',
                                                     'data': base64.b64encode(b'same clip bytes').decode()})

    def test_same_clip_reuses_reading_only_in_demo_mode(self):
        first = self.upload()
        with self.c:
            self.c.execute("UPDATE reference_runs SET status='done',result_json=? WHERE id=?",
                           (json.dumps({'duration': 40.0}), first['analysis_id']))
            self.c.execute("INSERT INTO reference_observations VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                           ('o1', first['analysis_id'], 37.5, 38.0, 'speech', 'Pour it slowly', 'whisper.cpp', 'x', None, None, 0))
        path = self.c.execute('PRAGMA database_list').fetchone()[2]
        second = self.upload()
        instant_replies.set_enabled(self.c, True)
        self.assertTrue(conversation.process_media_once(path))
        run = self.c.execute('SELECT status FROM reference_runs WHERE id=?', (second['analysis_id'],)).fetchone()
        self.assertEqual(run['status'], 'done')
        obs = self.c.execute('SELECT start,body FROM reference_observations WHERE run_id=?', (second['analysis_id'],)).fetchall()
        self.assertEqual([tuple(o) for o in obs], [(37.5, 'Pour it slowly')])
        self.assertTrue(self.c.execute('SELECT 1 FROM media_notifications WHERE run_id=?', (second['analysis_id'],)).fetchone())


class ClipReadBeforeFirstReplyTests(unittest.TestCase):
    setUp = QuoteChatReplayTests.setUp
    tearDown = QuoteChatReplayTests.tearDown

    def chat(self, model, clip_first):
        import base64
        c = self.c
        inquiry = conversation.create_inquiry(c, {'text': QuoteChatReplayTests.FIRST, 'request_id': 'start'},
                                              provider='gemini')['inquiry_id']
        up = conversation.upload(c, inquiry, {'filename': 'clip.mp4', 'mime': 'video/mp4',
                                              'data': base64.b64encode(b'clip').decode()})

        def clip_done():
            with c:
                c.execute("UPDATE reference_runs SET status='done',result_json='{}' WHERE id=?", (up['analysis_id'],))
                c.execute("INSERT INTO media_notifications(run_id,inquiry_id) VALUES (?,?)", (up['analysis_id'], inquiry))
        with patch.object(studio_assistant, 'generate', model):
            if clip_first:
                clip_done()
            studio_assistant.route(c, inquiry)
            studio_assistant.respond(c, inquiry)
            if not clip_first:
                clip_done()
            studio_assistant.route(c, inquiry)
            studio_assistant.respond(c, inquiry)
        return inquiry

    def test_demo_run_follows_the_saved_order_when_the_clip_finishes_first(self):
        def model(parts):
            data = json.loads(parts[0]['text'])
            return {'reply': 'Lovely! When do you need the finished video?',
                    'fact_changes': [] if data['media_analysis_id'] else
                    [{'subject': 'production.video_format', 'value': 'product promo video', 'status': 'confirmed'}]}

        self.chat(model, clip_first=False)            # the recorded run: message, then clip
        instant_replies.set_enabled(self.c, True)
        inquiry = self.chat(no_model, clip_first=True)  # the clip is ready before the first reply
        self.assertTrue(self.c.execute("SELECT 1 FROM inquiry_facts WHERE inquiry_id=? AND subject='production.video_format'",
                                       (inquiry,)).fetchone())
        self.assertEqual(self.c.execute("SELECT status FROM media_notifications WHERE inquiry_id=?", (inquiry,)).fetchone()[0], 'done')


class ChangeChatAndToggleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "BIDPILOT_STUDIO_ASSISTANT": "gemini"})
        cls.env.start()
        cls.tmp = tempfile.mkdtemp(prefix="bidpilot-instant-")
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

    def chat(self, f, text):
        status, raw = self.post(f["url"] + "/change-chat", {"text": text}, token=False)
        self.assertEqual(status, 200, raw)
        return json.loads(raw)

    def toggle(self, on):
        status, raw = self.post("/api/instant-replies", {"on": on})
        self.assertEqual(status, 200, raw)
        return json.loads(raw)

    def test_toggle_is_owner_only_and_shows_on_dashboard(self):
        status, _ = self.post("/api/instant-replies", {"on": True}, token=False)
        self.assertEqual(status, 403)
        self.assertTrue(self.toggle(True)["enabled"])
        _, raw = self.get("/api/state")
        self.assertTrue(json.loads(raw)["instant_replies"]["enabled"])
        self.assertFalse(self.toggle(False)["enabled"])
        status, _ = self.post("/api/instant-replies", {"on": "yes"})
        self.assertEqual(status, 400)
        _, page = self.get("/?owner=" + self.owner, token=False)
        self.assertIn("irSwitch", page)
        self.assertIn("Demo mode</button>", page)

    def test_presenter_clip_attach_is_owner_only(self):
        status, raw = self.post("/inquire", {"text": "hello", "request_id": "pc"}, token=False)
        token = json.loads(raw)["token"]
        status, _ = self.post("/i/" + token + "/presenter-clip", {}, token=False)
        self.assertEqual(status, 404)

    def test_client_pages_never_mention_it(self):
        f = self.flow("ir-client")
        self.toggle(True)
        try:
            _, page = self.get(f["url"], token=False)
            _, quote = self.get("/inquire", token=False)
        finally:
            self.toggle(False)
        for text in (page, quote):
            self.assertNotIn("Instant repl", text)
            self.assertNotIn("instant-repl", text)
            self.assertNotIn("Demo mode", text)

    def test_change_chat_replays_saved_answer(self):
        text = "Could we add a third video? Same date."
        answer = {"reply": "Got it: a third video by the same date. Should it have captions too?",
                  "terms": {"count": 3}}
        a, b = self.flow("ir-change-a"), self.flow("ir-change-b")
        with patch.object(change_chat, "_gemini", lambda payload: answer):
            first = self.chat(a, text)
        self.toggle(True)
        try:
            with patch.object(change_chat, "_gemini", no_model):
                second = self.chat(b, text)
        finally:
            self.toggle(False)
        self.assertEqual(second["turns"][-1]["text"], answer["reply"])
        self.assertEqual(second["terms"], first["terms"])


if __name__ == "__main__":
    unittest.main()
