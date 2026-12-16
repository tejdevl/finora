from decimal import Decimal

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from rest_framework.test import APIRequestFactory

from banking.models import BankAccount
from transactions.models import MoneyField
from .models import User
from .views import PrivateViewSet


class AliasView(PrivateViewSet):
    queryset = BankAccount.objects.all()


class FoundationTests(TestCase):
    def test_health(self):
        response = self.client.get("/api/health/", HTTP_ORIGIN="http://localhost:5173")
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertEqual(response["Access-Control-Allow-Origin"], "http://localhost:5173")
        self.assertEqual(self.client.post("/api/health/").status_code, 405)

    def test_unknown_origin(self):
        response = self.client.get("/api/health/", HTTP_ORIGIN="https://example.org")
        self.assertNotIn("Access-Control-Allow-Origin", response)

    def test_defaults(self):
        self.assertEqual(User().currency, "INR")
        self.assertEqual(MoneyField().clean("0.10", None) + Decimal("0.20"), Decimal("0.30"))

    def test_owner_filter(self):
        a, b = [User.objects.create_user(name) for name in ("one", "two")]
        record = BankAccount.objects.create(owner=a, alias="Demo")
        view = AliasView()
        view.request = APIRequestFactory().get("/")
        for user, expected in [(a, [record]), (b, []), (AnonymousUser(), [])]:
            view.request.user = user
            self.assertEqual(list(view.get_queryset()), expected)

    def test_private_by_default(self):
        response = AliasView.as_view({"get": "list"})(APIRequestFactory().get("/"))
        self.assertEqual(response.status_code, 403)
