# Finora - Intelligent Personal Finance Management System

**Master of Computer Applications · Final-year project report**

| Submission detail | To be completed |
|---|---|
| Student | [Student name] |
| Registration number | [Registration number] |
| Department | [Department name] |
| Institution | [College name] |
| University | [University name] |
| Project guide | [Guide name and designation] |
| Academic year | [Academic year] |
| Submission | [Place and date] |

**Technical baseline** · Repository revision `8334405` through Phase 12. Academic verification completed 18 December 2026. All examples are synthetic. The deployment chapter describes configuration and release requirements.

## Abstract

A bank statement records movements of money, but several movements can represent one economic event. A transfer between a person's two accounts produces a debit and a credit. Counting them as spending and earnings inflates both measures. Finora addresses this problem by preserving bank postings separately from the decisions that interpret them. A user reviews extracted statement rows before confirmation, then examines classifications, possible salary payments and other receipts. Budgets, goal contributions and recurring commitments remain distinct from recorded expenses.

The system combines a React interface, Django REST APIs and PostgreSQL. Local rules use merchant terms, direction, payer history and dates. Users can inspect reasons and correct decisions. A synthetic twelve-month demonstration exercises the workflow without personal statements. Verification covers reconciliation, duplicate handling, access control, concurrency and report exports. The project establishes a reproducible local implementation. It does not measure classification accuracy on a representative population or establish production readiness.

**Keywords** · personal finance, statement reconciliation, transaction classification, income confirmation, budgeting, relational integrity.

## Contents

| Chapter | Subject |
|---|---|
| 1 | Introduction, problem and objectives |
| 2 | Existing process, proposed system and feasibility |
| 3 | Software requirements and acceptance |
| 4 | Architecture, data flows and interfaces |
| 5 | Implementation by phase |
| 6 | Financial algorithms and worked examples |
| 7 | Database design and integrity |
| 8 | Testing and results |
| 9 | Demonstration and screenshot plan |
| 10 | Limitations and future enhancements |
| 11 | Conclusion |
| 12 | References and supporting materials |

The complete requirements, system design and algorithms appear below. Appendix A contains the physical dictionary. Appendix B indexes every Django test. The [diagram atlas](diagrams/README.md) supplies 20 vector figures and editable sources.

## Chapter 1. Introduction, problem and objectives

### 1.1 Background

Personal finance analysis depends on how entries are interpreted. A rent receipt and an own-account transfer may both appear as credits. An EMI and a movement into a savings account may both appear as debits. File formatting, overlapping exports and incomplete dates can obscure the difference. A useful system needs to preserve the original evidence and make its interpretation inspectable.

### 1.2 Problem statement

How can a user combine statements from several personal accounts into a monthly view that separates gross bank movement, recognized income, classified spending and future commitments, while retaining control over uncertain classifications and overlapping imports?

Consider a salary credited to one bank and partly transferred to another. The user wants both account statements to reconcile and only one salary to appear. Later, allocating part of that salary to a goal must leave both statements unchanged. This scenario motivates the separation between evidence, interpretation and plans.

### 1.3 Objectives

1. Extract bounded digital statements, preserve their provenance and require explicit confirmation before posting.
2. Explain salary proposals and transaction classifications, supporting correction and voluntary income decisions.
3. Derive consistent totals across the dashboard, budgets and reports, retaining coverage warnings.
4. Track goals, expected bills and reminders without initiating payments.
5. Protect owner boundaries and verify critical operations with synthetic, reproducible tests.

## Chapter 2. Existing process, proposed system and feasibility

### 2.1 Comparison process

The comparison baseline is a manual workflow in which a person downloads separate bank statements, copies rows into a spreadsheet, labels entries and calculates monthly totals. This is an analytical baseline. No field survey, market-share claim or measured time saving is assumed.

| Manual task | Failure illustrated by the baseline | Finora response |
|---|---|---|
| Combine two export periods | A shared line appears twice | File digest and row-level overlap review |
| Sum bank credits | Transfer proceeds resemble earnings | Paired references, credit classification and receipt decisions |
| Forecast bills | Missing statement rows can look like missed payments | Due schedule with matched and unverified states |
| Track savings | A virtual earmark can be mistaken for a debit | Independent goal ledger with balance validation |
| Compare months | A partial month can appear unusually cheap | Boundary checks and visible coverage limitations |

### 2.2 Proposed solution and scope

The user supplies digital statements and chooses the account. Finora extracts a table, supports correction, checks balances and retains accepted rows. Interpretation is computed from postings, personal rules and confirmed decisions. The same monthly calculation feeds planning and analysis. The scope includes registration, private profiles, bank accounts, reports, alerts, local demonstration and operational tooling. It excludes direct bank access, payment execution, portfolio trading and financial advice.

### 2.3 Feasibility assessment

| Dimension | Basis for assessment | Remaining condition |
|---|---|---|
| Technical | The local project includes a relational schema, implemented parser and tested reporting flow. | Real bank layouts vary. Each additional layout needs synthetic regression fixtures. |
| Operational | Review, editable mappings and optional salary decisions let users resolve ambiguity. | Users must understand the selected account, coverage and duplicate choices. No user study has quantified ease of use. |
| Economic | The demonstrated workflow uses local software and requires no external inference service. | Hosting, certificate management, SMTP, support and backup costs have no validated budget. |
| Schedule | Twelve implementation phases supply a working baseline and synthetic rehearsal. | Release verification and any institutional submission deadlines remain separate tasks. |
| Privacy and governance | Access checks, private exports and synthetic fixtures reduce unnecessary disclosure. | Real deployment needs retention, consent, recovery and incident procedures appropriate to its context. No regulatory certification is claimed. |

## Chapter 3. Software requirements and acceptance

**Finora - Intelligent Personal Finance Management System**  
Baseline 8334405 · MCA submission · Scope through Phase 12

### 3.1 Purpose and product perspective

This specification describes the implemented personal finance web application. It is for students, examiners, developers and operators. “Shall” denotes a verifiable baseline behavior. Future ideas in the report are outside acceptance. A posting is an imported bank line. A receipt is an income confirmation. An allocation is a planning entry. Coverage describes evidence available in a selected period.

The product consumes user-supplied files and manual decisions. Users need a browser, an account, and suitable digital statements for automated import. They may use planning tools without an import. Bank systems are outside the integration boundary. Control of a Finora account does not establish legal ownership of an uploaded statement.

### 3.2 Actors and access

| Actor | Goals | Boundary |
|---|---|---|
| Visitor | Read public previews, register, verify, recover access | Public routes and identity operations |
| Account holder | Maintain profile, import, analyse, allocate, review alerts, export | Own records and related objects only |
| Authorized staff | Activate, suspend and revoke sessions | Permission checks, stronger checks for staff targets |
| Local demonstrator | Provision and remove a synthetic identity | Development settings, loopback and matching proof |
| Operator | Configure roles, run jobs, check readiness and rehearse recovery | Management commands and restricted infrastructure |
| SMTP relay | Accept account verification and reset mail | Account delivery only |

### 3.3 Functional requirements and acceptance

The last column identifies observable acceptance criteria. [Test cases](TEST_CASES.md) map the requirement identifiers to source evidence.

