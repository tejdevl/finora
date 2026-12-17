# Finora contributor rules

- Keep Phase 11 limited to security and deployment. Preserve the Phase 10 UI and UX. Preserve private in-app alerts and preferences. Preserve reports and downloads. Preserve recurring expenses, savings goals, navigation, budgets, categorization, income decisions and monthly analysis. Defer later phases. Preserve manual decisions and immutable postings. Keep analysis local and read-only until explicit user actions. Only public previews may show sample figures. Label all demo data and placeholders.
- Read README.md for commands and financial invariants. Use Decimal, INR and Asia/Kolkata. Separate postings, forecasts and allocations.
- Never use real statements, credentials or personal data in fixtures, logs or Git. Keep private storage outside public routes.
- Inherit PrivateRecord and PrivateViewSet for owner-scoped resources. Raw ORM queries are unscoped. Use for_user for every read, including exports and aggregates. Derive owner from the authenticated request and validate related objects against the same owner. Test cross-user access and anonymous denial.
- Commit model changes together with migrations. Run Django tests and makemigrations --check against PostgreSQL and npm run build in frontend. Check both themes and narrow layouts after UI changes.
- Keep dependency locks current. Do not edit generated environments or build output.

- Follow API.md. Protect every write with CSRF. Keep access JWTs in memory and refresh credentials in HttpOnly cookies. Never log credentials or reset links.
- Enforce current-user ownership in profile endpoints. Expected sources are preferences only. Keep money as decimal strings on the wire.
- Use PostgreSQL port 55432 and Django port 8001 locally. Test rotation, revocation, reset and isolation after authentication changes.
- Use only generated synthetic fixtures. Install backend/requirements-test.txt for tests. Run npm.cmd run test:banking against disposable local development data with Chrome installed.
- Treat signed previews as private data. Never log uploads, passwords, tables or tickets. Keep parsing bounded and local. Do not store raw files or infer categories from direction.
- Preserve authenticated account binding, server revalidation, per-account locks, atomic confirmation and explicit duplicate decisions. Add synthetic regression tests for parser changes.

## Phase 5 · Budget safeguards

- Keep allocations virtual. Only save limits after an explicit action. Never write postings, receipts or forecasts from budget code. Resolve one effective limit per user, category and Kolkata month. Preserve other monthly overrides when a series changes.
- Reuse Phase 4 classified expenses across owned accounts. Overall takes precedence over category allocations in summaries. Never sum both. Count confirmed Income rows only for the recommendation cap. Never assume missing months have zero spending.
- Follow the authenticated Endpoint pattern for the aggregate API, with CSRF, scoped queries and atomic writes serialized on the user. Keep database uniqueness constraints and use additive migrations. Preserve zero limits separately from missing limits.
- Repeat the README checks for edits. Phase 5 baseline was 42 passing PostgreSQL tests, successful TypeScript and Vite build and Chrome at 1280, 768 and 375 px. Test both themes, series exceptions, copy collisions, thresholds, isolation and fresh classification. Coverage is a posting-date heuristic and the browser test uses synthetic data only.

## Phase 5.1 · Public navigation

- Route Features through React Router at /features. Keep the homepage overview short and label upcoming tools Coming Soon. Use static illustrative previews only. Never request private financial records for marketing pages.
- Keep dashboard, onboarding, profile and security routes behind Private. Preserve the password reset fragment handling. Keep active links visible at narrow widths, reset scroll on page changes and respect reduced motion.
- Run npm.cmd run test:navigation and npm.cmd run test:banking with the local servers and Chrome. Check direct URLs, browser history and signed-in and signed-out links. Keep authentication throttles enabled. Follow README.md for shared rate limits.

## Phase 6 · Savings safeguards

- Keep goals and allocations private and virtual. No transfers, inferred savings, automated contributions, bank edits or changes to income, expenses or budgets. Keep public examples static and illustrative.
- Serialize writes on the authenticated user inside an atomic transaction. Check versions and scoped goal, entry and posting ownership. Validate every running balance in date and ID order after edits. Enforce the absolute posting cap across all goals including archived ones. Never release linked capacity merely because of a withdrawal.
- Derive completion from the current target and balance. Keep archive independent. Require explicit confirmation for permanent deletion and history corrections. Use Kolkata dates and Decimal arithmetic. Label surplus and historical estimates and retain coverage warnings.
- Run the README regression commands including PostgreSQL concurrency, stale version, rollback and isolation tests. Exercise /dashboard/goals in both themes and at desktop, tablet and phone widths with synthetic data only.

## Phase 7 · Recurring safeguards

