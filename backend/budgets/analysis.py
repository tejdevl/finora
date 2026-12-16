from decimal import Decimal, ROUND_DOWN
from calendar import monthrange

from django.utils import timezone

from banking.models import BankAccount
from intelligence.analysis import ZERO, postings_for, shift, summarize
from intelligence.models import Income
from intelligence.rules import SPENDING, classified

from .models import Budget

CATEGORIES = ["Overall", *SPENDING]
CENT = Decimal("0.01")


def resolve(user, month):
    rows = Budget.objects.for_user(user)
    series = rows.filter(scope="series", month__lte=month).order_by(
        "category", "-month"
    ).distinct("category")
    active = {b.category: b for b in series if b.limit is not None}
    effective = active.copy()
    for b in rows.filter(scope="monthly", month=month):
        if b.limit is None:
            effective.pop(b.category, None)
        else:
            effective[b.category] = b
    return effective, active


def usage(limit, spent):
    percent = None
    if limit:
        percent = (100 * spent / limit).quantize(CENT, rounding=ROUND_DOWN)
    level = next((v for v in (100, 90, 75) if (percent or 0) >= v), 0)
    return {
        "limit": str(limit), "spent": str(spent),
        "remaining": str(max(ZERO, limit - spent)),
        "overspent": str(max(ZERO, spent - limit)),
        "percent": str(percent) if percent is not None else None,
        "warning": 100 if spent > limit else level,
    }


def snapshot(month, accounts, postings, records):
    data = summarize(month, 0, accounts, postings, records)
    return {
        "month": data["month"], "expenses": data["totals"]["expenses"],
        "spending": data["spending"], "incomplete": not accounts or bool(data["gaps"]),
        "observed": bool(data["rows"]),
    }


def recommendations(history, income, hidden, limits):
    observed = [h for h in history if h["observed"]]
    if not observed:
        return []
    total = sum(Decimal(h["expenses"]) for h in observed)
    if not total:
        return []
    average = total / len(observed)
    target = min(average, income) if income else average
    result = []
    for category in CATEGORIES:
        if category in hidden or category in limits:
            continue
        cost = total if category == "Overall" else sum(
            Decimal(h["spending"].get(category, "0")) for h in observed
        )
        value = (target * cost / total).quantize(CENT)
        if ZERO < value < 10**16:
            result.append({"category": category, "limit": str(value),
                           "average": str((cost / len(observed)).quantize(CENT))})
    return result


def overview(user, month):
    start = shift(month, -3)
    accounts = list(BankAccount.objects.for_user(user))
    postings = list(classified(user, postings_for(user).filter(
        date__gte=start, date__lt=shift(month, 1)
    )))
    records = list(Income.objects.for_user(user).filter(month__range=(start, month)))
    income = sum((r.amount for r in records if r.month == month), ZERO)
    history = [snapshot(shift(month, i), accounts, postings, records) for i in range(-3, 0)]
    current = snapshot(month, accounts, postings, records)
    costs = {k: Decimal(v) for k, v in current["spending"].items()}
    costs["Overall"] = Decimal(current["expenses"])
    limits, active = resolve(user, month)
    previous, _ = resolve(user, shift(month, -1))
    hidden = set(Budget.objects.for_user(user).filter(
        scope="dismiss", month=month
    ).values_list("category", flat=True))
    items = [
        dict(category=k, recurring=limits[k].scope == "series",
             series=str(active[k].limit) if k in active else None,
             **usage(limits[k].limit, costs.get(k, ZERO)))
        for k in CATEGORIES if k in limits
    ]
    summary = None
    if limits:
        keys = ["Overall"] if "Overall" in limits else list(limits)
        allocated = sum(limits[k].limit for k in keys)
        spent = sum((costs.get(k, ZERO) for k in keys), ZERO)
        today = timezone.localdate()
        days = monthrange(month.year, month.month)[1]
        elapsed = today.day if today.replace(day=1) == month else (days if today > month else 0)
        left = days - today.day + 1 if today.replace(day=1) == month else (0 if elapsed else days)
        summary = dict(
            **usage(allocated, spent), overall="Overall" in limits,
            outside=str(costs["Overall"] - spent),
            daily=str((max(ZERO, allocated - spent) / left).quantize(CENT, rounding=ROUND_DOWN)) if left else None,
            pace=str((spent / elapsed).quantize(CENT)) if elapsed else None,
        )
    return dict(
        **current, categories=CATEGORIES, items=items, summary=summary,
        history=history, confirmed=str(income),
        copyable=sorted(previous.keys() - limits.keys()),
        skipped=sorted(active.keys() - limits.keys()),
        suggestions=recommendations(history, income, hidden, limits),
        dismissed=sorted(hidden - limits.keys()),
    )
