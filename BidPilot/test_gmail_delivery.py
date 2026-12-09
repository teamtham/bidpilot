import base64
import io
import json
import os
import unittest
import urllib.error
from unittest.mock import Mock
from email.message import EmailMessage
from unittest.mock import patch

import delivery

ENV = {'BIDPILOT_GMAIL_CLIENT_ID': 'id', 'BIDPILOT_GMAIL_CLIENT_SECRET': 'secret',
       'BIDPILOT_GMAIL_REFRESH_TOKEN': 'refresh'}

class Response(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *args): self.close()

class GmailDeliveryTests(unittest.TestCase):
    def test_fallback_preserves_existing_greeting_and_signoff(self):
        conn = Mock()
        conn.execute.return_value.fetchone.return_value = None
        cases = [
            ('Hi,\n\nThanks Juniper Cafe.\n\nAlex', 'Hi,\n\nThanks Juniper Cafe.\n\nYour proposal: [proposal link]\n\nAlex'),
            ('Hi Mei,\n\nHere is your proposal.', 'Hi Mei,\n\nHere is your proposal.\n\nYour proposal: [proposal link]\n\nAlex'),
            ('Here is your proposal.\n\nAlex', 'Hi,\n\nHere is your proposal.\n\nYour proposal: [proposal link]\n\nAlex'),
            ('Here is your proposal.', 'Hi,\n\nHere is your proposal.\n\nYour proposal: [proposal link]\n\nAlex'),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                result = delivery.draft(conn, {'page_json': None, 'draft_body': source, 'deal_id': 'd', 'id': 'v'})
                self.assertEqual(result['body'], expected)

    def test_submits_encoded_message_with_refreshed_token(self):
        message = EmailMessage()
        message['From'], message['To'], message['Subject'] = 'me@example.com', 'you@example.com', 'Proposal'
        message.set_content('Private link')
        calls = []
        def open_request(req, **kwargs):
            calls.append(req)
            return Response(b'{"access_token":"access"}' if len(calls) == 1 else b'{"id":"gmail-id"}')
        with patch.dict(os.environ, ENV), patch('delivery.urllib.request.urlopen', side_effect=open_request):
            delivery._gmail_send(message)
        self.assertEqual(calls[1].get_header('Authorization'), 'Bearer access')
        self.assertEqual(base64.urlsafe_b64decode(json.loads(calls[1].data)['raw']), message.as_bytes())

    def test_token_failure_never_submits_message(self):
        with patch.dict(os.environ, ENV), patch('delivery.urllib.request.urlopen', side_effect=TimeoutError) as request:
            with self.assertRaises(delivery.MailRejected): delivery._gmail_send(EmailMessage())
            self.assertEqual(request.call_count, 1)

    def test_send_timeout_is_unknown_and_rejection_is_known(self):
        for failure, expected in [(TimeoutError(), TimeoutError),
                                  (urllib.error.HTTPError('url', 403, 'forbidden', {}, None), delivery.MailRejected),
                                  (urllib.error.HTTPError('url', 503, 'unavailable', {}, None), urllib.error.HTTPError)]:
            with self.subTest(error=expected), patch.dict(os.environ, ENV), patch('delivery.urllib.request.urlopen', side_effect=[Response(b'{"access_token":"access"}'), failure]):
                with self.assertRaises(expected): delivery._gmail_send(EmailMessage())

if __name__ == '__main__': unittest.main()