- Keep local detection read-only and limited to twelve months of eligible owned debits. Never log merchant evidence or send it externally. Revalidate candidate evidence on confirmation and preserve merchant decisions. Scope every posting through statement and account ownership.
- Serialize writes on the authenticated user before taking account locks. Preserve atomic import confirmation and database uniqueness on posting and bill/due pairs. Keep posted rows immutable. Recurring matches and forecasts must never create or recategorize expenses. Do not count forecasts in balances, income, budgets or savings.
- Preserve the schedule anchor across short months, use Decimal INR and Kolkata dates, and distinguish estimates from matched debits. Missing coverage cannot establish nonpayment. Reminders are optional and in-app only. Cancellation never contacts a provider.
- Follow README regression commands. Include date clamping, variable ranges, multiple plans competing for one debit, stale writes, lifecycle, coverage and owner isolation. Check detection review and reminders in Chrome at desktop, tablet and phone widths in both themes.

- Phase 7 baseline passed all 62 PostgreSQL tests, Django checks, TypeScript, production build and both Chrome suites. Retain the clamped month-end and concurrent match regressions. Annual detection is constrained by the 12-month lookback and coverage checks are only heuristics.

## Phase 8 · Reports safeguards

- Keep report and export endpoints authenticated, CSRF-protected, rate-limited, no-store and read-only. Validate filters before querying. Bound comparisons, user history and export sizes. Never accept client totals, owner IDs or arbitrary spreadsheet formulas.
- Reuse intelligence.analysis.summarize, scoped postings, budget resolution and usage, goal progress and recurring annual estimates. Keep Decimal until chart rendering. Do not sum rate percentages or add matches, forecasts, expected income or virtual allocations to actuals. Distinguish gaps, zero values and unavailable rates.
- Derive downloads from the same report as the screen. Include filters, dates, INR and coverage. Keep user text literal in XLSX, neutralize formula prefixes in CSV, avoid markup evaluation in PDF and omit identifying metadata. Do not persist generated files or log financial details.
- Run PostgreSQL, TypeScript, build and both Chrome suites per README. Cover custom and calendar boundaries, ownership, unverified activity, transfers, linked income, budget precedence, all download formats, formula injection, mobile tables and both themes. Keep ReportLab in runtime requirements.

## Phase 9 · Notification safeguards

- Keep delivery in-app. Use only authenticated, owner-scoped, CSRF-protected and throttled endpoints with no-store responses. Keep security events mandatory. Never copy raw statement content, account identifiers, filenames, secrets, free-form labels or external URLs into messages. Derive links from the server allowlist.
- Reuse financial services, Decimal INR and Kolkata dates. Treat missing coverage as unknown. Do not create matches, receipts, postings, allocations or financial decisions from alert checks. Keep polling lightweight, single-flight and paused in background tabs.
- Preserve per-user locking, uniqueness and stable event keys across retries and deletion. Clear deleted content without allowing event regeneration. Emit success inside the source transaction and record failures after rollback. Keep scheduled execution idempotent and isolate failures per owner. Log only aggregate counts.
- Test permissions, CSRF, concurrent checks, alert thresholds, income evidence, reminders, milestones, snapshots, preferences and import rollback. Use a dedicated test database and manage.py test --keepdb. Never auto-drop an existing database. Repeat the README build and Chrome checks at all four widths in both themes with synthetic records only.

## Phase 10 · Interface safeguards

- Keep the original mark, local fonts and shared theme tokens. Maintain accessible focus, contrast, labeled status and chart table alternatives. Keep all actions reachable with the sidebar collapsed and the mobile drawer open. Preserve the print layout.
- Keep decoration optional. Disable reflections and shine on touch, hidden pages and reduced motion. Do not collect or persist pointer coordinates.
- Reuse the existing monthly analysis and INR formatter. Never substitute illustrative figures or expected income for actuals. Keep empty, incomplete coverage and failed requests distinct. No changes to API contracts, schema, calculations, authentication or data ownership for styling.
- Use the README isolated browser configuration and synthetic data. Run test --keepdb before starting the isolated server. Do not reset or drop databases. Run the build and all three Chrome suites including the five-width, two-theme route matrix. Review representative synthetic screenshots locally and keep them out of Git.

## Phase 11 · Release safeguards

- Read DEPLOYMENT.md and API.md. Preserve the legacy null verification state and the pending account gate. Keep revocation, CSRF, signed links, generic responses and queue invalidation under test. Never expose user financial models, credentials or free-form activity in admin or audit logs.
- Use isolated synthetic databases with unique FINORA_TEST_DB names and --keepdb. Use additive migrations only. Never drop, reset or restore over a database. Never run a restore drill against live data or send external mail from tests.
- Keep the runtime role separate from migrations. Preserve trusted proxy isolation, non-root services, the networkless parser, locked background tasks and fail-closed Redis throttles. Run deploy/check.py, backend and Chrome suites, dependency checks, the isolated recovery drill and container CI before a release. Do not publish without approval.

## Phase 12 · Demonstration safeguards

Keep seed_demo development-only and loopback-only. Require explicit cleanup confirmation and verified local proof of the generated non-staff identity. Never reuse a matching address alone. Keep credentials, statements, screenshots and exports under ignored .local. Preserve the original snapshot on reruns. Use the existing import, receipt, matching and notification services. Exercise cleanup only in an isolated test database with --keepdb.
