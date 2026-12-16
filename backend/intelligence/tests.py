from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from banking.models import BankAccount, Statement
from transactions.models import Posting

from .models import Income


class AnalysisTests(TestCase):
    url = "/api/intelligence/2026-01/0/"

    def setUp(self):
        self.user = User.objects.create(username="synthetic")
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.first, self.second = [
            Statement.objects.create(
                owner=self.user,
                account=BankAccount.objects.create(owner=self.user, alias=alias),
                audit={},
                count=0,
                format="csv",
                digest=alias,
            )
            for alias in ["Primary", "Other"]
        ]
        self.line = 0

    def add(self, text, amount, day="2026-01-02", statement=None):
        self.line += 1
        return Posting.objects.create(
            owner=self.user,
            statement=statement or self.first,
            line=self.line,
            date=day,
            description=text,
            amount=Decimal(amount),
            fingerprint="test",
        ).pk

    def post(self, action, status=200, **kwargs):
        result = self.api.post(self.url, dict(action=action, **kwargs), format="json")
        self.assertEqual(result.status_code, status, result.data)

    def read(self):
        result = self.api.get(self.url)
        self.assertEqual(result.status_code, 200)
        return result.json()

    def test_flow_and_category_math(self):
        for text, amount in [
            ("SWIGGY", "-10.01"),
            ("ATM", "-20"),
            ("SIP", "-30"),
            ("SELF transfer", "-100"),
            ("loan disbursement", "50"),
            ("Amazon refund", "10"),
            ("interest", "4.09"),
            ("SALARY", "400"),
            ("SELF transfer", "100"),
            ("unknown", "-12"),
        ]:
            self.add(text, amount)
        data = self.read()
        self.assertEqual(
            data["totals"],
            {
                "deposits": "564.09",
                "withdrawals": "172.01",
                "expenses": "10.01",
                "other": "4.09",
                "salary": "0.00",
                "income": "4.09",
                "savings": "-5.92",
            },
        )
        self.assertEqual(data["spending"], {"Food": "10.01"})
        self.assertEqual(len(data["candidates"]), 1)
        self.assertTrue(data["gaps"])
        self.assertEqual(data, self.read())
        self.assertFalse(Income.objects.for_user(self.user).exists())
        self.assertEqual(len(self.api.get("/api/banking/postings/").json()), 10)

    def test_cross_account_variable_pay_and_month_boundary(self):
        old = self.add("NEFT Example Industries", "400", "2025-12-31", self.second)
        new = self.add("NEFT Example Industries", "650")
        data = self.read()
        self.assertEqual(data["candidates"][0]["id"], new)
        self.assertIn("Similar pay date", data["candidates"][0]["reasons"])
        self.post("decision", posting=new, rejected=True)
        self.assertFalse(self.read()["candidates"])
        self.post("income", kind="Salary", posting=new, amount="999")
        self.post(
            "rule", direction="credit", category="Other Income", keyword="example"
        )
        self.assertEqual(self.read()["totals"]["income"], "650.00")
        self.url = "/api/intelligence/2025-12/0/"
        self.post("income", kind="Salary", posting=old)
        self.url = "/api/intelligence/2026-01/0/"
        self.assertEqual(self.read()["previous"]["totals"]["salary"], "400.00")
        self.url = f"/api/intelligence/2026-01/{self.second.account_id}/"
        self.assertEqual(self.read()["totals"]["salary"], "0.00")

    def test_manual_override_and_rules(self):
        p = self.add("New Cafe", "-5")
        self.post("decision", posting=p, category="Bills")
        self.post("rule", keyword="CAFE", direction="debit", category="Entertainment")
        self.add("New cafe", "-8")
        self.assertEqual(
            self.read()["spending"], {"Entertainment": "8.00", "Bills": "5.00"}
        )
        self.post("decision", posting=p, category="Salary", status=400)
        self.post("decision", posting=p, category="")
        self.assertEqual(self.read()["spending"], {"Entertainment": "13.00"})

    def test_external_then_import(self):
        fields = {
            "date": "2026-01-02",
            "amount": "99.99",
            "kind": "Freelance",
            "description": "Project",
        }
        self.post("income", **fields)
        self.post("income", status=400, **fields)
        new = self.add("Freelance", "99.99")
        self.assertEqual(self.read()["totals"]["income"], "99.99")
        self.post("income", kind="Salary", posting=new, status=400)
        pk = self.read()["records"][0]["id"]
        self.post("income", kind="Salary", posting=new, id=pk)
        self.post("income", kind="Interest", posting=new, status=400)
        self.post(
            "income", kind="Salary", posting=self.add("Payroll", "250"), status=400
        )
        self.assertEqual(self.read()["totals"]["income"], "99.99")
        self.post("remove_income", id=pk)
        self.post("income", status=400, **fields)

    def test_sensitive_descriptions_and_personal_rules(self):
        self.post(
            "rule", direction="credit", keyword="example", category="Other Income"
        )
        for text in ["Example refund", "Example loan", "Example self transfer"]:
            self.add(text, "30")
        self.assertEqual(self.read()["totals"]["income"], "0.00")

    def test_validation(self):
        for desc, amount in [
            ("loan", "2"),
            ("refund", "2"),
            ("transfer", "2"),
            ("uber", "-2"),
        ]:
            self.post(
                "income", kind="Business", posting=self.add(desc, amount), status=400
            )
        for amount in ["0", "-1", "2.333", "NaN"]:
            self.post(
                "income",
                kind="Other",
                amount=amount,
                date="2026-01-03",
                description="Test",
                status=400,
            )
        self.post(
            "income",
            kind="Other",
            amount="5",
            date="2026-02-03",
            description="Test",
            status=400,
        )
        self.assertIsNone(self.read()["rate"])

    def test_paired_references_exclude_internal_movements(self):
        first = self.add("NEFT Cafe", "-50")
        second = self.add("NEFT Payroll", "50", statement=self.second)
        Posting.objects.for_user(self.user).filter(pk__in=[first, second]).update(
            reference="TEST-123456"
        )
        result = self.read()
        self.assertEqual(
            [r["category"] for r in result["rows"]], ["Transfer", "Transfer"]
        )
        self.assertFalse(result["candidates"])
        self.assertEqual(result["totals"]["expenses"], "0.00")
        self.post("income", kind="Salary", posting=second, status=400)

    def test_salary_manual_edit_and_another_month(self):
        self.post(
            "income",
            kind="Salary",
            date="2026-01-05",
            amount="10",
            description="Manual",
        )
        item = self.read()["records"][0]
        self.post(
            "income",
            id=item["id"],
            kind="Salary",
            date="2026-01-05",
            amount="20",
            description="Corrected",
        )
        self.assertEqual(self.read()["totals"]["salary"], "20.00")
        self.assertFalse(Posting.objects.for_user(self.user).exists())
        self.url = "/api/intelligence/2026-02/0/"
        self.assertFalse(self.read()["salary_set"])
        self.assertEqual(self.read()["previous"]["totals"]["salary"], "20.00")

    def test_isolation(self):
        p = self.add("Payroll", "20")
        self.post("income", kind="Salary", posting=p)
        self.post("rule", keyword="Payroll", category="Salary", direction="credit")
        income = self.read()["records"][0]["id"]
        rule = self.read()["rules"][0]["id"]
        self.api.force_authenticate(User.objects.create(username="second"))
        self.assertEqual(self.read()["rows"], [])
        self.assertEqual(self.read()["records"], [])
        self.assertEqual(self.read()["rules"], [])
        self.post("income", kind="Salary", posting=p, status=400)
        self.post("remove_income", id=income, status=404)
        self.post("remove_rule", id=rule, status=404)
        self.post("decision", posting=p, rejected=True, status=404)
        self.assertEqual(
            self.api.get(
                f"/api/intelligence/2026-01/{self.first.account_id}/"
            ).status_code,
            404,
        )
        self.assertEqual(APIClient().get(self.url).status_code, 403)
        csrf = APIClient(enforce_csrf_checks=True)
        csrf.force_authenticate(self.user)
        self.assertEqual(
            csrf.post(
                self.url, {"action": "remove_income", "id": income}, format="json"
            ).status_code,
            403,
        )
