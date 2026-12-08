"""Hosted mode: one https address serves buyers and, with the token, the owner."""
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import server
from deploy import seed_hosted_db

PUBLIC = "https://bidpilot.example.com"
HOST = {"Host": "bidpilot.example.com"}


def fetch(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.headers
    except urllib.error.HTTPError as err:
        return err.code, err.headers


class HostedTests(unittest.TestCase):
    def serve(self, hosted):
        tmp = tempfile.mkdtemp(prefix="bidpilot-hosted-")
        srv, owner = server.make_server(str(Path(tmp) / "t.db"), port=0, public_origin=PUBLIC,
                                        hosted=hosted)
        self.srv = srv
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return f"http://127.0.0.1:{srv.server_address[1]}", owner

    def test_owner_link_works_on_public_host_only_when_hosted(self):
        base, owner = self.serve(hosted=True)
        status, headers = fetch(f"{base}/?owner={owner}", HOST)
        self.assertEqual(status, 200)
        self.assertIn("Secure", headers.get("Set-Cookie"))
        self.assertEqual(fetch(f"{base}/", HOST)[0], 403)
        self.assertEqual(fetch(f"{base}/?owner=wrong-token-wrong-token-wrong-token", HOST)[0], 403)
        base, owner = self.serve(hosted=False)
        self.assertEqual(fetch(f"{base}/?owner={owner}", HOST)[0], 403)

    def test_qwenwork_sign_in_by_pasting_the_returned_address(self):
        base, owner = self.serve(hosted=True)
        api = self.srv.qwenwork_api
        api.start_login = lambda: "https://qwenwork.example/auth?state=abc"
        seen = []
        api.finish_login = lambda query: seen.append(query)
        req = urllib.request.Request(f"{base}/qwenwork/connect?owner={owner}", headers=HOST)
        with urllib.request.urlopen(req, timeout=10) as resp:
            page = resp.read().decode()
        self.assertIn("https://qwenwork.example/auth?state=abc", page)
        self.assertIn("Paste it here", page)
        pasted = urllib.parse.quote("https://geek-twisty-fade.ngrok-free.dev/qwenwork/callback?code=C1&state=S1")
        self.assertEqual(fetch(f"{base}/qwenwork/finish?owner={owner}&pasted={pasted}", HOST)[0], 200)
        self.assertEqual(seen, [{"code": ["C1"], "state": ["S1"]}])
        self.assertEqual(fetch(f"{base}/qwenwork/finish?pasted={pasted}", HOST)[0], 403)
        conn = sqlite3.connect(self.srv.db_path)
        conn.execute("INSERT INTO qwenwork_drive_files VALUES ('a','/bidpilot/x','f',0)")
        conn.commit()
        fetch(f"{base}/qwenwork/finish?owner={owner}&pasted={pasted}", HOST)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM qwenwork_drive_files").fetchone()[0], 1)
        fetch(f"{base}/qwenwork/finish?owner={owner}&pasted={pasted}&other_account=1", HOST)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM qwenwork_drive_files").fetchone()[0], 0)
        conn.close()

    def test_seed_creates_once_and_never_overwrites(self):
        db = Path(tempfile.mkdtemp()) / "data" / "bidpilot.db"
        self.assertTrue(seed_hosted_db.seed(db))
        with sqlite3.connect(db) as conn:
            clients = sorted(r[0] for r in conn.execute("SELECT client FROM deals"))
            paths = [r[0] for r in conn.execute("SELECT path FROM reference_assets")]
        self.assertEqual(clients, ["Brew & Co.", "Orchard Fitness"])
        self.assertTrue(all(p.startswith(str(db.parent)) for p in paths))
        self.assertFalse(seed_hosted_db.seed(db))


if __name__ == "__main__":
    unittest.main()
