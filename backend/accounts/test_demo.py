import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.demo import BANKS, client_for
from accounts.management.commands import seed_demo
from accounts.models import User
from banking.models import BankAccount
from budgets.models import Budget
from goals.models import Goal
from intelligence.analysis import report, shift
from intelligence.models import Income
from notifications.models import Notification
from recurring.analysis import overview
from recurring.models import Payment
from transactions.models import Posting


class DemoTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "demo"
        self.enterContext(patch.object(seed_demo, "ROOT", self.root))

    def run_demo(self, **kwargs):
        call_command("seed_demo", local=True, stdout=StringIO(), **kwargs)

    @override_settings(PRODUCTION=True)
    def test_production(self):
        for cleanup in (True, False):
            with self.assertRaises(CommandError):
                self.run_demo(cleanup=cleanup, confirm="DELETE-FINORA-DEMO")

    def test_collision(self):
        user = User.objects.create(username="other", email=seed_demo.EMAIL)
        for cleanup in (True, False):
            with self.assertRaises(CommandError):
                self.run_demo(cleanup=cleanup, confirm="DELETE-FINORA-DEMO")
        user.refresh_from_db()

    def test_workflow(self):
        other = User.objects.create(username="neighbor")
        untouched = BankAccount.objects.create(owner=other, alias="Neighbor")
        today = timezone.localdate()
        self.run_demo()
        self.run_demo()
        user = User.objects.get(email=seed_demo.EMAIL)
        rows = Posting.objects.for_user(user)
        self.assertTrue(500 <= rows.count() <= 800)
        self.assertFalse(Posting.objects.for_user(other).exists())
        banks = list(BankAccount.objects.for_user(user).order_by("id"))
        self.assertEqual(len(banks), 3)
        for account, (_, _, balance) in zip(banks, BANKS):
            for row in rows.filter(statement__account=account).order_by("line"):
                balance += row.amount
                self.assertEqual(row.balance, balance)
                self.assertGreaterEqual(balance, 0)
        self.assertEqual(Income.objects.for_user(user).filter(kind="Salary").count(), 11)
        current = report(user, shift(today, 0), 0)
        self.assertFalse(current["salary_set"])
        self.assertTrue(current["candidates"])
        self.assertEqual(Budget.objects.for_user(user).count(), 84)
        self.assertEqual(Goal.objects.for_user(user).count(), 4)
        self.assertGreater(Payment.objects.for_user(user).count(), 36)
        self.assertIn("Unverified Overdue", str(overview(user, today)["items"]))
        for kind in ("payment", "income", "milestone", "deadline"):
            self.assertTrue(Notification.objects.for_user(user).filter(kind=kind).exists(), kind)

        client = client_for(user)
        params = dict(period="custom", start=str(shift(today, -11)), end=str(today))
        for fmt, magic in [("pdf", b"%PDF"), ("xlsx", b"PK"), ("csv", b"")]:
            response = client.post("/api/reports/export/", dict(params, file=fmt), format="json")
            self.assertEqual(response.status_code, 200)
            self.assertGreater(len(response.content), 5000)
            self.assertTrue(response.content.startswith(magic))
        self.assertEqual(client.post("/api/reports/", dict(params, account=untouched.pk),
                                     format="json").status_code, 404)
        password = json.loads((self.root / "credentials.json").read_text())["pdf_password"]
        files = sorted((self.root / "samples").iterdir())
        self.assertEqual(len(files), 6)
        before = rows.count()
        for i, bank in enumerate([0, 0, 1, 2, 2, 1]):
            url = f"/api/banking/accounts/{banks[bank].pk}/"
            with files[i].open("rb") as stream:
                data = {"file": stream, "password": password if i == 4 else ""}
                source = client.post(url + "extract/", data, format="multipart").data
            options = dict(header=0, mapping=source["mapping"])
            payload = dict(ticket=source["ticket"], options=options)

            def review():
                return client.post(url + "review/", payload, format="json").data

            if i == 1:
                self.assertFalse(review()["ready"])
                options["edits"] = {"2": {"choice": "skip"}}
            if i == 5:
                self.assertFalse(source["mapping"])
                options["mapping"] = dict(date=0, description=1, debit=2, credit=3, balance=4, reference=5)
                self.assertFalse(review()["ready"])
                options["edits"] = {"2": {"values": {"debit": "215"}}}
            preview = review()
            self.assertTrue(preview["ready"])
            self.assertFalse(preview["warnings"])
            payload["revision"] = preview["revision"]
            self.assertEqual(client.post(url + "confirm/", payload, format="json").status_code, 201)
        self.assertEqual(rows.count(), before + 7)
        with self.assertRaises(CommandError):
            self.run_demo(cleanup=True)
        with self.captureOnCommitCallbacks(execute=True):
            self.run_demo(cleanup=True, confirm="DELETE-FINORA-DEMO")
        untouched.refresh_from_db()
        self.assertFalse(User.objects.filter(pk=user.pk).exists())
        self.assertFalse(self.root.exists())
