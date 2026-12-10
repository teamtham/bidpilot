import os
import unittest
from unittest.mock import patch

import delivery
import finished_jobs
import thank_you
import test_finished_jobs


class ThankYouTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'BIDPILOT_THANKYOU_EMAIL': '1'}, clear=False)
        self.env.start()
        self.fixture = test_finished_jobs.MarkFinished()
        self.fixture.setUp()
        self.conn, self.deal = self.fixture.conn, self.fixture.deal
        finished_jobs.mark_finished(self.conn, {'deal_id': self.deal, 'actual_hours': 25, 'end': '2026-12-09'})

    def tearDown(self):
        self.fixture.tearDown()
        self.env.stop()

    def test_draft_then_edited_send(self):
        with patch.object(delivery, 'recipient', return_value={'email': 'client@example.test'}), patch.object(delivery, 'send_message') as mail:
            thank_you.draft(self.conn, self.deal)
            row = self.conn.execute('SELECT * FROM thank_you_emails').fetchone()
            self.assertEqual(row['recipient'], 'client@example.test')
            self.assertIn('Hi there', row['body'])
            mail.assert_not_called()
            with patch.object(delivery, 'configuration', return_value={'ready': True}), patch.object(thank_you.threading.Thread, 'start'):
                thank_you.send(self.conn, self.deal, 'edited@example.test', 'Edited', 'Owner edited this', self.fixture.tmp.name + '/t.db')
            thank_you._send(self.fixture.tmp.name + '/t.db', self.deal)
            mail.assert_called_once_with('edited@example.test', 'Edited', 'Owner edited this')
            self.assertEqual(self.conn.execute('SELECT status FROM thank_you_emails').fetchone()[0], 'sent')
            with patch.object(delivery, 'configuration', return_value={'ready': True}):
                with self.assertRaises(ValueError):
                    thank_you.send(self.conn, self.deal, 'edited@example.test', 'Edited', 'Again', self.fixture.tmp.name + '/t.db')
