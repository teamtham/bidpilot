import socket
import threading
import time
import unittest
from unittest.mock import patch

import delivery
import server


class PageIntroTests(unittest.TestCase):
    def test_email_only_lines_stay_off_the_page(self):
        text = ('Hi Mei,\n\nThanks for the brief. Two options below.\n\n'
                'Your proposal: https://x.up.railway.app/p/diPVP3nobgAaVkLKP_0kjuigIO-90fIX\n\nAlex')
        self.assertEqual(server._page_intro(text), 'Thanks for the brief. Two options below.')
        self.assertEqual(server._page_intro('Thanks Juniper Cafe.\n\nYour proposal: [proposal link] Alex'),
                         'Thanks Juniper Cafe.')
        self.assertEqual(server._page_intro('Here is the plan for your launch.'), 'Here is the plan for your launch.')


class SendSoonTests(unittest.TestCase):
    def test_slow_send_answers_sending_at_once(self):
        gate = threading.Event()
        with patch('delivery.deliver_once', side_effect=lambda conn, vid: gate.wait(5)), \
                patch('delivery.db.connect') as connect:
            connect.return_value.execute.return_value.fetchone.return_value = {'status': 'queued', 'error': None}
            started = time.monotonic()
            result = delivery.send_soon('x.db', 'v1', wait=0.2)
            self.assertLess(time.monotonic() - started, 1.5)
            self.assertEqual(result['status'], 'sending')
            gate.set()

    def test_unreachable_mail_server_is_a_safe_failure(self):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        smtp = delivery._REAL_SMTP(timeout=2)
        with self.assertRaises(OSError):
            delivery._connect_ipv4_first(smtp, '127.0.0.1', port)


if __name__ == '__main__':
    unittest.main()
