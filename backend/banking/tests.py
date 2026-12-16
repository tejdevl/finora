from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO
from threading import Barrier
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connections
from django.test import SimpleTestCase, TransactionTestCase
from django.utils import timezone
from openpyxl import Workbook
from reportlab.pdfgen.canvas import Canvas
from rest_framework.test import APIClient

from accounts.models import User, LoginSession
from accounts.security import issue
from transactions.models import Posting
from .models import BankAccount, Statement
from .review import suggest, money
from notifications.models import Notification
from .worker import extract, Invalid

CSV = b"""Date,Description,Debit,Credit,Balance,Reference
01/02/2026,Sample,"1,23,456.70",,543.30,001
,Continuation,,,,
02/02/2026,Return,,100,643.30,002"""
ROOT = "/api/banking/"


class ParserTests(SimpleTestCase):
    def test_synthetic_profiles(self):
        fixtures = {
            "SBI": "Txn Date,Description,Debit,Credit,Balance,Ref No./Cheque No.",
            "HDFC": "Date,Narration,Withdrawal Amt.,Deposit Amt.,Closing Balance,Chq./Ref.No.",
            "ICICI": "Transaction Date,Transaction Remarks,Withdrawal (INR),Deposit (INR),Balance,Cheque Number",
            "Axis": "Tran Date,Particulars of Transaction,Debit,Credit,Balance,Chq No/Ref No",
            "Kotak": "Date,Narration,Dr,Cr,Balance,Chq Ref Number",
            "Canara": "Date,Transaction Particulars,Withdrawals,Deposits,Balance,Cheque Reference",
        }
        for bank, header in fixtures.items():
            with self.subTest(bank=bank):
                table = extract("csv", header.encode() + b"\n" + CSV.split(b"\n", 1)[1])
                result = suggest(bank, table)
                self.assertEqual(result["profile"], bank.lower())
                self.assertEqual(
                    result["mapping"],
                    dict(
                        date=0, description=1, debit=2, credit=3, balance=4, reference=5
                    ),
                )
                self.assertEqual(table[1][-1], "001")

    def test_xlsx(self):
        book = Workbook()
        book.active.append(["Date", "Description", "Amount"])
        book.active.append(["01-Feb-26", "Example", "-51"])
        buf = BytesIO()
        book.save(buf)
        self.assertEqual(extract("xlsx", buf.getvalue())[1][2], "-51")
        book.active["C2"] = "=1+5"
        buf = BytesIO()
        book.save(buf)
        with self.assertRaises(Invalid):
            extract("xlsx", buf.getvalue())

    def test_pdf(self):
        for secret in [None, "synthetic-only"]:
            buf = BytesIO()
            canvas = Canvas(buf, encrypt=secret)
            canvas.drawString(30, 740, "Date|Description|Debit|Credit")
            canvas.drawString(30, 715, "01-02-2026|Example|100|")
            canvas.save()
            if secret:
                with self.assertRaisesRegex(Invalid, "password"):
                    extract("pdf", buf.getvalue(), "wrong")
            self.assertEqual(extract("pdf", buf.getvalue(), secret or "")[1][2], "100")
        buf = BytesIO()
        canvas = Canvas(buf)
        canvas.rect(5, 5, 20, 20)
        canvas.save()
        with self.assertRaisesRegex(Invalid, "Scanned"):
            extract("pdf", buf.getvalue())

    def test_invalid(self):
        buf = BytesIO()
        with ZipFile(buf, "w", ZIP_DEFLATED) as archive:
            archive.writestr("xl/workbook.xml", b"A" * 500000)
        for fmt, data in [
            ("xlsx", buf.getvalue()),
            ("pdf", CSV),
            ("csv", b"bad\x00data"),
        ]:
            with self.assertRaises(Invalid):
                extract(fmt, data)
        for value in ["1,23", "1.001", "NaN", "2e5", "10000000000000000"]:
            with self.assertRaises(ValueError):
                money(value)


