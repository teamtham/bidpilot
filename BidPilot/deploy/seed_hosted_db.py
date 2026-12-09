"""Create the hosted database from deploy/hosted_seed.sql.gz on first boot.

Does nothing when the database file already exists, so redeploys and restarts
never touch live data. The seed holds the studio's settings and past projects
plus the two demo deals (Orchard Fitness and Brew & Co.).
"""
import gzip
import json
import os
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def seed(db_path, seed_path=HERE / "hosted_seed.sql.gz"):
    db_path = Path(db_path)
    if db_path.exists() and db_path.stat().st_size > 0:
        print(f"Database already present at {db_path}, seed skipped", flush=True)
        return False
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = db_path.with_name(db_path.name + ".seeding")
    tmp.unlink(missing_ok=True)
    conn = sqlite3.connect(tmp)
    try:
        conn.executescript(gzip.decompress(Path(seed_path).read_bytes()).decode("utf-8"))
        # Uploaded reference files live next to the database; point the rows there.
        media = db_path.resolve().parent / (db_path.name + ".media")
        for asset_id, path in conn.execute("SELECT id, path FROM reference_assets").fetchall():
            conn.execute("UPDATE reference_assets SET path=? WHERE id=?",
                         (str(media / Path(path).name), asset_id))
        conn.commit()
    finally:
        conn.close()
    os.replace(tmp, db_path)
    print(f"Seeded {db_path} from {seed_path}", flush=True)
    return True


def reconcile(db_path, records_path=HERE / "drive_files.json"):
    """Run on every boot, after seeding.

    QwenWork Drive paths cannot be overwritten, and the portfolio was already
    uploaded from the Mac under the same content-addressed paths. Record those
    files so the hosted server reuses them instead of failing to re-upload.
    Then give briefs that failed before ever reaching QwenWork another try.
    """
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS qwenwork_drive_files (sha256 TEXT NOT NULL, drive_path TEXT NOT NULL,"
                     " file_id TEXT NOT NULL, uploaded_at REAL NOT NULL, PRIMARY KEY(sha256, drive_path))")
        added = 0
        # Once only: after that the owner may connect another account, whose
        # Drive starts empty (the connect page clears these records then).
        conn.execute("CREATE TABLE IF NOT EXISTS sample_seed_meta (key TEXT PRIMARY KEY, value TEXT)")
        if conn.execute("INSERT OR IGNORE INTO sample_seed_meta VALUES ('drive_records_v1','1')").rowcount:
            for row in json.loads(Path(records_path).read_text()):
                added += conn.execute("INSERT OR IGNORE INTO qwenwork_drive_files VALUES (?,?,?,?)",
                                      (row["sha256"], row["drive_path"], row["file_id"], row["uploaded_at"])).rowcount
        requeued = 0
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='qwenwork_work'").fetchone():
            requeued = conn.execute(
                "UPDATE qwenwork_work SET status='queued', due=0, error=NULL, finished_at=NULL, attempts=0"
                " WHERE kind IN ('brief','scoping') AND status='blocked' AND error='api_or_contract_failure'"
                " AND session_id IS NULL").rowcount
        conn.commit()
        print(f"Drive records added: {added}; briefs queued again: {requeued}", flush=True)
    finally:
        conn.close()


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else os.environ["BIDPILOT_DB"]
    seed(target)
    reconcile(target)
