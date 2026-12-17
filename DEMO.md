# Finora demonstration

All records belong to Maya · Demo, a fictional local profile with a reserved example.invalid address. No bank connection or external mail is needed. Use a private browser window and only the generated data. Never import these samples into a personal account or real statements into the demo.

## Prepare locally

Follow [README](README.md) for development settings, dependencies, migrations and the local servers. Use config.settings with loopback PostgreSQL on 55432. From backend run

```powershell
.\.venv\Scripts\python manage.py seed_demo --local
```

Open the ignored **.local/demo/credentials.json** in the repository root privately. Use email and password at [Sign in](http://127.0.0.1:5173/login). The separate pdf_password unlocks sample 05. Close the file before screen sharing. Keep the folder accessible only to your OS account. Never publish credentials, screenshots, exports or synthetic statements. The command generates random credentials and creates a verified user locally. It does not change registration or verification for anyone else.

A repeat run leaves decisions, imports, credentials and the original Kolkata snapshot date intact. Use cleanup followed by a new seed for a new month. The bank history spans the current partial month and eleven prior months. One CSV per bank passes through the import pipeline with opening and closing checks. Starting balances are ₹35,000 for SBI, ₹18,400 for HDFC and ₹62,000 for ICICI. Import times reflect the rehearsal date.

## Five-minute tour

1. Open [Dashboard](http://127.0.0.1:5173/dashboard). Compare this month with last month. Point out the coverage warning. The current salary hasn't been confirmed, so recorded savings may be negative.
2. In Banking, compare the three accounts and open import history. In Transactions and Categories find paired own-account transfers, the Amazon refund and merchant classifications. Try a correction and review its effect on spending.
3. In Income Analysis select a completed month. Show variable payroll, freelance receipts, parking rental, interest and dividends. Return to this month and confirm the Juniper Studio candidate. Compare the updated totals with deposits and the separate expected salary on the profile. This choice persists.
4. Review the overall and category limits in Budgets. Compare a completed month and the current partial month. Show an allocation on Savings Goals, the completed studio laptop, the bike, emergency fund and near-deadline vacation. Goal contributions are virtual.
5. Open Recurring Expenses. Compare matched rent and mobile payments with the upcoming Netflix reminder and the previous month's missing broadband match. Unverified does not establish nonpayment. Review alerts in Notifications, then try read filters and preferences.
6. In Reports use a custom range from the first day of the earliest seeded month through the snapshot date. Compare the combined view with one bank. Inspect the trend, category donut, merchant rankings and ledger. Export PDF, XLSX and CSV. Forecasts stay separate from posted expenses.
7. Finish with the statement lab below. Sign out after presenting.

## Statement lab

Use Banking → Upload and the files in **.local/demo/samples** in numeric order. Choose the bank named in each file. Preview before confirming. All entries are dated on the snapshot day. The six exercises add seven fresh postings in total.

| Sample | Exercise |
| --- | --- |
| 01 SBI CSV | Import the Metro ride. Upload the same file again to see the existing import. |
| 02 SBI CSV | Skip the overlapping Metro row. Keep the new café purchase. |
| 03 HDFC XLSX | Check the grocery purchase and closing balance. |
| 04 ICICI PDF | Preview the pharmacy payment. |
| 05 ICICI locked PDF | Use pdf_password to unlock the fuel payment. |
| 06 HDFC repair CSV | Use the first row as headers. Map When → Date, Memo → Description, Out → Debit, In → Credit, After → Balance, Code → Reference. Change the first debit from 2?5 to 215 and review again. |

## Remove only the demo

Sign out first. This permanently removes the verified fictional user and all its activity, including subsequent demo edits. From backend run

```powershell
.\.venv\Scripts\python manage.py seed_demo --local --cleanup --confirm DELETE-FINORA-DEMO
```

The command requires matching local credentials, ID and generated username. It refuses staff accounts, collisions, missing proof, non-loopback databases and production settings. If the demo password changes, update its local password field privately before cleanup. After commit the credential file is removed and the remaining directory is archived under .local/demo-retired-* for private review. Missing files or an interrupted filesystem operation require manual inspection. Never bypass identity checks or reset the database.