| ID | The system shall | Acceptance |
|---|---|---|
| FR01 | Serve public landing and Features pages and guard workspace routes | A signed-out protected deep link reaches authentication. Public previews are labelled. |
| FR02 | Register by email, enforce password checks and support verification and resend | Repeated registration returns a generic response. Pending accounts cannot log in. |
| FR03 | Authenticate, restore, rotate and terminate API sessions | A consumed refresh credential fails on reuse. Logout revokes its family. |
| FR04 | Support recovery and authenticated password changes | Invalid proof is rejected. A valid replacement revokes sessions and creates a security event in the inbox. |
| FR05 | Allow optional onboarding, expected sources, theme, name and avatar changes | Skipping onboarding is possible. Expected pay creates no posting. Invalid images fail. |
| FR06 | Keep multiple private accounts with bank, alias, type and optional suffix | The suffix accepts four digits or blank. Another owner cannot retrieve an account. |
| FR07 | Extract PDF, CSV and XLSX and suggest bank-specific or generic mappings | Text-based and protected samples can be reviewed. Unsupported content fails safely. |
| FR08 | Accept mapping changes, row edits, exclusions, duplicate decisions and balance checks | Unresolved duplicate choices block import. Conflicting balances require acknowledgement. |
| FR09 | Require confirmation before atomic import and expose history and ledger | Reconfirming the same file for one account creates no additional posting. |
| FR10 | Classify postings and support personal rules and manual decisions | A manual category survives subsequent analysis. Transfers stay separate from purchases. |
| FR11 | Rank salary evidence and support voluntary confirmation, rejection, replacement and external entry | One salary per owner-month, with a visible explanation before confirmation. |
| FR12 | Record other linked or external income and compare months by account | One linked deposit contributes once. A single-account view omits external receipts. |
| FR13 | Create, edit, remove, copy and override recurring budget limits | A monthly exception preserves subsequent series values. Overall and categories are never added together. |
| FR14 | Suggest limits, calculate usage and show pace, thresholds and coverage | Suggestions require action. Zero limits and overspending remain distinguishable. |
| FR15 | Maintain, archive, restore and delete goals with priorities and deadlines | Reaching target shows completion. Permanent deletion requires confirmation. |
| FR16 | Track contributions, withdrawals, posting links and estimates | Over-allocation and negative running balances fail without partial writes. |
| FR17 | Detect recurring debits and support review and manual plan lifecycle | Rejected series stay suppressed. Cancelled plans cannot resume. |
| FR18 | Match payments and expose estimates, reminders and uncertainty | A debit satisfies at most one occurrence. A past gap displays unverified status. |
| FR19 | Compare monthly, quarterly, yearly and custom reports with charts and ledger | Invalid filters fail. Observed zero differs from absent data. |
| FR20 | Provide printable results and PDF, XLSX and CSV downloads | Reports carry scope, INR and coverage. User-controlled spreadsheet text stays literal. |
| FR21 | Generate and manage searchable alerts with preferences and pagination | Rechecking the same event preserves a single key. Essential security alerts stay enabled. |
| FR22 | Expose restricted account controls, operational checks and workers | Last active staff superuser is protected. Failed dependencies affect readiness. |
| FR23 | Provide guarded local demo creation and cleanup | Repeated seeding preserves user choices. Cleanup refuses production or an unverified identity. |

### 3.4 Quality requirements

| ID | Constraint and measurable check |
|---|---|
| N01 Accuracy | Use Decimal INR at the service boundary, two-place stored money, calendar months in Asia/Kolkata and string amounts in API representations. Validate sums using [worked examples](ALGORITHMS.md). |
| N02 Confidentiality | Derive owner from authentication, scope all private reads including exports and validate related ownership. Exclude credentials, tickets and statement contents from logs and public previews. |
| N03 Session safety | Require CSRF validation for unsafe API calls. Check active server session on bearer use. In production require configured host, trusted proxy, HTTPS, secure cookies and Redis throttling. |
| N04 Integrity | Revalidate signed previews on commit. Use transactions, locks, uniqueness and versions where implemented. Failed imports must preserve existing postings. |
| N05 Bounded work | Limit a statement to 2 MiB, extracted tables to 1,100 rows and 32 columns, review to 1,000 transaction rows and custom reports to 366 inclusive days. Reject excess scope explicitly. |
| N06 Usability | Provide keyboard controls, visible focus, light and dark themes, responsive navigation, loading, empty, error and uncertainty states. Inspect the Chrome matrix and reduced motion behavior. No accessibility certification is implied. |
| N07 Recoverability | Keep durable mail tasks, job pulses, persistent deployment volumes and an isolated encrypted restore procedure. A failed worker health check requires investigation. |
| N08 Maintainability | Keep app-specific services, migration history, dependency locks, automated checks and synthetic fixtures reproducible. Require additive schema evolution for existing records. |
| N09 Explainability | Show reasons and confidence for proposals and distinguish recorded, estimated, expected and manually confirmed values. No automatic transfer or credit instruction follows a forecast. |

### 3.5 External interfaces and environment

| Area | Supported baseline or prerequisite |
|---|---|
| Workstation | Processor and OS compatible with the installed Python, Node and PostgreSQL builds. A keyboard, display and modern browser are sufficient for the client. Chrome is required by the regression scripts. |
| Server capacity | Writable private storage for PostgreSQL, retained audits, backups and temporary work. Size CPU, memory and storage from concurrent imports, history and retention. No benchmark establishes a minimum CPU, RAM or disk size. |
| Development | Python 3.13, PostgreSQL 17, Node.js 22.12+ per repository setup, npm and isolated virtual environment. Local ports 5173, 8001 and 55432. |
| Backend | Django 5.2.20, DRF 3.18.3, psycopg 3.3.10, PyJWT 2.15.1, pandas 3.1.2, openpyxl 3.1.5, pdfplumber 0.11.11 and ReportLab 5.1.3 per [runtime lock](../../backend/requirements.txt). |
| Client | React 19, Vite 7, TypeScript, React Router 7, Recharts 3 and local Manrope assets. See [manifest](../../frontend/package.json) and [lock](../../frontend/package-lock.json). |
| Production design | Linux containers with Compose, TLS certificate and DNS, Nginx, Gunicorn, PostgreSQL 17, Redis 7.4, SMTP, private networks and separate database roles. See [deployment guide](../../DEPLOYMENT.md). |
| Inputs and outputs | Same-origin JSON, multipart files and binary downloads. Day-first or ISO import dates, ISO API dates, YYYY-MM planning periods. Only the supplied files establish transaction history. |

### 3.6 Principal acceptance scenarios

**UC1 · Review a statement.** Given an authenticated owner and an account, upload a file, inspect the proposed columns, resolve issues, check balances and confirm. A valid commit creates an audit and its postings. On expiry repeat extraction. On changed evidence repeat review. On exact replay return the existing result.

**UC2 · Explain a month.** Given owned history, choose a month, compare deposits with income, inspect candidate evidence, then optionally link the salary. The updated month counts one receipt. Reanalysis respects prior decisions. With no salary, review can end without a write.

**UC3 · Plan against spending.** Given classified expenses, inspect a budget proposal, adjust and save it, then record a virtual contribution. Reopening the ledger shows identical postings. An invalid withdrawal leaves the saved total unchanged.

**UC4 · Produce a report.** Select a range and an owned account or all accounts. Review coverage, compare equivalent periods and export the chosen format. Another owner's account is unavailable. Excessive ranges require narrower filters.

### 3.7 Exclusions and dependencies

Availability depends on the local services or a correctly provisioned private deployment. Verification and recovery depend on delivery configuration. A valid partial statement can still omit activity. There is no bank synchronization, funds transfer, OCR guarantee, trained model, investment advice, uptime target or certified production capacity in this baseline.

## Chapter 4. Architecture, data flows and interfaces

![Development architecture](diagrams/01-development.svg)

*Figure 1. The browser reaches a single development origin. Django performs financial operations and delegates file parsing.*

### 4.1 Logical structure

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

### 4.2 Data design

[Full ERD](diagrams/19-erd.svg) · [Ledger relationships](diagrams/20-ledger.svg) · [Dictionary](DATA_DICTIONARY.md)

User is the principal. Profile and alert preferences are optional one-to-one extensions. Expected sources can be many. User permissions and groups use Django join tables. Session digests, mail tasks, staff audit events and worker pulses serve different retention and access needs.

Account → statement → posting preserves provenance without repeating bank labels on each transaction. Statement audit JSON deliberately retains source rows and review choices. A corrected category lives in Decision. A linked Income or Payment points to evidence with a unique posting reference within that table. These relationships serve different purposes. Ownership checks and direction rules complement database constraints. Multiple positive goal allocations can share posting capacity. A negative entry has no posting.

A Budget is keyed by owner, month, category and scope. A Bill is a schedule, a Payment is matched evidence, and a Review holds a merchant decision. Notification links are derived from a fixed table, keeping arbitrary destinations out of inbox data. A soft-deleted event retains its digest. Derived classifications, rates and forecasts can be recomputed without rewriting the ledger.

The [context DFD](diagrams/05-context.svg) shows people and mail exchange. [Level 1](diagrams/06-processes.svg) groups logical stores by purpose. [Import](diagrams/07-import-data.svg) and [analysis](diagrams/08-analysis-data.svg) decompose the main evidence paths. Logical DFD stores share PostgreSQL. The [use cases](diagrams/17-use-cases.svg) model actors and the [class view](diagrams/18-classes.svg) focuses on the request boundary.

### 4.3 Trust and session lifecycle

[Sequence](diagrams/09-auth.svg) · [Public and private API contract](../../API.md)

Registration normalizes email and serializes concurrent attempts with an advisory lock. The model retains Django's username. Email login uses a case-insensitive lookup. Password validation includes a minimum of 12 characters, a 256-character input limit, similarity, common and numeric checks. Production requires verification. A legacy null verification state is accepted. Explicit false blocks access until verification or successful reset.

The client obtains a CSRF value and cookie before writes. Public identity operations still enforce CSRF. Successful login issues a five-minute HS256 bearer JWT with session ID and expiry plus a separate opaque refresh credential in an HttpOnly, SameSite Strict cookie scoped to /api/auth/. The server stores its digest. Requests verify the session is active, unexpired, unrevoked and attached to an eligible user. Rotation locks and revokes the old session, retaining its family and original seven-day expiry. An invalid refresh returns 401. Logout revokes the family. Password replacement revokes all API sessions for the user. The client coordinates pending refreshes and allows one retry of eligible 403 responses, distinguishing CSRF failures and checking account continuity.

