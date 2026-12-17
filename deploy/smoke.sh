#!/usr/bin/env bash
# Ephemeral CI checkout only. Never use a live Compose project or certificate.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ! -e deploy/.env && ! -e .env ]] || exit 2
umask 077
export BIND_IP=127.0.0.1 HTTP_PORT=8080 HTTPS_PORT=8443
export FINORA_HOST=finora.invalid EMAIL_HOST=smtp.invalid DEFAULT_FROM_EMAIL=no-reply@finora.invalid
for name in DJANGO_SECRET_KEY POSTGRES_PASSWORD MIGRATOR_PASSWORD RUNTIME_PASSWORD REDIS_PASSWORD; do
  export "$name=$(openssl rand -hex 40)"
done
mkdir deploy/tls
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj "/CN=$FINORA_HOST" -addext "subjectAltName=DNS:$FINORA_HOST" \
  -keyout deploy/tls/privkey.pem -out deploy/tls/fullchain.pem 2>/dev/null
chmod 711 deploy/tls
chmod 644 deploy/tls/fullchain.pem
sudo chown 101:101 deploy/tls/privkey.pem
dc=(docker compose -p "finora_ci_$(openssl rand -hex 5)" -f compose.production.yaml)
"${dc[@]}" config -q
cleanup() {
  # Only service names and states. Never dump the environment, commands or logs.
  "${dc[@]}" ps -a --format 'table {{.Service}}\t{{.State}}\t{{.Health}}\t{{.ExitCode}}' || true
  "${dc[@]}" stop
}
trap cleanup EXIT
echo 'Building production images'
"${dc[@]}" build
echo 'Starting isolated stack'
"${dc[@]}" up -d --wait --wait-timeout 300
"${dc[@]}" exec -T proxy nginx -t
"${dc[@]}" exec -T schedule python manage.py worker schedule --health
"${dc[@]}" exec -T mail python manage.py worker mail --health
echo 'Testing HTTPS and private routes'
request() {
  curl --cacert deploy/tls/fullchain.pem -sS --noproxy '*' --resolve "$FINORA_HOST:8443:127.0.0.1" "https://$FINORA_HOST:8443$1" "${@:2}"
}
for route in /dashboard/reports /dashboard/goals /features /verify; do
  request "$route" -f | grep -q 'id="root"'
done
request /api/health/ -f | grep -q '"ok"'
request /api/ready/ -f | grep -q '"ready"'
request /static/admin/css/base.css -f -o /dev/null
test "$(request /api/auth/me/ -o /dev/null -w '%{http_code}')" = 403
test "$(request /admin/ -o /dev/null -w '%{http_code}')" = 403
echo 'Testing role grants, concurrent Redis throttling and networkless parsing'
"${dc[@]}" exec -T parser python -c 'import socket; assert {name for _, name in socket.if_nameindex()} == {"lo"}'
"${dc[@]}" exec -T api python manage.py shell -c '
from concurrent.futures import ThreadPoolExecutor
from accounts.throttles import consume
from banking.parser_service import isolated
from django.db import connection
with connection.cursor() as c:
    c.execute("SELECT has_schema_privilege(current_user, %s, %s), has_table_privilege(current_user, %s, %s)", ["public","CREATE","transactions_posting","DELETE"])
    assert c.fetchone() == (False,False)
with ThreadPoolExecutor(12) as pool:
    hits = list(pool.map(lambda _: consume("ci",5,60), range(40)))
    assert hits.count(0) == 5 and consume("independent",5,60) == 0
assert b"Sample" in isolated("csv",b"\"\"\nDate,Description,Amount\n01/01/2026,Sample,1")
'

