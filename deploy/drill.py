"""Use only a dedicated synthetic Django test database."""
from pathlib import Path
import os
import re
import secrets
import tempfile
import psycopg
from cryptography.exceptions import InvalidTag
from backup import backup, restore

source = os.environ['PGDATABASE']
if not re.fullmatch("test_finora_[a-z0-9_]+", source) or os.environ["PGHOST"] != "127.0.0.1":
    raise RuntimeError("Expected synthetic test source")
os.environ["BACKUP_KEY"] = secrets.token_hex(32)
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "synthetic.enc"
    backup(path)
    try:
        backup(path)
        raise AssertionError("Overwrite allowed")
    except FileExistsError:
        pass
    target = restore(path)
    assert target != source
    for table in ("accounts_user", "django_migrations", "transactions_posting"):
        def count(db):
            with psycopg.connect(dbname=db) as conn:
                return conn.execute("SELECT count(*) FROM " + table).fetchone()
        assert count(source) == count(target)
    bad = Path(folder) / "bad.enc"
    bad.write_bytes(path.read_bytes()[:-1])
    try:
        restore(bad)
        raise AssertionError("Truncation accepted")
    except InvalidTag:
        pass
    print("Recovery, count comparison, overwrite and authentication checks passed:", target)