Authentication alone is insufficient for access. [PrivateViewSet](../../backend/accounts/views.py) filters by request user and sets the owner on writes. Aggregate views validate related IDs and scope queries explicitly. Posting retrieval checks owner across posting, statement and bank. Role checks restrict administrative changes. Operators with account-change permission may act on ordinary users. Only superusers may target staff or superusers. A serialized suspension check protects the last active staff superuser.

### 4.4 Endpoint inventory

Routes below are relative to `/api/` with trailing slashes. See [URL configuration](../../backend/config/urls.py) including the DRF SimpleRouter. Read operations use GET unless specified. JSON is the default. Endpoint responses use no-store. The private rows require bearer authentication. OPTIONS and implicit HEAD are omitted.

#### Public and identity routes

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

#### Private routes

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

### 4.5 Transaction boundaries and exceptional paths

- [Import sequence](diagrams/10-import.svg). A parser child receives bounded input through standard input. Production adds a private Unix socket service. Signed previews expire after 1,800 seconds and carry sensitive table values. A signature supplies integrity only. Confirmation locks the user then the bank. A fresh import returns 201 and exact replay returns the prior summary. Tracked failures may emit a separate failure alert outside the rolled-back commit.
- [Salary sequence](diagrams/11-salary.svg). The server rechecks owner, month, direction and duplicates. A confirmed record suppresses suggestions for that month across banks. Category changes on a linked receipt require resolving that receipt first.
- [Export sequence](diagrams/12-export.svg). The server rebuilds the report per download. Current and comparison rows are bounded together. The posting and receipt limits are 10,000 each. Accounts, personal rules, goals and active plans have 500-item guards in their respective paths. Spreadsheet writers protect user text. Changing data between screen load and export may change results.
- Validation failures generally return 400, inaccessible owned objects 404, stale previews or versions 409, oversized requests 413 and throttled requests 429. CSRF failures return 403. No client-provided owner or calculated total authorizes a write.

### 4.6 Runtime and operations

Development uses Vite's API proxy and Django with a loopback PostgreSQL server. The default private mail outbox can be replaced by SMTP. Production settings require explicit secrets and host values, enforce the trusted proxy and secure cookies, and configure CSP and HSTS. Rate enforcement uses Redis rolling windows. Registration, login and recovery have address and IP controls. The standard production user limit is 180/minute. Specialized examples include extraction at 12/minute, reports at 30/minute, inbox at 90/minute and manual notification checks at 3/minute.

The [Compose specification](../../compose.production.yaml) separates migration from runtime grants. Nginx serves the SPA, routes the API and restricts staff access. The API and parser share a socket volume. The parser has no network. The mail worker has outbound connectivity. A persistent PostgreSQL volume and Redis counters volume outlive container restarts by design.

The schedule worker checks hourly alert and daily cleanup jobs. Mail is eligible every five seconds with up to 25 tasks per tick. Advisory locks prevent overlapping job execution. Worker health combines failure state and last success. A mail task checks account state, fingerprint and age before delivery. Failed sends back off exponentially with a six-attempt limit. Verification and reset proofs expire after 30 minutes. Financial reminders stay inside the application.

[Deployment and recovery](../../DEPLOYMENT.md) describes encrypted backups, isolated restore checks, operational prerequisites and release gates. The architecture describes intended container operation. The evidence available here does not establish that this topology is running.

![Production configuration](diagrams/02-production.svg)

*Figure 2. Proposed runtime boundaries. Container startup and production operation require separate verification.*

## Chapter 5. Implementation by phase

The table traces capabilities in the current tree. Its phase labels organize the project history. The present code includes subsequent hardening of earlier features.

| Phase | Implemented contribution | Primary evidence |
|---|---|---|
| 1 | Modular Django apps, custom identity, PostgreSQL, health route, INR and Kolkata conventions, React workspace | [Settings](../../backend/config/settings.py), [routing](../../frontend/main.tsx) |
| 2 | Authentication, profile, optional expected income, theme and password workflows | [Account views](../../backend/accounts/api.py), [account UI](../../frontend/account.tsx) |
| 3 | Multiple bank accounts, statement extraction, editable review, reconciliation, commit, history and ledger | [Banking](../../frontend/banking.tsx), [review](../../backend/banking/review.py) |
| 4 | Directional rules, category decisions, multi-account salary review and other income | [Intelligence API](../../backend/intelligence/views.py), [Insights UI](../../frontend/insights.tsx) |
| 5 | Effective monthly budgets, series exceptions, suggestions, pace and warnings | [Budget API](../../backend/budgets/views.py), [budget UI](../../frontend/budgets.tsx) |
| 5.1 | Dedicated public Features route and signed-in navigation | [Features](../../frontend/features.tsx), [navigation regression](../../frontend/navigation.smoke.cjs) |
| 6 | Goal lifecycle, contribution history, shared posting limits and milestone progress | [Goal API](../../backend/goals/views.py), [goal UI](../../frontend/goals.tsx) |
| 7 | Merchant cadence, review decisions, active and paused plans, cancellation and payment matching | [Recurring API](../../backend/recurring/views.py), [recurring UI](../../frontend/recurring.tsx) |
| 8 | Date and account filters, comparisons, charts, merchant rankings, printable and downloadable reports | [Report UI](../../frontend/reports.tsx), [export writers](../../backend/reports/exports.py) |
| 9 | In-app bell, read states, preferences, generation checks and event deduplication | [Inbox](../../frontend/notifications.tsx), [checks](../../backend/notifications/checks.py) |
| 10 | Emerald and navy surfaces, responsive sidebar and drawer, keyboard use, motion controls and chart alternatives | [Styles](../../frontend/premium.css), [design tests](../../frontend/design.smoke.cjs) |
| 11 | Verification, durable mail, restricted staff actions, worker jobs and infrastructure configuration | [Production settings](../../backend/config/production.py), [Compose](../../compose.production.yaml) |
| 11.1 | Release checks, smoke workflow and local verification record | [Workflow](../../.github/workflows/verify.yml), [release gates](../../DEPLOYMENT.md) |
| 12 | Guarded fixture creation, reconciled synthetic statements and interactive demonstration | [Command](../../backend/accounts/management/commands/seed_demo.py), [generator](../../backend/accounts/demo.py) |

### 5.1 How modules cooperate

When an owner corrects a merchant category, the system stores a decision beside the posting. A fresh monthly analysis classifies the same posting using the correction. Budget usage and report rankings are recalculated on subsequent reads. Neither a second import nor an adjustment to the original amount is needed. A previously generated alert remains an event from its original check.

The dashboard's analytics and intelligence route aliases both lead to the Insights component. The monthly analysis and reporting services provide the calculations. Report merchants are normalized descriptions ranked by classified spending, limited to the top ten. Similar names can group distinct merchants.

## Chapter 6. Financial algorithms and worked examples

The examples below are invented arithmetic exercises. Finora uses local rules, counts and calendar arithmetic. A confidence score ranks evidence. It has no measured probability interpretation. Neither training nor an external inference service appears in these paths.

### 6.1 Statement interpretation and confirmation

Sources include [worker](../../backend/banking/worker.py), [review](../../backend/banking/review.py) and [account actions](../../backend/banking/views.py).

```text
extract bounded rows using the parser selected by extension
for each of the first 30 possible header rows
    strip punctuation and case, compare bank and general aliases
    score one point per unambiguous mapped field
choose maximum score, breaking ties toward the first row
verify signed source, owner, account and age on review and confirmation
apply mapping, corrections and exclusions to the extracted values
parse day and Decimal amounts, retaining row errors
fingerprint = SHA256(normalized date + "|" + signed amount)
compare counts within source and existing postings of this account
require keep or another explicit resolution for ambiguous matches
reconcile in selected chronological direction
under owner then account locks
    return prior import if file digest already exists for this account
    rebuild review and compare signed revision
    require ready rows and acknowledgement of outstanding warnings
    create statement audit and accepted postings
    capture payment matches and emit import event in the same transaction
```

SBI, HDFC, ICICI, Axis, Kotak and Canara profiles supplement common headers. The user can change the header and mapping. CSV uses a width check before pandas parsing. XLSX uses openpyxl with a single-sheet requirement, a 150-entry archive limit and 12 MiB expanded-size guard. PDF extraction uses pdfplumber with a 40-page maximum. Description-only continuation lines append to the preceding row. PDF text and tables are supported. Scanned pages require another export. Amounts may be split debit and credit or signed with direction. An exclusion breaks balance continuity. A skipped existing row can still support reconciliation of the source balance. A skip requires an existing match. A repeated date and value can represent two genuine purchases, so the fingerprint alone cannot authorize deletion.

