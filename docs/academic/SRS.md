# Software Requirements Specification

**Finora - Intelligent Personal Finance Management System**  
Baseline 8334405 · MCA submission · Scope through Phase 12

## 1. Purpose and product perspective

This specification describes the implemented personal finance web application. It is for students, examiners, developers and operators. “Shall” denotes a verifiable baseline behavior. Future ideas in the report are outside acceptance. A posting is an imported bank line. A receipt is an income confirmation. An allocation is a planning entry. Coverage describes evidence available in a selected period.

The product consumes user-supplied files and manual decisions. Users need a browser, an account, and suitable digital statements for automated import. They may use planning tools without an import. Bank systems are outside the integration boundary. Control of a Finora account does not establish legal ownership of an uploaded statement.

## 2. Actors and access

| Actor | Goals | Boundary |
|---|---|---|
| Visitor | Read public previews, register, verify, recover access | Public routes and identity operations |
| Account holder | Maintain profile, import, analyse, allocate, review alerts, export | Own records and related objects only |
| Authorized staff | Activate, suspend and revoke sessions | Permission checks, stronger checks for staff targets |
| Local demonstrator | Provision and remove a synthetic identity | Development settings, loopback and matching proof |
| Operator | Configure roles, run jobs, check readiness and rehearse recovery | Management commands and restricted infrastructure |
| SMTP relay | Accept account verification and reset mail | Account delivery only |

## 3. Functional requirements and acceptance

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

## 4. Quality requirements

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

## 5. External interfaces and environment

| Area | Supported baseline or prerequisite |
|---|---|
| Workstation | Processor and OS compatible with the installed Python, Node and PostgreSQL builds. A keyboard, display and modern browser are sufficient for the client. Chrome is required by the regression scripts. |
| Server capacity | Writable private storage for PostgreSQL, retained audits, backups and temporary work. Size CPU, memory and storage from concurrent imports, history and retention. No benchmark establishes a minimum CPU, RAM or disk size. |
| Development | Python 3.13, PostgreSQL 17, Node.js 22.12+ per repository setup, npm and isolated virtual environment. Local ports 5173, 8001 and 55432. |
| Backend | Django 5.2.20, DRF 3.18.3, psycopg 3.3.10, PyJWT 2.15.1, pandas 3.1.2, openpyxl 3.1.5, pdfplumber 0.11.11 and ReportLab 5.1.3 per [runtime lock](../../backend/requirements.txt). |
| Client | React 19, Vite 7, TypeScript, React Router 7, Recharts 3 and local Manrope assets. See [manifest](../../frontend/package.json) and [lock](../../frontend/package-lock.json). |
| Production design | Linux containers with Compose, TLS certificate and DNS, Nginx, Gunicorn, PostgreSQL 17, Redis 7.4, SMTP, private networks and separate database roles. See [deployment guide](../../DEPLOYMENT.md). |
| Inputs and outputs | Same-origin JSON, multipart files and binary downloads. Day-first or ISO import dates, ISO API dates, YYYY-MM planning periods. Only the supplied files establish transaction history. |

## 6. Principal acceptance scenarios

**UC1 · Review a statement.** Given an authenticated owner and an account, upload a file, inspect the proposed columns, resolve issues, check balances and confirm. A valid commit creates an audit and its postings. On expiry repeat extraction. On changed evidence repeat review. On exact replay return the existing result.

**UC2 · Explain a month.** Given owned history, choose a month, compare deposits with income, inspect candidate evidence, then optionally link the salary. The updated month counts one receipt. Reanalysis respects prior decisions. With no salary, review can end without a write.

**UC3 · Plan against spending.** Given classified expenses, inspect a budget proposal, adjust and save it, then record a virtual contribution. Reopening the ledger shows identical postings. An invalid withdrawal leaves the saved total unchanged.

**UC4 · Produce a report.** Select a range and an owned account or all accounts. Review coverage, compare equivalent periods and export the chosen format. Another owner's account is unavailable. Excessive ranges require narrower filters.

## 7. Exclusions and dependencies

Availability depends on the local services or a correctly provisioned private deployment. Verification and recovery depend on delivery configuration. A valid partial statement can still omit activity. There is no bank synchronization, funds transfer, OCR guarantee, trained model, investment advice, uptime target or certified production capacity in this baseline.
