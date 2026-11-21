"""Run on a read-only IES source. All upgrades use a disposable online backup."""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


def fingerprints(db, columns):
    result = {}
    for table, fields in columns.items():
        quoted = ", ".join('"' + f.replace('"','""') + '"' for f in fields)
        name = '"' + table.replace('"','""') + '"'
        digest = hashlib.sha256()
        for row in db.execute(f"SELECT {quoted} FROM {name} ORDER BY {quoted}"):
            digest.update(repr(row).encode() + b"\n")
        result[table] = digest.digest()
    return result


def rehearse(source):
    with tempfile.TemporaryDirectory() as scratch:
        target = Path(scratch) / "rehearsal.db"
        with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro",uri=True)) as original:
            with closing(sqlite3.connect(target)) as copy:
                original.backup(copy)
                columns = {t: [r[1] for r in copy.execute("SELECT * FROM pragma_table_info(?)",(t,))]
                           for t, in copy.execute("SELECT name FROM sqlite_master WHERE type='table'")
                           if t not in ("company_sequences","alembic_version") and not t.startswith("sqlite_")}
                before = fingerprints(copy, columns)
        env = dict(os.environ, OVELAH_ENV="development", DATABASE_URL="sqlite:///"+target.as_posix())
        for _ in range(2):
            subprocess.run([sys.executable,"create_database.py"], cwd=Path(__file__).resolve().parents[1],
                           env=env,check=True)
        with closing(sqlite3.connect(target)) as copy:
            if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Restored database failed SQLite integrity checks")
            if before != fingerprints(copy, columns):
                raise ValueError("Original row values differ after upgrade")
            for table in columns.keys()-{"companies"}:
                if copy.execute(f'SELECT 1 FROM "{table}" WHERE company_id IS NOT 1 LIMIT 1').fetchone():
                    raise ValueError(f"Unexpected owner in {table}")
    print("Verified business records, IES ownership and repeated upgrade on a temporary copy.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    rehearse(parser.parse_args().source)
