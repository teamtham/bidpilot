import json
import os
import stat
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import case_study
import finished_jobs
import hashmeta
import server
import test_finished_jobs


class Fake:
    def __init__(self):
        self.calls = []
        self.task = {'status': 'COMPLETED', 'url': 'https://app.hashmeta.ai/task/1'}
        self.fail = False

    def call(self, name, args):
        self.calls.append((name, args))
        if self.fail:
            raise OSError('offline')
        if name == 'list_pages':
            return {'pages': [{'slug': 'case-studies/a-local-business-videos', 'url': 'https://example.test/draft'}]}
        if name == 'create_task':
            return {'taskId': 'task-1'}
        if name == 'get_task':
            return self.task
        raise AssertionError(name)


class CaseStudyTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'HASHMETA_CASE_STUDY': '1'}, clear=False)
        self.env.start()
        self.fixture = test_finished_jobs.MarkFinished()
        self.fixture.setUp()
        self.conn, self.deal = self.fixture.conn, self.fixture.deal
        finished_jobs.mark_finished(self.conn, {'deal_id': self.deal, 'actual_hours': 25, 'end': '2026-12-09'})
        self.fake = Fake()

    def tearDown(self):
        self.fixture.tearDown()
        self.env.stop()

    def test_anonymous_draft_filters_money_and_tracks_steps(self):
        facts = [{'subject': 'business.type', 'value': 'neighbourhood coffee roaster', 'status': 'confirmed'},
                 {'subject': 'production.style', 'value': 'Kopi Lane Roasters S$1950 and 3 hours', 'status': 'confirmed'},
                 {'subject': 'production.purpose', 'value': 'launch films', 'status': 'confirmed'}]
        with patch.object(server, 'chat_brief_facts', return_value=facts), patch.object(server, 'deal_references', return_value=[]):
            case_study.request(self.conn, self.deal, False)
            row = self.conn.execute('SELECT * FROM case_study_drafts').fetchone()
            case_study.tick(self.conn, self.fake, row['next_attempt'] + 1)
        self.assertEqual([x[0] for x in self.fake.calls], ['list_pages', 'create_task'])
        payload = self.fake.calls[1][1]
        self.assertEqual(len(payload['steps']), 2)
        text = json.dumps(payload).lower()
        for forbidden in ('kopi lane roasters', 'kopi-lane-roasters', 's$', 'sgd', 'hours', 'rate', '1950'):
            self.assertNotIn(forbidden, text)
        row = self.conn.execute('SELECT * FROM case_study_drafts').fetchone()
        self.fake.task = {'status': 'RUNNING', 'steps': [{'status': 'COMPLETED'}, {'status': 'RUNNING'}]}
        case_study.tick(self.conn, self.fake, row['updated_at'] + 30)
        row = self.conn.execute('SELECT * FROM case_study_drafts').fetchone()
        self.assertIn('Step 2 of 2', row['progress'])
        self.fake.task = {'status': 'FAILED', 'steps': [{'error': 'failed'}]}
        case_study.tick(self.conn, self.fake, row['updated_at'] + 30)
        self.assertEqual(self.conn.execute('SELECT status FROM case_study_drafts').fetchone()[0], 'failed')
        case_study.retry(self.conn, self.deal)
        self.assertEqual(self.conn.execute('SELECT status FROM case_study_drafts').fetchone()[0], 'queued')

    def test_retry_backoff_and_timeout(self):
        case_study.request(self.conn, self.deal)
        self.fake.fail = True
        now = time.time() + 40
        for i in range(4):
            case_study.tick(self.conn, self.fake, now)
            row = self.conn.execute('SELECT * FROM case_study_drafts').fetchone()
            now = row['next_attempt'] + 1
        self.assertEqual((row['status'], row['attempts']), ('failed', 4))
        self.conn.execute("UPDATE case_study_drafts SET status='writing', created_at=?, next_attempt=0", (time.time() - 1900,))
        self.conn.commit()
        case_study.tick(self.conn, self.fake)
        self.assertEqual(self.conn.execute('SELECT error FROM case_study_drafts').fetchone()[0], 'Hashmeta is taking too long')

    def test_ready_links(self):
        case_study.request(self.conn, self.deal)
        self.conn.execute("UPDATE case_study_drafts SET status='writing',task_id='task-1',slug='case-studies/a-local-business-videos',next_attempt=0")
        self.conn.commit()
        case_study.tick(self.conn, self.fake)
        row = self.conn.execute('SELECT * FROM case_study_drafts').fetchone()
        self.assertEqual((row['status'], row['page_url'], row['task_url']), ('ready', 'https://example.test/draft', 'https://app.hashmeta.ai/task/1'))