class ImportTests(TransactionTestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("synthetic")
        self.account = BankAccount.objects.create(
            owner=self.user, bank="SBI", alias="Demo"
        )
        self.url = ROOT + f"accounts/{self.account.pk}/"
        self.client = self.authenticated()

    def authenticated(self):
        client = APIClient()
        client.force_authenticate(self.user)
        return client

    def prepare(self, data=CSV):
        result = self.client.post(
            self.url + "extract/", {"file": SimpleUploadedFile("demo.csv", data)}
        )
        self.assertEqual(result.status_code, 200, result.data)
        return {
            "ticket": result.data["ticket"],
            "options": dict(
                header=0,
                mapping=result.data["mapping"],
                opening="124000",
                closing="643.30",
            ),
        }

    def check(self, payload):
        result = self.client.post(self.url + "review/", payload, format="json")
        self.assertEqual(result.status_code, 200, result.data)
        payload["revision"] = result.data["revision"]
        return result.data

    def confirm(self, payload):
        return self.client.post(self.url + "confirm/", payload, format="json")

    def test_reconciliation_and_replay(self):
        payload = self.prepare()
        self.assertEqual(self.confirm(payload).status_code, 409)
        result = self.check(payload)
        self.assertEqual(result["checks"], 3)
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["rows"][0]["amount"], "-123456.70")
        self.assertIn("Continuation", result["rows"][0]["values"]["description"])
        payload["options"]["closing"] = "1"
        self.assertEqual(self.confirm(payload).status_code, 409)
        self.assertTrue(self.check(payload)["warnings"])
        self.assertEqual(self.confirm(payload).status_code, 400)
        payload["acknowledge"] = True
        self.assertEqual(self.confirm(payload).status_code, 201)
        self.assertEqual(self.confirm(payload).status_code, 200)
        alerts = Notification.objects.for_user(self.user).filter(kind="statement")
        self.assertEqual(alerts.filter(severity="success").count(), 1)
        self.assertEqual(alerts.filter(severity="warning").count(), 1)
        self.assertEqual(Posting.objects.count(), 2)

    def test_overlap(self):
        first = self.prepare()
        self.check(first)
        second = self.prepare(CSV.replace(b"Return", b"Other"))
        self.check(second)
        self.confirm(first)
        self.assertEqual(self.confirm(second).status_code, 409)
        self.assertFalse(self.check(second)["ready"])
        second["options"]["edits"] = {"2": {"choice": "skip"}, "4": {"choice": "keep"}}
        self.assertTrue(self.check(second)["ready"])
        self.assertEqual(self.confirm(second).status_code, 201)
        self.assertEqual(Posting.objects.count(), 3)

    def test_correction_exclusion_and_same_day_twins(self):
        payload = self.prepare(
            b"Date,Description,Amount\nwrong,A,50\n01/02/26,A,+50\nbad,B,0"
        )
        self.assertFalse(self.check(payload)["ready"])
        payload["options"].update(
            opening="",
            closing="",
            edits={
                "2": {"values": {"date": "01/02/26", "amount": "+50"}},
                "4": {"choice": "exclude"},
            },
        )
        self.assertFalse(self.check(payload)["ready"])
        payload["options"]["edits"]["2"]["choice"] = "keep"
        payload["options"]["edits"]["3"] = {"choice": "keep"}
        self.check(payload)
        self.assertEqual(self.confirm(payload).status_code, 201)
        self.assertEqual(Posting.objects.count(), 2)

    def test_ownership(self):
        payload = self.prepare()
        self.check(payload)
        self.confirm(payload)
        self.assertEqual(APIClient().get(ROOT + "accounts/").status_code, 403)
        other = User.objects.create_user("another")
        self.client.force_authenticate(other)
        for path in ["accounts", "history", "postings"]:
            self.assertEqual(self.client.get(ROOT + path + "/").data, [])
        self.assertEqual(self.client.patch(self.url, {"alias": "no"}).status_code, 404)
        self.assertEqual(self.confirm(payload).status_code, 404)
        another = BankAccount.objects.create(owner=other, alias="Another")
        self.url = ROOT + f"accounts/{another.pk}/"
        self.assertEqual(self.confirm(payload).status_code, 400)

    def test_csrf_and_expired_session(self):
        client = APIClient(enforce_csrf_checks=True)
        token = issue(self.user).data["access"]
        client.credentials(HTTP_AUTHORIZATION="Bearer " + token)
        self.assertEqual(client.post(self.url + "extract/", {}).status_code, 403)
        self.assertEqual(client.get(self.url).status_code, 200)
        LoginSession.objects.update(expires=timezone.now() - timedelta(seconds=1))
        self.assertEqual(client.get(self.url).status_code, 403)

    def test_rollback(self):
        payload = self.prepare()
        self.check(payload)
        with patch.object(Posting.objects, "bulk_create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.confirm(payload)
        self.assertFalse(Statement.objects.exists())
        self.assertFalse(Posting.objects.exists())
        self.assertEqual(Notification.objects.for_user(self.user).get().severity, "warning")

    def test_concurrent(self):
        payload = self.prepare()
        self.check(payload)
        barrier = Barrier(2)

        def send(_):
            try:
                barrier.wait(timeout=5)
                return (
                    self.authenticated()
                    .post(self.url + "confirm/", payload, format="json")
                    .status_code
                )
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(send, range(2))), [200, 201])
        self.assertEqual(Posting.objects.count(), 2)

    def test_binary_uploads_end_to_end(self):
        buf = BytesIO()
        secret = "synthetic-pass"
        canvas = Canvas(buf, encrypt=secret)
        for x in [20, 140, 290, 390, 490]:
            canvas.line(x, 660, x, 740)
        for y in [660, 700, 740]:
            canvas.line(20, y, 490, y)
        for y, fields in [
            (715, ["Date", "Description", "Debit", "Credit"]),
            (675, ["05/02/2026", "Demo", "125", ""]),
        ]:
            for x, label in zip([30, 150, 300, 400], fields):
                canvas.drawString(x, y, label)
        canvas.save()
        pdf = buf.getvalue()
        book = Workbook()
        book.active.append(["Date", "Description", "Debit", "Credit"])
        book.active.append(["06/02/2026", "Example", None, 60.5])
        buf = BytesIO()
        book.save(buf)
        for filename, content in [("test.pdf", pdf), ("test.xlsx", buf.getvalue())]:
            result = self.client.post(
                self.url + "extract/",
                {"file": SimpleUploadedFile(filename, content), "password": secret},
            )
            self.assertEqual(result.status_code, 200, result.data)
            payload = dict(
                ticket=result.data["ticket"],
                options=dict(header=0, mapping=result.data["mapping"]),
            )
            self.check(payload)
            self.assertEqual(self.confirm(payload).status_code, 201)
            self.assertNotIn(secret, str(Statement.objects.latest("id").audit))
        self.assertEqual(
            [str(p.amount) for p in Posting.objects.order_by("date")],
            ["-125.00", "60.50"],
        )

    def test_mask_and_private_account(self):
        body = dict(bank="Demo", kind="current", alias="Sample", last_four="123456789")
        self.assertEqual(self.client.post(ROOT + "accounts/", body).status_code, 400)
        body.update(last_four="0012", owner=998)
        result = self.client.post(ROOT + "accounts/", body)
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.data["last_four"], "0012")
        self.assertEqual(BankAccount.objects.get(pk=result.data["id"]).owner, self.user)
        self.assertEqual(result["Cache-Control"], "no-store")

    def test_bad_files_and_tamper(self):
        for filename, data in [
            ("bad.csv", b"bad"),
            ("bad.pdf", CSV),
            ("bad.xls", CSV),
            ("bad.csv", b"x" * (2**21 + 1)),
        ]:
            response = self.client.post(
                self.url + "extract/", {"file": SimpleUploadedFile(filename, data)}
            )
            self.assertEqual(response.status_code, 400)
        payload = self.prepare()
        payload["ticket"] += "x"
        self.assertEqual(self.confirm(payload).status_code, 400)

    def test_reverse_and_boundaries(self):
        payload = self.prepare(
            b"Opening balance,75,,,\nDate,Description,Amount,Balance\n02/02/26,B,+10,80\n01/02/26,A,-5,70\nClosing balance,80"
        )
        payload["options"].update(header=1, reverse=True, opening="", closing="")
        result = self.check(payload)
        self.assertEqual(result["checks"], 3)
        self.assertEqual(result["warnings"], [])
