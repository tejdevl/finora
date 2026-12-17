from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

import fakeredis
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.utils import timezone
from redis.exceptions import ConnectionError
from rest_framework.test import APIClient

from .admin import site
from .delivery import enqueue, process_one
from .jobs import healthy, tick
from .models import JobPulse, LoginSession, MailTask, SecurityEvent, User
from .operations import operate
from .security import COOKIE, issue
from .throttles import consume


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class SecurityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.client.credentials(HTTP_X_CSRFTOKEN=self.client.get("/api/auth/csrf/").data["csrf"])
        self.payload = {"email": "synthetic@example.invalid", "password": "Safe-Fiction!Pass-1134"}

    def post(self, route, data):
        return self.client.post("/api/auth/" + route + "/", data, format="json")

    @override_settings(VERIFY_EMAIL=True)
    def test_verification_and_replay(self):
        self.assertEqual(self.post("register", self.payload).status_code, 200)
        self.assertEqual(self.post("login", self.payload).status_code, 400)
        self.assertTrue(process_one())
        uid, token = mail.outbox[0].body.split("#")[1].split("/")
        data = dict(uid=uid, token=token, password=self.payload["password"])
        self.assertEqual(self.post("verify", data).status_code, 200)
        self.assertEqual(self.post("verify", data).status_code, 400)
        self.assertEqual(self.post("login", self.payload).status_code, 200)
        self.assertFalse(MailTask.objects.exists())

    @override_settings(VERIFY_EMAIL=True)
    def test_legacy_and_family_logout(self):
        User.objects.create_user("legacy", **self.payload)
        first = self.post("login", self.payload)
        old = first.cookies[COOKIE].value
        fresh = self.post("refresh", {})
        self.client.cookies[COOKIE] = old
        self.assertEqual(self.post("logout", {}).status_code, 204)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + fresh.data["access"])
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 403)

    def test_mail_retry_and_invalidation(self):
        user = User.objects.create_user("sample", **self.payload)
        enqueue(user, "reset")
        with patch("accounts.delivery.send", side_effect=TimeoutError):
            self.assertTrue(process_one())
        self.assertEqual(MailTask.objects.get().attempts, 1)
        MailTask.objects.update(due=timezone.now())
        user.set_unusable_password()
        user.save()
        self.assertTrue(process_one())
        self.assertFalse(mail.outbox)

    def test_admin_guard(self):
        root = User.objects.create(username="root", is_staff=True, is_superuser=True)
        operator = User.objects.create(username="support", is_staff=True)
        target = User.objects.create(username="customer")
        with self.assertRaises(PermissionDenied):
            operate(root, [root.id], "suspend")
        with self.assertRaises(PermissionDenied):
            operate(operator, [target.id], "revoke")
        operator.user_permissions.add(Permission.objects.get(codename="change_user"))
        with self.assertRaises(PermissionDenied):
            operate(operator, [root.id], "suspend")
        issue(target)
        operate(operator, [target.id], "suspend")
        operate(operator, [target.id], "activate")
        self.assertTrue(LoginSession.objects.get().revoked)
        self.assertEqual(set(site._registry), {User, SecurityEvent})
        self.client.force_login(operator)
        response = self.client.get("/admin/accounts/user/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "root")
        self.assertContains(response, "suspend")
        operate(root, [operator.id], "revoke")
        self.assertEqual(self.client.get("/admin/accounts/user/").status_code, 302)

    @override_settings(REDIS_PASSWORD="synthetic")
    def test_redis_configuration(self):
        from .throttles import client
        try:
            self.assertEqual(client().connection_pool.connection_kwargs["host"], "redis")
        finally:
            client.cache_clear()

    def test_atomic_limit(self):
        with patch("accounts.throttles.client", return_value=fakeredis.FakeRedis()):
            with ThreadPoolExecutor(6) as pool:
                hits = list(pool.map(lambda _: consume("same", 5, 60), range(22)))
            self.assertEqual(hits.count(0), 5)
            self.assertEqual(consume("other", 5, 60), 0)
        with patch("accounts.throttles.client", side_effect=ConnectionError):
            self.assertTrue(consume("same", 5, 60))

    def test_scheduler(self):
        user = User.objects.create(username="timer")
        issue(user)
        LoginSession.objects.create(owner=user, expires=timezone.now()-timedelta(days=1), digest="test")
        tick("cleanup")
        self.assertTrue(healthy("cleanup"))
        self.assertEqual(LoginSession.objects.count(), 1)
        with patch("accounts.jobs.call_command") as dispatch:
            tick("alerts")
            tick("alerts")
            dispatch.assert_called_once()
        JobPulse.objects.update(succeeded=None)
        with patch("accounts.jobs.call_command", side_effect=RuntimeError):
            tick("alerts")
        self.assertFalse(healthy("alerts"))

    @override_settings(PRODUCTION=True, TRUSTED_PROXY="10.0.0.2", CONTENT_POLICY="default-src 'none'")
    def test_boundary(self):
        self.assertEqual(self.client.get("/api/health/", HTTP_X_FORWARDED_PROTO="https").status_code, 403)
        r = self.client.get("/api/health/", REMOTE_ADDR="10.0.0.2")
        self.assertEqual(r["Content-Security-Policy"], "default-src 'none'")
        self.assertIn("no-store", r["Cache-Control"])
        with patch("accounts.throttles.client", side_effect=ConnectionError):
            self.assertEqual(self.client.get("/api/ready/", REMOTE_ADDR="10.0.0.2").status_code, 503)

    def test_job_overlap(self):
        from django.db import connections
        from .jobs import exclusive

        def contender():
            try:
                with exclusive(7128999) as acquired:
                    return acquired
            finally:
                connections.close_all()

        with exclusive(7128999) as held, ThreadPoolExecutor(1) as pool:
            self.assertTrue(held)
            self.assertFalse(pool.submit(contender).result(timeout=8))

    def test_body_limit(self):
        self.assertEqual(self.client.post("/api/auth/login/", b"x"*270000,
                                         content_type="application/json").status_code, 413)
        self.assertEqual(self.client.get("/api/ready/").status_code, 200)


class ParserBoundaryTests(TestCase):
    def test_child_and_request_limits(self):
        from io import BytesIO
        from banking.parser_service import application

        body = b'""\nDate,Description,Amount\n01/01/2026,Sample,1'
        def request(path, length):
            status = []
            result = application({
                "PATH_INFO": path, "CONTENT_LENGTH": str(length),
                "REQUEST_METHOD": "POST", "wsgi.input": BytesIO(body),
            }, lambda code, headers: status.append(code))
            return status[0], result[0]

        status, data = request("/csv", len(body))
        self.assertEqual(status, "200 OK")
        self.assertIn(b"Sample", data)
        for path, size in [("/csv", 3 << 20), ("/exe", len(body)), ("/csv", 0)]:
            self.assertEqual(request(path, size), ("400 Bad Request", b""))
