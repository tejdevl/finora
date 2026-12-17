"""Synthetic fixtures only. Invoked by the guarded, atomic seed_demo command."""
import csv
from datetime import timedelta
from decimal import Decimal
from io import StringIO
from random import Random

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import CommandError
from openpyxl import Workbook
from reportlab.pdfgen.canvas import Canvas
from rest_framework.test import APIClient

from banking.views import AccountSerializer
from budgets.models import Budget
from budgets.views import Change
from goals.models import Goal
from goals.views import Details, record, validate
from intelligence.analysis import postings_for, shift
from intelligence.views import save_income
from notifications.checks import check
from recurring.analysis import capture
from recurring.detection import advance
from recurring.models import Bill
from recurring.views import apply_plan

HEADER = ["Date", "Description", "Debit", "Credit", "Balance", "Reference"]
BANKS = [("SBI", "Payroll", 35000), ("HDFC", "Everyday", 18400), ("ICICI", "Reserve", 62000)]
RECEIPTS = {
    "NEFT Salary Juniper Studio": "Salary", "Freelance illustration": "Freelance",
    "Savings interest": "Interest", "Rental income parking": "Rent", "Dividend": "Other",
}


def client_for(user):
    client = APIClient(enforce_csrf_checks=True, HTTP_HOST="127.0.0.1")
    client.force_authenticate(user=user)
    client.credentials(HTTP_X_CSRFTOKEN=client.get("/api/auth/csrf/").data["csrf"])
    return client


def import_history(client, account, rows, opening):
    buf = StringIO()
    csv.writer(buf).writerows([HEADER, *rows])
    url = f"/api/banking/accounts/{account.pk}/"

    def post(action, data, fmt="json"):
        response = client.post(url + action + "/", data, format=fmt)
        if not 200 <= response.status_code < 300:
            raise CommandError(f"Synthetic {action} failed ({response.status_code}).")
        return response.data

    source = post("extract", {"file": SimpleUploadedFile("synthetic.csv", buf.getvalue().encode())}, "multipart")
    body = dict(ticket=source["ticket"], options=dict(
        header=source["header"], mapping=source["mapping"], opening=str(opening), closing=rows[-1][4]))
    preview = post("review", body)
    if not preview["ready"] or preview["warnings"] or preview["checks"] != len(rows) + 1:
        raise CommandError("Synthetic history did not reconcile.")
    post("confirm", dict(body, revision=preview["revision"]))


def ledger(user, today, months, accounts):
    rng = Random(today.toordinal())
    events = [[], [], []]
    upcoming = today + timedelta(days=2)
    # Choose a past anchor with the same day, even for a reminder on the 31st.
    anchors = (advance(upcoming, "Monthly", n=-n) for n in range(10, 6, -1))
    subscription = next(day for day in anchors if day.day == upcoming.day)
    plans = [
        (0, "House Rent", "Rent", 12500, months[0].replace(day=3)),
        (1, "Cedar Broadband", "Utilities", 849, months[0].replace(day=8)),
        (1, "Jio recharge", "Utilities", 349, months[0].replace(day=14)),
        (1, "Netflix subscription", "Subscription", 499, subscription),
    ]
    for bank, name, category, amount, anchor in plans:
        bill = Bill(owner=user)
        apply_plan(user, bill, dict(name=name, category=category, amount=str(amount),
                                    account=accounts[bank].pk, frequency="Monthly",
                                    due=str(anchor), reminder=True))
        bill.save()
        for n in range(12):
            due = advance(anchor, "Monthly", n=n)
            if due <= today and not (name == "Cedar Broadband" and n == 10):
                events[bank].append((due, name, -amount, ""))

    for i, month in enumerate(months):
        last = min(today, shift(month, 1) - timedelta(days=1))

        def add(bank, day, name, amount, ref=""):
            if day <= last.day:
                events[bank].append((month.replace(day=day), name, amount, ref))

        add(0, 1, "NEFT Salary Juniper Studio", rng.randint(45000, 55000))
        for bank, amount in [(1, 19000), (2, 7200)]:
            ref = f"SELF-{i:02}-{bank}"
            add(0, 2, "Own account transfer", -amount, ref)
            add(bank, 2, "Own account transfer", amount, ref)
        add(0, 6, "Auto EMI", -4650)
        add(2, 4, "Rental income parking", 2500)
        add(2, 10, "Savings interest", Decimal(rng.randint(10525, 36988)) / 100)
        if i % 3:
            add(1, 12, "Freelance illustration", rng.randint(3000, 8500))
        else:
            add(2, 15, "Dividend", 735)
        add(2, 18, "Mutual fund SIP", -3000)
        add(1, 9, "Electricity utility", -rng.randint(780, 1700))
        if i % 2:
            add(1, 5, "Amazon order", -699)
            add(1, 7, "Amazon refund", 699)
        for index, (merchant, count, low, high) in enumerate([
            ("BigBasket", 7, 360, 980), ("Cafe Fern", 8, 85, 280),
            ("Zomato", 6, 130, 470), ("Metro", 7, 35, 110),
            ("HPCL Fuel", 3, 450, 940), ("Myntra", 2, 650, 1860),
            ("Apollo pharmacy", 2, 175, 650), ("Cinema", 2, 200, 480),
        ]):
            for day in rng.sample(range(1, (shift(month, 1) - month).days + 1), count):
                # Separate paise bands avoid accidental same-date duplicate flags.
                paise = index * 10 + rng.randint(1, 9)
                add(1, day, merchant, -rng.randint(low, high) - Decimal(paise) / 100)
    client = client_for(user)
    balances = []
    for bank, entries in enumerate(events):
        opening = BANKS[bank][2]
        balance = Decimal(opening)
        rows = []
        for index, (day, name, amount, ref) in enumerate(sorted(entries, key=lambda e: e[0])):
            balance += amount
            rows.append([day.isoformat(), name, f"{-amount:.2f}" if amount < 0 else "",
                         f"{amount:.2f}" if amount > 0 else "", f"{balance:.2f}",
                         ref or f"DEMO-{bank}-{index:04}"])
        if rows:
            import_history(client, accounts[bank], rows, opening)
        balances.append(balance)
    capture(user, today)
    return balances


