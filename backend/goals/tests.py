from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

from django.db import connections
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIClient

from accounts.models import User
from banking.models import BankAccount, Statement
from intelligence.models import Income
from transactions.models import Posting
from .models import Allocation, Goal

URL = "/api/goals/"


def posting(user):
    account = BankAccount.objects.create(owner=user, alias="Demo")
    statement = Statement.objects.create(
        owner=user, account=account, audit={}, count=1, format="csv", digest="test"
    )
    return Posting.objects.create(
        owner=user, statement=statement, line=1, date=date(2026, 1, 1),
        amount=Decimal("-100.00"), description="Cafe", fingerprint="synthetic"
    )


class GoalTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="demo")
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.goal = self.write("create", name="Demo", target="100")["id"]

    def write(self, action, status=200, **data):
        if action != "create":
            data.setdefault("goal", self.goal)
            data.setdefault("version", Goal.objects.for_user(self.user).get(pk=data["goal"]).version)
        result = self.api.post(URL, {"action": action, **data}, format="json")
        self.assertEqual(result.status_code, status, result.data)
        return result.json()

    def entry(self, amount, day="2025-12-01", kind="save", **data):
        return self.write("add", amount=amount, date=day, kind=kind, **data)

    def read(self):
        return self.api.get(URL).json()["items"][0]

    def test_completion_archive_restore_delete(self):
        self.write("edit", initial="25", priority="High", monthly="10.01")
        self.assertEqual(self.read()["percent"], "25.00")
        self.entry("75.01")
        self.assertEqual(self.read()["status"], "Completed")
        self.write("archive")
        self.assertEqual(self.read()["status"], "Archived")
        self.assertEqual(self.api.get(URL).json()["saved"], "0.00")
        self.entry("1", status=400)
        self.write("restore")
        self.assertEqual(self.read()["status"], "Completed")
        self.entry("0.02", kind="withdraw")
        self.assertEqual(self.read()["status"], "Active")
        self.write("delete", status=400)
        self.write("delete", confirm=True)
        self.assertFalse(Allocation.objects.for_user(self.user).exists())
        self.assertFalse(Goal.objects.for_user(self.user).exists())

    def test_history_rollback_and_confirmation(self):
        self.entry("70")
        item = self.read()["history"][0]["id"]
        self.entry("50", kind="withdraw")
        self.entry("40")
        self.entry("1", "2025-11-30", "withdraw", status=400)
        self.write("remove", entry=item, confirm=True, status=400)
        change = dict(entry=item, date="2025-12-01", kind="save")
        self.write("change", amount="49", confirm=True, status=400, **change)
        self.write("change", amount="60", status=400, **change)
        self.assertEqual(self.read()["saved"], "60.00")
        self.write("change", amount="60", confirm=True, **change)
        self.assertEqual(self.read()["saved"], "50.00")
        last = self.read()["history"][0]["id"]
        self.write("remove", entry=last, status=400)
        self.write("remove", entry=last, confirm=True)
        self.assertEqual(self.read()["saved"], "10.00")

    def test_split_across_archived_and_active(self):
        p = posting(self.user)
        self.entry("75.50", posting=p.pk)
        self.write("archive")
        other = self.write("create", name="Other", target="50")["id"]
        self.entry("24.51", posting=p.pk, goal=other, status=400)
        self.entry("24.50", posting=p.pk, goal=other)
        self.entry("0.01", posting=p.pk, goal=other, status=400)
        p.refresh_from_db()
        self.assertEqual(p.amount, Decimal("-100"))
        self.assertFalse(Income.objects.for_user(self.user).exists())

    def test_isolation_and_csrf(self):
        other = User.objects.create(username="other")
        p = posting(other)
        self.entry("1", posting=p.pk, status=404)
        self.entry("2")
        entry = self.read()["history"][0]["id"]
        self.api.force_authenticate(other)
        self.assertEqual(self.api.get(URL).json()["items"], [])
        self.write("delete", confirm=True, status=404)
        own = self.write("create", name="Own", target="1")["id"]
        result = self.api.post(URL, dict(action="remove", goal=own, version=1,
                                         entry=entry, confirm=True), format="json")
        self.assertEqual(result.status_code, 404)
        client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(client.get(URL).status_code, 403)
        client.force_authenticate(self.user)
        self.assertEqual(client.post(URL, {}, format="json").status_code, 403)

    def test_stale_writes_and_amount_validation(self):
        self.entry("1")
        self.entry("1", version=1, status=409)
        for bad in [1, "0", "-1", "0.001", "1e4", "NaN"]:
            self.entry(bad, status=400)
        self.entry("1", "9999-12-31", status=400)
        self.assertEqual(self.read()["saved"], "1.00")

    @patch("goals.analysis.timezone.localdate", return_value=date(2026, 1, 10))
    def test_overdue_zero_income_and_surplus(self, _):
        self.write("edit", deadline="2025-12-31")
        data = self.api.get(URL).json()
        self.assertTrue(data["incomplete"])
        self.assertTrue(data["items"][0]["overdue"])
        self.assertEqual(data["shortfall"], "100.00")
        self.write("edit", deadline="2026-03-01")
        self.assertEqual(self.read()["required"], "33.34")
        posting(self.user)
        Income.objects.create(owner=self.user, month=date(2026,1,1), date=date(2026,1,2),
                              amount="120", kind="Salary")
        data = self.api.get(URL).json()
        self.assertEqual(data["surplus"], "20.00")
        self.assertEqual(data["shortfall"], "13.34")

    @patch("goals.analysis.timezone.localdate", return_value=date(2026, 1, 10))
    def test_pace_includes_quiet_months_and_withdrawals(self, _):
        self.write("edit", initial="10")
        self.assertIsNone(self.read()["estimate"])
        self.entry("40", "2025-10-01")
        self.entry("10", kind="withdraw")
        self.assertEqual(self.read()["estimate"], "2026-06")


class ConcurrencyTests(TransactionTestCase):
    def test_posting_cap_under_concurrent_requests(self):
        user = User.objects.create(username="race")
        source = posting(user)
        goals = [Goal.objects.create(owner=user, target="100", name=n) for n in ("A", "B")]
        barrier = Barrier(2)

        def submit(g):
            try:
                client = APIClient()
                client.force_authenticate(user)
                barrier.wait(timeout=10)
                return client.post(URL, dict(action="add", kind="save", date="2025-12-01",
                                              goal=g.pk, version=1, amount="60",
                                              posting=source.pk), format="json").status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(submit, goals)), [200, 400])
        self.assertEqual(Allocation.objects.for_user(user).count(), 1)
