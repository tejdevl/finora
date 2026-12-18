# Data dictionary

The catalogue covers managed models in the Django registry, including automatically created permission joins and Django infrastructure. Each heading uses the physical PostgreSQL table name. PK implies uniqueness. FK targets use Django labels and the ORM deletion policy. NULL describes storage, while serializer rules may be stricter. Defaults describe ORM behavior. Monetary columns are INR numeric(18,2). Dates follow Asia/Kolkata business boundaries. No row values were read.

For a financial relationship overview see the [ledger diagram](diagrams/20-ledger.svg). The migration recorder django_migrations is internal bookkeeping outside this model registry. PrivateRecord is abstract. Its owner column appears in each concrete financial table. Owner equality across related rows is checked by application queries and validators, beyond ordinary foreign keys.

## accounts_incomesource

**accounts.IncomeSource** · Expected source and cadence only.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| name | varchar(80) | no | — |
| amount | numeric(18, 2) | yes | — |
| frequency | varchar(20) | no | default 'variable' |


## accounts_jobpulse

**accounts.JobPulse** · Last successful worker tick and failure indicator.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| name | varchar(32) | no | PK |
| succeeded | timestamp with time zone | yes | — |
| failed | boolean | no | default False |


## accounts_loginsession

**accounts.LoginSession** · Digest and expiry for a rotating refresh family. Revocation also invalidates access.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| family | uuid | yes | Indexed |
| digest | varchar(64) | no | Unique |
| expires | timestamp with time zone | no | — |
| revoked | boolean | no | default False |


## accounts_mailtask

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


## accounts_profile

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


## accounts_securityevent

**accounts.SecurityEvent** · Audit metadata. Numeric actor and subject identifiers are deliberately not foreign keys.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| created | timestamp with time zone | no | on creation |
| action | varchar(32) | no | — |
| actor_id | bigint | yes | — |
| subject_id | bigint | yes | — |


## accounts_user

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


## accounts_user_groups

**accounts.User_groups** · Django many-to-many join table.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| user_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| group_id | integer | no | Indexed, FK → auth.Group · CASCADE |

- Unique together on user, group

## accounts_user_user_permissions

**accounts.User_user_permissions** · Django many-to-many join table.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| user_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| permission_id | integer | no | Indexed, FK → auth.Permission · CASCADE |

- Unique together on user, permission

## django_admin_log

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


## auth_group

**auth.Group** · Django role grouping.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | integer | no | PK |
| name | varchar(150) | no | Unique |


## auth_group_permissions

**auth.Group_permissions** · Django many-to-many join table.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| group_id | integer | no | Indexed, FK → auth.Group · CASCADE |
| permission_id | integer | no | Indexed, FK → auth.Permission · CASCADE |

- Unique together on group, permission

## auth_permission

**auth.Permission** · Django model permission.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | integer | no | PK |
| name | varchar(255) | no | — |
| content_type_id | integer | no | Indexed, FK → contenttypes.ContentType · CASCADE |
| codename | varchar(100) | no | — |

- Unique together on content_type, codename

## banking_bankaccount

**banking.BankAccount** · Owned bank alias and masked suffix. No live bank connection.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| alias | varchar(80) | no | — |
| bank | varchar(80) | no | default '' |
| kind | varchar(12) | no | default 'savings' |
| last_four | varchar(4) | no | default '' |


## banking_statement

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

## budgets_budget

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

## django_content_type

**contenttypes.ContentType** · Django model registry.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | integer | no | PK |
| app_label | varchar(100) | no | — |
| model | varchar(100) | no | — |

- Unique together on app_label, model

## goals_allocation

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

## goals_goal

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

## intelligence_decision

**intelligence.Decision** · Manual classification and salary rejection for one posting.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| posting_id | bigint | no | Unique, FK → transactions.Posting · CASCADE |
| category | varchar(32) | no | — |
| rejected | boolean | no | default False |


## intelligence_income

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

## intelligence_rule

**intelligence.Rule** · Owner-specific directional keyword exception.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| keyword | varchar(80) | no | — |
| direction | varchar(6) | no | — |
| category | varchar(32) | no | — |

- unique_personal_keyword · unique on owner, direction, keyword

## notifications_notification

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

## notifications_preferences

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

## recurring_bill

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

## recurring_payment

**recurring.Payment** · Debit evidence assigned to one expected occurrence.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| bill_id | bigint | no | Indexed, FK → recurring.Bill · CASCADE |
| posting_id | bigint | no | Unique, FK → transactions.Posting · PROTECT |
| due | date | no | — |

- one_bill_payment · unique on bill, due

## recurring_review

**recurring.Review** · Decision about a recurring merchant series.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| id | bigint | no | PK |
| owner_id | bigint | no | Indexed, FK → accounts.User · CASCADE |
| key | varchar(64) | no | — |
| decision | varchar(12) | no | — |

- one_bill_review · unique on owner, key

## django_session

**sessions.Session** · Django server-side session store, separate from API refresh sessions.

| Column | PostgreSQL | Null | Keys and ORM behavior |
|---|---|---|---|
| session_key | varchar(40) | no | PK |
| session_data | text | no | — |
| expire_date | timestamp with time zone | no | Indexed |


## transactions_posting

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

## Migration evidence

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
