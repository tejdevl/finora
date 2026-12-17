from contextlib import contextmanager
from datetime import timedelta

from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.db import connection
from django.utils import timezone

from .delivery import process_one
from .models import JobPulse, LoginSession, MailTask


@contextmanager
def exclusive(key):
    # Session advisory locks release on process failure. Use direct PostgreSQL connections.
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s)", [key])
        acquired, = cursor.fetchone()
        try:
            yield acquired
        finally:
            if acquired:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [key])


def cleanup():
    now = timezone.now()
    LoginSession.objects.filter(expires__lte=now).delete()
    Session.objects.filter(expire_date__lte=now).delete()
    MailTask.objects.filter(created__lt=now-timedelta(days=1)).delete()


def mail():
    for _ in range(25):
        if not process_one():
            break
    if MailTask.objects.filter(attempts__gte=6).exists():
        raise RuntimeError("Delivery retries exhausted")


JOBS = {
    "alerts": (7128002, 3600, lambda: call_command("check_notifications")),
    "cleanup": (7128003, 86400, cleanup),
    "mail": (7128004, 5, mail),
}


def tick(name):
    key, interval, task = JOBS[name]
    with exclusive(key) as acquired:
        if not acquired:
            return
        pulse, _ = JobPulse.objects.get_or_create(name=name)
        if pulse.succeeded and pulse.succeeded > timezone.now()-timedelta(seconds=interval):
            return
        try:
            task()
        except Exception:
            pulse.failed = True
        else:
            pulse.succeeded = timezone.now()
            pulse.failed = False
        pulse.save()


def healthy(name):
    interval = JOBS[name][1]
    return JobPulse.objects.filter(name=name, failed=False, succeeded__gte=timezone.now() -
                                   timedelta(seconds=interval + 300)).exists()