class ConnectionTests(unittest.TestCase):
    def test_sse_and_json(self):
        self.assertEqual(hashmeta.parse_response(b'{"id":3,"result":{}}', 3)['id'], 3)
        self.assertEqual(hashmeta.parse_response(b'data: {"id":2}\n\ndata: {"id":3,"result":{}}\n', 3)['id'], 3)

    def test_login_state_and_private_file(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'BIDPILOT_PUBLIC_URL': 'https://example.test'}, clear=False):
            client = hashmeta.Client(tmp + '/app.db')
            def fake(url, data, **kw):
                return (json.dumps({'client_id': 'client'} if url == hashmeta.REGISTER else {'access_token': 'a', 'refresh_token': 'r', 'expires_in': 3600}).encode(), {})
            with patch.object(client, '_request', side_effect=fake):
                state = parse_qs(urlsplit(client.start_login()).query)['state'][0]
                with self.assertRaises(hashmeta.ConnectionError):
                    client.finish_login({'state': ['bad'], 'code': ['code']})
                client.finish_login({'state': [state], 'code': ['code']})
            self.assertEqual(stat.S_IMODE(os.stat(client.token_file).st_mode), 0o600)
            self.assertTrue(client.connected())
            with patch.object(client, '_request', side_effect=OSError('offline')):
                with self.assertRaises(hashmeta.ConnectionError):
                    client._token(refresh=True)
            self.assertTrue(client.reconnect)


class FeatureOffTests(unittest.TestCase):
    def test_state_and_worker_are_unchanged_when_off(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'HASHMETA_CASE_STUDY': '0', 'BIDPILOT_THANKYOU_EMAIL': '0'}, clear=False):
            with patch.object(server, 'StudioServer') as cls:
                http, _ = server.make_server(tmp + '/app.db')
            try:
                import db
                conn = db.connect(tmp + '/app.db')
                try:
                    state = server.state(conn)
                    self.assertNotIn('hashmeta', state)
                    self.assertNotIn('thankyou', state)
                    self.assertIsNone(http.case_study_worker)
                finally:
                    conn.close()
            finally:
                http.server_close()

    def test_refresh_after_unauthorized(self):
        import urllib.error
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'HASHMETA_API_TOKEN': ''}, clear=False):
            client = hashmeta.Client(tmp + '/app.db')
            client._save({'client_id': 'id', 'access_token': 'old', 'refresh_token': 'refresh', 'expires_at': time.time() + 3600})
            calls = []
            def request(url, data, headers=None, form=False):
                calls.append((url, headers))
                if url == hashmeta.TOKEN:
                    return json.dumps({'access_token': 'new', 'expires_in': 3600}).encode(), {}
                if headers['Authorization'] == 'Bearer old':
                    raise urllib.error.HTTPError(url, 401, 'unauthorized', {}, None)
                return json.dumps({'id': data['id'], 'result': {'ok': True}}).encode(), {}
            with patch.object(client, '_request', side_effect=request):
                self.assertTrue(client._rpc('test', {})['ok'])
            self.assertEqual([url for url, _ in calls], [hashmeta.MCP, hashmeta.TOKEN, hashmeta.MCP])


class FinishRouteTests(unittest.TestCase):
    def test_finish_queues_only_when_selected(self):
        import types
        env = patch.dict(os.environ, {'HASHMETA_CASE_STUDY': '1', 'BIDPILOT_THANKYOU_EMAIL': '0'}, clear=False)
        env.start()
        fixture = test_finished_jobs.MarkFinished()
        fixture.setUp()
        try:
            handler = object.__new__(server.Handler)
            handler.conn = fixture.conn
            handler.server = types.SimpleNamespace(db_path=fixture.tmp.name + '/t.db')
            handler.send_json = lambda value, code=200: (value, code)
            data = {'deal_id': fixture.deal, 'actual_hours': 25, 'end': '2026-12-09', 'case_study': True, 'use_name': False}
            with patch.object(hashmeta.Client, 'call', side_effect=AssertionError('network called')):
                result, code = handler.owner_route('/api/mark-finished', data)
            self.assertEqual(code, 200)
            self.assertTrue(result['ok'])
            self.assertEqual(fixture.conn.execute('SELECT status FROM case_study_drafts').fetchone()[0], 'queued')
            snapshot = server.state(fixture.conn)
            deal = next(d for d in snapshot['deals'] if d['deal_id'] == fixture.deal)
            self.assertEqual(deal['case_study']['status'], 'queued')
            self.assertTrue(snapshot['hashmeta']['enabled'])
        finally:
            fixture.tearDown()
            env.stop()
