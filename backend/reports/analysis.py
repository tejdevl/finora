"""Read-only, bounded slices of the same ledger used by Income Analysis."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from banking.models import BankAccount
from budgets.analysis import resolve, usage
from goals.analysis import progress
from goals.models import Goal, Allocation
from intelligence.analysis import ZERO, postings_for, shift, summarize
from intelligence.models import Income, Rule
from intelligence.rules import classified
from recurring.analysis import annual
from recurring.detection import CENT, normalize
from recurring.models import Bill, Payment

DAY = timedelta(days=1)
MAX_ROWS = 10000


def bounded(rows, limit=MAX_ROWS):
    values = list(rows[:limit + 1])
    if len(values) > limit:
        raise ValidationError("Report exceeds the record limit. Narrow the range or account.")
    return values


def periods(first, last, daily=False):
    while first <= last:
        stop = min(last, first if daily else shift(first, 1) - DAY)
        yield first, stop
        first = stop + DAY


def aggregate(start, end, account, banks, postings, receipts):
    totals = defaultdict(lambda: ZERO)
    costs = defaultdict(lambda: ZERO)
    rows, slices, records = [], [], []
    for left, right in periods(start, end):
        month = left.replace(day=1)
        data = summarize(month, account, banks,
                         [p for p in postings if left <= p.date <= right],
                         [r for r in receipts if left <= r.date <= right])
        rows.extend(data["rows"])
        records.extend(data["records"])
        for name, value in data["totals"].items():
            totals[name] += Decimal(value)
        for name, value in data["spending"].items():
            costs[name] += Decimal(value)
        boundaries = {(r["account"], r["date"]) for r in data["rows"]}
        incomplete = not banks or any((bank.pk, d) not in boundaries
                                      for bank in banks for d in (left, right))
        slices.append((month, data, incomplete))
    rate = None
    if totals["income"]:
        rate = str((100 * totals["savings"] / totals["income"]).quantize(CENT))
    summary = dict(start=start, end=end, totals={k: str(v) for k, v in totals.items()},
                   rate=rate, observed=bool(rows or records), postings=len(rows),
                   incomplete=any(gap for _, _, gap in slices))
    return summary, slices, rows, records, costs


def trends(start, end, slices, postings, receipts, account, banks):
    if (end - start).days >= 31:
        return [dict(label=d["month"], observed=bool(d["rows"] or d["records"]),
                     incomplete=gap, **d["totals"]) for _, d, gap in slices]
    points = []
    by_date, by_receipt = defaultdict(list), defaultdict(list)
    for p in postings:
        by_date[p.date].append(p)
    for r in receipts:
        by_receipt[r.date].append(r)
    for d, _ in periods(start, end, daily=True):
        data = summarize(d.replace(day=1), account, banks, by_date[d], by_receipt[d])
        points.append(dict(label=d.isoformat(), observed=bool(data["rows"] or data["records"]),
                           incomplete=len({r["account"] for r in data["rows"]}) < len(banks) or not banks, **data["totals"]))
    return points


def budgets(user, slices):
    result = []
    for month, data, gap in slices:
        limits, _ = resolve(user, month)
        if not limits:
            continue
        basis = dict(month=data["month"], observed=bool(data["rows"]), incomplete=gap)
        spent = {**data["spending"], "Overall": data["totals"]["expenses"]}
        keys = ["Overall"] if "Overall" in limits else list(limits)
        summary = usage(sum(limits[k].limit for k in keys),
                        sum((Decimal(spent.get(k, ZERO)) for k in keys), ZERO))
        result.append(dict(**basis, category="Overall" if "Overall" in limits
                           else "Budgeted categories", summary=True, **summary))
        for k, item in sorted(limits.items()):
            if k != "Overall":
                result.append(dict(**basis, category=k, summary=False,
                                   **usage(item.limit, Decimal(spent.get(k, ZERO)))))
    return result


def savings(user, start, end):
    entries = defaultdict(list)
    goals, changes = [], []
    today = timezone.localdate()
    for a in bounded(Allocation.objects.for_user(user).filter(goal__owner=user)
                     .order_by("date", "pk")):
        entries[a.goal_id].append(a)
    for g in bounded(Goal.objects.for_user(user).order_by("pk"), 500):
        result = progress(g, entries[g.pk], today)
        goals.append({key: result[key] for key in ("name", "target", "saved", "percent", "status")})
        changes.extend(dict(name=g.name, date=a.date, amount=str(a.amount))
                       for a in entries[g.pk] if start <= a.date <= end)
    return goals, sorted(changes, key=lambda a: a["date"], reverse=True)


def recurring(user, account, owned):
    plans = Bill.objects.for_user(user).filter(status="Active")
    if account:
        plans = plans.filter(account_id=account)
    plans = bounded(plans.order_by("pk"), 500)
    yearly = sum((annual(b) for b in plans), ZERO)
    matches = Payment.objects.for_user(user).filter(bill__owner=user, posting__in=owned)
    paid = defaultdict(lambda: ZERO)
    for name, amount in bounded(matches.values_list("bill__name", "posting__amount")):
        paid[name] -= amount
    return dict(monthly=str((yearly / 12).quantize(CENT)), annual=str(yearly.quantize(CENT)),
                plans=[dict(name=b.name, frequency=b.frequency, amount=str(b.amount),
                            days=b.days) for b in plans],
                matched=[dict(name=name, amount=str(amount)) for name, amount in sorted(paid.items())])


def rankings(rows, costs):
    merchants = defaultdict(lambda: ZERO)
    counts = defaultdict(int)
    for r in rows:
        if r["counted"] == "Expense":
            name = normalize(r["description"]).title() or "Unknown merchant"
            merchants[name] -= Decimal(r["amount"])
            counts[name] += 1
    categories = [dict(name=k, amount=str(costs[k])) for k in sorted(costs, key=costs.get, reverse=True)]
    top = [dict(name=k, amount=str(merchants[k]), count=counts[k])
           for k in sorted(merchants, key=merchants.get, reverse=True)[:10]]
    return categories, top


def explain(current, prior, categories, rows):
    notes = []
    if categories:
        top = categories[0]
        share = Decimal(top["amount"]) * 100 / Decimal(current["totals"]["expenses"])
        notes.append(f"{top['name']} led spending at {share:.1f}% of classified expenses.")
    if current["observed"] and prior["observed"]:
        change = Decimal(current["totals"]["savings"]) - Decimal(prior["totals"]["savings"])
        notes.append(f"Recorded net savings changed by INR {change:+,.2f} versus the previous period.")
    elif not prior["observed"]:
        notes.append("No previous records for a comparison.")
    uncertain = sum(row["uncertain"] for row in rows)
    if uncertain:
        notes.append(f"Review {uncertain} uncertain {'posting' if uncertain == 1 else 'postings'} in Categories.")
    if not current["observed"]:
        notes.append("No records in this period. Activity is unknown.")
    return notes


def build(user, period, account, start, end, previous):
    accounts = bounded(BankAccount.objects.for_user(user).order_by("id"), 500)
    labels = {a.pk: f"{a.bank} · {a.alias}" for a in accounts}
    if account and account not in labels:
        raise NotFound("Account unavailable.")
    banks = [a for a in accounts if not account or a.pk == account]
    owned = postings_for(user).filter(date__range=(previous, end))
    if account:
        owned = owned.filter(statement__account_id=account)
    # Bound before applying user keyword rules and reference pairing.
    ids = bounded(owned.values_list("pk", flat=True))
    if Rule.objects.for_user(user)[500:501].exists():
        raise ValidationError("Too many personal rules to run this report.")
    postings = list(classified(user, owned.filter(pk__in=ids).order_by("-date", "-pk")))
    receipts = bounded(Income.objects.for_user(user).filter(date__range=(previous, end)))
    current, slices, rows, records, costs = aggregate(start, end, account, banks, postings, receipts)
    prior = aggregate(previous, start - DAY, account, banks, postings, receipts)[0]
    categories, merchants = rankings(rows, costs)
    goals, changes = ([], []) if account else savings(user, start, end)
    points = trends(start, end, slices, postings, receipts, account, banks)
    ledger = [dict(date=r["date"], account=labels[r["account"]], description=r["description"],
                   category=r["category"], amount=r["amount"], counted=r["counted"] or "Excluded",
                   uncertain=r["uncertain"]) for r in rows]
    ledger.extend(dict(date=r["date"], account="External", description=r["description"],
                       category=r["kind"], amount=r["amount"], counted="Income", uncertain=False)
                  for r in records if not r["posting"])
    return dict(period=period, account=labels.get(account, "All accounts"), accounts=labels,
                currency="INR", current=current, previous=prior, trends=points,
                categories=categories, merchants=merchants, insights=explain(current, prior, categories, rows),
                budgets=budgets(user, slices), goals=goals, contributions=changes,
                recurring=recurring(user, account, owned.filter(date__gte=start)),
                rows=sorted(ledger, key=lambda r: r["date"], reverse=True))
