# Finora · Phase 1

An MCA personal finance project. The landing page and dashboard show synthetic illustrations. Only the API status is live. No uploads, bank connections, login UI, transaction processing, forecasts or recommendations are enabled.

## Run this prepared Windows workspace

Start in the repository root. Skip any service already running. This machine uses an ignored local PostgreSQL 17 cluster on loopback port 55432. Its binaries and data are outside Git. The local administrator password is in .local/.env and the separate development role uses backend/.env.

~~~powershell
$ctl = ".local\node_modules\@embedded-postgres\windows-x64\native\bin\pg_ctl.exe"
& $ctl -D .local/data status
# If stopped
& $ctl -D .local/data -l .local/postgres.log -o "-p 55432 -h 127.0.0.1" start
Set-Location backend
.\.venv\Scripts\python manage.py runserver 127.0.0.1:8000
~~~

In another terminal from the root run the frontend commands below. To shut down the database after stopping Django, run `& $ctl -D .local/data stop` from the root with the same variable defined.

## Fresh checkout

Use Python 3.13, Node 22.12+ and PostgreSQL 17. From a PostgreSQL administrator session in psql create a development role and database. CREATEDB enables Django's temporary test database. Use a separate restricted role for deployment.

~~~sql
CREATE ROLE finora LOGIN CREATEDB;
\password finora
CREATE DATABASE finora OWNER finora;
~~~

~~~powershell
Set-Location backend
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(64))"
~~~

Put the generated key in DJANGO_SECRET_KEY and the role password in PGPASSWORD in backend/.env. Match PGPORT to your server (default 5432). Shell environment values win over the file.

~~~powershell
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py makemigrations --check
.\.venv\Scripts\python manage.py test
.\.venv\Scripts\python manage.py runserver 127.0.0.1:8000
~~~

### Frontend from the repository root

~~~powershell
Set-Location frontend
npm.cmd ci
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1
~~~

Open [Finora](http://127.0.0.1:5173/) or [Dashboard](http://127.0.0.1:5173/dashboard). Vite proxies /api/ to Django. [GET /api/health/](http://127.0.0.1:8000/api/health/) returns `{"status":"ok"}` for process liveness only.

## Architecture

- frontend/main.tsx contains React Router routes, shared navigation, theme and page components. Trend.tsx loads Recharts on demand. api.ts isolates HTTP calls. Theme preference alone is stored locally.
- backend/config owns settings and URL routing. Use slash-terminated JSON endpoints under /api/, snake_case keys, decimal strings and standard HTTP status codes. DRF requires authenticated sessions by default. Health is public. Keep CSRF protection for writes and allow only explicit CORS origins.
- accounts defines User, PrivateRecord and PrivateViewSet. banking contains the owner-linked display alias. transactions defines MoneyField. Remaining app packages reserve intelligence, analytics, budgets, goals, recurring, reports and notifications. Pandas, scikit-learn, pdfplumber and openpyxl are deferred until their workflows exist.
- Keep private files under backend/private outside static assets. No media route is mounted. Restrict filesystem access with OS permissions or Windows ACLs. Only synthetic data belongs in this development workspace.

## Financial invariants

Use Decimal with 18 digits and two decimal places for INR. Validate scale at input and avoid floats. Use aware timestamps and Asia/Kolkata calendar boundaries. Only posted, deduplicated actual transactions affect balances. Expected income is a forecast until matched to a posting. Budgets and earmarked savings are virtual allocations and never create spending. Exclude internal transfers from aggregate income and expenses. Keep currencies separate until a conversion policy exists.
