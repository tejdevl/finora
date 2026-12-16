# Finora contributor rules

- Keep Phase 4 limited to categorization, income decisions and monthly analysis. Defer budgets and goals. Preserve manual decisions and immutable postings. Keep analysis local and read-only until explicit user actions. Only public previews may show sample figures. Label all demo data and placeholders.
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
