# Finora · Phase 11

Personal finance workspace with email sign-in, a private profile and optional financial onboarding. [Register](http://127.0.0.1:5173/register) or [sign in](http://127.0.0.1:5173/login). The public landing page is illustrative. Authenticated dashboards have no invented balances. Import and review synthetic statements in [Banking](http://127.0.0.1:5173/dashboard/banking). Open [Income Analysis](http://127.0.0.1:5173/dashboard/income) or [Categories](http://127.0.0.1:5173/dashboard/categories) to review posted transactions.

See [API.md](API.md) for session rotation, request formats, onboarding fields and rate limits.

## Phase 11 · Security and production

Review [the deployment runbook](DEPLOYMENT.md) before using the [production stack](compose.production.yaml). Local ports and Phase 10 design remain unchanged. Install backend/requirements-test.txt into the existing virtual environment and run manage.py migrate before restarting the local server. The two new migrations add verification and session fields, mail tasks, job status and security events. Existing accounts retain access. Development registration keeps immediate login unless VERIFY_EMAIL=true. Use the private development outbox for local verification. Production requires verification for new registrations, STARTTLS mail, Redis and a trusted TLS proxy.

For an isolated backend run from the repository root in PowerShell use a new test database name. Do not point a test run at a database holding user records. Keep this name for the subsequent isolated browser server in place of test_finora.

```powershell
$env:FINORA_TEST_DB = "test_finora_" + [guid]::NewGuid().ToString("N")
.\backend\.venv\Scripts\python deploy/check.py
Set-Location backend
.\.venv\Scripts\python manage.py test --keepdb
```

Phase 11 verification passed 88 tests on PostgreSQL, system and migration checks, deployment checks with synthetic settings, TypeScript, production build and the three Phase 10 Chrome suites. The security suite uses an in-process Redis emulator for concurrent Lua tests. Native PostgreSQL encrypted restore checks passed. See [Phase 11.1 release verification](DEPLOYMENT.md#phase-111-release-verification--17-december-2026) for the subsequent native service tests and outstanding container gates. The GitHub workflow includes a disposable container smoke test and dependency checks.

## Phase 10 · Interface and browser verification

Open the [dashboard](http://127.0.0.1:5173/dashboard). The sidebar collapses on desktop. At 1000 px and below, open the navigation drawer with the menu button and press Escape to dismiss it. The first keyboard link skips to the workspace. The profile, theme and alert controls remain in the header. Sidebar state lasts while the dashboard is mounted. Theme preferences use the existing account settings.

The current Kolkata month uses the Income Analysis summary and category comparison. No recorded activity produces an invitation to import a statement or review income. Missing coverage can understate spending. Review the warnings before relying on any chart. Open Income Analysis for account and month filters. The budget, goals and reminders panels retain their separate data sources. The overview reads on entry and does not live-sync financial changes from other tabs.

The original mark and local Manrope font remain in use. Shared tokens and workspace layouts live in frontend/premium.css. frontend/finish.tsx draws fine lines and manages decorative reflections. Touch, hidden pages and reduced motion disable pointer effects. No new dependencies or backend changes are required.

### Isolated Chrome tests on Windows

Use this procedure for all three suites. Run backend checks first with the normal development configuration. The retained Django test database must be reserved for synthetic tests. Keep the test server stopped while running Django tests. Never point it at an existing user database.

```powershell
Set-Location backend
.\.venv\Scripts\python manage.py check --database default
.\.venv\Scripts\python manage.py makemigrations --check --dry-run
.\.venv\Scripts\python manage.py migrate --check
.\.venv\Scripts\python manage.py test --keepdb
```

With the prepared project's test_finora on PostgreSQL port 55432, start a separate Django process from backend in a dedicated terminal. Keep these variables local to that shell.

```powershell
$env:PGDATABASE = "test_finora"
$env:CORS_ALLOWED_ORIGINS = "http://127.0.0.1:5174"
.\.venv\Scripts\python manage.py runserver 127.0.0.1:8010 --noreload
```

From frontend in another terminal, start a second Vite proxy. This leaves the normal 5173 and 8001 services in place.

```powershell
node --input-type=module -e "import {createServer} from 'vite';const server=await createServer({server:{port:5174,host:'127.0.0.1',proxy:{'/api/':'http://127.0.0.1:8010'}}});await server.listen();server.printUrls()"
```

Run these commands from frontend in a third terminal with Chrome installed. The environment flag selects 5174 for both original suites. Without it they target 5173. The design suite always uses 5174. Use a fresh browser context and random synthetic accounts. Test records remain in test_finora after browser runs. Stop the isolated servers with Ctrl+C when finished.

```powershell
$env:FINORA_ISOLATED = "1"
npm.cmd run build
npm.cmd run test:navigation
npm.cmd run test:banking
npm.cmd run test:design
```

The design suite checks 23 routes including historical aliases at 1440, 1280, 768, 375 and 320 px in both themes. It checks page overflow, keyboard collapse and drawer dismissal, motion preferences, primary text and field contrast tokens, and a synthetic monthly receipt. It writes representative screenshots under ignored .local/phase10. These checks do not constitute a complete accessibility audit or physical-device coverage.

Phase 10 verification passed all 78 PostgreSQL tests with --keepdb, the Django system and migration checks, TypeScript, the Vite production build and all three Chrome suites. The route matrix found no horizontal page overflow in 230 combinations. Browser fixtures used the separate test database.

## Phase 5.1 · Features and navigation

Open [Features](http://127.0.0.1:5173/features) from the main navigation or either Features link on the homepage. All eleven available tools use static, illustrative previews. Get Started opens registration with the existing redirect for signed-in users. Dashboard requires a session. The account shortcut opens Profile when signed in and shows the current account page during setup or account management.

React Router handles browser history. Page changes reset scroll to the top, including Back and Forward. Motion respects the reduced-motion setting. On deployment serve index.html for client routes including /features and /dashboard/* while keeping /api/ routed to Django. No new dependencies or migrations are needed.

With the local servers and Chrome running, use the commands below from frontend. The navigation test checks direct loading, active links, history, signed-out redirects and both themes at 1280, 768, 375 and 320 px. The banking test also covers authenticated navigation and session restoration on a direct dashboard reload. It creates synthetic development data. Repeated reloads across suites share the development refresh throttle of 15 requests per minute per IP. If limited, wait for the window to expire before rerunning.

~~~powershell
npm.cmd run build
npm.cmd run test:navigation
npm.cmd run test:banking
~~~

## Run this prepared Windows workspace

Start in the repository root. Skip any service already running. This machine uses an ignored local PostgreSQL 17 cluster on loopback port 55432. Its binaries and data are outside Git. The local administrator password is in .local/.env and the separate development role uses backend/.env.

~~~powershell
$ctl = ".local\node_modules\@embedded-postgres\windows-x64\native\bin\pg_ctl.exe"
& $ctl -D .local/data status
# If stopped
& $ctl -D .local/data -l .local/postgres.log -o "-p 55432 -h 127.0.0.1" start
Set-Location backend
.\.venv\Scripts\python manage.py runserver 127.0.0.1:8001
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
.\.venv\Scripts\python -m pip install -r requirements-test.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(64))"
~~~

Put the generated key in DJANGO_SECRET_KEY and the role password in PGPASSWORD in backend/.env. The supplied example uses 55432. Match PGPORT to your server. Shell environment values win over the file.

~~~powershell
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py makemigrations --check
.\.venv\Scripts\python manage.py test --keepdb
.\.venv\Scripts\python manage.py runserver 127.0.0.1:8001
~~~

### Frontend from the repository root

~~~powershell
Set-Location frontend
npm.cmd ci
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1
~~~

Open [Finora](http://127.0.0.1:5173/) or [Dashboard](http://127.0.0.1:5173/dashboard). Vite proxies /api/ to Django. [GET /api/health/](http://127.0.0.1:8001/api/health/) returns `{"status":"ok"}` for process liveness only.

## Authentication setup

Install updated requirements and run migrate even on a Phase 1 checkout. Use port 8001. The old port 8000 process may still serve Phase 1. For loopback HTTP only set SECURE_COOKIES=false in backend/.env. Keep DJANGO_DEBUG=false. Use 127.0.0.1 throughout.

Development reset mail is written to ignored backend/private/outbox/*.eml. Open the latest message locally and follow its link. Treat the directory as sensitive and restrict its Windows ACL. Never commit or share messages. To use SMTP, set EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend and configure EMAIL_HOST, EMAIL_PORT (587 for STARTTLS), EMAIL_HOST_USER, EMAIL_HOST_PASSWORD and DEFAULT_FROM_EMAIL. Set FRONTEND_URL to the trusted frontend origin without a trailing slash.

For deployment require HTTPS, SECURE_COOKIES=true, a random secret, explicit hosts and origins, same-origin API routing and SPA fallback. Replace the development background mail thread with a monitored durable queue. See API.md for throttle limitations. Registration does not verify mailbox ownership. Use only synthetic accounts in this development project.

## Architecture

- frontend/main.tsx contains React Router routes, shared navigation, theme and page components. account.tsx owns the protected forms and session provider. The Phase 1 chart is unused. api.ts isolates HTTP calls. Theme preference alone is stored locally.
- backend/config owns settings and URL routing. Use slash-terminated JSON endpoints under /api/, snake_case keys, decimal strings and standard HTTP status codes. DRF defaults to JWT authentication backed by revocable database sessions. Health is public. Keep CSRF protection for writes and allow only explicit CORS origins.
- accounts defines User, PrivateRecord and PrivateViewSet. banking owns accounts, imports, the parser worker and review rules. transactions defines MoneyField and signed postings. intelligence owns private decisions, rules, receipts and monthly reports. budgets owns virtual spending limits, monthly overrides and suggestion dismissals. goals owns virtual savings and dated allocations. recurring owns schedules, review decisions and payment matches. reports assembles read-only reports and private downloads. notifications owns the private inbox, preferences, event keys and scheduled checks. The analytics package remains reserved. Machine learning remains deferred.
- Keep private files under backend/private outside static assets. No media route is mounted. Restrict filesystem access with OS permissions or Windows ACLs. Only synthetic data belongs in this development workspace.

## Financial invariants

Use Decimal with 18 digits and two decimal places for INR. Validate scale at input and avoid floats. Use aware timestamps and Asia/Kolkata calendar boundaries. Only posted, deduplicated actual transactions affect balances. Expected income is a forecast until matched to a posting. Budgets and earmarked savings are virtual allocations and never create spending. Exclude internal transfers from aggregate income and expenses. Keep currencies separate until a conversion policy exists.

## Phase 3 upgrade and verification

From backend run the following commands. ReportLab is required at runtime for report downloads and used in synthetic PDF tests. The runtime lock is requirements.txt.

~~~powershell
.\.venv\Scripts\python -m pip install -r requirements-test.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py check --database default
.\.venv\Scripts\python manage.py makemigrations --check --dry-run
.\.venv\Scripts\python manage.py test --keepdb
~~~

Restart Django after upgrading. In frontend run npm.cmd ci and npm.cmd run build. With both servers running and Chrome installed, run npm.cmd run test:banking. This creates a random synthetic user and private sample postings in the local development database and signs out. Use a dedicated development database. Django tests use a separate test database.

### Import workflow

1. Create a savings, current or other account. Enter a bank name and alias, optionally the last four digits. Check the destination before upload. Finora does not verify the account number with a bank.
2. Drop a synthetic statement on Import statement. Confirm the header and column mapping. Supply missing opening or closing balances if known. Select newest first for reverse order. Dates use the Indian calendar day with ISO or day-first dates.
3. Review signs, dates, references and running balances. Fix ambiguous rows or exclude them. Retain genuine repeats individually. Choose Skip for existing postings to preserve reconciliation. An exclusion interrupts that chain. Recheck edits before confirming. Review warnings explicitly. Zero comparisons means balances are unverified.
4. Confirmation writes a private audit record and postings in one transaction. History lists confirmed imports. Transactions displays the most recent 100 postings. Byte-identical reuploads to the same account cannot add excluded rows later. There is no undo or editing of confirmed postings in this phase.

### Supported inputs and limits

- UTF-8 CSV including BOM, quoted fields, Indian grouping, multiline descriptions and common comma, tab, semicolon or pipe delimiters. Single values-only XLSX sheet. Store references and long numbers as text to preserve zeros and precision. Formulas and error cells are rejected.
- Text PDFs with ruled transaction tables or pipe-separated rows, including password-protected exports supported by pdfminer. Scanned and blank pages fail with guidance. There is no OCR. Borderless or unusual layouts can fail or omit content outside detected tables. Compare with the original and use CSV when uncertain.
- Synthetic tests cover selected header aliases for SBI, HDFC, ICICI, Axis, Kotak and Canara. These do not establish compatibility with every bank export. Generic mapping supports other headers. Use one account, consistent columns and INR amounts per file.
- Up to 2 MiB per file, 40 PDF pages, 1,100 extracted rows, 32 columns, 2,000 characters per cell, 350,000 serialized table characters and 1,000 review rows. XLSX limits include 150 archive members, 12 MiB uncompressed and 180× expansion per entry.
- Processing uses private memory, a 20-second timeout, worker memory limits and two worker slots per Django process. File bytes and passwords are discarded after processing. Signed previews contain sensitive data and expire after 30 minutes. Leaving the page discards the in-memory review. Confirmed imports retain the file digest, extracted table from the header onward, mapping, corrections, decisions and checks in PostgreSQL. Protect the database and backups. Set deployment request limits, shared throttling, worker isolation, encryption and retention policies before handling sensitive material.

## Phase 4 · Income and categories

Use the same servers and dependencies. Run the upgrade commands above including migrate, then restart Django. The additive intelligence migration creates Decision, Rule and Income. No posting backfill is necessary. The Chrome smoke test now includes salary review, external income, bank filters, category rules and reanalysis.

- Choose a calendar month and account in Income Analysis. All accounts includes external receipts. Single-account totals include only postings and receipts linked to that account. Expected profile amounts never appear in these totals. Dates are Asia/Kolkata calendar dates.
- Salary is optional. Confirm a suggested deposit, reject it, select another credit or enter an external payment manually. One salary is allowed per user per month. Edit or remove it explicitly to change it. Reject hides the suggestion and leaves its original category visible. A salary label alone contributes zero income.
- Record freelance, business, rental, interest, gift or other income manually or link a deposit. Linked amounts and dates come from the posting. A link replaces any automatic income contribution. Removing a link restores ordinary classification. External entries never create postings or affect bank balances.
- A matching date and amount blocks duplicate external entries, even for distinct same-day payments. A matching later import stays out of automatic income pending review. Edit the external record to link it. Distinct bank postings remain separate. Different dates or amounts cannot reliably identify the same receipt.
- Categories applies explicit links and manual corrections first. Paired references and likely refunds, own transfers or loan credits get safety checks before personal keyword rules. Newest matching personal rule wins over general merchant rules. Clear a correction with Use automatic rules. Reanalyze reads current data without writing decisions.
- Deposits and withdrawals include all signed movements. Income includes confirmed salary, other receipts and credits classified as Other Income. Expenses include spending categories including EMI. Investments, cash withdrawals, transfers, refunds and unclassified movements stay outside expenses. Refunds do not offset original expenses. Savings equal income minus expenses. The savings rate divides savings by income and is unavailable at zero income. Compare these estimates with the prior calendar month.
- Scores use payroll terms, a normalized English payer name over six earlier months across accounts, nearby pay dates and amounts within 30%. Scores of at least 50 are suggested. These are local heuristics. They can miss abbreviated names, split pay or unmatched transfers. Matching references require at least six characters, opposite amounts on the same day and distinct owned accounts. No external AI calls are made.
- Coverage warnings use the earliest and latest postings per account. Quiet days can trigger warnings. Even postings on both boundaries cannot establish complete coverage. Review uncertain entries and original statements before relying on totals. Income Analysis loads the selected month's rows in one response.

## Phase 5 · Smart budgets

Use the Phase 3 upgrade commands above with the existing environments. The additive budgets.0001_initial migration creates one table. Restart Django and open [Budgets](http://127.0.0.1:5173/dashboard/budgets). The [overview](http://127.0.0.1:5173/dashboard) shows the current Kolkata month.

- Select a month and set an overall limit, category limits or both. Monthly edits and deletions affect that month only. Choose This and following months to start or replace a series until its next scheduled change. Stop from this month also removes the selected month's override. Other one-month overrides and later series changes survive. Use the restore controls to undo a skip or revert to the underlying recurring limit.
- Copy previous month fills missing limits with one-month values after confirmation. It can fill a skipped category. It never replaces an effective limit or copies recurrence.
- Each read recalculates spending using the same all-account expenses as Income Analysis. Return to Budgets after an import or category change. Reload an already open tab after changes elsewhere. Limits have no effect on balances, bank postings or income.
- Overall takes precedence for totals. Without Overall, the summary pools only covered categories and shows spending outside the plan separately. A pooled surplus can coexist with a category overrun. Remaining and overspent are independently floored at zero. Usage rounds down to two decimal places with alerts starting at 75%, 90% and 100%. A zero limit has no percentage and any spending triggers the highest alert.
- Daily allowance divides remaining funds by days left including today, rounded down to paise. Pace divides tracked spending by elapsed calendar days including today. Past months have no allowance and future months have no pace. These are estimates across the selected limits.
- Suggestions use up to three preceding calendar months with postings. Missing months are omitted. For each observed month an absent expense category contributes zero. When positive, this month's confirmed salary and other recorded receipts cap average total spending. Category averages scale by the same ratio, rounded independently to paise. With no confirmed income the estimate uses spending alone. No positive historical spending means no suggestions. Existing limits are excluded. Edit before accepting or dismiss for this month. Suggestions never save themselves.
- Estimates can understate expenses when statements are incomplete or classifications are uncertain. The coverage check looks for postings at both month boundaries per account, so quiet days and ongoing months can trigger warnings. History compares all classified expenses regardless of budget scope. Reports read four months of postings in memory. There is no live cross-tab sync.

Verification on the local PostgreSQL setup passed all 42 Django tests, database checks, migration checks and npm.cmd run build including TypeScript. The expanded npm.cmd run test:banking workflow passed in Chrome at 1280, 768 and 375 px in both themes. It adds synthetic users, imports and budgets to the development database. No new dependencies are required.

## Phase 6 · Savings Goals

Apply the Phase 3 upgrade commands including migrate. The additive goals.0001_initial migration creates Goal and Allocation. No new dependencies are required. Restart Django and open [Savings Goals](http://127.0.0.1:5173/dashboard/goals). The dashboard shows the first three active deadlines, oldest first, including overdue goals.

- Create a goal with a positive target. Initial savings are the opening balance before all entries. Edit them via Edit goal. Use Contribute or Withdraw to record changes through today in Kolkata. History supports corrections and deletion. All entries are virtual and never move money. Monthly targets are reminders of intent only.
- A contribution can reference either direction of posting. The picker shows the latest 100. Split a posting up to its absolute value across all goals. Archiving and withdrawing preserve the original link. Edit or delete that contribution to release it. Unlinked manual entries cannot be matched automatically.
- Saved equals initial plus contributions less withdrawals. The running balance cannot become negative, including after a backdated correction. Same-day entries use creation order. Completed means saved meets or exceeds target. A withdrawal or higher target can reopen it. Percentages stop at 100 while saved retains excess. Archived goals are read-only until restored and excluded from the summary. Permanent deletion removes the goal and history together.
- Required monthly amounts round up to paise across calendar months including this month and the target month. Overdue balances are due now. Flexible goals add no requirement. The estimated gap compares the combined requirement with positive current-month all-account income less classified expenses, using Income Analysis. It does not reserve funds or subtract budgets. Missing statements, incomplete months and classification errors affect the comparison.
- Estimated finish assumes the mean net entries from up to three previous calendar months, starting no earlier than the first entry. Quiet months count. Initial savings and the ongoing month are excluded from the pace. The current month is the first projected installment. Nonpositive pace or a date beyond year 9999 gives no forecast. History currently loads in full. Reload after changes in another tab.

## Phase 7 · Recurring expenses

Apply the upgrade commands under Phase 3, including migrate, and restart Django. The additive recurring.0001_initial migration creates Bill, Review and Payment. No new dependencies are required. Visit [Recurring Expenses](http://127.0.0.1:5173/dashboard/recurring) or use Manage recurring expenses on the dashboard.

- Review a detected merchant or create a plan. Use the statement merchant text for matching. Plans can cover one or all accounts. Fixed plans require the exact amount. Variable plans require a positive estimate within a minimum and maximum. Enable dashboard reminders for the next 30 days. No emails, provider requests or payments are sent. Cancelling stops tracking permanently and does not cancel the underlying service.
- Detection groups eligible posted debits by owned account and normalized merchant for the previous twelve months through today, including both endpoints. It removes numbers, common transaction tokens and month names. It excludes likely transfers, reversals, refunds, cash withdrawals and investments. Named bill types need three regular debits, or two for annual patterns. Unknown merchants require four equal uncategorized payments. Confidence rewards more observations, recognizable terms and fixed amounts. It is a heuristic, not a probability. Reject and Dismiss suppress the same account and merchant on future reads. Manual creation remains available.
- Weekly detection allows one day of drift. Calendar intervals allow three days. Custom detection uses near-equal intervals of at least four days. Manual custom plans accept 1–730 days. Dates clamp to the last valid day of short months and retain the original anchor. The limited lookback makes yearly detection uncommon. Skipped cycles, inconsistent descriptions, multiple services billed by one merchant and unrelated purchases on a schedule can cause missed or incorrect suggestions.
- Confirming a suggestion associates its displayed history. Manual schedules start on the supplied due date. New matches require the normalized merchant and amount or range, within three days of an occurrence, with smaller windows for short intervals. Nearest date wins, then a specific account, then the older plan. A posting can satisfy only one due date across plans. Paid means a bank debit matched, without independent verification by the provider. Confirmed imports and plan writes preserve matches. Pausing and cancellation retain history. Resume starts at the next scheduled date on or after today. Review prior history before editing because existing matches are retained.
- The calendar and reminders span today through 30 days ahead, with totals through day 7 and day 30 inclusive. Past unmatched dates within the lookback are Unverified Overdue. Even an account with postings at both boundaries of the current month to date may have coverage gaps. A missing match never proves nonpayment. Higher debits outside the range stay unverified and can trigger a price warning. Duplicate warnings compare active merchant names.
- Active estimates use 52 weeks, 12 months, four quarters or 365 divided by a custom day interval per year. Monthly estimates divide annual commitments by 12. These estimates are separate from actual expenses, budgets, goal allocations and bank balances. Comparisons use this month's confirmed receipts and applicable budget limits independently. Utilities and insurance map to Bills, subscriptions and memberships to Entertainment, rent and EMI to their respective budgets. This approximate mapping does not recategorize postings. All dates follow Asia/Kolkata.
- The report loads matching history in memory. Refresh after imports or changes in another tab. No background scheduler runs.

Phase 7 verification passed 62 PostgreSQL tests including 12 recurring tests, Django database and migration checks, TypeScript and the Vite production build. The navigation suite passed in Chrome at 1280, 768, 375 and 320 px. The banking suite exercised synthetic detection, confirmation, plan management and dashboard reminders at 1280, 768 and 375 px in both themes. The smoke suite leaves synthetic development data behind.

## Phase 8 · Advanced financial reports

Open [Reports](http://127.0.0.1:5173/dashboard/reports) after signing in. Install the updated backend requirements and restart Django. ReportLab moved from test dependencies into the runtime lock. No schema changes or data backfill are required.

- Choose a calendar month, quarter, year or inclusive custom span of up to 366 days and click Run report. Calendar periods compare with the preceding full period, even for an ongoing month. Custom spans compare with the immediately preceding equal number of days. Dates use Asia/Kolkata. Trends use daily values through 31 days and calendar months for longer periods. Expand View chart data for exact values.
- The reports service reuses Income Analysis for each date slice, including linked receipts, duplicate checks and corrections. External receipts appear only in All accounts. The transaction list includes these receipts separately from bank movements. Expected profile values are excluded everywhere. Net savings and the rate use combined income and expenses across the period. Charts use numbers for drawing only.
- A gap means the selected account lacks a posting on a boundary of a selected calendar-month slice. The all-accounts check covers every account. This can flag quiet days or ongoing months. Even boundary postings cannot prove full coverage. Read totals as recorded amounts. Blank values indicate unavailable data or an undefined rate. Merchant estimates group normalized expense descriptions, so similar names may combine and spelling variants may split.
- Budget rows compare selected spending with full monthly limits, including partial months and single-account views. Summary rows use Overall first, otherwise the pool of budgeted categories. Goal balances reflect current progress across all accounts, with dated contributions and withdrawals in the selected period. Goals are hidden in a single-account view. Recurring matches use stored payments by posting date. Current active commitments are estimates, with only account-specific plans in a single-account view. Neither plans nor allocations add income or expenses.
- Search and pagination are local to the transaction table. Print and downloads include the full applied period. Downloads recalculate when requested. Refresh the report after edits elsewhere. PDF is a branded, printable tabular report. Its built-in fonts cover Western characters. Use XLSX or UTF-8 CSV for multilingual descriptions. CSV contains labeled sections. XLSX has one sheet per section and stores high-precision numbers beyond Excel's 15 digits as text.
- Downloads contain private descriptions. Keep them on a trusted device. The server generates files in memory and omits raw statements, separate reference fields, credentials, account number fields, profile details and internal IDs. Free-text descriptions can contain sensitive information. See API.md for limits. Queries and spreadsheet files run synchronously. The development rate limit uses a local cache.

Phase 8 verification passed all 70 PostgreSQL tests, including eight report tests, database and migration checks, TypeScript and the production build. Chrome navigation and authenticated report layouts passed at 1280, 768, 375 and 320 px in both themes. The banking suite checked all four reporting periods, an account filter, chart rendering, a donut tooltip, pagination, search, print output and PDF, XLSX and CSV downloads. It leaves synthetic development records in PostgreSQL.

## Phase 9 · Smart notifications

Open [Notifications](http://127.0.0.1:5173/dashboard/notifications) or use the signed-in bell. It checks the four latest unread alerts every 45 seconds while visible and refreshes on opening and inbox actions. Open the center to search, filter, mark read or unread, clear all unread flags or confirm individual deletions. Mark all read applies across filters. Preferences control future checks. Password changes and resets always generate a security notice. All alerts stay in Finora.

### Running checks

From backend with the existing development environment, apply the additive migration and run a single pass. Only run the last command when you intend to generate alerts for all active users. For one signed-in user, choose Check now in the center.

~~~powershell
.\.venv\Scripts\python manage.py migrate notifications
.\.venv\Scripts\python manage.py check_notifications
~~~

For local periodic testing use Windows Task Scheduler with the absolute virtual environment python.exe as program, manage.py check_notifications as arguments, backend as working directory and an hourly trigger. In production run the same command hourly with the application service account and environment. An example cron entry for a Linux deployment follows. Adjust paths to match the deployment and monitor the exit code. No scheduler is installed automatically.

~~~text
5 * * * * cd /srv/finora/backend && .venv/bin/python manage.py check_notifications
~~~

- Statement extraction and confirmation failures, confirmed imports and password updates generate immediate events. Preview edits and requests denied before an owned import attempt do not. Repeated failures for the same file at the same stage are grouped. No filenames, raw merchant descriptions, account numbers or credentials enter the inbox.
- Other rules run on scheduled or explicit checks using Asia/Kolkata dates. Choose a 70%, 80% (default) or 90% alert for each effective budget. Spending above the limit, even a zero limit, has its own event. A first observation already over budget issues only the exceeded alert. This setting is independent of the budget page progress colors.
- The current and previous months use Income Analysis salary candidates and unlinked income keywords. Review possible income before confirming. The previous month gets one recorded summary when there is evidence. Unusual spending means current classified expenses reach at least 150% of a positive average over the last three calendar months. Skip comparisons unless each owned account has boundary postings in every historical month. Coverage is still an estimate.
- Enable reminders on the individual recurring plan as well as in preferences. One reminder per unmatched occurrence is eligible from 1, 3 (default) or 7 days before through the due date. Missing matches never establish nonpayment. A larger matching subscription debit or a possible out-of-range debit can trigger review. Active savings goals get deadline reminders within seven days. Each reached quarter of a non-archived goal is recorded once, including thresholds already reached on the first check.
- Alerts are snapshots. Corrections, later imports and changes to preferences do not rewrite history. An offline scheduler may miss short-lived conditions. Checks process one owner at a time and load financial history in memory. Plan for this on large ledgers. Repeated or concurrent checks share stable per-owner event keys. Deletion clears the message and title and retains a hidden deduplication record. No external delivery or background transfers occur.

Phase 9 verification passed all 78 PostgreSQL tests, Django checks, migration checks, TypeScript, the Vite build and both Chrome suites. The authenticated smoke test opens the dropdown, updates preferences, runs checks, searches, changes read status and confirms deletion. It checks inbox layouts in both themes at 1280, 768, 375 and 320 px and leaves synthetic development records behind.

## Phase 12 · Local demonstration

See [DEMO.md](DEMO.md) for the guarded seed and cleanup commands, private credentials location, synthetic statement lab and walkthrough. No schema or frontend changes are required.
