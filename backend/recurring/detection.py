import re
from calendar import monthrange, month_name, month_abbr
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
from hashlib import sha256
from statistics import median

from intelligence.analysis import shift, postings_for
from intelligence.rules import classified, matches

CENT = Decimal("0.01")
MONTHS = {"Monthly": 1, "Quarterly": 3, "Yearly": 12}
FREQUENCIES = ["Weekly", *MONTHS, "Custom"]
PATTERNS = {
    "EMI": "emi|instalment|installment|loan repayment",
    "Rent": "rent|rental",
    "Insurance": "insurance|premium|lic",
    "Membership": "membership|gym|club",
    "Utilities": "electricity|utility|utilities|water|gas bill|broadband|internet|airtel|jio|power|mobile bill",
    "Subscription": "subscription|netflix|spotify|prime video|hotstar|youtube|apple music|autopay|mandate|recurring",
}
CATEGORIES = [*PATTERNS, "Other"]
IGNORE = set("upi pos card debit dr ach nach ecs payment paid to ref txn id inr imps neft".split())
IGNORE.update(m.lower() for m in [*month_name, *month_abbr])


def normalize(text):
    words = re.findall(r"[^\W\d_]+", text.casefold())
    return " ".join(w for w in words if w not in IGNORE)[:160].strip()


def advance(anchor, frequency, days=None, n=1):
    if frequency in MONTHS:
        start = shift(anchor, MONTHS[frequency] * n)
        return start.replace(day=min(anchor.day, monthrange(start.year, start.month)[1]))
    return anchor + timedelta(days=(7 if frequency == "Weekly" else days) * n)


def dates(bill, start, end):
    start = max(start, bill.since)
    if bill.frequency in MONTHS:
        distance = (start.year - bill.anchor.year) * 12 + start.month - bill.anchor.month
        n = max(0, distance // MONTHS[bill.frequency])
    else:
        n = max(0, (start - bill.anchor).days // (bill.days or 7))
    while bill.anchor <= end:
        due = advance(bill.anchor, bill.frequency, bill.days, n)
        if due > end:
            break
        if due >= start:
            yield due
        n += 1


def history(user, today):
    start = advance(today, "Yearly", n=-1)
    rows = postings_for(user).filter(date__range=(start, today), amount__lt=0).order_by("date", "pk")
    groups = defaultdict(list)
    for p in classified(user, rows):
        if p.category in ("Transfer", "Refund", "Investment", "Cash Withdrawal"):
            continue
        merchant = normalize(p.description)
        if not merchant or matches(merchant, "refund|reversal|reversed|chargeback|transfer|trf|self|sweep"):
            continue
        groups[p.statement.account_id, merchant].append(p)
    return groups


def receipt(p):
    return dict(id=p.pk, date=p.date, description=p.description[:160], amount=str(-p.amount))


def pattern(rows):
    intervals = [(b.date - a.date).days for a, b in zip(rows, rows[1:])]
    if not intervals or min(intervals) < 4:
        return
    for freq in ["Weekly", *MONTHS]:
        tolerance = 1 if freq == "Weekly" else 3
        if all(abs((advance(rows[0].date, freq, n=i) - p.date).days) <= tolerance
               for i, p in enumerate(rows)):
            return freq, None
    days = int(median(intervals))
    if len(rows) >= 3 and all(abs(d - days) <= 1 for d in intervals):
        return "Custom", days


def detect(groups):
    for (account, merchant), rows in groups.items():
        if len(rows) < 2:
            continue
        category = next((k for k, v in PATTERNS.items() if matches(merchant, v)), None)
        cadence = pattern(rows)
        if not cadence:
            continue
        freq, days = cadence
        amounts = [-p.amount for p in rows]
        variable = len(set(amounts)) > 1
        if not category:
            if variable or len(rows) < 4 or any(p.category != "Uncategorized" for p in rows):
                continue
            category = "Other"
        if len(rows) < 3 and freq != "Yearly":
            continue
        key = sha256(f"{account}:{merchant}".encode()).hexdigest()
        typical = (sum(amounts) / len(rows)).quantize(CENT) if variable else amounts[-1]
        intervals = [(b.date - a.date).days for a, b in zip(rows, rows[1:])]
        yield dict(
            series=key, key=sha256((key + ":" + ",".join(str(p.pk) for p in rows)).encode()).hexdigest(),
            merchant=merchant, account=account, name=merchant.title()[:100],
            category=category, amount=str(typical), frequency=freq, days=days,
            low=str(min(amounts)) if variable else None,
            high=str(max(amounts)) if variable else None,
            due=advance(rows[0].date, freq, days, len(rows)), notes="", reminder=False,
            confidence=min(98, 45 + min(len(rows), 5) * 7 + (10 if category != "Other" else 0)
                           + (8 if not variable else 0)),
            reason=f"{len(rows)} debits to {merchant} on a {freq.lower()} schedule · "
                   + ("variable amounts" if variable else "same amount")
                   + f" · intervals {min(intervals)}–{max(intervals)} days",
            increase=amounts[-1] > amounts[-2], matches=[receipt(p) for p in rows],
        )
