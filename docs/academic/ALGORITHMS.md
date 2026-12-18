# Financial algorithms and worked examples

The examples below are invented arithmetic exercises. Finora uses local rules, counts and calendar arithmetic. A confidence score ranks evidence. It has no measured probability interpretation. Neither training nor an external inference service appears in these paths.

## 1. Statement interpretation and confirmation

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

## 2. Classification and linked income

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

## 3. Salary review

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

## 4. Monthly totals, reporting and coverage

```text
income = salary + other
net savings = income - expenses
rate = round_to_two_places(100 * net savings / income) if income else unavailable
partition inclusive report bounds at calendar month ends
sum the monthly slices and recompute the combined rate
compare with the preceding calendar unit or equal-length prior custom interval
```

The example in §2 gives 76.47%. A month with ₹0 income and ₹600 spending gives −₹600 savings and an undefined rate. A quiet ledger and a ledger with offsetting movements are different states. Monthly analysis checks earliest and latest dates per account. [Report aggregation](../../backend/reports/analysis.py) checks both endpoints of each included slice for every included bank. Boundary postings cannot establish continuous coverage. Trends use daily points through 31 inclusive days, then monthly points. The export uses the same build function and selected filters. Search and page state in the browser do not redefine the financial totals.

## 5. Budgets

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

## 6. Savings allocations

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

## 7. Recurring detection and matching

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

## 8. Alerts and delivery

Sources [checks](../../backend/notifications/checks.py), [event creation](../../backend/notifications/events.py) and [job control](../../backend/accounts/jobs.py).

```text
read current owner preferences under an owner lock
derive event keys from the underlying month, item, due date or milestone
unless mandatory security, suppress disabled event types
get or create (owner, SHA256(kind + ":" + event key))
retain the key after confirmed inbox deletion
```

Budget alerts use a selected 70%, 80% or 90% threshold and distinguish exceeding the limit. Payment lead time is 1, 3 or 7 days. Goal events use 25%, 50%, 75% and 100% plus approaching deadlines within seven days. A spending alert needs positive prior mean and no prior coverage gap. ₹15,000 so far against a three-month mean of ₹10,000 reaches the 1.5× rule. The previous month's summary requires observed postings or receipts. Repeated scheduled checks do not create another copy of the same event.
