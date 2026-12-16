from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from banking.models import BankAccount, Statement
from intelligence.models import Income
from transactions.models import Posting

from .analysis import usage
from .models import Budget


class BudgetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="synthetic")
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.account = BankAccount.objects.create(owner=self.user, alias="Demo")

    def read(self, period="2026-01"):
        res = self.api.get(f"/api/budgets/{period}/")
        self.assertEqual(res.status_code, 200)
        return res.json()

    def write(self, action, category="Food", period="2026-01", status=200, **kwargs):
        res = self.api.post(f"/api/budgets/{period}/", dict(
            action=action, category=category, **kwargs
        ), format="json")
        self.assertEqual(res.status_code, status, res.data)

    def imported(self, day, name="Cafe", amount="-10.00"):
        statement = Statement.objects.create(
            owner=self.user, account=self.account, audit={}, count=1,
            format="csv", digest=str(Statement.objects.for_user(self.user).count())
        )
        return Posting.objects.create(
            owner=self.user, statement=statement, line=1, date=day,
            amount=Decimal(amount), description=name, fingerprint="synthetic"
        )

    def test_monthly_crud_and_copy(self):
        self.write("create", limit="12.34")
        self.write("create", limit="3", status=400)
        self.write("edit", limit="23")
        self.write("create", "Overall", limit="30")
        self.write("create", period="2026-02", limit="5")
        for _ in range(2):
            self.write("copy", period="2026-02")
        feb = self.read("2026-02")
        self.assertEqual([i["limit"] for i in feb["items"]], ["30.00", "5.00"])
        self.assertEqual(feb["summary"]["limit"], "30.00")
        self.write("delete", "Overall")
        self.assertEqual(self.read()["summary"]["limit"], "23.00")
        self.write("delete")
        self.assertIsNone(self.read()["summary"])
        self.assertFalse(Posting.objects.for_user(self.user).exists())

    def test_series_override_skip_stop(self):
        self.write("create", limit="100", recurring=True, period="2025-12")
        self.write("edit", limit="0")
        self.assertEqual(self.read()["summary"]["limit"], "0.00")
        self.assertEqual(self.read("2026-02")["summary"]["limit"], "100.00")
        self.write("delete")
        self.assertIsNone(self.read()["summary"])
        self.write("reset")
        self.write("edit", limit="80", recurring=True)
        self.write("delete", recurring=True, period="2026-03")
        self.assertEqual(self.read("2025-12")["summary"]["limit"], "100.00")
        self.assertEqual(self.read("2026-02")["summary"]["limit"], "80.00")
        self.assertIsNone(self.read("2026-04")["summary"])

    def test_thresholds(self):
        for value, level in [("74.999", 0), ("75", 75), ("90", 90), ("100", 100), ("101", 100)]:
            self.assertEqual(usage(Decimal("100"), Decimal(value))["warning"], level)
        self.assertEqual(usage(Decimal("0"), Decimal("0"))["warning"], 0)
        self.assertIsNone(usage(Decimal("0"), Decimal("1"))["percent"])

    @patch("budgets.analysis.timezone.localdate", return_value=date(2026, 1, 30))
    def test_reanalysis_and_allowance(self, today):
        self.write("create", limit="0")
        self.write("create", "Overall", limit="30")
        self.assertEqual(self.read()["summary"]["daily"], "15.00")
        p = self.imported("2026-01-01")
        self.imported("2026-01-31", "ATM")
        self.imported("2026-01-02", "self transfer")
        item = self.read()["items"][1]
        self.assertEqual((item["warning"], item["overspent"]), (100, "10.00"))
        self.imported("2026-01-30", "Fuel", "-2.10")
        result = self.read()
        self.assertFalse(result["incomplete"])
        self.assertEqual(result["summary"]["spent"], "12.10")
        self.assertEqual(result["summary"]["daily"], "8.95")
        self.api.post("/api/intelligence/2026-01/0/", {
            "action": "decision", "posting": p.pk, "category": "Transfer"
        }, format="json")
        self.assertEqual(self.read()["summary"]["spent"], "2.10")
        self.write("delete", "Overall")
        self.assertEqual(self.read()["summary"]["outside"], "2.10")
        p.refresh_from_db()
        self.assertEqual(p.amount, Decimal("-10.00"))

    def test_recommendations(self):
        self.assertEqual(self.read()["suggestions"], [])
        self.imported("2025-09-30", amount="-500")
        self.imported("2025-10-31", amount="-20")
        self.imported("2025-12-31")
        self.imported("2026-01-01", "interest", "1")
        self.assertEqual(self.read()["suggestions"][1]["limit"], "15.00")
        self.assertFalse(Budget.objects.for_user(self.user).exists())
        Income.objects.create(owner=self.user, date="2026-01-01", kind="Salary",
                              month="2026-01-01", amount=Decimal("5.00"))
        self.assertEqual(self.read()["suggestions"][1]["limit"], "5.00")
        self.write("dismiss")
        self.assertEqual(len(self.read()["suggestions"]), 1)
        self.write("restore")
        self.assertEqual(len(self.read()["suggestions"]), 2)

    def test_isolation_csrf_and_validation(self):
        for value in ["-1", "1.001", "NaN", 5]:
            self.write("create", limit=value, status=400)
        self.write("create", "Transfer", limit="5", status=400)
        self.write("create", limit="9")
        self.imported("2026-01-01")
        self.api.force_authenticate(User.objects.create(username="another", email="other@example.invalid"))
        self.assertIsNone(self.read()["summary"])
        self.assertEqual(self.read()["expenses"], "0.00")
        self.write("delete", status=400, owner=self.user.pk)
        self.api = APIClient(enforce_csrf_checks=True)
        self.assertEqual(self.api.get("/api/budgets/2026-01/").status_code, 403)
        self.api.force_authenticate(self.user)
        self.write("delete", status=403)
        self.assertEqual(self.read()["summary"]["limit"], "9.00")
