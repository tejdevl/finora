from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from io import StringIO
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from django.core.management import call_command
from django.db import connections
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIClient

from accounts.models import User
from banking.models import BankAccount, Statement
from budgets.models import Budget
from goals.models import Goal
from recurring.models import Bill, Payment
from transactions.models import Posting
from .checks import check
from .events import emit
from .models import Notification, Preferences
from .views import InboxLimit

URL = "/api/notifications/"
TODAY = date(2024, 3, 10)


class Alerts(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="synthetic")
        self.other = User.objects.create(username="other")
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        bank = BankAccount.objects.create(owner=self.user, alias="Example", bank="Demo")
        self.statement = Statement.objects.create(owner=self.user, account=bank, count=1, audit={})
        self.alerts = Notification.objects.for_user(self.user)
        self.addCleanup(InboxLimit.cache.clear)
        self.line = 0

    def post(self, action, **data):
        return self.api.post(URL, dict(action=action, **data), format="json")

    def movement(self, amount, text="Cafe", day=TODAY):
        self.line += 1
        return Posting.objects.create(owner=self.user, statement=self.statement, line=self.line,
                                      date=day, description=text, amount=amount)

    def test_permissions_and_deletion(self):
        api = APIClient(enforce_csrf_checks=True)
        self.assertEqual(api.get(URL).status_code, 403)
        api.force_authenticate(self.user)
        for path in [URL, URL+"check/"]:
            self.assertEqual(api.post(path, {"action": "all"}).status_code, 403)
        emit(self.other, "statement", 1, "private", "private")
        foreign = Notification.objects.for_user(self.other).get()
        self.assertEqual(self.api.get(URL).data["unread"], 0)
        for action in ("read", "unread", "delete"):
            self.assertEqual(self.post(action, id=foreign.id, confirm=True).status_code, 404)
        emit(self.user, "statement", 1, "mine", "mine")
        pk = self.alerts.get().pk
        self.assertEqual(self.post("delete", id=pk).status_code, 400)
        self.assertEqual(self.post("delete", id=pk, confirm=True).data["total"], 0)
        self.assertFalse(emit(self.user, "statement", 1, "mine", "mine"))
        self.assertEqual(self.post("list").data["items"], [])

    def test_actions_and_filters(self):
        for i in range(12):
            emit(self.user, "statement", i, "File", f"Example {i}")
        self.assertEqual(len(self.api.get(URL).data["items"]), 4)
        self.assertEqual(len(self.post("list", page=2).data["items"]), 2)
        data = self.post("list", search="example 11", kind="statement").data
        self.assertEqual(data["total"], 1)
        item = data["items"][0]
        self.assertEqual(item["link"], "/dashboard/banking")
        self.assertNotIn("event", item)
        self.assertEqual(self.post("read", id=item["id"], status="read").data["total"], 1)
        self.assertEqual(self.post("unread", id=item["id"]).data["unread"], 12)
        self.assertEqual(self.post("all", status="unread").data["total"], 0)
        self.assertEqual(self.post("list", kind="unknown").status_code, 400)

    def test_preferences_and_security(self):
        settings = self.post("list").data["settings"]
        for bad in [dict(days=2), dict(threshold=75), dict(security=False)]:
            self.assertEqual(self.post("preferences", settings=settings | bad).status_code, 400)
        settings.update(days=1, threshold=70, statement=False)
        self.assertEqual(self.post("preferences", settings=settings).data["settings"], settings)
        self.assertFalse(emit(self.user, "statement", 1, "demo", "example"))
        current = str(uuid4())
        self.user.set_password(current)
        self.user.save()
        result = self.api.post("/api/auth/change/", dict(current=current, password=str(uuid4())+"Aa!"))
        self.assertEqual(result.status_code, 204)
        self.assertEqual(self.alerts.get().kind, "security")
        self.assertNotIn(current, str(self.api.get(URL).data))

    def test_budget_salary_and_income(self):
        self.movement(-70)
        self.movement(2000, "Salary 1234567890")
        self.movement(10, "Interest")
        self.movement(500, "Refund")
        Budget.objects.create(owner=self.user, scope="monthly", category="Food",
                              month=TODAY.replace(day=1), limit=100)
        prefs = Preferences.objects.create(owner=self.user, threshold=90)
        self.assertEqual(check(self.user, TODAY), 2)
        self.assertEqual(self.alerts.filter(kind="income").count(), 2)
        self.assertNotIn("1234567890", str(self.api.get(URL).data))
        prefs.threshold = 70
        prefs.save()
        self.assertEqual(check(self.user, TODAY), 1)
        self.movement(-31)
        self.assertEqual(check(self.user, TODAY), 1)
        self.assertEqual(check(self.user, TODAY), 0)
        self.assertTrue(self.alerts.filter(kind="budget", severity="important").exists())

    def test_historical_evidence_and_summary(self):
        self.movement(-30)
        for d in ("2023-12-01", "2023-12-31", "2024-01-01", "2024-01-31", "2024-02-01"):
            self.movement(-10, day=date.fromisoformat(d))
        self.assertEqual(check(self.user, TODAY), 1)
        self.assertIn("Coverage", self.alerts.get().message)
        self.movement(-10, day=date(2024, 2, 29))
        self.assertEqual(check(self.user, TODAY), 1)
        self.assertIn("20.00", self.alerts.get(kind="spending").message)

    def test_reminders_price_and_paid(self):
        due = TODAY + timedelta(days=3)
        bill = Bill.objects.create(owner=self.user, category="Subscription", reminder=True,
                                   merchant="netflix", amount=10, frequency="Monthly",
                                   since=due, anchor=due)
        self.movement(-11, "Netflix")
        prefs = Preferences.objects.create(owner=self.user, days=1)
        self.assertEqual(check(self.user, TODAY), 1)
        self.assertEqual(self.alerts.get().kind, "price")
        prefs.days = 3
        prefs.save()
        self.assertEqual(check(self.user, TODAY), 1)
        self.assertIn("unverified", self.alerts.get(kind="payment").message)
        next_due = date(2024, 4, 13)
        match = self.movement(-10, "Netflix", next_due)
        Payment.objects.create(owner=self.user, posting=match, bill=bill, due=next_due)
        check(self.user, next_due)
        self.assertEqual(self.alerts.filter(kind="payment").count(), 1)

    @patch("notifications.checks.timezone.localdate", return_value=TODAY)
    def test_schedule_and_milestones(self, _):
        goal = Goal.objects.create(owner=self.user, category="Home", initial=75,
                                   target=100, deadline=TODAY)
        for _ in range(2):
            call_command("check_notifications", stdout=StringIO())
        self.assertEqual(self.alerts.filter(kind="milestone").count(), 3)
        self.assertEqual(self.alerts.filter(kind="deadline").count(), 1)
        goal.initial = 100
        goal.save()
        self.assertEqual(self.api.post(URL+"check/", {}, format="json").data["created"], 1)
        self.assertEqual(self.alerts.filter(kind="milestone").count(), 4)
        self.assertFalse(Notification.objects.for_user(self.other).exists())


class ParallelAlerts(TransactionTestCase):
    def test_overlap(self):
        user = User.objects.create(username="parallel")
        Goal.objects.create(owner=user, initial=25, target=100, category="Travel")
        barrier = Barrier(2)

        def run(_):
            try:
                barrier.wait(timeout=5)
                return check(user, TODAY)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(run, range(2))), 1)
        self.assertEqual(Notification.objects.for_user(user).count(), 1)