With opening ₹1,000, a debit of ₹125.50 and credit of ₹25.50 imply successive balances ₹874.50 and ₹900. An observed ₹890 closing value merits review. A missing balance limits what is verifiable. A stale revision returns a conflict. The original file digest, line, source values and choices support later explanation.

### 6.2 Classification and linked income

See [rules](../../backend/intelligence/rules.py), [monthly calculations](../../backend/intelligence/analysis.py) and [income validation](../../backend/intelligence/views.py).

```text
scope posting, statement and account to the same owner
prefer an explicit category decision
then consider paired transfer, reversal, own-transfer and financing evidence
then test personal rules newest first for the matching direction
then test payroll, other income or spending terms and transfer fallback
otherwise return Uncategorized
for each in-scope posting
    accumulate gross credits or absolute debits
    if linked to a receipt, leave the receipt to count it
    else if credit matches an external receipt by date and amount, flag it
    else if Other Income, add the credit once
    else if in SPENDING, subtract the signed debit into category spending
add visible confirmed receipts once, split by Salary versus other kinds
```

An opposite amount on the same date at another owned account with the same reference supports a transfer when the trimmed reference has at least six characters. A manual classification can take priority. A linked income record takes precedence in the monthly display. Expense categories cover food, groceries, shopping, travel, fuel, bills, rent, healthcare, education, entertainment and EMI. Investment, cash withdrawal, refund, transfer and unknown movements are outside this expense set. A recognized other-income keyword can contribute while still flagged uncertain.

For a ₹50,000 confirmed salary, ₹1,000 linked freelance receipt, ₹12,000 rent, ₹500 refund and ₹4,000 transfer between two included accounts, deposits are ₹55,500 and withdrawals ₹16,000. Income is ₹51,000, expenses ₹12,000 and savings ₹39,000. The refund does not reverse previously classified spending automatically. External receipts appear only across all accounts. Their date and amount check may conflate genuinely separate credits.

### 6.3 Salary review

```text
history = eligible, non-rejected credits grouped by normalized payer
          within the six calendar months preceding the selected month
if a salary is recorded for that month, suppress proposals
for each eligible unlinked unrejected credit without external collision
    consider Salary or non-manually assigned Uncategorized only
    points = 75 for Salary, otherwise 0
    if same payer exists in history
        add min(45, 15 + 15 * distinct historical months)
        add 20 if a prior day is within four by the 31-day wrap rule
        add 15 if within 30 percent of any prior amount
    add 5 on days 1–5 or the last five calendar days
    cap at 99 and retain scores of at least 50 in descending order
```

Payer extraction uses alphabetic tokens of length three or more and removes channel, corporate, month and payroll words. A new payroll-labelled credit on day 1 scores 80. For an unlabelled eligible credit with two earlier payer months, a similar day and amount away from the boundary, the score is 45 + 20 + 15 = 80. A user can reject, choose another eligible credit, enter a manual receipt or leave the decision open. A unique conditional constraint limits salary to one per owner and month. A rejection does not erase the deposit.

### 6.4 Monthly totals, reporting and coverage

```text
income = salary + other
net savings = income - expenses
rate = round_to_two_places(100 * net savings / income) if income else unavailable
partition inclusive report bounds at calendar month ends
sum the monthly slices and recompute the combined rate
compare with the preceding calendar unit or equal-length prior custom interval
```

The example in §2 gives 76.47%. A month with ₹0 income and ₹600 spending gives −₹600 savings and an undefined rate. A quiet ledger and a ledger with offsetting movements are different states. Monthly analysis checks earliest and latest dates per account. [Report aggregation](../../backend/reports/analysis.py) checks both endpoints of each included slice for every included bank. Boundary postings cannot establish continuous coverage. Trends use daily points through 31 inclusive days, then monthly points. The export uses the same build function and selected filters. Search and page state in the browser do not redefine the financial totals.

### 6.5 Budgets

Source [budgets/analysis.py](../../backend/budgets/analysis.py).

```text
select latest series per category up to month, omitting null limits
apply this month's overrides, removing categories with null overrides
use Overall for the summary when present, else sum effective categories
remaining = max(limit - spent, 0)
over = max(spent - limit, 0)
usage = truncate(100 * spent / limit, 2) if limit > 0 else unavailable
warning = highest crossed level among 75, 90, 100 or 100 if overspent
```

₹3,900 against ₹4,000 yields 97.50%, a 90 warning and ₹100 remaining. A zero limit with positive spending still warns. For suggestions, retain months with observed postings among the previous three. With no observed expense return no suggestion. Cap their mean spending at current confirmed receipts when that sum is positive. Multiply the result by each category's historical share. Skip dismissed or already budgeted categories. With ₹30,000 mean, ₹24,000 confirmed and a 20% food share, suggested food is ₹4,800. For the current month, daily allowance divides the nonnegative remainder by days left including today. Pace divides spending by elapsed days including today. No limit is written until accepted. Coverage and the absence of confirmed income constrain interpretation.

### 6.6 Savings allocations

Sources [goal validation](../../backend/goals/views.py) and [progress](../../backend/goals/analysis.py).

```text
lock owner, check goal version and validate optional posting ownership
ensure total linked contributions across goals <= absolute posting amount
replay entries by date then ID from initial balance, rejecting negative prefixes
saved = initial + sum(signed allocations)
remaining = max(target - saved, 0)
progress = truncate(min(100, 100 * saved / target), 2)
required = round_up_to_paise(remaining / max(1, inclusive months to deadline))
```

Archived status takes precedence. Otherwise zero remaining means complete. For ₹20,000 remaining with three inclusive months the required pace is ₹6,666.67. A positive net pace from up to three prior months supports a ceiling estimate of periods needed, counting from the current month. Opening savings are excluded from pace. Withdrawals reduce saved money without releasing posting capacity. A deadline or pacing estimate triggers no transfer.

### 6.7 Recurring detection and matching

Sources [detection](../../backend/recurring/detection.py) and [matching](../../backend/recurring/analysis.py).

```text
group eligible prior-year debits by bank account and cleaned merchant
exclude transfer, reversal, investment and cash-withdrawal evidence
reject intervals below four days
test weekly within one day, then monthly, quarterly and yearly within three
otherwise try integer median interval within one day for at least three rows
require three observations except yearly, which permits two
for unknown merchants require four fixed, uncategorized observations
suggest fixed amount or mean with minimum and maximum
reserve existing Payment rows before considering new candidates
sort in-range matches by day distance, account specificity, bill, due and posting
accept only if both posting and occurrence are still unused
```

Detection scores start at 45, add seven per observation up to five, ten for a recognized category and eight for a fixed amount, capped at 98. Matching uses ±min(3, floor(((custom days or 7) − 1)/2)) days. An anchor on 31 January clamps to February's last valid day and returns to 31 March. Monthly ₹499 implies ₹5,988 annually. Weekly estimates use 52 payments, custom intervals use 365 divided by days. An unmatched past date is unverified. A plan and its match never add another expense.

### 6.8 Alerts and delivery

Sources [checks](../../backend/notifications/checks.py), [event creation](../../backend/notifications/events.py) and [job control](../../backend/accounts/jobs.py).

```text
read current owner preferences under an owner lock
derive event keys from the underlying month, item, due date or milestone
unless mandatory security, suppress disabled event types
get or create (owner, SHA256(kind + ":" + event key))
retain the key after confirmed inbox deletion
```

Budget alerts use a selected 70%, 80% or 90% threshold and distinguish exceeding the limit. Payment lead time is 1, 3 or 7 days. Goal events use 25%, 50%, 75% and 100% plus approaching deadlines within seven days. A spending alert needs positive prior mean and no prior coverage gap. ₹15,000 so far against a three-month mean of ₹10,000 reaches the 1.5× rule. The previous month's summary requires observed postings or receipts. Repeated scheduled checks do not create another copy of the same event.

![Statement review activity](diagrams/13-review.svg)

*Figure 13. The decision points before committing a statement. A declined or unresolved review leaves the ledger unchanged.*

## Chapter 7. Database design and integrity

The schema contains 21 first-party concrete models, three generated join tables and five additional managed Django models. It separates identities, evidence, user choices, virtual plans and delivery state. The [complete ERD](diagrams/19-erd.svg) displays all 29 tables, including isolated operational tables without foreign keys. The [editable source](diagrams/19-erd.puml) lists their fields.

![Ledger relationships](diagrams/20-ledger.svg)

*Figure 20. Evidence relationships. Read each child toward its parent. A unique nullable receipt link permits manual income without a posting.*

