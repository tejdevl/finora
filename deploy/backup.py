"""Encrypted PostgreSQL custom archives. Restore only into a new local drill DB."""
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

import psycopg
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC = b"Finora-1"
MAX = 512 << 20


def cipher():
    key = bytes.fromhex(os.environ["BACKUP_KEY"])
    if len(key) != 32:
        raise ValueError("Use a 256-bit backup key")
    return AESGCM(key)


def run(tool, *args, body=None):
    env = {k: v for k, v in os.environ.items() if k in (
        "PGUSER", "PGPASSWORD", "PGHOST", "PGPORT", "PGSSLMODE", "PGSSLROOTCERT",
        "SYSTEMROOT", "SystemRoot", "PATH", "Path", "TEMP", "TMP")}
    with subprocess.Popen([tool, *args], env=env, stdin=subprocess.PIPE if body else subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL if body else subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process:
        if body:
            process.communicate(body)
        else:
            payload = process.stdout.read(MAX+1)
            if len(payload) > MAX:
                process.kill()
                raise ValueError("Archive exceeds 512 MiB")
        if process.wait():
            raise RuntimeError("PostgreSQL utility failed")
        return None if body else payload


def backup(path):
    source = os.environ["PGDATABASE"]
    if not re.fullmatch("[a-zA-Z0-9_]+", source):
        raise ValueError("Invalid source name")
    nonce = secrets.token_bytes(12)
    payload = run("pg_dump", "-Fc", "--no-owner", "--no-acl", "-d", source)
    sealed = cipher().encrypt(nonce, payload, MAGIC)
    with open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as out:
        out.write(MAGIC + nonce + sealed)


def restore(path):
    if os.environ.get("PGHOST") != "127.0.0.1" or os.getenv("PGSERVICE") or os.getenv("PGHOSTADDR"):
        raise ValueError("Use an isolated loopback PostgreSQL instance")
    if path.stat().st_size > MAX+36:
        raise ValueError("Archive too large")
    blob = path.read_bytes()
    if not blob.startswith(MAGIC):
        raise ValueError("Invalid archive")
    payload = cipher().decrypt(blob[8:20], blob[20:], MAGIC)
    name = "restore_finora_" + secrets.token_hex(12)
    with psycopg.connect(dbname="postgres", autocommit=True) as conn:
        conn.execute("CREATE DATABASE " + name + " TEMPLATE template0")
    run("pg_restore", "--exit-on-error", "--single-transaction", "--no-owner", "--no-acl",
        "-d", name, body=payload)
    with psycopg.connect(dbname=name) as conn:
        conn.execute("SELECT 1 FROM django_migrations LIMIT 1")
        conn.execute("SELECT email_verified FROM accounts_user LIMIT 0")
    return name


if __name__ == "__main__":
    try:
        action, filename = sys.argv[1:]
        print({"backup": backup, "restore": restore}[action](Path(filename)) or "Encrypted archive created")
    except Exception:
        sys.exit("Backup or drill failed. Check key, target, limits and PostgreSQL permissions privately.")

