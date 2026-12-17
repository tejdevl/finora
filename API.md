# Finora API · Phase 11

## Production security differences

- New production registrations and development registrations with VERIFY_EMAIL=true require email proof. Existing accounts have a null verification state and remain eligible for sign-in. False indicates pending and True indicates verified. No user records are backfilled. A successful emailed password reset also verifies a pending account.
- POST /api/auth/resend/ with email returns a generic response. Open the verification link at /verify#uid/token and explicitly POST /api/auth/verify/ with uid, token and the registration password. The UI removes the fragment on mount. Use the same CSRF header and cookie as registration. Success returns 200 and requires sign-in. Links expire after 30 minutes, and verification cannot be replayed. A wrong password or invalid link returns 400. Never log fragments.
- The production outbox queues verification and reset messages transactionally. Development also attempts immediate delivery. The worker retries pending jobs. Activation does not bypass pending verification. Logout revokes the refresh family including rotated descendants. Operator revocation invalidates all active API sessions and staff session hashes.
- GET /api/health/ is public liveness. GET /api/ready/ returns 200 or a generic 503 for dependency failures. Admin is on the restricted /admin/ path using Django staff sessions, independent of bearer tokens.
- Production uses atomic rolling windows in Redis and rejects throttled calls on store failure. Standard private views use 180 requests/minute per user unless a module overrides it. Resend follows registration limits. Logout and verify use 15/minute per IP. Admin POST uses 10/minute per IP. At the edge bursts are also limited. Requests over 256 KiB normally return 413. Multipart allows 2,200,000 bytes for one file with the original 2 MiB file cap. Review and confirmation JSON allow 4 MiB.

## Prior contracts

Phase 10 keeps all endpoints, authentication, request formats and financial calculations unchanged. The dashboard now also reads GET /api/intelligence/{YYYY-MM}/0/ for the current Asia/Kolkata month. Reuse its totals, rate, previous period, spending, gaps and uncertainty flags. Empty rows and receipts indicate no recorded activity. Network failures have a separate error state. Budget, goal and recurring panels remain independent. The public illustrations never use private balances.

## Authentication

Use the same origin via Vite. Paths below are relative to /api/auth/ with trailing slashes. Responses are JSON except 204. Use Content-Type application/json except avatar. Responses are marked no-store.

1. GET csrf/ returns csrf and sets an HttpOnly CSRF cookie. Include both the cookie and X-CSRFToken header with that value on every POST and PATCH. Use a consistent host throughout.
2. POST register/ with email and password. Expect the same 200 message for new or existing addresses. Sign in separately. Passwords require 12–256 characters, Django similarity, common-password and numeric checks.
3. POST login/ with email and password. A 200 response provides access and user_id. Keep access in memory and send Authorization: Bearer followed by the JWT on private requests. The refresh cookie is HttpOnly, SameSite Strict and limited to /api/auth/.
4. POST refresh/ with an empty object on page load or access expiry. Rotation invalidates both old credentials. Never replay the old cookie. The original seven-day deadline does not slide. A 401 requires login. POST logout/ with an empty object revokes the cookie session and returns 204.
5. POST forgot/ with email. A generic 200 acknowledges submission. The email link carries uid and token in the URL fragment. POST reset/ with uid, token and password within 30 minutes. Authenticated POST change/ takes current and password. Both return 204 and revoke all sessions for the affected user.

## Private profile

GET me/ returns email, name, currency, theme, avatar (base64 JPEG or empty), occupation, salary, savings_target, completed and sources. PATCH me/ accepts any subset except email, currency and avatar. Only the authenticated owner is addressed. Never pass owner IDs.

- theme accepts system, light or dark. occupation accepts an empty string, salaried, student, freelancer, business, variable or none.
- salary and savings_target are monthly INR decimal strings or null. Values must be nonnegative with at most 16 whole digits and two decimal places.
- sources replaces the complete expected-income list atomically when supplied. Omit to preserve or send [] to clear. Up to 25 entries with optional name, amount and frequency (weekly, monthly, quarterly, yearly or variable). Amount follows the same decimal rules and refers to one period.
- completed is a boolean. Skip leaves the profile incomplete. No estimate creates a posting.
- POST avatar/ as multipart form field avatar. JPEG or PNG only, still images up to 2 MiB and 12 million pixels. Server decodes, resizes and re-encodes JPEG up to 320 × 320. Returns the updated private profile.