### 7.1 Integrity strategy

A foreign key establishes a valid target. The owner check additionally establishes that the caller may use that target. A unique account and digest pair addresses exact import replay, while a statement and source-line pair preserves row identity. Two genuine purchases can have the same date and amount. Consequently the fingerprint is indexed for review and is not a unique key.

A goal can have many allocations. A posting may support contributions to different goals within its absolute amount. Cross-row limits and historical balances require transactional application checks. Conditional uniqueness on confirmed salary and external receipt keys supplies a database backstop. The audit document retains a structured snapshot of source interpretation. It must be treated as private even though the binary upload is not retained.

## Chapter 8. Testing and results

### 8.1 Method

The test basis is the [SRS](SRS.md), Django source, PostgreSQL constraints and React workflows at revision 8334405. Synthetic files and users exercise normal behavior, input boundaries, invalid ownership, conflicting edits and concurrent operations. Unit tests isolate parsers and rules. API integration tests inspect response codes, stored state and rollback. Transaction tests exercise concurrent clients. Chrome scripts cover routing, layout and complete user flows. No personal data or credentials are included in this report.

### 8.2 Verification record

| Evidence | Actual result | Interpretation |
|---|---|---|
| Phase 13 local Django suite | 92 tests passed in 144.488 seconds, no failures reported | Fresh uniquely named PostgreSQL test database with --keepdb. All 92 methods are indexed below. |
| Phase 13 system and migration checks | Django system check reported no issues. Dry-run migration detection returned no changes. | No migration or application change was introduced. |
| Phase 13 data design | All 194 documented columns present. All 36 foreign-key triples matched catalogue metadata. | Includes Django-managed joins. See [type discrepancy](DATA_DICTIONARY.md). |
| Phase 13 figures | 20 SVGs parsed and opened locally in Chrome. No out-of-canvas or overlapping text boxes detected by the geometry check. | Editable source received structural checks. The SVG layout is independent of PlantUML. |
| Phase 12 local frontend verification | TypeScript and Vite build passed. Navigation, banking and design suites passed. Both populated themes and three download formats were exercised. | Prior local run recorded during the demo phase. These application browser suites were not rerun for the documentation pass. |
| Phase 11.1 local rehearsal | [Recorded evidence](../../DEPLOYMENT.md) includes native Redis, Nginx, SMTP sink, role checks and synthetic encrypted recovery. | The tests below use substitutes for some infrastructure, including fake Redis for atomic limit behavior. |
| Production | Unverified | No public deployment. Earlier container CI failure and staging requirements remain separate from these local results. No claim about the latest remote run. |

### 8.3 Acceptance cases

IDs in the last column refer to the method register below or the named Chrome suite. The scenarios summarize assertions across methods. A pass covers the tested inputs only.

| Requirements | Setup and action | Expected observable result | Evidence |
|---|---|---|---|
| FR01, N06 | Navigate directly, go back, resize and switch theme | Protected pages require login. Public history works. No horizontal page overflow at tested widths. | navigation, design |
| FR02–04, N02–03 | Attempt a write without CSRF, reuse verification and refresh credentials, then revoke | Requests fail at the relevant boundary. Rotation consumes the old credential and logout invalidates the family. | 01–02, 05–07, 11–13 |
| FR05 | Save optional preferences and test malformed avatar input | Private profile changes stay scoped. Invalid photos fail validation. | 03–04 |
| FR06–08, N05 | Try masked and unowned accounts, bank header variants, scanned, protected and malformed inputs | Only the owned scope is available. Valid samples yield a review. Invalid content cannot silently post. | 21, 27–35, 38–41 |
| FR09, N04 | Simulate insertion failure and race two confirmation attempts | Failure rolls back statement and postings, with warning recorded. Concurrent replay avoids duplicate posting. | 31–37 |
| FR10–12, N01, N09 | Pair opposite transfers, vary salary, override classification, import after external income | Transfers stay out of income. Receipt counting and correction remain consistent. | 56–64 |
| FR13–14 | Apply series override and skip, copy a month, correct spending and test zero limit | The appropriate month changes. Usage and recommendations reflect available evidence. | 42–47 |
| FR15–16 | Complete and restore a goal, backdate edits and compete for shared posting capacity | Invalid history and excessive allocations are rejected. Valid completion is derived. | 48–55 |
| FR17–18 | Vary recurring amount, advance a month-end plan, compete for a debit and pause | Clamping preserves the anchor. One debit is claimed once. Missing evidence stays uncertain. | 73–84 |
| FR19–20 | Compare calendar periods, filter another account, export formula-like descriptions | Invalid scope fails, classifications agree and spreadsheet text stays literal. | 85–92, banking |
| FR21 | Repeat notification checks, change preferences and delete an alert | One event key survives overlap. Security notices stay enabled. | 65–72 |
| FR22, N07 | Test privileged actions, job overlap, health and oversized bodies | Guarded targets and request limits hold. Jobs respect locks and pulse state. | 14–26 |
| FR23, N08 | Seed twice, reconcile, import six samples and clean up in a test database | Repeated seed preserves state. Seven fresh rows are added. Unrelated account survives. | 08–10 |

### 8.4 Reproduction

With the [development dependencies](../../README.md) and a local test-capable PostgreSQL role, run from backend in PowerShell. These commands create a separate database and leave it intact.

```powershell
$env:FINORA_TEST_DB = "test_finora_" + [guid]::NewGuid().ToString("N")
.\.venv\Scripts\python manage.py check --database default
.\.venv\Scripts\python manage.py makemigrations --check --dry-run
.\.venv\Scripts\python manage.py migrate --check
.\.venv\Scripts\python manage.py test --keepdb
```

For browser regression follow the isolated 5174/8010 instructions in README. Select only a synthetic database. Run npm.cmd run build, then test:navigation, test:banking and test:design with npm.cmd run in frontend. The [navigation script](../../frontend/navigation.smoke.cjs), [banking script](../../frontend/banking.smoke.cjs) and [design script](../../frontend/design.smoke.cjs) cover different workflows. The design matrix includes 1440, 1280, 768, 375 and 320 px in both themes. No formal usability trial, penetration test, load test, model-accuracy study or production uptime measurement follows from these results.

## Chapter 9. Demonstration and screenshot plan

The [walkthrough](../../DEMO.md) describes an isolated synthetic profile, three fictional bank accounts and twelve calendar months ending in a partial current month. The recorded 17 December 2026 demonstration contained 613 postings, 47 confirmed receipts including eleven historical salaries, 84 budget rows, four goals, 48 allocations, four plans, 45 matches and 18 alerts. These are figures from that rehearsal. The date-dependent generator can produce different counts later.

The main demonstration begins with an unconfirmed current salary. Record the difference between deposits and recognized income, confirm the intended deposit, reload and explain the change. Next show the budget and goal screens. Finish by reviewing an overlapping CSV and correcting a deliberately damaged debit in a separate sample. The sample lab contains six files, including an encrypted PDF. The [demo regression](../../backend/accounts/test_demo.py) exercises those files in a separate database.

### 9.1 Screenshot register

Use only the fictional account. Crop browser chrome, addresses, identifying text and files containing credentials. Leave visible chart axes, selected periods and coverage messages. Each slot below is deliberately empty.

| Insert here | Suggested caption |
|---|---|
| [Screenshot S01] | Public Features page showing the implemented workflows. |
| [Screenshot S02] | Optional onboarding with expected income kept separate from postings. |
| [Screenshot S03] | Populated dashboard in light mode before salary confirmation. |
| [Screenshot S04] | The same period in dark mode with monthly comparisons. |
| [Screenshot S05] | Fictional accounts with masked suffixes and import history. |
| [Screenshot S06] | Statement preview showing mapping, correction and duplicate choices. |
| [Screenshot S07] | Salary candidate with pay-date, payer and amount evidence. |
| [Screenshot S08] | Monthly income after confirmation with gross movements shown separately. |
| [Screenshot S09] | Category correction and updated monthly budget utilization. |
| [Screenshot S10] | Goal progress, contribution history and completed milestone. |
| [Screenshot S11] | Upcoming subscription and an unverified past occurrence. |
| [Screenshot S12] | Report comparison, top categories and coverage warning. |
| [Screenshot S13] | Exported report header showing the selected filters and INR. |
| [Screenshot S14] | Notification center with an unread reminder and preference controls. |

## Chapter 10. Limitations and future enhancements

