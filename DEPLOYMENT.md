# Finora operations · Phase 11

## Release gate

The checked-in stack binds to loopback. It does not publish Finora. Use a dedicated Linux host, current Docker Engine with Compose v2 supporting additional build contexts, PostgreSQL 17 clients, a dedicated DNS name and a certificate for that name. Run the container workflow on a clean runner and review dependency findings before release. Do not connect production data or open a public listener without approval. The Windows test environment has no Docker engine.

### Configuration

Use a fresh, restricted shell. From the root copy deploy/.env.example to deploy/.env only if absent. Restrict the file to the operator (0600). Prefer injecting secrets at runtime from an operator-controlled store. Docker administrators can inspect environment variables. Never print resolved Compose configuration, upload the file or commit keys. Use independent random values, for example 40 random bytes encoded as hex per secret.

- FINORA_HOST is a lowercase DNS hostname without port or scheme. BIND_IP defaults to 127.0.0.1. HTTP_PORT and HTTPS_PORT default to 8080 and 8443 for isolated probes. Redirects and mail links use canonical HTTPS port 443. For a full local rehearsal on a dedicated host use 80 and 443 on loopback and resolve the test name locally.
- DJANGO_SECRET_KEY signs sessions, JWTs and previews. Rotating it invalidates those credentials and pending links. REDIS_PASSWORD must be URL-safe. POSTGRES_PASSWORD is for initial cluster administration. MIGRATOR_PASSWORD and RUNTIME_PASSWORD are separate. Changing environment values alone does not rotate initialized database passwords. Coordinate role changes and application restarts in maintenance.
- EMAIL_HOST, EMAIL_PORT (587), EMAIL_HOST_USER, EMAIL_HOST_PASSWORD and DEFAULT_FROM_EMAIL configure STARTTLS delivery. Only the mail worker receives SMTP credentials. Use an isolated test SMTP sink for rehearsals. The CI smoke job uses an invalid mail domain and sends no messages.
- ADMIN_CIDR should be one private VPN or management CIDR. Default is loopback only. Do not allow the public internet. Require MFA through the management network. Django does not provide a second factor here.
- Place fullchain.pem and privkey.pem under deploy/tls, readable by proxy UID 101 only for the key. Renew outside the image and reload Nginx. The host must be HTTPS-only including all subdomains before enabling this HSTS policy. The preload header does not enroll a domain.
- The proxy overwrites client IP and scheme. The app accepts requests only from its fixed edge IP 172.28.10.2. Change the Compose subnet and TRUSTED_PROXY together on conflicts. Never publish Gunicorn directly or put another forwarding hop in front without reviewing IP trust. See [Django proxy guidance](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-proxy-ssl-header).
- CSP permits self-hosted scripts, local fonts, inline styles for charts and data images for avatars. No script exceptions for third parties. Nginx disables access logs. Application exceptions are deliberately suppressed in production logs. Monitor status codes, service health and job pulses separately. Never log requests, headers, query strings, mail, previews, statement rows or error payloads.

### Build and start

Run in a fresh dedicated Compose project. Inspect existing volumes first. Never mount the Windows development cluster or reuse an unrelated database. Run from the root in Bash.

```bash
dc() { docker compose --env-file deploy/.env -f compose.production.yaml "$@"; }
dc config -q
dc build
dc up -d --wait --wait-timeout 300
dc ps
dc exec proxy nginx -t
dc exec api python manage.py check --deploy --fail-level WARNING
dc exec api python manage.py migrate --check
dc exec schedule python manage.py worker schedule --health
dc exec mail python manage.py worker mail --health
```

The official PostgreSQL image runs deploy/roles.sql only on first initialization. finora_migrate owns schema objects. The one-shot migration job applies migrations and restrict_runtime before API and workers start. finora_api receives table DML and sequence usage with additional restrictions on roles, immutable statements, postings, audit events and migration history. The runtime can still access multiple owners. Application ownership checks remain essential. Use a separate reviewed DBA transition for existing production clusters. Do not rerun bootstrap against them.

