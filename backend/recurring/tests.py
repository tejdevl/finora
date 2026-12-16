from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.db import connections
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIClient

from accounts.models import User
from banking.models import BankAccount, Statement
from budgets.models import Budget
from intelligence.models import Income
from transactions.models import Posting
from .detection import advance
from .models import Bill, Payment, Review

URL = "/api/recurring/"
TODAY = date(2026, 4, 15)
PLAN = dict(name="Example Electricity", category="Utilities", amount="100.00",
            frequency="Monthly", due=TODAY.isoformat(), reminder=True)


class RecurringTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="synthetic")
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.account = BankAccount.objects.create(owner=self.user, alias="Example")
        self.statement = Statement.objects.create(owner=self.user, account=self.account,
                                                   digest="demo", count=1, audit={}, format="csv")
        self.clock = self.enterContext(patch("recurring.views.timezone.localdate", return_value=TODAY))
        self.line = 0

    def debit(self, day, amount="100.00", name="Example Electricity"):
        self.line += 1
        return Posting.objects.create(owner=self.user, statement=self.statement, date=day,
                                      line=self.line, amount=-Decimal(amount), description=name,
                                      fingerprint="demo")

    def read(self):
        result = self.api.get(URL)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result["Cache-Control"], "no-store")
        return result.json()

    def write(self, action, status=200, **kwargs):
        response = self.api.post(URL, dict(action=action, **kwargs), format="json")
        self.assertEqual(response.status_code, status, response.data)
        return response.json()

    def series(self, name="Example Electricity"):
        for m, amount in enumerate(["90", "100", "110"], 1):
            self.debit(date(2026, m, 15), amount, f"UPI/{name}/REF-{m}")

    def test_variable_confirmation_increase_and_new_posting(self):
        self.series()
        c, = self.read()["candidates"]
        self.assertEqual((c["low"], c["amount"], c["high"]), ("90.00","100.00","110.00"))
        self.assertEqual(c["due"], "2026-04-15")
        self.assertTrue(c["increase"])
        self.assertEqual(len(c["matches"]), 3)
        self.assertFalse(Bill.objects.for_user(self.user).exists())
        self.write("confirm", key=c["key"], name="Power", reminder=True)
        self.write("confirm", status=409, key=c["key"])
        result = self.read()
        self.assertFalse(result["candidates"])
        self.assertEqual(result["items"][0]["pending"][0]["status"], "Due Today")
        self.debit(TODAY, "107")
        b = self.read()["items"][0]
        self.assertEqual(b["history"][0]["status"], "Paid")
        self.assertEqual(len(b["history"]), 4)
        self.assertEqual(self.read()["week"], "0.00")
        self.assertEqual(Posting.objects.for_user(self.user).count(), 4)

    def test_dismiss_and_reject_survive_imports(self):
        self.series()
        self.series("Test gym")
        for c, action in zip(self.read()["candidates"], ["reject", "dismiss"]):
            self.write(action, key=c["key"])
        self.debit(TODAY)
        self.assertEqual(self.read()["candidates"], [])
        self.assertEqual(Review.objects.for_user(self.user).count(), 2)

    def test_exclusions_and_rolling_window(self):
        for name in ["Cafe", "Self transfer subscription", "Refund premium", "Grocery"]:
            for i in range(4):
                self.debit(TODAY-timedelta(days=i*7), name=name)
        self.debit(date(2025,4,14), name="Insurance")
        self.debit(TODAY, name="Insurance")
        self.assertFalse(self.read()["candidates"])

    def test_month_end_and_leap(self):
        self.assertEqual(advance(date(2024,1,31),"Monthly"), date(2024,2,29))
        self.assertEqual(advance(date(2024,1,31),"Monthly",n=2), date(2024,3,31))
        self.assertEqual(advance(date(2024,2,29),"Yearly"), date(2025,2,28))
        self.assertEqual(advance(date(2024,2,29),"Yearly",n=4), date(2028,2,29))

    def test_confirm_clamped_proposal_preserves_original_day(self):
        self.clock.return_value = date(2026, 2, 1)
        for day in (date(2025, 10, 31), date(2025, 11, 30), date(2025, 12, 31), date(2026, 1, 31)):
            self.debit(day)
        candidate, = self.read()["candidates"]
        self.assertEqual(candidate["due"], "2026-02-28")
        self.write("confirm", key=candidate["key"])
        self.clock.return_value = date(2026, 3, 1)
        self.assertEqual(self.read()["items"][0]["due"], "2026-03-31")

    def test_changed_proposal_cannot_be_confirmed(self):
        self.series()
        old, = self.read()["candidates"]
        self.debit(TODAY)
        self.write("confirm", key=old["key"], status=409)
        self.assertFalse(Review.objects.for_user(self.user).exists())

    def test_all_frequencies(self):
        for freq, days, count, name in [
            ("Weekly", None, 4, "Test gym"), ("Custom", 14, 4, "Test EMI"),
            ("Yearly", None, 2, "Test insurance"), ("Quarterly", None, 3, "Test rent"),
            ("Monthly", None, 3, "Test subscription")
        ]:
            for i in range(count):
                self.debit(advance(TODAY, freq, days, -i), name=name)
        self.assertEqual({c["frequency"] for c in self.read()["candidates"]},
                         {"Weekly","Custom","Yearly","Quarterly","Monthly"})

    def test_one_debit_two_plans_and_pause(self):
        self.debit(TODAY)
        first = self.write("create", **PLAN)
        self.write("create", **PLAN)
        bills = self.read()["items"]
        self.assertTrue(all(b["duplicate"] for b in bills))
        self.assertEqual(sum(len(b["history"]) for b in bills), 1)
        self.assertEqual(Payment.objects.for_user(self.user).count(), 1)
        paused = self.write("pause", **first)
        self.write("pause", status=409, **first)
        self.assertEqual(self.read()["monthly"], "100.00")
        self.clock.return_value = date(2026, 6, 1)
        resumed = self.write("resume", **paused)
        item = self.read()["items"][0]
        self.assertEqual(item["pending"][0]["due"], "2026-06-15")
        closed = self.write("cancel", **resumed)
        self.write("resume", status=400, **closed)
        item = self.read()["items"][0]
        self.assertFalse(item["pending"])
        self.assertEqual(len(item["history"]), 1)

    def test_missing_coverage_and_comparison(self):
        self.write("create", **{**PLAN, "due":"2026-04-13"})
        Budget.objects.create(owner=self.user, month=TODAY.replace(day=1), category="Bills",
                              scope="monthly", limit="90")
        Income.objects.create(owner=self.user, month=TODAY.replace(day=1), kind="Salary",
                              date=TODAY, amount="101")
        data = self.read()
        self.assertEqual(data["annual"], "1200.00")
        self.assertTrue(data["budgets"][0]["over"])
        self.assertFalse(data["above_income"])
        self.assertTrue(data["incomplete"])
        self.assertEqual(data["items"][0]["pending"][0]["status"], "Unverified Overdue")
        self.assertFalse(Posting.objects.for_user(self.user).exists())

    def test_ranges_custom_and_edit(self):
        for bad in [{"days":2}, {"low":"101","high":"120"}, {"amount":1},
                    {"amount":"0"}, {"frequency":"Custom"}]:
            self.write("create", status=400, **{**PLAN, **bad})
        item = self.write("create", **PLAN)
        self.write("edit", **item, **{**PLAN,"frequency":"Custom","days":7})
        self.assertEqual(self.read()["week"], "200.00")
        self.debit(TODAY, "101")
        self.assertTrue(self.read()["items"][0]["increase"])
        self.assertEqual(self.read()["month"], "500.00")

    def test_security(self):
        self.series()
        candidate = self.read()["candidates"][0]
        plan = self.write("create", **PLAN)
        client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(client.get(URL).status_code, 403)
        client.force_authenticate(self.user)
        self.assertEqual(client.post(URL, {}, format="json").status_code, 403)
        other = User.objects.create(username="other")
        self.api.force_authenticate(other)
        self.assertFalse(self.read()["items"])
        self.assertFalse(self.read()["candidates"])
        self.write("create", status=404, account=self.account.pk, **PLAN)
        self.write("cancel", status=404, **plan)
        self.write("confirm", status=409, key=candidate["key"])



class ConcurrentPlans(TransactionTestCase):
    def test_concurrent_creation_claims_one_debit_once(self):
        user = User.objects.create(username="concurrency")
        account = BankAccount.objects.create(owner=user, alias="Example")
        statement = Statement.objects.create(owner=user, account=account, format="csv",
                                              digest="demo", count=1, audit={})
        Posting.objects.create(owner=user, statement=statement, line=1, date=TODAY,
                               amount="-100", description=PLAN["name"], fingerprint="demo")
        barrier = Barrier(2)

        def create():
            try:
                client = APIClient()
                client.force_authenticate(user)
                barrier.wait(timeout=10)
                return client.post(URL, dict(action="create", **PLAN), format="json").status_code
            finally:
                connections.close_all()

        with patch("recurring.views.timezone.localdate", return_value=TODAY):
            with ThreadPoolExecutor(2) as pool:
                results = [pool.submit(create) for _ in range(2)]
                self.assertEqual([f.result() for f in results], [200, 200])
        self.assertEqual(Payment.objects.for_user(user).count(), 1)
        self.assertEqual(Bill.objects.for_user(user).count(), 2)
