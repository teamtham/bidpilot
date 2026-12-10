"""Owner cleanup: remove named deals with everything tied to them, keep the rest."""
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

import dashboard_ops
import db
import seed_sample_deals as seed
import server
from deploy import seed_hosted_db

KEYS = ('deal_id', 'offer_id', 'version_id', 'reservation_id', 'evaluation_id', 'inquiry_id')


class RemoveDealsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="bidpilot-remove-"))
        self.path = self.tmp / "bidpilot.db"
        seed_hosted_db.seed(self.path)
        srv, _ = server.make_server(str(self.path), port=0)
        srv.server_close()
        self.conn = db.connect(self.path)
        for t in ('deals', 'offers'):
            self.conn.execute(f"UPDATE {t} SET source_id='hosted-orchard' WHERE source_id='SAMPLE-orchard'")
        self.conn.commit()
        seed.seed(self.conn)
        import instant_replies
        instant_replies._ensure(self.conn)
        self.conn.execute("INSERT INTO instant_replies (key, kind, answer_json, created_at) VALUES ('k','chat','{}',0)")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def cols(self, table):
        return [r[1] for r in self.conn.execute(f'PRAGMA table_info("{table}")')]

    def snapshot(self, deal_id):
        """Every row that points at this deal or its offers, versions, inquiries."""
        conn = self.conn
        ids = {'deal_id': {deal_id}}
        ids['offer_id'] = {r[0] for r in conn.execute('SELECT id FROM offers WHERE deal_id=?', (deal_id,))}
        ids['version_id'] = {r[0] for r in conn.execute('SELECT id FROM proposal_versions WHERE deal_id=?', (deal_id,))}
        ids['inquiry_id'] = {r[0] for r in conn.execute('SELECT id FROM inquiries WHERE deal_id=?', (deal_id,))}
        out = {}
        for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            for col, vals in ids.items():
                if col in self.cols(t) and vals:
                    q = ','.join('?' * len(vals))
                    out[(t, col)] = conn.execute(f'SELECT COUNT(*) FROM "{t}" WHERE "{col}" IN ({q})',
                                                 list(vals)).fetchone()[0]
        return out

    def test_remove_all_but_one(self):
        conn = self.conn
        brew = conn.execute("SELECT id FROM deals WHERE client='Brew & Co.'").fetchone()[0]
        before = self.snapshot(brew)
        self.assertTrue(conn.execute('SELECT COUNT(*) FROM inquiries WHERE deal_id=?', (brew,)).fetchone()[0])
        self.assertTrue(conn.execute("SELECT COUNT(*) FROM reservations WHERE status='active'").fetchone()[0])
        seeds = {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                 for t in ('seed_past_projects', 'seed_rate_card', 'calendar_settings', 'price_list_items',
                           'portfolio_assets', 'instant_replies', 'calendar_blocks')}
        drop = [r[0] for r in conn.execute('SELECT id FROM deals WHERE id<>?', (brew,))]
        self.assertGreater(len(drop), 5)
        with self.assertRaises(ValueError):
            dashboard_ops.remove_deals(conn, {'deal_ids': drop})            # no confirm
        with self.assertRaises(ValueError):
            dashboard_ops.remove_deals(conn, {'deal_ids': drop + ['nope'], 'confirm': 'REMOVE DEALS'})
        self.assertEqual(conn.execute('SELECT COUNT(*) FROM deals').fetchone()[0], len(drop) + 1)

        result = dashboard_ops.remove_deals(conn, {'deal_ids': drop, 'confirm': 'REMOVE DEALS'})
        self.assertEqual(result['counts']['deals'], len(drop))
        self.assertEqual([r[0] for r in conn.execute('SELECT id FROM deals')], [brew])
        self.assertEqual(self.snapshot(brew), before)               # kept deal untouched
        for t, n in seeds.items():
            self.assertEqual(conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0], n, t)
        # No orphans: nothing points at a removed deal, offer, version or reservation.
        live = {
            'deal_id': {brew},
            'offer_id': {r[0] for r in conn.execute('SELECT id FROM offers')},
            'version_id': {r[0] for r in conn.execute('SELECT id FROM proposal_versions')},
            'reservation_id': {r[0] for r in conn.execute('SELECT id FROM reservations')},
            'evaluation_id': {r[0] for r in conn.execute('SELECT id FROM evaluations')},
        }
        for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
            for col, ok in live.items():
                if col in self.cols(t) and t not in ('deals',):
                    bad = [r[0] for r in conn.execute(f'SELECT "{col}" FROM "{t}" WHERE "{col}" IS NOT NULL')
                           if r[0] not in ok and not (t in ('offers', 'proposal_versions') and col != 'deal_id')]
                    self.assertEqual(bad, [], f'{t}.{col}')
        self.assertEqual(conn.execute('SELECT COUNT(*) FROM reservations').fetchone()[0], 0)
        st = server.state(conn)
        self.assertEqual([d['client'] for d in st['deals']], ['Brew & Co.'])
        self.assertEqual(st['capacity']['jobs'], [])

    def test_backup_is_a_full_copy(self):
        data = dashboard_ops.backup_bytes(self.conn)
        copy = self.tmp / 'copy.db'
        copy.write_bytes(data)
        c = sqlite3.connect(copy)
        self.assertEqual(c.execute('SELECT COUNT(*) FROM deals').fetchone()[0],
                         self.conn.execute('SELECT COUNT(*) FROM deals').fetchone()[0])
        c.close()


if __name__ == "__main__":
    unittest.main()