For upgrades first verify an encrypted backup and recovery drill. Stop writers and review the migration plan using the migration service with its command overridden. Rebuild and rerun the migration service before restarting all services. On failure keep traffic stopped. Review schema compatibility before rolling application images back. Never discard volumes or reverse migrations automatically.

Check the certificate, SPA deep links, /api/health/ for liveness and /api/ready/ for PostgreSQL and Redis. Test admin denial from outside the allowlist. Test mail, registration, reset, session rotation and synthetic imports with staging credentials only. Monitor TLS expiry, failed jobs, queue age, unhealthy containers and disk space. Restart policies handle process exits, not unhealthy-but-running containers. Database and Redis volumes require encrypted host storage. Only the proxy publishes ports. The parser runs networkless on a Unix socket with no application credentials. It uses an isolated child per upload with a 20-second timeout, process limits and bounded output. The service is not a VM sandbox.

### Operators and jobs

Provision staff using the migration role through a private operator terminal. Use interactive createsuperuser with a unique username, email and long password. Store recovery credentials securely. Bootstrap a second independent administrator. For delegated staff use a reviewed management shell with is_staff and only accounts.view_user for inspection, accounts.change_user for activation, suspension and revocation, or accounts.view_securityevent for audit review. Never grant general group or permission management. Admin lists numeric IDs and states. Actions affect all selected rows, including select-all. No delete, role edit, financial or password forms are exposed. Suspending the last active staff superuser is blocked through these actions. Direct DBA or shell changes bypass the guard. Staff should change passwords via the verified application flow.

The schedule worker checks notifications hourly and expired JWT/session rows daily. The mail worker polls every five seconds and retries failed deliveries up to six attempts with exponential delays. PostgreSQL advisory locks require direct connections, not transaction pooling. JobPulse tracks last success and failures. Investigate sustained failure and clear the cause before retrying. The outbox holds owner IDs, a keyed fingerprint and timing data. Tasks expire after 30 minutes and stale rows are cleaned daily. Delivery is at least once in a crash window after SMTP acceptance. There is no exactly-once guarantee. Run manage.py worker mail --once or manage.py worker schedule --once for a guarded pass. Avoid parallel manual check_notifications cron jobs.

### Backup and isolated recovery

Use the backend virtual environment, matching pg_dump and pg_restore on PATH and a dedicated trusted operator host. Provide PGHOST, PGPORT, PGUSER, PGPASSWORD and PGDATABASE through a private environment. Use a read-capable backup role on the private network. Use verified TLS for remote PostgreSQL or a protected local tunnel. Set BACKUP_KEY to an independent 32-byte key encoded as 64 hexadecimal characters. Escrow it separately from archives. Never put secrets on the command line.

```bash
umask 077
python deploy/backup.py backup /protected/unique-date.enc
```

Schedule nightly and before upgrades. Monitor exit status, keep versioned encrypted copies off-host and test recovery regularly. The utility buffers the compressed dump in memory up to 512 MiB, encrypts with AES-256-GCM and refuses an existing filename. It covers one database without roles, TLS keys or environment files. Back those up separately. For larger databases use a reviewed streaming backup system.

In a separate network-isolated recovery environment point PGHOST at 127.0.0.1 on a disposable PostgreSQL cluster with a dedicated non-superuser CREATEDB role. Do not run application workers there. Supply the archived key securely. Run only on trusted archives because [PostgreSQL restore can execute database code](https://www.postgresql.org/docs/17/app-pgrestore.html).

```bash
python deploy/backup.py restore /protected/unique-date.enc
```

The tool authenticates the entire archive before creating a randomly named restore_finora_ database from template0. It never targets a supplied database name. Verify migrations, controlled counts and invariants before planning any separately approved cutover. Restore does not recreate production grants. Keep failed drill databases isolated for review. deploy/drill.py automates a round trip on a synthetic test_finora_ source only. No script drops a database.

