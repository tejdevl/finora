"""Run Django's deployment checks with throwaway settings, no connections."""
import os
from pathlib import Path
import secrets
import subprocess
import sys

import yaml

base = Path(__file__).resolve().parents[1]
env = dict(os.environ, DJANGO_SETTINGS_MODULE="config.production", DJANGO_DEBUG="false",
           DJANGO_SECRET_KEY=secrets.token_urlsafe(64), FINORA_HOST="finora.invalid",
           TRUSTED_PROXY="172.28.10.2", PGDATABASE="test_finora", PGHOST="db",
           PGUSER="runtime", PGPASSWORD=secrets.token_hex(24), REDIS_PASSWORD=secrets.token_hex(24),
           EMAIL_HOST="mail.invalid", DEFAULT_FROM_EMAIL="no-reply@finora.invalid")
subprocess.run([sys.executable, "manage.py", "check", "--deploy", "--fail-level", "WARNING"],
               cwd=base / "backend", env=env, check=True)


# Exercise production HTTP settings without touching a database or real credentials.
probe = """
import django
django.setup()
from django.test import Client
client = Client(enforce_csrf_checks=True, HTTP_HOST='finora.invalid', REMOTE_ADDR='172.28.10.2',
                HTTP_X_REAL_IP='192.0.2.8', HTTP_X_FORWARDED_PROTO='https')
r = client.get('/api/auth/csrf/')
assert r.status_code == 200 and r.cookies['csrftoken']['secure']
assert r.cookies['csrftoken']['httponly'] and 'no-store' in r['Cache-Control']
assert 'max-age=31536000' in r['Strict-Transport-Security']
assert "script-src 'self'" in r['Content-Security-Policy']
assert client.get('/api/health/', HTTP_HOST='bad.invalid').status_code == 400
assert client.get('/api/health/', REMOTE_ADDR='192.0.2.8').status_code == 403
assert client.get('/api/health/', HTTP_X_FORWARDED_PROTO='http').status_code == 301
assert client.post('/api/auth/login/', {}).status_code == 403
"""
subprocess.run([sys.executable, "-c", probe], cwd=base / "backend", env=env, check=True)

compose = yaml.safe_load((base / "compose.production.yaml").read_text())
services = compose["services"]
assert services["parser"]["network_mode"] == "none"
assert set(services["api"]["networks"]) == {"edge", "data"}
assert services["api"]["environment"]["PGUSER"] != services["migrate"]["environment"]["PGUSER"]
for name, service in services.items():
    assert service["user"] not in ("root", "0")
    assert ("ports" in service) == (name == "proxy")
    assert service["read_only"] and "ALL" in service["cap_drop"]
    assert all(path.startswith("/") for path in service["tmpfs"])
    if name != "migrate":
        assert "healthcheck" in service and service["restart"] == "unless-stopped"
assert len(yaml.safe_load((base / ".github/workflows/verify.yml").read_text())["jobs"]) == 3
print("Production request boundary and static deployment checks passed")
