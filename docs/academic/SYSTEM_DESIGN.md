# System design and API reference

## 1. Logical structure

Finora is a React single-page client and a modular Django service with one relational database. [Development](diagrams/01-development.svg), [production architecture](diagrams/02-production.svg), [deployment](diagrams/03-deployment.svg) and [component dependencies](diagrams/04-components.svg) describe different views of that system.

The client in [main.tsx](../../frontend/main.tsx) defines the public site, guarded dashboard, profile and settings. The shared [API client](../../frontend/api.ts) chooses the route prefix, carries the CSRF header on writes, preserves browser-generated multipart boundaries and checks the account before accepting a private download. Recharts presents the returned series. Monetary decisions are made server-side.

| Layer | Responsibilities and evidence |
|---|---|
| Identity | [accounts/api.py](../../backend/accounts/api.py) covers public identity operations, optional onboarding and avatar upload. [security.py](../../backend/accounts/security.py) authenticates API sessions. |
| Ledger | [banking/views.py](../../backend/banking/views.py) manages accounts, upload and commit. [transactions/models.py](../../backend/transactions/models.py) stores signed postings. |
| Interpretation | [intelligence/rules.py](../../backend/intelligence/rules.py) classifies and scores. [analysis.py](../../backend/intelligence/analysis.py) combines evidence and receipts. |
| Planning | [Budgets](../../backend/budgets/analysis.py), [goals](../../backend/goals/analysis.py) and [recurrence](../../backend/recurring/analysis.py) operate on separate planning and evidence tables. |
| Reporting | [reports/analysis.py](../../backend/reports/analysis.py) builds period data. [exports.py](../../backend/reports/exports.py) formats private downloads. The analytics app has no separate financial model or report endpoint. |
| Alerts | [checks](../../backend/notifications/checks.py) evaluate owner data and [events](../../backend/notifications/events.py) map event kinds to local routes. |
| Operations | [Jobs](../../backend/accounts/jobs.py), [delivery](../../backend/accounts/delivery.py) and [staff operations](../../backend/accounts/operations.py) implement scheduled work, mail and controls. |

## 2. Data design

[Full ERD](diagrams/19-erd.svg) · [Ledger relationships](diagrams/20-ledger.svg) · [Dictionary](DATA_DICTIONARY.md)

User is the principal. Profile and alert preferences are optional one-to-one extensions. Expected sources can be many. User permissions and groups use Django join tables. Session digests, mail tasks, staff audit events and worker pulses serve different retention and access needs.

Account → statement → posting preserves provenance without repeating bank labels on each transaction. Statement audit JSON deliberately retains source rows and review choices. A corrected category lives in Decision. A linked Income or Payment points to evidence with a unique posting reference within that table. These relationships serve different purposes. Ownership checks and direction rules complement database constraints. Multiple positive goal allocations can share posting capacity. A negative entry has no posting.

A Budget is keyed by owner, month, category and scope. A Bill is a schedule, a Payment is matched evidence, and a Review holds a merchant decision. Notification links are derived from a fixed table, keeping arbitrary destinations out of inbox data. A soft-deleted event retains its digest. Derived classifications, rates and forecasts can be recomputed without rewriting the ledger.

The [context DFD](diagrams/05-context.svg) shows people and mail exchange. [Level 1](diagrams/06-processes.svg) groups logical stores by purpose. [Import](diagrams/07-import-data.svg) and [analysis](diagrams/08-analysis-data.svg) decompose the main evidence paths. Logical DFD stores share PostgreSQL. The [use cases](diagrams/17-use-cases.svg) model actors and the [class view](diagrams/18-classes.svg) focuses on the request boundary.

## 3. Trust and session lifecycle

[Sequence](diagrams/09-auth.svg) · [Public and private API contract](../../API.md)

Registration normalizes email and serializes concurrent attempts with an advisory lock. The model retains Django's username. Email login uses a case-insensitive lookup. Password validation includes a minimum of 12 characters, a 256-character input limit, similarity, common and numeric checks. Production requires verification. A legacy null verification state is accepted. Explicit false blocks access until verification or successful reset.

The client obtains a CSRF value and cookie before writes. Public identity operations still enforce CSRF. Successful login issues a five-minute HS256 bearer JWT with session ID and expiry plus a separate opaque refresh credential in an HttpOnly, SameSite Strict cookie scoped to /api/auth/. The server stores its digest. Requests verify the session is active, unexpired, unrevoked and attached to an eligible user. Rotation locks and revokes the old session, retaining its family and original seven-day expiry. An invalid refresh returns 401. Logout revokes the family. Password replacement revokes all API sessions for the user. The client coordinates pending refreshes and allows one retry of eligible 403 responses, distinguishing CSRF failures and checking account continuity.

Authentication alone is insufficient for access. [PrivateViewSet](../../backend/accounts/views.py) filters by request user and sets the owner on writes. Aggregate views validate related IDs and scope queries explicitly. Posting retrieval checks owner across posting, statement and bank. Role checks restrict administrative changes. Operators with account-change permission may act on ordinary users. Only superusers may target staff or superusers. A serialized suspension check protects the last active staff superuser.

## 4. Endpoint inventory

Routes below are relative to `/api/` with trailing slashes. See [URL configuration](../../backend/config/urls.py) including the DRF SimpleRouter. Read operations use GET unless specified. JSON is the default. Endpoint responses use no-store. The private rows require bearer authentication. OPTIONS and implicit HEAD are omitted.

### Public and identity routes