Validation failures return 400, missing or invalid access and CSRF failures return 403, and throttling returns 429. Errors may contain detail, a list of messages or a mapping of field errors. Use GET /api/health/ for public process liveness.

## Operational limits

Access lasts five minutes. Login, register and forgot each allow six requests per normalized address per hour. Public authentication writes except logout, plus change and avatar, each allow 15 requests per client IP per minute. Development throttles use Django's process-local cache and direct client IP. Use the Phase 11 production configuration and scheduled cleanup. Do not log request bodies, cookies, authorization headers, email content or reset links.

## Banking

All paths below are relative to /api/banking/. Use the same bearer header, session refresh and CSRF rules as for private profiles. Use JSON unless specified. Never send owner IDs. Unowned account lookups return 404. All responses are private and marked no-store.

- GET or POST accounts/ lists or creates accounts. GET or PATCH accounts/{id}/ reads or edits an account. Fields are bank, alias (each up to 80 characters), kind (savings, current, other) and optional last_four (empty or four digit string). Show only a masked suffix.
- POST accounts/{id}/extract/ uses multipart file and optional password. Let the browser set the multipart boundary. Maximum 12 attempts per user per minute. Success returns ticket, headers (first 30 rows), profile, header and mapping. A previously confirmed file returns imported with the existing summary. Keep the signed, readable ticket in memory only. It binds the table and digest to this owner and account for 30 minutes.
- POST accounts/{id}/review/ accepts ticket and options. Header and column indexes start at zero. Edit keys are one-based extracted table lines. Example options follow.

~~~json
{
  "header": 0,
  "mapping": {"date":0,"description":1,"debit":2,"credit":3,"balance":4,"reference":5},
  "opening": "100.00",
  "closing": "",
  "reverse": false,
  "edits": {"2":{"values":{"description":"Synthetic example"},"choice":"keep"}}
}
~~~

Map distinct date and description columns plus debit and/or credit, or amount with optional direction. Amount alone requires an explicit sign or DR/CR suffix. Direction accepts DR, CR, debit or credit with unsigned magnitude. Balance and reference are optional. Dates use day first or ISO. Set reverse for descending order. Opening and closing can come from two-cell labeled rows or explicit overrides.

Review returns normalized rows, count, ready, checks, warnings, opening, closing and revision. Corrections use mapped field names. Auto imports valid unmatched rows. Equal calendar date and signed amount within the account or preview trigger review. Up to three existing descriptions and references are shown. Choose keep for a separate posting, skip for an existing match or exclude to omit a line and interrupt running reconciliation. Review again after changes. No preview writes a posting.

- POST accounts/{id}/confirm/ repeats ticket and identical options plus revision and boolean acknowledge (required true for warnings). The server locks the account, recomputes matches and checks the authenticated revision. A stale preview returns 409. Invalid, expired or unresolved previews return 400. Success returns 201 with summary. Same-account replay by SHA-256 returns 200 with the original summary. Category rules run on read. Confirmation alone never creates an income record.
- GET history/ lists confirmed summaries newest first with id, account, created, format, count and warnings. GET postings/ returns the latest 100 rows by date and ID with category, account, statement, line, date, description, reference, signed amount and optional balance. Monetary values are INR strings. Format timestamps in Asia/Kolkata.

## Monthly intelligence

Use GET and POST /api/intelligence/{YYYY-MM}/{account}/ with private authentication, no-store and the same CSRF header on writes. Use 0 for all accounts or an owned bank account ID. Account selects a report view. Decisions belong to the user across accounts. All amounts are INR decimal strings. GET is read-only and recomputes current classifications.

GET returns month, accounts, totals (salary, other, income, expenses, savings, deposits, withdrawals), rate (percentage string or null), spending by category, gaps (account aliases), previous (month, totals, gaps), rows, records, salary_set, candidates, rules, credit, debit and kinds. Rows include posting id, account, date, description, amount, category, reason, counted, uncertain, manual, linked, eligible and rejected. Candidates add confidence and reasons. A candidate requires explicit confirmation to count as salary. Records contain id, posting or null, date, amount, description and kind.

