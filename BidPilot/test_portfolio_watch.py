import base64
import copy
import json
import unittest
from unittest.mock import patch

import core
import db
import portfolio
import portfolio_watch
import qwenwork_runtime as runtime


class Handler:
    def __init__(self, conn, data, allowed=True):
        self.conn, self.data, self.allowed = conn, data, allowed
        self.headers = {'Content-Length': str(len(json.dumps(data)))}
        self.response = None
    def owner_ok(self): return self.allowed
    def body(self): return self.data
    def forbidden(self, message): self.response = (403, message)
    def send_json(self, data, status=200): self.response = (status, data)


class PortfolioWatchTests(unittest.TestCase):
    def setUp(self):
        self.c = db.connect(':memory:')
        core.load_seed(self.c)
        self.c.executescript(runtime.SCHEMA)
        self.answer = {'title': 'Morning light', 'description': 'Coffee is prepared in warm light.',
                       'style_tags': ['coffee', 'warm', 'closeup', 'slow', 'interior', 'editorial'],
                       'watch_notes': [{'start': 0, 'end': 3, 'note': 'A close shot of coffee.'}]}
        self.c.execute("INSERT INTO portfolio_assets VALUES (?,?,?,?,?,?,?,?,?)", ('new', 'P-041', '', '', '', 'video/mp4', b'0000ftyp', 1, 'digest'))
        runtime.enqueue(self.c, 'watch', 'portfolio_watch', None, {'asset_id': 'new', 'digest': 'digest'})
        self.row = self.c.execute("SELECT * FROM qwenwork_work WHERE key='watch'").fetchone()
    def tearDown(self): self.c.close()
    def apply(self, answer):
        with patch.object(portfolio_watch, 'duration_seconds', return_value=10):
            return runtime.apply(self.c, self.row, answer)
    def test_owner_fields_are_preserved(self):
        self.c.execute("UPDATE portfolio_assets SET title='My title',description='My words',tags='mine' WHERE id='new'")
        self.apply(self.answer)
        row = self.c.execute("SELECT * FROM portfolio_assets WHERE id='new'").fetchone()
        self.assertEqual((row['title'], row['description'], row['tags']), ('My title', 'My words', 'mine'))
    def test_empty_fields_and_notes_are_saved(self):
        self.apply(self.answer)
        row = self.c.execute("SELECT a.*,w.* FROM portfolio_assets a JOIN portfolio_watch_results w ON a.id=w.asset_id WHERE a.id='new'").fetchone()
        self.assertEqual(row['title'], 'Morning light')
        self.assertEqual(row['title_author'], 'qwenwork')
        self.assertEqual(json.loads(row['watch_notes']), self.answer['watch_notes'])
    def test_invalid_answers_are_rejected(self):
        wrong = copy.deepcopy(self.answer); wrong['extra'] = 1
        timing = copy.deepcopy(self.answer); timing['watch_notes'][0]['end'] = 11
        price = copy.deepcopy(self.answer); price['description'] = 'The price is $500.'
        for answer in (wrong, timing, price):
            with self.subTest(answer=answer), self.assertRaises(ValueError): self.apply(answer)
        self.assertFalse(self.c.execute("SELECT 1 FROM portfolio_watch_results WHERE asset_id='new'").fetchone())
    def test_offline_upload_still_succeeds(self):
        data = {'project_id':'P-041','title':'','description':'','tags':'','shared':False,
                'content':base64.b64encode(b'0000ftypmore').decode()}
        handler = Handler(self.c, data)
        portfolio.dispatch_post(handler, '/api/portfolio/upload')
        self.assertEqual(handler.response[0], 200)
        self.assertTrue(self.c.execute("SELECT 1 FROM portfolio_assets WHERE digest != 'digest' AND content=?", (b'0000ftypmore',)).fetchone())
        self.assertTrue(self.c.execute("SELECT 1 FROM qwenwork_work WHERE error='sign_in_required'").fetchone())
    def test_edit_requires_owner_and_clears_provenance(self):
        self.apply(self.answer)
        data = {'id':'new','title':'Changed','description':'Coffee is prepared in warm light.', 'tags':', '.join(self.answer['style_tags'])}
        denied = Handler(self.c, data, False)
        portfolio.dispatch_post(denied, '/api/portfolio/edit')
        self.assertEqual(denied.response[0], 403)
        handler = Handler(self.c, data)
        portfolio.dispatch_post(handler, '/api/portfolio/edit')
        self.assertEqual(handler.response[0], 200)
        row = self.c.execute("SELECT * FROM portfolio_watch_results WHERE asset_id='new'").fetchone()
        self.assertEqual((row['title_author'], row['description_author']), ('alex', 'qwenwork'))
    def test_worker_dispatches_without_inquiry(self):
        client = unittest.mock.Mock()
        client.api.return_value = {'session_id': 'portfolio-session', 'first_turn_id': 'turn'}
        with patch.object(runtime, 'discover'), patch.object(runtime, 'prompt', return_value='watch clip'):
            runtime.tick(client, self.c)
        row = self.c.execute("SELECT * FROM qwenwork_work WHERE key='watch'").fetchone()
        self.assertEqual(row['status'], 'running')
        self.assertIsNone(row['inquiry_id'])
        self.assertEqual(client.api.call_args.args[2]['name'], 'BidPilot · Portfolio watch')

    def test_manifest_has_notes_without_private_text(self):
        self.apply(self.answer)
        self.c.execute("UPDATE portfolio_assets SET description='fee $900' WHERE id='new'")
        manifest = runtime.portfolio_manifest(self.c)
        asset = next(a for a in manifest['assets'] if a['asset_id'] == 'new')
        self.assertEqual(asset['watch_notes'], ['A close shot of coffee.'])
        self.assertNotIn('900', json.dumps(manifest))

if __name__ == '__main__': unittest.main()
