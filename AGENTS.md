# Finora contributor rules

- Keep Phase 5.1 limited to public features and navigation on top of Phase 5 budgets, categorization, income decisions and monthly analysis. Defer goals and recurring expense detection. Preserve manual decisions and immutable postings. Keep analysis local and read-only until explicit user actions. Only public previews may show sample figures. Label all demo data and placeholders.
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
