# Test design, traceability and results

## 1. Method

The test basis is the [SRS](SRS.md), Django source, PostgreSQL constraints and React workflows at revision 8334405. Synthetic files and users exercise normal behavior, input boundaries, invalid ownership, conflicting edits and concurrent operations. Unit tests isolate parsers and rules. API integration tests inspect response codes, stored state and rollback. Transaction tests exercise concurrent clients. Chrome scripts cover routing, layout and complete user flows. No personal data or credentials are included in this report.

## 2. Verification record

| Evidence | Actual result | Interpretation |
|---|---|---|
| Phase 13 local Django suite | 92 tests passed in 144.488 seconds, no failures reported | Fresh uniquely named PostgreSQL test database with --keepdb. All 92 methods are indexed below. |
| Phase 13 system and migration checks | Django system check reported no issues. Dry-run migration detection returned no changes. | No migration or application change was introduced. |
| Phase 13 data design | All 194 documented columns present. All 36 foreign-key triples matched catalogue metadata. | Includes Django-managed joins. See [type discrepancy](DATA_DICTIONARY.md). |
| Phase 13 figures | 20 SVGs parsed and opened locally in Chrome. No out-of-canvas or overlapping text boxes detected by the geometry check. | Editable source received structural checks. The SVG layout is independent of PlantUML. |
| Phase 12 local frontend verification | TypeScript and Vite build passed. Navigation, banking and design suites passed. Both populated themes and three download formats were exercised. | Prior local run recorded during the demo phase. These application browser suites were not rerun for the documentation pass. |
| Phase 11.1 local rehearsal | [Recorded evidence](../../DEPLOYMENT.md) includes native Redis, Nginx, SMTP sink, role checks and synthetic encrypted recovery. | The tests below use substitutes for some infrastructure, including fake Redis for atomic limit behavior. |
| Production | Unverified | No public deployment. Earlier container CI failure and staging requirements remain separate from these local results. No claim about the latest remote run. |

## 3. Acceptance cases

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

## 4. Reproduction

With the [development dependencies](../../README.md) and a local test-capable PostgreSQL role, run from backend in PowerShell. These commands create a separate database and leave it intact.

```powershell
$env:FINORA_TEST_DB = "test_finora_" + [guid]::NewGuid().ToString("N")
.\.venv\Scripts\python manage.py check --database default
.\.venv\Scripts\python manage.py makemigrations --check --dry-run
.\.venv\Scripts\python manage.py migrate --check
.\.venv\Scripts\python manage.py test --keepdb
```

For browser regression follow the isolated 5174/8010 instructions in README. Select only a synthetic database. Run npm.cmd run build, then test:navigation, test:banking and test:design with npm.cmd run in frontend. The [navigation script](../../frontend/navigation.smoke.cjs), [banking script](../../frontend/banking.smoke.cjs) and [design script](../../frontend/design.smoke.cjs) cover different workflows. The design matrix includes 1440, 1280, 768, 375 and 320 px in both themes. No formal usability trial, penetration test, load test, model-accuracy study or production uptime measurement follows from these results.

## 5. Django method register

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