POST accepts one JSON action and returns a saved boolean. Refetch GET after success. Validation failures return 400. Missing owned resources return 404 or a generic invalid deposit error. Never supply owner. Writes serialize on the authenticated user.

~~~json
{"action":"decision","posting":12,"category":"Food"}
{"action":"decision","posting":13,"rejected":true}
{"action":"rule","keyword":"example cafe","direction":"debit","category":"Food"}
{"action":"remove_rule","id":1}
{"action":"income","kind":"Salary","posting":13}
{"action":"income","kind":"Freelance","description":"Synthetic project","date":"2026-04-10","amount":"120.50"}
{"action":"remove_income","id":2}
~~~

- decision accepts a direction-compatible category from credit or debit, an empty string to return to automatic classification, and an optional rejected boolean for salary suggestions. Remove a linked receipt before editing its category.
- rule matches a literal case-insensitive substring (2–80 characters) for credit or debit. Reusing a direction and keyword replaces that rule across all months.
- income creates a receipt or replaces one in the selected month when id is included. Send the full replacement. Kinds are Salary, Freelance, Business, Rent, Interest, Gift and Other. For linked credits supply posting and optional description. For external payments omit posting and provide description, date and positive amount with up to two decimal places. Only one salary per month and one receipt per posting are allowed. See README for duplicate handling.

## Monthly budgets

GET and POST /api/budgets/{YYYY-MM}/ use private bearer authentication, no-store and CSRF on writes. The month is an Asia/Kolkata calendar month, years 0002 through 9998. All accounts are included. Amounts are INR decimal strings. The owner comes only from authentication.

GET returns month, expenses, spending by category, observed, incomplete, categories, items, summary, history, confirmed, copyable, skipped, suggestions and dismissed. History contains the three prior snapshots with month, expenses, spending, observed and incomplete. Coverage is estimated from posting dates. Confirmed includes only explicitly recorded receipts for the selected month. Suggestions include category, average and proposed limit. See README for the income cap and missing-month rules.

Each item includes category, recurring (whether the effective amount comes from a series), series (underlying amount or null), limit, spent, remaining, overspent, percent (null for a zero limit) and warning (0, 75, 90 or 100). Summary is null without budgets. Otherwise it includes the same usage fields plus overall, outside, daily and pace. Overall excludes category limits from aggregation. Without it, outside reports expenses in unbudgeted categories. Daily is null after month end. Pace is null before month start.

POST one action per request. Examples use synthetic values.

~~~json
{"action":"create","category":"Overall","limit":"20000.00","recurring":true}
{"action":"edit","category":"Overall","limit":"0.00"}
{"action":"delete","category":"Overall","recurring":true}
{"action":"copy"}
{"action":"dismiss","category":"Food"}
{"action":"restore","category":"Food"}
{"action":"reset","category":"Food"}
~~~

- Choose Overall or a Phase 4 spending category from categories. Create also accepts a customized suggestion. Limits are nonnegative strings with up to 16 whole digits and two decimal places. Duplicate creates and edits or deletions without a matching effective limit return 400.
- Recurring defaults to false. A monthly override or skip takes precedence over the latest series event on or before the month. Reset removes the monthly override or skip. A recurring edit or deletion replaces the selected month's series event and clears its override. Later events and other monthly overrides remain independent.
- Copy fills missing limits from the previous effective plan for this month only. Dismiss hides a suggestion for this month. Restore clears that dismissal. Writes serialize on the authenticated owner. Success returns a saved boolean. Refetch after changes. Validation returns 400, missing authentication or CSRF returns 403.
- Phase 5 checks covered PostgreSQL CRUD, isolation, CSRF, zero limits, thresholds, new postings, corrections and suggestions plus the Chrome workflow. Requests recalculate on read and do not push changes to other tabs.

## Savings goals

GET and POST /api/goals/ use private bearer authentication, no-store and CSRF on writes. Use INR decimal strings with up to 16 whole digits and two decimal places. Dates are ISO calendar days in Asia/Kolkata.