| Current limitation | Proposed future work | Evidence needed before adoption |
|---|---|---|
| Synthetic bank fixtures cover selected layouts. Image-only PDFs are unsupported. | Add local OCR with review thresholds. | Measure date and amount extraction errors on varied synthetic layouts and reject low-quality rows. |
| Rules depend on keywords and payer normalization. | Extend multilingual merchant aliases and evaluate candidate ranking. | Label independent examples and report false positives and missed matches. |
| Boundary dates indicate possible gaps. | Store verified statement coverage intervals where supported. | Check adjacent, overlapping and partial periods against known coverage. |
| Date and amount collisions can represent separate transactions. | Add optional reference and merchant evidence to duplicate review. | Retain legitimate twins and preserve existing import provenance. |
| Current goal status and recurring forecasts can accompany historical reports. | Introduce explicit point-in-time planning snapshots if required. | Reproduce past views after later plan edits without changing actuals. |
| The demonstration is local and production gates remain open. | Rehearse container startup, restart, isolated mail, restore and operational monitoring. | Retain sanitized evidence for the exact release revision. |

None of the proposed enhancements above is part of the evaluated implementation. A future accuracy study would need an independently labelled corpus. Passing unit tests alone cannot provide sensitivity, precision or generalization estimates.

## Chapter 11. Conclusion

Finora's central design decision is to keep each bank movement available for reconciliation while allowing the interpretation of that movement to change. A user can confirm salary, correct a purchase or earmark funds without inventing another bank entry. The same distinction makes period comparisons and exports explainable. Local regression results support the tested implementation and synthetic workflows. Wider statement compatibility, user studies and deployment validation remain open.

## Chapter 12. References and supporting materials

The following primary sources are part of the Finora repository at revision `8334405`. The linked code and tests supply the implementation evidence. No external study or unverified performance claim is used.

1. Finora. [Project setup and financial invariants](../../README.md) and [contributor safeguards](../../AGENTS.md).
2. Finora. [API contract](../../API.md), [URL configuration](../../backend/config/urls.py) and [client transport](../../frontend/api.ts).
3. Finora. [Runtime dependencies](../../backend/requirements.txt), [test dependencies](../../backend/requirements-test.txt) and [client manifest](../../frontend/package.json).
4. Finora. [Bank import review](../../backend/banking/review.py), [classification rules](../../backend/intelligence/rules.py) and [monthly analysis](../../backend/intelligence/analysis.py).
5. Finora. [Budget calculations](../../backend/budgets/analysis.py), [goal calculations](../../backend/goals/analysis.py) and [recurrence](../../backend/recurring/detection.py).
6. Finora. [Report aggregation](../../backend/reports/analysis.py), [download writers](../../backend/reports/exports.py) and [notification checks](../../backend/notifications/checks.py).
7. Finora. [Release evidence and limitations](../../DEPLOYMENT.md), [CI configuration](../../.github/workflows/verify.yml) and [demo instructions](../../DEMO.md).
8. Finora. [Diagram index with source paths](diagrams/README.md), [data dictionary](DATA_DICTIONARY.md) and [test method register](TEST_CASES.md).

## Appendix A. Physical data dictionary

The catalogue covers managed models in the Django registry, including automatically created permission joins and Django infrastructure. Each heading uses the physical PostgreSQL table name. PK implies uniqueness. FK targets use Django labels and the ORM deletion policy. NULL describes storage, while serializer rules may be stricter. Defaults describe ORM behavior. Monetary columns are INR numeric(18,2). Dates follow Asia/Kolkata business boundaries. No row values were read.

For a financial relationship overview see the [ledger diagram](diagrams/20-ledger.svg). The migration recorder django_migrations is internal bookkeeping outside this model registry. PrivateRecord is abstract. Its owner column appears in each concrete financial table. Owner equality across related rows is checked by application queries and validators, beyond ordinary foreign keys.

### accounts_incomesource

**accounts.IncomeSource** · Expected source and cadence only.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| name | varchar(80) | no | — |
| amount | numeric(18, 2) | yes | — |
| frequency | varchar(20) | no | default 'variable' |


### accounts_jobpulse

**accounts.JobPulse** · Last successful worker tick and failure indicator.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| name | varchar(32) | no | PK |
| succeeded | timestamp with time zone | yes | — |
| failed | boolean | no | default False |


### accounts_loginsession

**accounts.LoginSession** · Digest and expiry for a rotating refresh family. Revocation also invalidates access.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| family | uuid | yes | Indexed |
| digest | varchar(64) | no | Unique |
| expires | timestamp with time zone | no | — |
| revoked | boolean | no | default False |


### accounts_mailtask

**accounts.MailTask** · Queued purpose, state fingerprint and retry timing.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| purpose | varchar(12) | no | — |
| fingerprint | varchar(64) | no | — |
| created | timestamp with time zone | no | on creation |
| due | timestamp with time zone | no | Indexed, default now |
| attempts | smallint | no | default 0 |


### accounts_profile

**accounts.Profile** · Optional onboarding and appearance. Expected amounts are preferences.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Unique, FK → accounts.User · CASCADE |
| theme | varchar(10) | no | default 'system' |
| occupation | varchar(20) | no | — |
| salary | numeric(18, 2) | yes | — |
| savings_target | numeric(18, 2) | yes | — |
| completed | boolean | no | default False |
| avatar | bytea | yes | — |


### accounts_securityevent

**accounts.SecurityEvent** · Audit metadata. Numeric actor and subject identifiers are deliberately not foreign keys.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| created | timestamp with time zone | no | on creation |
| action | varchar(32) | no | — |
| actor_id | bigint | yes | — |
| subject_id | bigint | yes | — |


### accounts_user

**accounts.User** · Identity, authentication, verification and staff flags. Email login uses a case-insensitive lookup.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| password | varchar(128) | no | — |
| last_login | timestamp with time zone | yes | — |
| is_superuser | boolean | no | default False |
| username | varchar(150) | no | Unique |
| first_name | varchar(150) | no | — |
| last_name | varchar(150) | no | — |
| email | varchar(254) | no | — |
| is_staff | boolean | no | default False |
| is_active | boolean | no | default True |
| date_joined | timestamp with time zone | no | default now |
| email_verified | boolean | yes | — |
| session_epoch | integer | yes | — |
| currency | varchar(3) | no | default 'INR' |


### accounts_user_groups

**accounts.User_groups** · Django many-to-many join table.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| user_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| group_id | integer | no | Indexed, FK → auth.Group · CASCADE |

- Unique together on user, group

### accounts_user_user_permissions

**accounts.User_user_permissions** · Django many-to-many join table.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| user_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| permission_id | integer | no | Indexed, FK → auth.Permission · CASCADE |

- Unique together on user, permission

### django_admin_log

**admin.LogEntry** · Django administration history.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | integer | no | PK |
| action_time | timestamp with time zone | no | default now |
| user_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| content_type_id | integer | yes | Indexed, FK → contenttypes.ContentType · SET_NULL |
| object_id | text | yes | — |
| object_repr | varchar(200) | no | — |
| action_flag | smallint | no | — |
| change_message | text | no | — |


### auth_group

**auth.Group** · Django role grouping.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | integer | no | PK |
| name | varchar(150) | no | Unique |


### auth_group_permissions

**auth.Group_permissions** · Django many-to-many join table.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| group_id | integer | no | Indexed, FK → auth.Group · CASCADE |
| permission_id | integer | no | Indexed, FK → auth.Permission · CASCADE |

- Unique together on group, permission

### auth_permission

**auth.Permission** · Django model permission.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | integer | no | PK |
| name | varchar(255) | no | — |
| content_type_id | integer | no | Indexed, FK → contenttypes.ContentType · CASCADE |
| codename | varchar(100) | no | — |

- Unique together on content_type, codename

### banking_bankaccount

**banking.BankAccount** · Owned bank alias and masked suffix. No live bank connection.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| alias | varchar(80) | no | — |
| bank | varchar(80) | no | default '' |
| kind | varchar(12) | no | default 'savings' |
| last_four | varchar(4) | no | default '' |


### banking_statement

**banking.Statement** · File digest and private JSON audit containing the extracted table, options and review. Original binaries are not archived.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| account_id | bigint | no | Indexed, FK → banking.BankAccount · PROTECT |
| digest | varchar(64) | no | — |
| format | varchar(4) | no | — |
| created | timestamp with time zone | no | on creation |
| count | integer | no | — |
| audit | jsonb | no | — |

- one_file_per_account · unique on account, digest

### budgets_budget

**budgets.Budget** · Monthly override, ongoing series or dismissed suggestion. Null can suppress a limit.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| month | date | no | — |
| category | varchar(32) | no | — |
| scope | varchar(12) | no | — |
| limit | numeric(18, 2) | yes | — |

- unique_budget_scope · unique on owner, month, category, scope
- nonnegative_budget · check `(AND: ('limit__gte', 0))`
- budget_first_day · check `(AND: ('month__day', 1))`

### django_content_type

**contenttypes.ContentType** · Django model registry.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | integer | no | PK |
| app_label | varchar(100) | no | — |
| model | varchar(100) | no | — |

