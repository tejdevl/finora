from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Exists, OuterRef

from banking.models import BankAccount
from transactions.models import Posting

from .models import Income, Rule
from .rules import CREDIT, DEBIT, KINDS, SPENDING, classified, eligible, payer, score

ZERO = Decimal("0.00")


def shift(month, delta):
    year, index = divmod(month.year * 12 + month.month - 1 + delta, 12)
    return date(year, index + 1, 1)


def postings_for(user):
    owned = Posting.objects.for_user(user).filter(
        statement__owner=user, statement__account__owner=user
    )
    # A reference alone can repeat. Require a matching opposite movement at a different owned account.
    opposite = owned.filter(
        reference=OuterRef("reference"),
        date=OuterRef("date"),
        amount=-OuterRef("amount"),
    ).exclude(statement__account_id=OuterRef("statement__account_id"))
    return (
        owned.annotate(paired=Exists(opposite))
        .select_related("statement")
        .defer("statement__audit")
    )


def receipt(item):
    return {
        "id": item.pk,
        "kind": item.kind,
        "posting": item.posting_id,
        "date": item.date,
        "amount": str(item.amount),
        "description": item.description,
    }


def summarize(month, account, accounts, postings, records):
    items = [r for r in records if r.month == month]
    linked = {r.posting_id: r for r in items if r.posting_id}
    external = {(r.date, r.amount) for r in items if not r.posting_id}
    salary = next((r for r in items if r.kind == "Salary"), None)
    totals = dict.fromkeys(
        ["salary", "other", "expenses", "deposits", "withdrawals"], ZERO
    )
    spending = defaultdict(lambda: ZERO)
    dates = defaultdict(list)
    rows, candidates, visible = [], [], []
    history = defaultdict(list)
    for p in postings:
        if (
            shift(month, -6) <= p.date < month
            and eligible(p)
            and payer(p)
            and not p.rejected
        ):
            history[payer(p)].append(p)

    for p in postings:
        if p.date.replace(day=1) != month:
            continue
        bank = p.statement.account_id
        item = linked.get(p.pk)
        if item and (not account or bank == account):
            visible.append(receipt(item))
        if account and bank != account:
            continue
        dates[bank].append(p.date)
        credit = p.amount > 0
        totals["deposits" if credit else "withdrawals"] += abs(p.amount)
        category, reason = p.category, p.reason
        counted = ""
        possible_duplicate = credit and (p.date, p.amount) in external
        if item:
            category = "Salary" if item.kind == "Salary" else "Other Income"
            reason = "Confirmed · " + item.kind
        elif possible_duplicate:
            reason = "Check against external receipt"
        elif category == "Other Income":
            totals["other"] += p.amount
            counted = "Other income"
        elif category in SPENDING:
            totals["expenses"] -= p.amount
            spending[category] -= p.amount
            counted = "Expense"
        if item:
            counted = category
        uncertain = not item and (
            possible_duplicate
            or category in ("Uncategorized", "Salary")
            or reason.startswith("Possible")
            or reason == "Income keyword"
        )
        row = {
            "id": p.pk,
            "account": bank,
            "description": p.description,
            "date": p.date,
            "amount": str(p.amount),
            "category": category,
            "reason": reason,
            "counted": counted,
            "uncertain": uncertain,
            "linked": bool(item),
            "eligible": eligible(p) and not item,
            "manual": p.reason == "Manual correction",
            "rejected": p.rejected,
        }
        rows.append(row)
        if (
            not salary
            and row["eligible"]
            and not p.rejected
            and not possible_duplicate
            and category in ("Uncategorized", "Salary")
            and (category == "Salary" or not row["manual"])
        ):
            confidence, reasons = score(p, history)
            if confidence >= 50:
                candidates.append(dict(**row, confidence=confidence, reasons=reasons))
    if not account:
        visible.extend(receipt(r) for r in items if not r.posting_id)
    for record in visible:
        totals["salary" if record["kind"] == "Salary" else "other"] += Decimal(
            record["amount"]
        )
    totals["income"] = totals["salary"] + totals["other"]
    totals["savings"] = totals["income"] - totals["expenses"]
    rate = None
    if totals["income"]:
        rate = str(
            (100 * totals["savings"] / totals["income"]).quantize(Decimal("0.01"))
        )
    last = shift(month, 1) - timedelta(days=1)
    gaps = [
        a.alias
        for a in accounts
        if (not account or a.pk == account)
        and (not dates[a.pk] or min(dates[a.pk]) > month or max(dates[a.pk]) < last)
    ]
    return {
        "month": month.isoformat()[:7],
        "totals": {k: str(v) for k, v in totals.items()},
        "rate": rate,
        "spending": {
            k: str(v) for k, v in sorted(spending.items(), key=lambda x: -x[1])
        },
        "rows": rows,
        "gaps": gaps,
        "records": visible,
        "salary_set": bool(salary),
        "candidates": sorted(candidates, key=lambda x: -x["confidence"]),
    }


def report(user, month, account):
    accounts = list(BankAccount.objects.for_user(user).order_by("id"))
    previous = shift(month, -1)
    postings = list(
        classified(
            user,
            postings_for(user)
            .filter(date__gte=shift(previous, -6), date__lt=shift(month, 1))
            .order_by("-date", "-id"),
        )
    )
    records = list(
        Income.objects.for_user(user)
        .filter(month__range=(previous, month))
        .order_by("-date", "-id")
    )
    current = summarize(month, account, accounts, postings, records)
    prior = summarize(previous, account, accounts, postings, records)
    return dict(
        **current,
        previous={k: prior[k] for k in ("month", "totals", "gaps")},
        accounts={a.pk: f"{a.bank} · {a.alias}" for a in accounts},
        rules=list(
            Rule.objects.for_user(user)
            .order_by("-id")
            .values("id", "keyword", "direction", "category")
        ),
        credit=CREDIT,
        debit=DEBIT,
        kinds=KINDS,
    )