GET returns today, categories, priorities, icons, items, saved, required, surplus, shortfall, incomplete and the latest 100 owned postings with available allocation amounts. Items include id, version, editable fields, status, saved, remaining, percent, overdue, required (nullable), estimate (YYYY-MM or null) and history, newest first. History uses positive amounts for contributions and negative for withdrawals. See README for calculation and coverage limits.

POST one JSON action. Synthetic examples below illustrate independent operations. Always refetch after success and use the latest goal version.

~~~json
{"action":"create","name":"Study","target":"25000.00","description":"Course","initial":"100","monthly":"800","priority":"High","icon":"Book","category":"Education","deadline":"2030-06-01"}
{"action":"edit","goal":1,"version":1,"monthly":null}
{"action":"add","goal":1,"version":2,"kind":"save","date":"2026-02-01","amount":"100","posting":12,"note":"Study fund"}
{"action":"change","goal":1,"version":3,"entry":3,"kind":"save","date":"2026-02-01","amount":"90","confirm":true}
{"action":"add","goal":1,"version":4,"kind":"withdraw","date":"2026-02-02","amount":"20"}
{"action":"remove","goal":1,"version":5,"entry":4,"confirm":true}
{"action":"archive","goal":1,"version":6}
{"action":"restore","goal":1,"version":7}
{"action":"delete","goal":1,"version":8,"confirm":true}
~~~

- Create requires name and positive target. Edit accepts a subset. Optional initial is nonnegative. Monthly is positive or null. Deadline can be null. Defaults are Custom, Medium and Target. Limits are 80 characters for name, 400 for description and 250 for note.
- Add and change require kind, positive amount and date through today. Change replaces the entry, clearing omitted note and posting. Only save accepts a posting ID. Remove and change require the entry ID and explicit confirmation. Permanent goal deletion also requires boolean confirm.
- Writes lock the authenticated user. Success returns 200 with id on creation or saved true otherwise. Expect 400 for validation or allocation conflicts, 403 for missing authentication or CSRF, 404 for inaccessible IDs and 409 for stale versions. Reload before retrying. Never send owner IDs.

## Recurring expenses

GET and POST /api/recurring/ use private bearer authentication, no-store and CSRF on writes. Amounts are positive INR decimal strings with up to 16 whole digits and two decimal places. Use ISO calendar dates in Asia/Kolkata.

GET returns today, categories, frequencies, accounts, candidates, items, monthly, annual, week, month, income, above_income, budgets and incomplete. Week and month are unmatched estimates through today plus 7 and 30 days. Each budget comparison has category, amount, limit and over. Each candidate includes an opaque key, suggested fields, confidence, reason, matches and increase. Items include id, version, status, plan fields, history, pending, increase and duplicate. History contains Paid matches with posting id, description, date, due and positive amount. Pending entries carry due, amount and status (Upcoming, Due Today or Unverified Overdue).

POST one action and refetch. Synthetic examples are independent.

~~~json
{"action":"create","name":"Example power","merchant":"Example Electricity","category":"Utilities","account":null,"frequency":"Monthly","amount":"500.00","low":"300","high":"700","due":"2027-01-31","notes":"Home","reminder":true}
{"action":"confirm","key":"<candidate key>","name":"Example plan","reminder":true}
{"action":"reject","key":"<candidate key>"}
{"action":"dismiss","key":"<candidate key>"}
{"action":"edit","id":1,"version":1,"name":"Example gym","category":"Membership","frequency":"Custom","days":14,"amount":"200","due":"2027-02-01"}
{"action":"pause","id":1,"version":2}
{"action":"resume","id":1,"version":3}
{"action":"cancel","id":1,"version":4}
~~~

- Create and edit take a full plan. Name (100 characters), category, amount, frequency and due are required. Merchant defaults to name (160 characters), account to all owned accounts, notes to empty (500 characters) and reminder to false. Supply both low and high for variable payments. Custom alone requires days from 1 through 730. Other frequencies are Weekly, Monthly, Quarterly and Yearly. Categories are Subscription, Rent, Utilities, Insurance, EMI, Membership and Other.
- Confirm accepts optional changes to suggested fields, keeping the detected merchant and account. The key is rechecked against current owned postings. Reject and dismiss return saved true. Other successes return id and version. Send current id and version for edits and state transitions. Validation returns 400, authentication or CSRF failures 403, inaccessible IDs 404 and stale proposals or plan versions 409. Cancelled plans are closed. See README for matching limits.

