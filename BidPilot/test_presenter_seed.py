"""Owner tool: add Mei Lim's Juniper Cafe deal from the saved run, with no network."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import conversation as chat
import db
import instant_replies
import presenter_seed
import server
import test_instant_replies as tir
from test_http import INQUIRY

FACTS = [('production.video_format', 'product promo videos'), ('production.asset_supply', 'please film everything'),
         ('production.shoot_days', 'one shoot day'), ('production.location_requirements', 'one location only'),
         ('production.original_edits', '2 original edits'), ('production.caption_requirement', 'Captions: not needed'),
         ('production.script_supply', 'light scripting'), ('production.revision_rounds', '2 rounds of changes'),
         ('production.final_delivery_date', '18 December 2026'), ('production.edit_level', 'standard edit'),
         ('budget_sgd', '1950 SGD')]


class PresenterSeedTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {'BIDPILOT_STUDIO_ASSISTANT': 'gemini', 'BIDPILOT_QWENWORK_SPLIT': '0',
                                      'BIDPILOT_PRESENTER_EMAIL': 'meilim.junipercafe@gmail.com'})
        env.start()
        self.addCleanup(env.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / 'app.db')
        srv, _ = server.make_server(self.path, port=0)
        srv.server_close()
        self.c = db.connect(self.path)

    def tearDown(self):
        self.c.close()
        self.tmp.cleanup()

    def save_run(self):
        text, at = presenter_seed._brief_text(), round(chat.presenter_moment(), 1)
        turns = [{'sender': 'buyer', 'body': text, 'references': [{'start': at}]}]
        instant_replies.save(self.c, 'chat', instant_replies.chat_key(turns, None), {
            'reply': 'Thanks Mei! That covers everything. Press Send my brief when it looks right.',
            'fact_changes': [{'subject': s, 'value': v, 'status': 'confirmed'} for s, v in FACTS],
            'proposal_email': {'email': 'meilim.junipercafe@gmail.com', 'confirmed': True}})
        instant_replies.save(self.c, 'chat', instant_replies.chat_key(turns, 'media'),
                             {'reply': 'Love that angle on the pour.', 'fact_changes': []})
        brief = json.loads(json.dumps(tir.QwenWorkReplayTests.BRIEF))
        brief['offer_request']['offer']['client'] = 'Juniper Cafe'
        brief['offer_request']['production_facts'] = {}
        instant_replies.save(self.c, 'brief', instant_replies.key('brief', [text], False), brief)
        instant_replies.save(self.c, 'compose', instant_replies.key('compose', [text], False), tir.QwenWorkReplayTests.PAGE)

    def test_needs_a_saved_run(self):
        with self.assertRaisesRegex(ValueError, 'Do one full Ctrl'):
            presenter_seed.seed(self.c, self.path, server.presenter_clip_path())

    def test_adds_a_ready_deal_with_no_network(self):
        self.save_run()
        with patch('studio_assistant.generate', tir.no_model):
            result = presenter_seed.seed(self.c, self.path, server.presenter_clip_path())
        deal = self.c.execute('SELECT client FROM deals WHERE id=?', (result['deal_id'],)).fetchone()
        self.assertEqual(deal['client'], 'Juniper Cafe')
        page = self.c.execute('SELECT page_json FROM proposal_versions WHERE deal_id=? ORDER BY version_no DESC',
                              (result['deal_id'],)).fetchone()['page_json']
        self.assertIn('Your cafe launch', page)
        state = server.state(self.c)
        mine = next(d for d in state['deals'] if d['deal_id'] == result['deal_id'])
        print('phase', mine['phase'], mine['phase_label'])

    def test_uses_the_real_runs_proposal_when_demo_mode_did_not_save_it(self):
        self.save_run()
        with patch('studio_assistant.generate', tir.no_model):
            presenter_seed.seed(self.c, self.path, server.presenter_clip_path())
            with self.c:  # e.g. the page arrived after Approve and send, so it was never saved
                self.c.execute("DELETE FROM instant_replies WHERE kind='compose'")
            self.assertIn("QwenWork's proposal", presenter_seed.missing_saved(self.c))
            result = presenter_seed.seed(self.c, self.path, server.presenter_clip_path())
        page = self.c.execute('SELECT page_json FROM proposal_versions WHERE deal_id=? ORDER BY version_no DESC',
                              (result['deal_id'],)).fetchone()['page_json']
        self.assertIn('Your cafe launch', page)

    def test_follows_a_run_that_answered_the_message_and_clip_together(self):
        self.save_run()
        text, at = presenter_seed._brief_text(), round(chat.presenter_moment(), 1)
        turns = [{'sender': 'buyer', 'body': text, 'references': [{'start': at}]}]
        combined = json.loads(self.c.execute('SELECT answer_json FROM instant_replies WHERE key=?',
                                             (instant_replies.chat_key(turns, None),)).fetchone()[0])
        with self.c:
            self.c.execute("DELETE FROM instant_replies WHERE kind='chat'")
        instant_replies.save(self.c, 'chat', instant_replies.chat_key(turns, 'media', True), combined)
        self.assertEqual(presenter_seed.missing_saved(self.c), [])
        with patch('studio_assistant.generate', tir.no_model):
            result = presenter_seed.seed(self.c, self.path, server.presenter_clip_path())
        self.assertTrue(result['deal_id'])


if __name__ == '__main__':
    unittest.main()
