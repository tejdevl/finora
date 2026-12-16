from io import BytesIO
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from banking.models import BankAccount
from .api import send_reset
from .models import IncomeSource, User
from .security import COOKIE


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AccountTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.root = "/api/auth/"
        self.credentials = dict(email="sample@example.invalid", password="Synthetic!long-pass-123")
        self.csrf = self.client.get(self.root+"csrf/").data["csrf"]
        self.client.credentials(HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(self.post("register", self.credentials).status_code, 200)

    def post(self, path, data=None):
        return self.client.post(self.root+path+"/", data or {}, format="json")

    def login(self):
        response = self.post("login", self.credentials)
        self.assertTrue(response.cookies[COOKIE]["httponly"])
        self.client.credentials(HTTP_X_CSRFTOKEN=self.csrf,
                                HTTP_AUTHORIZATION="Bearer "+response.data["access"])

    def test_csrf_and_password(self):
        self.assertEqual(self.post("register", dict(self.credentials, password="short")).status_code, 400)
        self.assertEqual(self.post("register", self.credentials).status_code, 200)
        self.assertEqual(User.objects.count(), 1)
        self.client.credentials()
        self.assertEqual(self.post("login", self.credentials).status_code, 403)

    def test_rotation_logout(self):
        self.login()
        old = self.client.cookies[COOKIE].value
        self.client.credentials()
        self.assertEqual(self.post("refresh").status_code, 403)
        self.client.credentials(HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(self.post("refresh").status_code, 200)
        new = self.client.cookies[COOKIE].value
        self.assertNotEqual(old, new)
        self.client.cookies[COOKIE] = old
        self.assertEqual(self.post("refresh").status_code, 401)
        self.client.cookies[COOKIE] = new
        self.assertEqual(self.post("logout").status_code, 204)
        self.client.cookies[COOKIE] = new
        self.assertEqual(self.post("refresh").status_code, 401)

    def test_optional_and_private(self):
        self.login()
        url = self.root+"me/"
        self.assertFalse(self.client.get(url).data["completed"])
        other = User.objects.create_user("other")
        IncomeSource.objects.create(owner=other, name="Hidden")
        data = {"occupation": "variable", "owner": other.pk, "sources": [
            {"frequency": "variable", "amount": None}, {"amount": "450.00", "frequency": "weekly"}]}
        result = self.client.patch(url, data, format="json")
        self.assertEqual(len(result.data["sources"]), 2)
        self.assertEqual(IncomeSource.objects.for_user(other).get().name, "Hidden")
        self.assertFalse(BankAccount.objects.exists())
        self.assertEqual(self.client.patch(url, {"salary": "-1"}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(url, {"sources": []}, format="json").data["sources"], [])
        self.assertEqual(IncomeSource.objects.count(), 1)

    def test_photo(self):
        self.login()
        url = self.root+"avatar/"
        bad = SimpleUploadedFile("bad.jpg", b"invalid")
        self.assertEqual(self.client.post(url, {"avatar": bad}).status_code, 400)
        buf = BytesIO()
        Image.new("RGB", (8, 8)).save(buf, "PNG")
        good = SimpleUploadedFile("ok.png", buf.getvalue())
        self.assertTrue(self.client.post(url, {"avatar": good}).data["avatar"])

    def test_reset(self):
        self.login()
        with patch("accounts.api.pool.submit", side_effect=lambda fn, arg: send_reset(arg)):
            found = self.post("forgot", self.credentials)
            missing = self.post("forgot", {"email": "unknown@example.invalid"})
        self.assertEqual(found.data, missing.data)
        uid, token = mail.outbox[0].body.split("#")[1].split("/")
        payload = dict(uid=uid, token=token, password="Another-long-value!123")
        self.assertEqual(self.post("reset", payload).status_code, 204)
        self.assertEqual(self.post("reset", payload).status_code, 400)
        self.assertEqual(self.client.get(self.root+"me/").status_code, 403)

    def test_change(self):
        self.login()
        self.assertEqual(self.post("change", {"current": self.credentials["password"],
                                               "password": "Another-long-value!123"}).status_code, 204)
        self.assertEqual(self.client.get(self.root+"me/").status_code, 403)

    def test_limit(self):
        for _ in range(7):
            result = self.post("login", dict(self.credentials, password="wrong"))
        self.assertEqual(result.status_code, 429)
