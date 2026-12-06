"""Create the hosted database from deploy/hosted_seed.sql.gz on first boot.

Does nothing when the database file already exists, so redeploys and restarts
never touch live data. The seed holds the studio's settings and past projects
plus the two demo deals (Orchard Fitness and Brew & Co.).
"""
import gzip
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


if __name__ == "__main__":
    seed(sys.argv[1] if len(sys.argv) > 1 else os.environ["BIDPILOT_DB"])