- Unique together on app_label, model

### goals_allocation

**goals.Allocation** · Signed virtual movement. Only positive contributions may link to postings.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| goal_id | bigint | no | Indexed, FK → goals.Goal · CASCADE |
| posting_id | bigint | yes | Indexed, FK → transactions.Posting · PROTECT |
| date | date | no | — |
| note | varchar(250) | no | — |
| amount | numeric(18, 2) | no | — |

- valid_goal_allocation · check `(OR: ('amount__gt', 0), (AND: ('amount__lt', 0), ('posting', None)))`

### goals_goal

**goals.Goal** · Virtual savings target. Completion is derived. Version guards edits.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| name | varchar(80) | no | — |
| description | varchar(400) | no | — |
| category | varchar(24) | no | — |
| icon | varchar(20) | no | — |
| priority | varchar(10) | no | — |
| target | numeric(18, 2) | no | — |
| initial | numeric(18, 2) | no | default 0 |
| monthly | numeric(18, 2) | yes | — |
| deadline | date | yes | — |
| archived | boolean | no | default False |
| version | bigint | no | default 1 |

- valid_goal_amounts · check `(AND: ('initial__gte', 0), ('monthly__gt', 0), ('target__gt', 0))`

### intelligence_decision

**intelligence.Decision** · Manual classification and salary rejection for one posting.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| posting_id | bigint | no | Unique, FK → transactions.Posting · CASCADE |
| category | varchar(32) | no | — |
| rejected | boolean | no | default False |


### intelligence_income

**intelligence.Income** · Confirmed receipt, linked or external. Month is the calendar bucket.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| posting_id | bigint | yes | Unique, FK → transactions.Posting · PROTECT |
| month | date | no | — |
| date | date | no | — |
| amount | numeric(18, 2) | no | — |
| kind | varchar(16) | no | — |
| description | varchar(200) | no | — |

- positive_income · check `(AND: ('amount__gt', 0))`
- one_salary_per_month · unique on owner, month `(AND: ('kind', 'Salary'))`
- unique_external_receipt · unique on owner, date, amount `(AND: ('posting__isnull', True))`

### intelligence_rule

**intelligence.Rule** · Owner-specific directional keyword exception.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| keyword | varchar(80) | no | — |
| direction | varchar(6) | no | — |
| category | varchar(32) | no | — |

- unique_personal_keyword · unique on owner, direction, keyword

### notifications_notification

**notifications.Notification** · Deduplicated in-app event. Deleted entries retain their event key.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| event | varchar(64) | no | — |
| kind | varchar(16) | no | — |
| severity | varchar(12) | no | — |
| title | varchar(120) | no | — |
| message | varchar(500) | no | — |
| created | timestamp with time zone | no | on creation |
| read | boolean | no | default False |
| deleted | boolean | no | default False |

- unique_owner_alert · unique on owner, event
- notificatio_owner_i_773626_idx · index on owner, deleted, -id

### notifications_preferences

**notifications.Preferences** · Optional alert switches, usage threshold and payment lead time.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Unique, FK → accounts.User · CASCADE |
| budget | boolean | no | default True |
| income | boolean | no | default True |
| payment | boolean | no | default True |
| price | boolean | no | default True |
| milestone | boolean | no | default True |
| deadline | boolean | no | default True |
| statement | boolean | no | default True |
| summary | boolean | no | default True |
| spending | boolean | no | default True |
| threshold | smallint | no | default 80 |
| days | smallint | no | default 3 |

- alert_threshold · check `(AND: ('threshold__in', [70, 80, 90]))`
- alert_days · check `(AND: ('days__in', [1, 3, 7]))`

### recurring_bill

**recurring.Bill** · Expected schedule with optional account and amount range. Anchor controls recurrence.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| name | varchar(100) | no | — |
| merchant | varchar(160) | no | — |
| account_id | bigint | yes | Indexed, FK → banking.BankAccount · PROTECT |
| category | varchar(24) | no | — |
| amount | numeric(18, 2) | no | — |
| low | numeric(18, 2) | yes | — |
| high | numeric(18, 2) | yes | — |
| frequency | varchar(12) | no | — |
| days | smallint | yes | — |
| anchor | date | no | — |
| since | date | no | — |
| notes | varchar(500) | no | — |
| reminder | boolean | no | default False |
| status | varchar(12) | no | default 'Active' |
| version | bigint | no | default 1 |

- positive_bill · check `(AND: ('amount__gt', 0))`
- custom_bill_interval · check `(OR: (NOT (AND: ('frequency', 'Custom'))), (AND: ('days__gte', 1), ('days__isnull', False)))`

### recurring_payment

**recurring.Payment** · Debit evidence assigned to one expected occurrence.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| bill_id | bigint | no | Indexed, FK → recurring.Bill · CASCADE |
| posting_id | bigint | no | Unique, FK → transactions.Posting · PROTECT |
| due | date | no | — |

- one_bill_payment · unique on bill, due

### recurring_review

**recurring.Review** · Decision about a recurring merchant series.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| key | varchar(64) | no | — |
| decision | varchar(12) | no | — |

- one_bill_review · unique on owner, key

### django_session

**sessions.Session** · Django server-side session store, separate from API refresh sessions.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| session_key | varchar(40) | no | PK |
| session_data | text | no | — |
| expire_date | timestamp with time zone | no | Indexed |


### transactions_posting

**transactions.Posting** · Immutable source line. Positive credit or negative debit with optional running balance.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| statement_id | bigint | no | Indexed, FK → banking.Statement · PROTECT |
| line | integer | no | — |
| date | date | no | — |
| description | text | no | — |
| reference | varchar(200) | no | — |
| amount | numeric(18, 2) | no | — |
| balance | numeric(18, 2) | yes | — |
| fingerprint | varchar(64) | no | Indexed |

- one_posting_per_line · unique on statement, line
- nonzero_posting · check `(NOT (AND: ('amount', 0)))`

### Migration evidence

The runtime model registry and offline migration state agree on table membership, relation targets, nullability, unique fields, ORM delete policies and named model constraint sets. One type differs. For auth_group_permissions.id, Django runtime metadata reports integer while the migration state and local PostgreSQL catalogue report bigint. The catalogue type appears here and in the ERD. No schema edits were made.

The local public schema contained all 194 documented columns and matched the 36 foreign keys and column nullability. The four additional columns belong to Django migration bookkeeping. Verification used metadata only. These results describe the local database and do not certify production. See [ERD](diagrams/README.md).

- accounts · 0004_session_family
- admin · 0003_logentry_add_action_flag_choices
- auth · 0012_alter_user_first_name_max_length
- banking · 0002_bankaccount_bank_bankaccount_kind_and_more
- budgets · 0001_initial
- contenttypes · 0002_remove_content_type_name
- goals · 0001_initial
- intelligence · 0001_initial
- notifications · 0001_initial
- recurring · 0001_initial
- sessions · 0001_initial
- transactions · 0001_initial

## Appendix B. Automated test register

The register follows source-file order within each test class. It is an index of the passing suite, independent of Django execution order.

