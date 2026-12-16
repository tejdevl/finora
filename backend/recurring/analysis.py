from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from banking.models import BankAccount
from budgets.analysis import resolve
from intelligence.analysis import ZERO, postings_for
from intelligence.models import Income

from .detection import CENT, MONTHS, advance, dates, detect, history, receipt
from .models import Bill, Payment, Review


def annual(bill):
    if bill.frequency in MONTHS:
        return bill.amount * (12 // MONTHS[bill.frequency])
    if bill.frequency == "Weekly":
        return bill.amount * 52
    return bill.amount * 365 / bill.days


def payments(user, bills, groups, today, increases=None):
    # Recorded matches have precedence. Resolve all remaining slots together so
    # the same posting cannot satisfy two concurrent plans or adjacent dates.
    existing = Payment.objects.for_user(user).filter(
        bill__owner=user, posting__in=postings_for(user)
    ).select_related("posting")
    used = set()
    paid = defaultdict(dict)
    for payment in existing:
        used.add(payment.posting_id)
        paid[payment.bill_id][payment.due] = payment.posting

    start = advance(today, "Yearly", n=-1)
    end = today + timedelta(days=30)
    pending = defaultdict(list)
    candidates = []
    warnings = set()
    by_merchant = defaultdict(list)
    for (_, key), rows in groups.items():
        by_merchant[key].extend(rows)
    for b in bills:
        if b.status != "Active":
            continue
        rows = groups.get((b.account_id, b.merchant), []) if b.account_id else by_merchant[b.merchant]
        by_date = defaultdict(list)
        for p in rows:
            by_date[p.date].append(p)
        tolerance = min(3, ((b.days or 7) - 1) // 2)
        for due in dates(b, start, end):
            if due in paid[b.pk]:
                continue
            pending[b.pk].append(due)
            for delta in range(-tolerance, tolerance + 1):
                for p in by_date[due + timedelta(days=delta)]:
                    if p.pk in used:
                        continue
                    if (b.low or b.amount) <= -p.amount <= (b.high or b.amount):
                        candidates.append((abs(delta), not b.account_id, b.pk, due, p.pk, p))
                    elif -p.amount > (b.high or b.amount):
                        warnings.add(b.pk)
                        if increases is not None:
                            increases[b.pk] = p
    fresh = []
    for _, _, pk, due, pid, p in sorted(candidates):
        if pid not in used and due not in paid[pk]:
            paid[pk][due] = p
            used.add(pid)
            fresh.append(Payment(owner=user, bill_id=pk, posting=p, due=due))
    return paid, pending, fresh, warnings, used


def capture(user, today):
    """Called under the owner lock after a confirmed import or schedule change."""
    bills = list(Bill.objects.for_user(user).filter(status="Active").order_by("pk"))
    if bills:
        _, _, fresh, _, _ = payments(user, bills, history(user, today), today)
        Payment.objects.bulk_create(fresh)


def suggestions(user, groups, bills, used):
    reviewed = set(Review.objects.for_user(user).values_list("key", flat=True))
    available = {k: [p for p in rows if p.pk not in used] for k, rows in groups.items()
                 if not any(b.merchant == k[1] and b.account_id in (None, k[0]) for b in bills)}
    return [c for c in detect(available) if c["series"] not in reviewed]


def describe(b, paid, pending, warnings, bills, today):
    history = [dict(receipt(p), due=d, status="Paid") for d, p in sorted(paid.items(), reverse=True)]
    upcoming = []
    for due in pending:
        if due in paid:
            continue
        status = "Upcoming" if due > today else "Due Today" if due == today else "Unverified Overdue"
        upcoming.append(dict(due=due, status=status, amount=str(b.amount)))
    future = next((p["due"] for p in upcoming if p["due"] >= today), None)
    if not future and b.status == "Active":
        future = next((d for d in dates(b, today, max(today, b.anchor) + timedelta(days=1500))
                       if d not in paid), None)
    duplicate = any(other.pk != b.pk and other.status == "Active"
                    and other.merchant == b.merchant for other in bills)
    increase = b.pk in warnings or (len(history) > 1 and
                                   Decimal(history[0]["amount"]) > Decimal(history[1]["amount"]))
    return dict(
        id=b.pk, version=b.version, name=b.name, account=b.account_id, merchant=b.merchant,
        frequency=b.frequency, category=b.category, days=b.days, notes=b.notes,
        amount=str(b.amount), low=str(b.low) if b.low else None, high=str(b.high) if b.high else None,
        reminder=b.reminder, status=b.status, due=future or b.anchor, history=history,
        pending=upcoming, duplicate=duplicate and b.status == "Active", increase=increase,
    )


def overview(user, today):
    groups = history(user, today)
    bills = list(Bill.objects.for_user(user).order_by("pk"))
    paid, pending, _, warnings, used = payments(user, bills, groups, today)
    candidates = suggestions(user, groups, bills, used)
    for candidate in candidates:
        candidate.pop("series")
    items = [describe(b, paid[b.pk], pending[b.pk], warnings, bills, today) for b in bills]
    month = today.replace(day=1)
    accounts = list(BankAccount.objects.for_user(user))
    observed = set(postings_for(user).filter(date__range=(month, today)).values_list(
        "statement__account_id", "date"))
    incomplete = not accounts or any(
        (a.pk, boundary) not in observed for a in accounts for boundary in (month, today)
    )
    income = sum(Income.objects.for_user(user).filter(month=month).values_list("amount", flat=True), ZERO)
    limits, _ = resolve(user, month)
    yearly = sum((annual(b) for b in bills if b.status == "Active"), ZERO)
    monthly = (yearly / 12).quantize(CENT)
    by_category = defaultdict(lambda: ZERO)
    for b in bills:
        if b.status == "Active":
            category = {"Utilities": "Bills", "Insurance": "Bills", "Subscription": "Entertainment",
                        "Membership": "Entertainment"}.get(b.category, b.category)
            by_category[category] += annual(b) / 12
    comparisons = []
    for name, budget in limits.items():
        if name == "Overall" or name in by_category:
            amount = monthly if name == "Overall" else by_category[name].quantize(CENT)
            comparisons.append(dict(category=name, limit=str(budget.limit), amount=str(amount),
                                    over=amount > budget.limit))

    def upcoming(days):
        return str(sum((b.amount for b in bills for d in pending[b.pk]
                        if today <= d <= today + timedelta(days=days) and d not in paid[b.pk]), ZERO))

    return dict(today=today, items=items, candidates=candidates,
                accounts=[dict(id=a.pk, alias=a.alias) for a in accounts],
                monthly=str(monthly), annual=str(yearly.quantize(CENT)), week=upcoming(7),
                month=upcoming(30), income=str(income), above_income=monthly > income,
                budgets=comparisons, incomplete=incomplete)
