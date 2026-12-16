import re
from calendar import monthrange
from decimal import Decimal

from .models import Decision, Rule

SPENDING = {
    "Food": "swiggy|zomato|restaurant|cafe|pizza|food",
    "Groceries": "dmart|bigbasket|blinkit|zepto|groceries|grocery|supermarket",
    "Shopping": "amazon|flipkart|myntra|shopping|ajio",
    "Travel": "uber|ola|irctc|rapido|airlines|metro|makemytrip",
    "Fuel": "petrol|fuel|hpcl|bpcl|iocl|indianoil|diesel",
    "Bills": "electricity|broadband|water bill|airtel|jio|recharge|utility",
    "Rent": "rent|house rent",
    "Healthcare": "hospital|pharmacy|apollo|clinic|medical|healthcare",
    "Education": "school|college|tuition|university|education|udemy",
    "Entertainment": "netflix|spotify|cinema|bookmyshow|hotstar",
    "EMI": "emi|loan repayment|loan instalment",
}
CREDIT = ["Salary", "Other Income", "Refund", "Transfer", "Uncategorized"]
DEBIT = [*SPENDING, "Investment", "Cash Withdrawal", "Transfer", "Uncategorized"]
KINDS = ["Salary", "Freelance", "Business", "Rent", "Interest", "Gift", "Other"]
BLOCKED = ["Refund", "Transfer"]


def matches(text, pattern):
    return bool(re.search(r"\b(?:" + pattern + r")\b", text))


def classify(p, decision, rules):
    credit = p.amount > 0
    text = p.description.casefold().replace("_", " ")
    if decision and decision.category:
        return decision.category, "Manual correction"
    if getattr(p, "paired", False) and len(p.reference.strip()) >= 6:
        return "Transfer", "Possible internal transfer · matching reference"
    if matches(text, "refund|reversal|reversed|chargeback"):
        return ("Refund" if credit else "Uncategorized"), "Possible reversal"
    if matches(
        text,
        "self|own account|internal transfer|a/c transfer|transfer to own|own transfer|account sweep|selftransfer",
    ):
        return "Transfer", "Possible internal transfer"
    if credit:
        if matches(text, "loan|disbursal|borrowed|disbursement|cashback|reimbursement"):
            return "Uncategorized", "Possible financing or reimbursement"
    for rule in rules:
        if (
            rule.direction == ("credit" if credit else "debit")
            and rule.keyword in p.description.casefold()
        ):
            return rule.category, "Your rule · " + rule.keyword
    if credit:
        if matches(text, "salary|payroll|sal|wages"):
            return "Salary", "Payroll keyword"
        if matches(text, "interest|int paid|freelance|dividend|rental income|gift"):
            return "Other Income", "Income keyword"
    else:
        for category, pattern in {
            **SPENDING,
            "Investment": "sip|mutual fund|zerodha|groww|investment",
            "Cash Withdrawal": "atm|cash withdrawal|cash wdl",
        }.items():
            if matches(text, pattern):
                return category, "Merchant or payment keyword"
    if matches(text, "transfer|trf"):
        return "Transfer", "Possible transfer"
    return "Uncategorized", "No clear match"


def classified(user, postings):
    rules = list(Rule.objects.for_user(user).order_by("-id"))
    decisions = {
        d.posting_id: d
        for d in Decision.objects.for_user(user).filter(posting__in=postings)
    }
    for p in postings:
        decision = decisions.get(p.pk)
        p.category, p.reason = classify(p, decision, rules)
        p.rejected = bool(decision and decision.rejected)
        yield p


def eligible(p):
    return (
        p.amount > 0
        and p.category not in BLOCKED
        and not p.reason.startswith("Possible financing")
    )


def payer(p):
    words = re.findall(r"[a-z]{3,}", p.description.casefold())
    return " ".join(
        w
        for w in words
        if w
        not in {
            "neft",
            "imps",
            "upi",
            "rtgs",
            "salary",
            "sal",
            "payroll",
            "credit",
            "payment",
            "from",
            "limited",
            "pvt",
            "ltd",
            "bank",
            "transfer",
            "jan",
            "feb",
            "mar",
            "apr",
            "may",
            "jun",
            "jul",
            "aug",
            "sep",
            "oct",
            "nov",
            "dec",
        }
    )


def score(p, history):
    reasons = []
    points = 0
    if p.category == "Salary":
        points = 75
        reasons.append(p.reason)
    prior = history.get(payer(p), [])
    if prior:
        months = len({q.date.replace(day=1) for q in prior})
        points += min(45, 15 + 15 * months)
        reasons.append(f"Same payer in {months} prior month(s)")
        if any(
            min(abs(p.date.day - q.date.day), 31 - abs(p.date.day - q.date.day)) <= 4
            for q in prior
        ):
            points += 20
            reasons.append("Similar pay date")
        if any(abs(q.amount - p.amount) <= q.amount * Decimal("0.30") for q in prior):
            points += 15
            reasons.append("Within 30% of a previous payment")
    if p.date.day <= 5 or p.date.day >= monthrange(p.date.year, p.date.month)[1] - 4:
        points += 5
        reasons.append("Near month boundary")
    return min(99, points), reasons