| ID | Class and source line | Method |
|---|---|---|
| 01 | [AccountTests](../../backend/accounts/test_auth.py#L37) | `test_csrf_and_password` |
| 02 | [AccountTests](../../backend/accounts/test_auth.py#L44) | `test_rotation_logout` |
| 03 | [AccountTests](../../backend/accounts/test_auth.py#L60) | `test_optional_and_private` |
| 04 | [AccountTests](../../backend/accounts/test_auth.py#L76) | `test_photo` |
| 05 | [AccountTests](../../backend/accounts/test_auth.py#L86) | `test_reset` |
| 06 | [AccountTests](../../backend/accounts/test_auth.py#L98) | `test_change` |
| 07 | [AccountTests](../../backend/accounts/test_auth.py#L104) | `test_limit` |
| 08 | [DemoTests](../../backend/accounts/test_demo.py#L36) | `test_production` |
| 09 | [DemoTests](../../backend/accounts/test_demo.py#L41) | `test_collision` |
| 10 | [DemoTests](../../backend/accounts/test_demo.py#L48) | `test_workflow` |
| 11 | [SecurityTests](../../backend/accounts/test_security.py#L36) | `test_verification_and_replay` |
| 12 | [SecurityTests](../../backend/accounts/test_security.py#L48) | `test_legacy_and_family_logout` |
| 13 | [SecurityTests](../../backend/accounts/test_security.py#L58) | `test_mail_retry_and_invalidation` |
| 14 | [SecurityTests](../../backend/accounts/test_security.py#L70) | `test_admin_guard` |
| 15 | [SecurityTests](../../backend/accounts/test_security.py#L95) | `test_redis_configuration` |
| 16 | [SecurityTests](../../backend/accounts/test_security.py#L102) | `test_atomic_limit` |
| 17 | [SecurityTests](../../backend/accounts/test_security.py#L111) | `test_scheduler` |
| 18 | [SecurityTests](../../backend/accounts/test_security.py#L128) | `test_boundary` |
| 19 | [SecurityTests](../../backend/accounts/test_security.py#L136) | `test_job_overlap` |
| 20 | [SecurityTests](../../backend/accounts/test_security.py#L151) | `test_body_limit` |
| 21 | [ParserBoundaryTests](../../backend/accounts/test_security.py#L158) | `test_child_and_request_limits` |
| 22 | [FoundationTests](../../backend/accounts/tests.py#L18) | `test_health` |
| 23 | [FoundationTests](../../backend/accounts/tests.py#L24) | `test_unknown_origin` |
| 24 | [FoundationTests](../../backend/accounts/tests.py#L28) | `test_defaults` |
| 25 | [FoundationTests](../../backend/accounts/tests.py#L32) | `test_owner_filter` |
| 26 | [FoundationTests](../../backend/accounts/tests.py#L41) | `test_private_by_default` |
| 27 | [ParserTests](../../backend/banking/tests.py#L33) | `test_synthetic_profiles` |
| 28 | [ParserTests](../../backend/banking/tests.py#L55) | `test_xlsx` |
| 29 | [ParserTests](../../backend/banking/tests.py#L68) | `test_pdf` |
| 30 | [ParserTests](../../backend/banking/tests.py#L86) | `test_invalid` |
| 31 | [ImportTests](../../backend/banking/tests.py#L141) | `test_reconciliation_and_replay` |
| 32 | [ImportTests](../../backend/banking/tests.py#L161) | `test_overlap` |
| 33 | [ImportTests](../../backend/banking/tests.py#L174) | `test_correction_exclusion_and_same_day_twins` |
| 34 | [ImportTests](../../backend/banking/tests.py#L194) | `test_ownership` |
| 35 | [ImportTests](../../backend/banking/tests.py#L209) | `test_csrf_and_expired_session` |
| 36 | [ImportTests](../../backend/banking/tests.py#L218) | `test_rollback` |
| 37 | [ImportTests](../../backend/banking/tests.py#L228) | `test_concurrent` |
| 38 | [ImportTests](../../backend/banking/tests.py#L248) | `test_binary_uploads_end_to_end` |
| 39 | [ImportTests](../../backend/banking/tests.py#L287) | `test_mask_and_private_account` |
| 40 | [ImportTests](../../backend/banking/tests.py#L297) | `test_bad_files_and_tamper` |
| 41 | [ImportTests](../../backend/banking/tests.py#L312) | `test_reverse_and_boundaries` |
| 42 | [BudgetTests](../../backend/budgets/tests.py#L45) | `test_monthly_crud_and_copy` |
| 43 | [BudgetTests](../../backend/budgets/tests.py#L62) | `test_series_override_skip_stop` |
| 44 | [BudgetTests](../../backend/budgets/tests.py#L76) | `test_thresholds` |
| 45 | [BudgetTests](../../backend/budgets/tests.py#L83) | `test_reanalysis_and_allowance` |
| 46 | [BudgetTests](../../backend/budgets/tests.py#L106) | `test_recommendations` |
| 47 | [BudgetTests](../../backend/budgets/tests.py#L122) | `test_isolation_csrf_and_validation` |
| 48 | [GoalTests](../../backend/goals/tests.py#L52) | `test_completion_archive_restore_delete` |
| 49 | [GoalTests](../../backend/goals/tests.py#L70) | `test_history_rollback_and_confirmation` |
| 50 | [GoalTests](../../backend/goals/tests.py#L88) | `test_split_across_archived_and_active` |
| 51 | [GoalTests](../../backend/goals/tests.py#L100) | `test_isolation_and_csrf` |
| 52 | [GoalTests](../../backend/goals/tests.py#L118) | `test_stale_writes_and_amount_validation` |
| 53 | [GoalTests](../../backend/goals/tests.py#L127) | `test_overdue_zero_income_and_surplus` |
| 54 | [GoalTests](../../backend/goals/tests.py#L143) | `test_pace_includes_quiet_months_and_withdrawals` |
| 55 | [ConcurrencyTests](../../backend/goals/tests.py#L152) | `test_posting_cap_under_concurrent_requests` |
| 56 | [AnalysisTests](../../backend/intelligence/tests.py#L54) | `test_flow_and_category_math` |
| 57 | [AnalysisTests](../../backend/intelligence/tests.py#L88) | `test_cross_account_variable_pay_and_month_boundary` |
| 58 | [AnalysisTests](../../backend/intelligence/tests.py#L108) | `test_manual_override_and_rules` |
| 59 | [AnalysisTests](../../backend/intelligence/tests.py#L120) | `test_external_then_import` |
| 60 | [AnalysisTests](../../backend/intelligence/tests.py#L142) | `test_sensitive_descriptions_and_personal_rules` |
| 61 | [AnalysisTests](../../backend/intelligence/tests.py#L150) | `test_validation` |
| 62 | [AnalysisTests](../../backend/intelligence/tests.py#L179) | `test_paired_references_exclude_internal_movements` |
| 63 | [AnalysisTests](../../backend/intelligence/tests.py#L193) | `test_salary_manual_edit_and_another_month` |
| 64 | [AnalysisTests](../../backend/intelligence/tests.py#L216) | `test_isolation` |
| 65 | [Alerts](../../backend/notifications/tests.py#L48) | `test_permissions_and_deletion` |
| 66 | [Alerts](../../backend/notifications/tests.py#L66) | `test_actions_and_filters` |
| 67 | [Alerts](../../backend/notifications/tests.py#L81) | `test_preferences_and_security` |
| 68 | [Alerts](../../backend/notifications/tests.py#L96) | `test_budget_salary_and_income` |
| 69 | [Alerts](../../backend/notifications/tests.py#L115) | `test_historical_evidence_and_summary` |
| 70 | [Alerts](../../backend/notifications/tests.py#L125) | `test_reminders_price_and_paid` |
| 71 | [Alerts](../../backend/notifications/tests.py#L145) | `test_schedule_and_milestones` |
| 72 | [ParallelAlerts](../../backend/notifications/tests.py#L160) | `test_overlap` |
| 73 | [RecurringTests](../../backend/recurring/tests.py#L57) | `test_variable_confirmation_increase_and_new_posting` |
| 74 | [RecurringTests](../../backend/recurring/tests.py#L77) | `test_dismiss_and_reject_survive_imports` |
| 75 | [RecurringTests](../../backend/recurring/tests.py#L86) | `test_exclusions_and_rolling_window` |
| 76 | [RecurringTests](../../backend/recurring/tests.py#L94) | `test_month_end_and_leap` |
| 77 | [RecurringTests](../../backend/recurring/tests.py#L100) | `test_confirm_clamped_proposal_preserves_original_day` |
| 78 | [RecurringTests](../../backend/recurring/tests.py#L110) | `test_changed_proposal_cannot_be_confirmed` |
| 79 | [RecurringTests](../../backend/recurring/tests.py#L117) | `test_all_frequencies` |
| 80 | [RecurringTests](../../backend/recurring/tests.py#L128) | `test_one_debit_two_plans_and_pause` |
| 81 | [RecurringTests](../../backend/recurring/tests.py#L149) | `test_missing_coverage_and_comparison` |
| 82 | [RecurringTests](../../backend/recurring/tests.py#L163) | `test_ranges_custom_and_edit` |
| 83 | [RecurringTests](../../backend/recurring/tests.py#L174) | `test_security` |
| 84 | [ConcurrentPlans](../../backend/recurring/tests.py#L193) | `test_concurrent_creation_claims_one_debit_once` |
| 85 | [ReportTests](../../backend/reports/tests.py#L59) | `test_shared_calculations_and_transfer_pair` |
| 86 | [ReportTests](../../backend/reports/tests.py#L86) | `test_ranges_and_comparisons` |
| 87 | [ReportTests](../../backend/reports/tests.py#L106) | `test_no_data_vs_observed_zero_and_correction` |
| 88 | [ReportTests](../../backend/reports/tests.py#L118) | `test_plans_do_not_create_spending` |
| 89 | [ReportTests](../../backend/reports/tests.py#L139) | `test_invalid_or_unowned_filters` |
| 90 | [ReportTests](../../backend/reports/tests.py#L149) | `test_external_only_does_not_imply_bank_coverage` |
| 91 | [ReportTests](../../backend/reports/tests.py#L160) | `test_session_and_csrf` |
| 92 | [ReportTests](../../backend/reports/tests.py#L167) | `test_private_exports_and_spreadsheet_safety` |