Phase 7 verification included PostgreSQL concurrent claims on one posting, CSRF, isolation, stale evidence, preserved decisions, date boundaries, ranges and missing coverage. The Chrome suite exercised the private API through statement import, detection and lifecycle changes. No provider API or external reminders are involved.

## Phase 8 · Financial reports

POST JSON to /api/reports/ for analysis or /api/reports/export/ for a file. Both are read-only, require a bearer session and X-CSRFToken, and return Cache-Control no-store. Send filters in the body. Never supply an owner. Use decimal strings for returned INR amounts.

~~~json
{"period":"quarterly","start":"2026-05-10","account":0}
~~~

~~~json
{"period":"custom","start":"2026-03-15","end":"2026-04-14","account":0,"file":"xlsx"}
~~~

- period accepts monthly, quarterly, yearly or custom. start is any ISO day in the desired calendar period. Only custom requires and accepts end. Start years run from 1900 through 9998. End must fall within 366 days inclusive and through year 9998. The prior window follows the rules in README.md. account defaults to 0 for all, otherwise use an owned bank account ID.
- JSON includes accounts, account label, currency, period, current, previous, trends, categories, merchants, insights, budgets, goals, contributions, recurring and rows. current and previous include start, end, observed, incomplete, postings count, rate and totals with income, expenses, savings, salary, other, deposits and withdrawals. Check observed before displaying totals. Review incomplete even when observed is true. A null rate means no income. Budget rows include observed and incomplete flags for each month. Hide spending, utilization and overspending when there are no postings. A zero budget limit has no utilization percentage.
- Rows include date, account label, description, signed amount, category, counted and uncertain. Linked income appears once. Excluded rows remain bank movements. The ten highest merchant groups use expense rows only. Budget summaries take precedence over detail rows. Goals are current snapshots. Recurring matched debits and monthly and annual estimates are distinct.
- Export requires file equal to pdf, xlsx or csv. The response is a binary attachment. It repeats the report filters, currency, coverage notices and comparison dates. Client search and pagination have no effect on download contents.
- A user can make 30 combined requests per minute. Selected and previous periods together allow up to 10,000 postings and 10,000 receipts. Other limits are 500 accounts, 500 rules, 500 goals, 10,000 allocations across goal history and 500 active plans. PDF allows at most 2,000 combined transactions and contribution entries and 250,000 transaction description characters. Use CSV or XLSX for larger exports. Errors use 400 for invalid or excessive requests, 403 for authentication or CSRF, 404 for unavailable accounts and 429 for throttling.

## Phase 9 · Notifications

All endpoints require the existing authenticated bearer session. POST also requires CSRF and a JSON object. Responses are private and no-store. GET and POST to /api/notifications/ share a 90 requests per minute per-user limit.

- GET returns unread count in unread and the latest four unread items in items. Each item has id, kind, severity (info, success, warning or important), title, message, created (timestamp), read and a server-selected relative link. No owner or event key is returned.
- POST returns the current filtered page with items, page (one-based, clamped), total, global unread and settings. Newest first, ten items per page. Optional filters are search (up to 100 characters across title and message), status (all, unread, read), kind (all or a notification type) and page.
- Supply action list to query, read or unread with id to change an item, all to mark the entire inbox read, delete with id and literal confirm true to delete, or preferences with the complete settings object to replace preferences. Security is a filterable kind and cannot be switched off. Other kinds match the Boolean fields below. All toggles default on.
- POST /api/notifications/check/ with {} runs the same rules as check_notifications for the caller only and returns created (new alert count). Limit three per minute per user. The polling endpoint never runs financial checks.
- Invalid input returns 400, unauthenticated or CSRF failures 403, unavailable items 404 and throttling 429.

~~~json
{"action":"list","kind":"payment","status":"unread","search":"expected","page":1}
~~~

~~~json
{"action":"preferences","settings":{"budget":true,"threshold":80,"income":true,"payment":true,"days":3,"price":true,"milestone":true,"deadline":true,"statement":true,"summary":true,"spending":true}}
~~~

Allowed thresholds are 70, 80 and 90. Reminder lead times are 1, 3 and 7 days. See README.md for evidence windows and scheduling.
