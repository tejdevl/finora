#!/usr/bin/env bash
# Ephemeral CI checkout only. Never use a live Compose project or certificate.
set -euo pipefail
umask 077
export FINORA_HOST=finora.invalid EMAIL_HOST=smtp.invalid DEFAULT_FROM_EMAIL=no-reply@finora.invalid
for name in DJANGO_SECRET_KEY POSTGRES_PASSWORD MIGRATOR_PASSWORD RUNTIME_PASSWORD REDIS_PASSWORD; do
  export "$name=$(openssl rand -hex 40)"
done
mkdir deploy/tls
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj "/CN=$FINORA_HOST" -addext "subjectAltName=DNS:$FINORA_HOST" \
  -keyout deploy/tls/privkey.pem -out deploy/tls/fullchain.pem 2>/dev/null
sudo chown -R 101:101 deploy/tls
dc=(docker compose -p "finora_ci_$(openssl rand -hex 5)" -f compose.production.yaml)
"${dc[@]}" config -q
trap '"${dc[@]}" stop' EXIT
"${dc[@]}" up --build -d --wait --wait-timeout 300
"${dc[@]}" exec -T proxy nginx -t
request() {
  curl -ksS --noproxy '*' --resolve "$FINORA_HOST:8443:127.0.0.1" "https://$FINORA_HOST:8443$1" "${@:2}"
}
request /dashboard/reports -f | grep -q 'id="root"'
request /api/health/ -f | grep -q '"ok"'
request /api/ready/ -f | grep -q '"ready"'
request /static/admin/css/base.css -f -o /dev/null
test "$(request /api/auth/me/ -o /dev/null -w '%{http_code}')" = 403
test "$(request /admin/ -o /dev/null -w '%{http_code}')" = 403
"${dc[@]}" exec -T api python manage.py shell -c '
from accounts.throttles import consume
from banking.parser_service import isolated
from django.db import connection
with connection.cursor() as c:
    c.execute("SELECT has_schema_privilege(current_user, %s, %s), has_table_privilege(current_user, %s, %s)", ["public","CREATE","transactions_posting","DELETE"])
    assert c.fetchone() == (False,False)
assert not consume("ci",1,60) and consume("ci",1,60)
assert b"Sample" in isolated("csv",b"\"\"\nDate,Description,Amount\n01/01/2026,Sample,1")
'