| Method | Path | Request and result |
|---|---|---|
| GET | health/ | Liveness status |
| GET | ready/ | Database check and production Redis ping, generic 503 on failure |
| GET | auth/csrf/ | CSRF token and cookie |
| POST | auth/register/ | Email and password, generic acknowledgement |
| POST | auth/resend/ | Email, generic acknowledgement |
| POST | auth/verify/ | User ID as uid, token and original password, then sign in separately |
| POST | auth/login/ | Email and password, access token and user ID plus cookie |
| POST | auth/refresh/ | Cookie and empty object, rotating session response |
| POST | auth/logout/ | Cookie and empty object, clears cookie and returns 204 |
| POST | auth/forgot/ | Email, generic response and conditional reset task |
| POST | auth/reset/ | uid, token and replacement password, invalidates sessions |

### Private routes

| Method | Path | Request and result |
|---|---|---|
| GET, PATCH | auth/me/ | Read or update name, theme, occupation, optional salary and savings target, completion and up to 25 expected sources |
| POST | auth/avatar/ | Multipart avatar, validated JPEG or PNG up to 2 MiB |
| POST | auth/change/ | Current password field current and replacement field password |
| GET, POST | banking/accounts/ | List or create with bank, alias, kind and optional last_four |
| GET, PATCH | banking/accounts/{id}/ | Retrieve or update one owned account |
| POST | banking/accounts/{id}/extract/ | Multipart file and optional PDF password, returns imported summary or signed ticket and header suggestion |
| POST | banking/accounts/{id}/review/ | Ticket and options, returns interpreted rows, balance warnings, readiness and revision |
| POST | banking/accounts/{id}/confirm/ | Same input plus revision and conditional acknowledge, returns import summary |
| GET | banking/history/ | Newest import summaries, omitting private audit tables |
| GET | banking/postings/ | Latest 100 postings with categories and references |
| GET, POST | intelligence/{period}/{account}/ | Monthly report or action income, decision, rule, remove_income or remove_rule |
| GET, POST | budgets/{period}/ | Overview or create, edit, delete, copy, dismiss, restore or reset |
| GET, POST | goals/ | Overview or create, edit, archive, restore, delete, add, change or remove |
| GET, POST | recurring/ | Plans and evidence or create, confirm, reject, dismiss, edit, pause, resume or cancel |
| POST | reports/ | Period, start, optional custom end and account, returns comparison and ledger |
| POST | reports/export/ | Same filters with file pdf, xlsx or csv, returns attachment |
| GET, POST | notifications/ | Unread count and latest four unread, or list, read, unread, all, delete or preferences |
| POST | notifications/check/ | Evaluate this owner's checks and return created count |

Monthly period paths use YYYY-MM. Account 0 selects all. A report period is monthly, quarterly, yearly or custom. For example, this read-only JSON request selects the quarter containing the supplied date.

```json
{"period":"quarterly","start":"2026-05-01","account":0}
```

Write actions carry an action discriminator. For example, a monthly budget create body might be `{"action":"create","category":"Food","limit":"3500.00"}`. A goal history change also requires the current version, goal and entry IDs, replacement values and confirmation. Refresh the resource after mutations. Inbox POST supports status, kind, search and page with ten results per page. Admin at `/admin/` uses Django staff sessions.

## 5. Transaction boundaries and exceptional paths

- [Import sequence](diagrams/10-import.svg). A parser child receives bounded input through standard input. Production adds a private Unix socket service. Signed previews expire after 1,800 seconds and carry sensitive table values. A signature supplies integrity only. Confirmation locks the user then the bank. A fresh import returns 201 and exact replay returns the prior summary. Tracked failures may emit a separate failure alert outside the rolled-back commit.
- [Salary sequence](diagrams/11-salary.svg). The server rechecks owner, month, direction and duplicates. A confirmed record suppresses suggestions for that month across banks. Category changes on a linked receipt require resolving that receipt first.
- [Export sequence](diagrams/12-export.svg). The server rebuilds the report per download. Current and comparison rows are bounded together. The posting and receipt limits are 10,000 each. Accounts, personal rules, goals and active plans have 500-item guards in their respective paths. Spreadsheet writers protect user text. Changing data between screen load and export may change results.
- Validation failures generally return 400, inaccessible owned objects 404, stale previews or versions 409, oversized requests 413 and throttled requests 429. CSRF failures return 403. No client-provided owner or calculated total authorizes a write.

## 6. Runtime and operations

Development uses Vite's API proxy and Django with a loopback PostgreSQL server. The default private mail outbox can be replaced by SMTP. Production settings require explicit secrets and host values, enforce the trusted proxy and secure cookies, and configure CSP and HSTS. Rate enforcement uses Redis rolling windows. Registration, login and recovery have address and IP controls. The standard production user limit is 180/minute. Specialized examples include extraction at 12/minute, reports at 30/minute, inbox at 90/minute and manual notification checks at 3/minute.

The [Compose specification](../../compose.production.yaml) separates migration from runtime grants. Nginx serves the SPA, routes the API and restricts staff access. The API and parser share a socket volume. The parser has no network. The mail worker has outbound connectivity. A persistent PostgreSQL volume and Redis counters volume outlive container restarts by design.

The schedule worker checks hourly alert and daily cleanup jobs. Mail is eligible every five seconds with up to 25 tasks per tick. Advisory locks prevent overlapping job execution. Worker health combines failure state and last success. A mail task checks account state, fingerprint and age before delivery. Failed sends back off exponentially with a six-attempt limit. Verification and reset proofs expire after 30 minutes. Financial reminders stay inside the application.

[Deployment and recovery](../../DEPLOYMENT.md) describes encrypted backups, isolated restore checks, operational prerequisites and release gates. The architecture describes intended container operation. The evidence available here does not establish that this topology is running.
