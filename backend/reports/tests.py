import csv
from datetime import date
from decimal import Decimal
from io import BytesIO, StringIO

import pdfplumber
from django.test import TestCase
from openpyxl import load_workbook
from rest_framework.test import APIClient

from accounts.models import User
from banking.models import BankAccount, Statement
from budgets.models import Budget
from goals.models import Goal, Allocation
from intelligence.analysis import report
from intelligence.models import Decision, Income
from recurring.models import Bill, Payment
from transactions.models import Posting
from .views import ReportLimit

URL = "/api/reports/"
EXPORT = URL + "export/"
MONTH = date(2024, 2, 1)


class ReportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="synthetic-report")
        self.other = User.objects.create(username="synthetic-other")
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.a, self.b, self.private = [self.bank(u, alias) for u, alias in
                                        [(self.user, "Everyday"), (self.user, "Bills"),
                                         (self.other, "PrivateBank")]]
        self.line = 0
        self.posting(self.private, "2024-02-06", "-999", "PrivateCafe")
        self.addCleanup(ReportLimit.cache.clear)

    def bank(self, user, alias):
        a = BankAccount.objects.create(owner=user, alias=alias, bank="Demo")
        return Statement.objects.create(owner=user, account=a, digest="demo", format="csv",
                                         audit={}, count=2)

    def posting(self, s, day, amount, desc, ref=""):
        self.line += 1
        return Posting.objects.create(owner=s.owner, statement=s, line=self.line,
                                      date=date.fromisoformat(day), amount=Decimal(amount),
                                      description=desc, reference=ref, fingerprint="synthetic")

    def read(self, status=200, **fields):
        values = dict(period="monthly", start="2024-02-15")
        values.update(fields)
        response = self.api.post(EXPORT if "file" in values else URL, values, format="json")
        self.assertEqual(response.status_code, status)
        self.assertEqual(response["Cache-Control"], "no-store")
        if status == 200:
            return response if "file" in values else response.json()

    def test_shared_calculations_and_transfer_pair(self):
        salary = self.posting(self.a, "2024-02-01", "100.15", "Payroll")
        Income.objects.create(owner=self.user, month=MONTH, date=salary.date,
                              kind="Salary", amount=salary.amount, posting=salary)
        Income.objects.create(owner=self.user, month=MONTH, date=MONTH,
                              kind="Freelance", amount="3.50", description="External receipt")
        self.posting(self.b, "2024-02-01", "3.50", "Interest")
        self.posting(self.b, "2024-02-02", "2.01", "Interest")
        self.posting(self.a, "2024-02-04", "-500", "Rent", "paired")
        self.posting(self.b, "2024-02-04", "500", "Interest", "paired")
        self.posting(self.a, "2024-02-29", "-6.00", "Demo cafe 123")
        self.posting(self.b, "2024-02-28", "-4.01", "Demo cafe 456")
        data = self.read()
        summary = data["current"]
        self.assertEqual(summary["totals"], report(self.user, MONTH, 0)["totals"])
        self.assertEqual(summary["totals"], dict(income="105.66", savings="95.65",
            expenses="10.01", deposits="605.66", withdrawals="510.01", salary="100.15", other="5.51"))
        self.assertEqual(summary["rate"], "90.53")
        self.assertEqual(data["trends"][0]["income"], "103.65")
        self.assertEqual(data["merchants"], [dict(name="Demo Cafe", amount="10.01", count=2)])
        self.assertEqual(len(data["rows"]), 8)
        single = self.read(account=self.a.account_id)
        self.assertEqual(single["current"]["totals"]["income"], "100.15")
        self.assertEqual(single["current"]["totals"]["expenses"], "6.00")
        self.assertNotIn("External receipt", str(single))
        self.assertEqual(len(single["rows"]), 3)

    def test_ranges_and_comparisons(self):
        self.posting(self.a, "2024-01-31", "-10", "Cafe")
        self.posting(self.a, "2024-02-29", "-11", "Cafe")
        self.posting(self.a, "2024-03-01", "-12", "Cafe")
        for period, start, end, previous in [
            ("monthly", "2024-02-01", "2024-02-29", "2024-01-01"),
            ("quarterly", "2024-01-01", "2024-03-31", "2023-10-01"),
            ("yearly", "2024-01-01", "2024-12-31", "2023-01-01"),
        ]:
            data = self.read(period=period)
            self.assertEqual(data["current"]["start"], start)
            self.assertEqual(data["current"]["end"], end)
            self.assertEqual(data["previous"]["start"], previous)
        data = self.read(period="custom", start="2024-02-01", end="2024-02-29")
        self.assertEqual(data["previous"]["start"], "2024-01-03")
        self.assertEqual(data["previous"]["totals"]["expenses"], "10.00")
        self.assertEqual(data["current"]["totals"]["expenses"], "11.00")
        self.assertIsNone(data["current"]["rate"])
        self.assertEqual(len(data["trends"]), 29)

    def test_no_data_vs_observed_zero_and_correction(self):
        self.assertFalse(self.read()["current"]["observed"])
        p = self.posting(self.a, "2024-02-01", "-2.30", "ATM")
        self.assertTrue(self.read()["current"]["incomplete"])
        self.posting(self.a, "2024-02-29", "2.30", "Refund")
        summary = self.read(account=self.a.account_id)["current"]
        self.assertTrue(summary["observed"])
        self.assertFalse(summary["incomplete"])
        self.assertEqual(summary["totals"]["expenses"], "0.00")
        Decision.objects.create(owner=self.user, posting=p, category="Food")
        self.assertEqual(self.read()["current"]["totals"]["expenses"], "2.30")

    def test_plans_do_not_create_spending(self):
        p = self.posting(self.a, "2024-02-01", "-12.50", "Electricity")
        for k in ("Overall", "Bills"):
            Budget.objects.create(owner=self.user, month=MONTH, category=k, scope="series", limit="10")
        g = Goal.objects.create(owner=self.user, name="Course", target=100, initial=5)
        Allocation.objects.create(owner=self.user, goal=g, amount=25, date=MONTH)
        b = Bill.objects.create(owner=self.user, name="Power", amount="12.50", frequency="Monthly",
                                account=self.a.account, anchor=MONTH, since=MONTH)
        Payment.objects.create(owner=self.user, bill=b, posting=p, due=MONTH)
        data = self.read()
        self.assertEqual(data["goals"][0]["percent"], "30.00")
        self.assertEqual(data["contributions"][0]["amount"], "25.00")
        self.assertEqual(data["recurring"]["matched"][0]["amount"], "12.50")
        self.assertEqual(data["recurring"]["annual"], "150.00")
        self.assertEqual(data["budgets"][0]["overspent"], "2.50")
        self.assertEqual(data["budgets"][0]["percent"], "125.00")
        self.assertEqual(data["current"]["totals"]["expenses"], "12.50")
        other = self.read(account=self.b.account_id)
        self.assertFalse(other["goals"] or other["recurring"]["plans"] or other["recurring"]["matched"])
        self.assertEqual(Posting.objects.for_user(self.user).count(), 1)

    def test_invalid_or_unowned_filters(self):
        for fields in [dict(period="custom"), dict(period="custom", end="2024-01-01"),
                       dict(period="custom", end="2026-04-01"), dict(period="weekly"),
                       dict(owner=1), dict(start="2023-02-29"), dict(account=-1),
                       dict(file="html"), dict(start="0001-01-01")]:
            self.read(400, **fields)
        self.read(404, account=self.private.account_id)
        self.read(404, account=self.private.account_id, file="csv")
        self.assertNotIn("Private", str(self.read()))

    def test_external_only_does_not_imply_bank_coverage(self):
        Budget.objects.create(owner=self.user, month=MONTH, category="Overall", scope="monthly", limit=50)
        Income.objects.create(owner=self.user, month=MONTH, date=MONTH, kind="Gift", amount="5.00")
        data = self.read()
        self.assertTrue(data["current"]["observed"])
        self.assertFalse(data["budgets"][0]["observed"])
        book = load_workbook(BytesIO(self.read(file="xlsx").content))
        self.assertIsNone(book["Budgets"]["D2"].value)
        self.assertIsNone(book["Summary"]["B7"].value)
        self.assertEqual(book["Summary"]["B2"].value, 5)

    def test_session_and_csrf(self):
        for endpoint in [URL, EXPORT]:
            self.assertEqual(APIClient().post(endpoint, {}, format="json").status_code, 403)
            strict = APIClient(enforce_csrf_checks=True)
            strict.force_authenticate(self.user)
            self.assertEqual(strict.post(endpoint, {}, format="json").status_code, 403)

    def test_private_exports_and_spreadsheet_safety(self):
        for desc in ["=1+2", " \t@SUM(1)", "+123", "-5", "＝1", "Cafe"]:
            self.posting(self.a, "2024-02-01", "-1.02", desc)
        csv_data = self.read(file="csv").content.decode("utf-8-sig")
        self.assertNotIn("Private", csv_data)
        rows = list(csv.reader(StringIO(csv_data)))
        self.assertIn("INR", csv_data)
        self.assertIn("Incomplete coverage", csv_data)
        self.assertTrue(all(r[2].startswith("'") for r in rows if len(r) == 7 and r[0] == "2024-02-01" and r[2] != "Cafe"))
        book = load_workbook(BytesIO(self.read(file="xlsx").content))
        self.assertEqual(book["Summary"]["B3"].value, 1.02)
        self.assertEqual(book["Transactions"]["C7"].value, "=1+2")
        for sheet in book:
            for row in sheet:
                for cell in row:
                    self.assertNotEqual(cell.data_type, "f")
                    self.assertNotIn("PrivateCafe", str(cell.value))
        result = self.read(file="pdf", account=self.a.account_id)
        self.assertIn("attachment", result["Content-Disposition"])
        with pdfplumber.open(BytesIO(result.content)) as doc:
            text = " ".join(p.extract_text() for p in doc.pages)
        for label in ("Finora", "Everyday", "2024-02-29", "Incomplete coverage", "INR", "Cafe"):
            self.assertIn(label, text)
        self.assertNotIn("PrivateCafe", text)