def populate(user, today):
    months = [shift(today, i) for i in range(-11, 1)]
    accounts = []
    for i, (bank, alias, _) in enumerate(BANKS):
        form = AccountSerializer(data=dict(bank=bank, alias="Demo " + alias,
                                          last_four=str(1100 + i), kind="savings"))
        form.is_valid(raise_exception=True)
        accounts.append(form.save(owner=user))
    balances = ledger(user, today, months, accounts)
    for p in postings_for(user).filter(description__in=list(RECEIPTS)):
        month = p.date.replace(day=1)
        kind = RECEIPTS[p.description]
        if kind != "Salary" or month != months[-1]:
            save_income(user, month, dict(kind=kind, posting=p.pk))

    for i, month in enumerate(months):
        for category, limit in {"Overall": 34500 + i % 3 * 2000, "Groceries": 5500,
                                "Food": 3400, "Rent": 12500, "Bills": 3200,
                                "Shopping": 2150, "Fuel": 2800}.items():
            data = validate(Change, dict(action="create", category=category, limit=str(limit)))
            Budget.objects.create(owner=user, month=month, category=category,
                                  scope="monthly", limit=data["limit"])

    for name, category, icon, target, monthly, priority, remaining in [
        ("City bike", "Vehicle", "Car", 90000, 4000, "Medium", 11),
        ("Studio laptop", "Electronics", "Laptop", 48000, 4000, "High", 0),
        ("Emergency fund", "Emergency Fund", "Shield", 120000, 3000, "High", 28),
        ("Coastal vacation", "Travel", "Plane", 25000, 2000, "Low", 0),
    ]:
        deadline = shift(today, remaining) if remaining else today + timedelta(days=6)
        goal = Goal.objects.create(owner=user, **validate(Details, dict(
            name=name, category=category, icon=icon, target=str(target),
            monthly=str(monthly), priority=priority, deadline=str(deadline))))
        for month in months:
            record(user, goal, dict(date=str(min(month.replace(day=5), today)),
                                    amount=str(monthly), kind="save", note="Monthly allocation"), None)
    check(user, today)
    return balances



def samples(folder, today, balances, password):
    folder.mkdir(mode=0o700)

    def row(bank, label, cost):
        balances[bank] -= cost
        return [str(today), "Synthetic " + label, str(cost), "", f"{balances[bank]:.2f}", f"LAB{cost}"]

    def write(name, table):
        with (folder / name).open("x", newline="", encoding="utf8") as stream:
            csv.writer(stream).writerows(table)

    first = row(0, "Metro", 82)
    write("01-SBI-synthetic.csv", [HEADER, first])
    write("02-SBI-synthetic-overlap.csv", [HEADER, first, row(0, "Cafe", 175)])
    book = Workbook()
    book.active.append(HEADER)
    book.active.append(row(1, "Groceries", 328))
    book.save(folder / "03-HDFC-synthetic.xlsx")
    for name, secret, entry in [
        ("04-ICICI-synthetic.pdf", None, row(2, "Pharmacy", 436)),
        ("05-ICICI-synthetic-locked.pdf", password, row(2, "Fuel", 550)),
    ]:
        canvas = Canvas(str(folder / name), encrypt=secret)
        canvas.setTitle("Finora synthetic training statement")
        canvas.drawString(30, 740, "|".join(HEADER))
        canvas.drawString(30, 715, "|".join(entry))
        canvas.save()
    broken = row(1, "Cafe", 215)
    broken[2] = "2?5"
    write("06-HDFC-synthetic-repair.csv", [
        ["When", "Memo", "Out", "In", "After", "Code"], broken, row(1, "Metro", 95)])
