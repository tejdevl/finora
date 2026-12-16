"""Read financial data under the same owner lock as financial writes."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal, localcontext

from django.db import transaction
from django.utils import timezone

from accounts.models import User
from banking.models import BankAccount
from budgets.analysis import resolve
from goals.analysis import progress
from goals.models import Allocation, Goal
from intelligence.analysis import postings_for, shift, summarize
from intelligence.models import Income
from intelligence.rules import classified
from recurring.analysis import payments
from recurring.detection import history
from recurring.models import Bill
from reports.analysis import aggregate

from .events import emit, preferences


def finances(user, prefs, today):
    month = today.replace(day=1)
    previous = shift(month, -1)
    banks = list(BankAccount.objects.for_user(user))
    rows = list(classified(user, postings_for(user).filter(
        date__range=(shift(previous, -6), today))))
    records = list(Income.objects.for_user(user).filter(date__range=(shift(month, -3), today)))
    current = summarize(month, 0, banks, rows, records)
    if prefs.income:
        for data in (current, summarize(previous, 0, banks, rows, records)):
            for r in data["candidates"]:
                yield "income", r["id"], "Possible salary", (
                    f"Review the credit dated {r['date']} in Income Analysis for {data['month']}. "
                    "Confirm only if it was salary."), "info"
            for r in data["rows"]:
                if r["eligible"] and not r["rejected"] and r["reason"] == "Income keyword":
                    yield "income", r["id"], "Review possible income", (
                        f"A credit on {r['date']} looks like other income. Check the classification "
                        "before confirming a linked receipt."), "info"
    if prefs.budget:
        for category, budget in resolve(user, month)[0].items():
            spent = Decimal(current["totals"]["expenses"] if category == "Overall"
                            else current["spending"].get(category, "0"))
            if not spent or spent * 100 < prefs.threshold * budget.limit:
                continue
            over = spent > budget.limit
            label = "exceeded" if over else f"at least {prefs.threshold}% used"
            yield "budget", f"{month}:{category}:{over}", f"{category} budget · {label}", (
                f"{month:%B %Y}: ₹{spent:,.2f} recorded against ₹{budget.limit:,.2f}. "
                "Statement coverage may be incomplete."), "important" if over else "warning"

    prior, slices, *_ = aggregate(shift(month, -3), month - timedelta(days=1), 0, banks, rows, records)
    last, data, gap = slices[-1]
    if prefs.summary and (data["rows"] or data["records"]):
        totals = data["totals"]
        yield "summary", last, f"{last:%B %Y} summary", (
            f"Recorded income ₹{totals['income']} · Expenses ₹{totals['expenses']} · "
            f"Net savings ₹{totals['savings']}. " +
            ("Coverage may be incomplete." if gap else "Based on available records.")), "info"
    if prefs.spending and not prior["incomplete"]:
        mean = Decimal(prior["totals"]["expenses"]) / 3
        spent = Decimal(current["totals"]["expenses"])
        if mean > 0 and spent >= mean * Decimal("1.5"):
            yield "spending", month, "Higher spending than usual", (
                f"{month:%B} expenses so far (₹{spent:,.2f}) are at least 50% above the previous "
                f"three months’ average (₹{mean:,.2f}). Coverage is estimated from posting dates."), "warning"


def savings(user, prefs, today):
    entries = defaultdict(list)
    for row in Allocation.objects.for_user(user).filter(goal__owner=user).order_by("date", "pk"):
        entries[row.goal_id].append(row)
    for goal in Goal.objects.for_user(user).filter(archived=False):
        data = progress(goal, entries[goal.pk], today)
        for step in (25, 50, 75, 100):
            if prefs.milestone and Decimal(data["percent"]) >= step:
                yield "milestone", f"{goal.pk}:{step}", f"{step}% savings milestone", (
                    f"Your {goal.category} goal has reached at least {step}% of ₹{goal.target:,.2f}."), "success"
        if (prefs.deadline and data["status"] == "Active" and goal.deadline and
                today <= goal.deadline <= today + timedelta(days=7)):
            yield "deadline", f"{goal.pk}:{goal.deadline}", "Savings deadline approaching", (
                f"Your {goal.category} target date is {goal.deadline}. ₹{data['remaining']} left to allocate."), "warning"


def recurring(user, prefs, today):
    bills = list(Bill.objects.for_user(user).filter(status="Active").order_by("pk"))
    if not bills:
        return
    evidence = {}
    paid, pending, *_ = payments(user, bills, history(user, today), today, evidence)
    for bill in bills:
        if prefs.payment and bill.reminder:
            for due in pending[bill.pk]:
                if due not in paid[bill.pk] and 0 <= (due - today).days <= prefs.days:
                    yield "payment", f"{bill.pk}:{due}", f"{bill.category} reminder", (
                        f"Expected on {due} · estimated ₹{bill.amount:,.2f}. "
                        "Payment status is unverified. Check your records."), "info"
        if prefs.price and bill.category == "Subscription":
            matches = [p for _, p in sorted(paid[bill.pk].items())]
            if len(matches) >= 2 and matches[-1].amount < matches[-2].amount:
                evidence[bill.pk] = matches[-1]
            if bill.pk in evidence:
                p = evidence[bill.pk]
                yield "price", f"{bill.pk}:{p.pk}", "Possible subscription price increase", (
                    f"A ₹{-p.amount:,.2f} debit on {p.date} exceeds the previous match or expected "
                    "range. Review the recurring payment."), "warning"


@transaction.atomic
def check(user, today=None):
    user = User.objects.select_for_update().get(pk=user.pk, is_active=True)
    prefs = preferences(user)
    today = today or timezone.localdate()
    with localcontext() as ctx:
        ctx.prec = 48
        sources = []
        if prefs.income or prefs.summary or prefs.budget or prefs.spending:
            sources.append(finances)
        if prefs.milestone or prefs.deadline:
            sources.append(savings)
        if prefs.price or prefs.payment:
            sources.append(recurring)
        return sum(emit(user, *event, prefs=prefs)
                   for source in sources for event in source(user, prefs, today))
