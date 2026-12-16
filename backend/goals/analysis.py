from collections import defaultdict
from decimal import Decimal, ROUND_CEILING, ROUND_DOWN

from django.utils import timezone

from banking.models import BankAccount
from intelligence.analysis import ZERO, postings_for, shift, summarize
from intelligence.models import Income
from intelligence.rules import classified
from .models import Allocation, Goal

CENT = Decimal("0.01")


def months(first, last):
    return 12 * (last.year - first.year) + last.month - first.month + 1


def progress(goal, entries, today):
    saved = goal.initial + sum((a.amount for a in entries), ZERO)
    remaining = max(ZERO, goal.target - saved)
    percent = min(Decimal(100), saved * 100 / goal.target).quantize(CENT, rounding=ROUND_DOWN)
    state = "Archived" if goal.archived else "Active" if remaining else "Completed"
    required = None
    if goal.deadline and remaining:
        count = max(1, months(today, goal.deadline))
        required = str((remaining / count).quantize(CENT, rounding=ROUND_CEILING))

    # Use up to three complete calendar months. Opening savings are not a trend.
    month = today.replace(day=1)
    start = max(shift(month, -3), entries[0].date) if entries else month
    count = months(start, month) - 1
    net = sum((a.amount for a in entries if start <= a.date < month), ZERO)
    estimate = None
    if net > 0 and remaining:
        periods = int((remaining * count / net).to_integral_value(rounding=ROUND_CEILING))
        if periods <= months(today, today.max):
            estimate = shift(month, periods - 1).isoformat()[:7]
    return {
        "id": goal.pk, "version": goal.version, "name": goal.name,
        "description": goal.description, "category": goal.category, "icon": goal.icon,
        "priority": goal.priority, "deadline": goal.deadline, "status": state,
        "monthly": str(goal.monthly) if goal.monthly else None,
        "target": str(goal.target), "initial": str(goal.initial),
        "saved": str(saved), "remaining": str(remaining), "percent": str(percent),
        "required": required, "estimate": estimate,
        "overdue": bool(remaining and goal.deadline and goal.deadline < today),
        "history": [
            {"id": a.pk, "date": a.date, "amount": str(a.amount),
             "note": a.note, "posting": a.posting_id}
            for a in reversed(entries)
        ],
    }


def overview(user):
    today = timezone.localdate()
    month = today.replace(day=1)
    accounts = list(BankAccount.objects.for_user(user))
    owned = postings_for(user)
    postings = list(classified(user, owned.filter(date__gte=month, date__lt=shift(month, 1))))
    records = list(Income.objects.for_user(user).filter(month=month))
    report = summarize(month, 0, accounts, postings, records)
    surplus = Decimal(report["totals"]["savings"])
    entries = defaultdict(list)
    used = defaultdict(lambda: ZERO)
    for row in Allocation.objects.for_user(user).filter(goal__owner=user).order_by("date", "pk"):
        entries[row.goal_id].append(row)
        if row.posting_id:
            used[row.posting_id] += row.amount

    items = [progress(g, entries[g.pk], today)
             for g in Goal.objects.for_user(user).order_by("-pk")]
    current = [g for g in items if g["status"] != "Archived"]
    needed = sum((Decimal(g["required"]) for g in current if g["required"]), ZERO)
    return {
        "today": today, "items": items, "surplus": str(surplus),
        "incomplete": not accounts or bool(report["gaps"]),
        "saved": str(sum((Decimal(g["saved"]) for g in current), ZERO)),
        "required": str(needed), "shortfall": str(max(ZERO, needed - max(ZERO, surplus))),
        "postings": [
            {"id": p.pk, "date": p.date, "description": p.description[:80],
             "amount": str(p.amount), "available": str(abs(p.amount) - used[p.pk])}
            for p in owned.order_by("-date", "-pk")[:100]
        ],
    }
