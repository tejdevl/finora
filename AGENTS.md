# Finora contributor rules

- Keep Phase 1 limited to infrastructure and illustrative screens. Label all demo data and placeholders.
- Read README.md for commands and financial invariants. Use Decimal, INR and Asia/Kolkata. Separate postings, forecasts and allocations.
- Never use real statements, credentials or personal data in fixtures, logs or Git. Keep private storage outside public routes.
- Inherit PrivateRecord and PrivateViewSet for owner-scoped resources. Raw ORM queries are unscoped. Use for_user for every read, including exports and aggregates. Derive owner from the authenticated request and validate related objects against the same owner. Test cross-user access and anonymous denial.
- Commit model changes together with migrations. Run Django tests and makemigrations --check against PostgreSQL and npm run build in frontend. Check both themes and narrow layouts after UI changes.
- Keep dependency locks current. Do not edit generated environments or build output.
