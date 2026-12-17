"""Transactional outbox. Tokens exist only in the outgoing message."""
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import MailTask


class Verification(PasswordResetTokenGenerator):
    key_salt = "finora.verify.v1"

    def _make_hash_value(self, user, timestamp):
        return super()._make_hash_value(user, timestamp) + str(user.email_verified)


verification = Verification()


def fingerprint(user):
    return salted_hmac("finora.outbox", f"{user.password}:{user.email}:{user.session_epoch}",
                       algorithm="sha256").hexdigest()


def enqueue(user, purpose):
    MailTask.objects.create(owner=user, purpose=purpose, fingerprint=fingerprint(user))


def send(user, purpose):
    verify = purpose == "verify"
    generator = verification if verify else default_token_generator
    link = f"{settings.FRONTEND_URL}/{purpose}#{user.pk}/{generator.make_token(user)}"
    subject = "Verify your Finora email" if verify else "Reset your Finora password"
    if send_mail(subject, f"Open within 30 minutes:\n{link}",
                 settings.DEFAULT_FROM_EMAIL, [user.email]) != 1:
        raise RuntimeError("Delivery failed")


@transaction.atomic
def process_one(email=None):
    now = timezone.now()
    tasks = MailTask.objects.filter(due__lte=now, attempts__lt=6)
    if email:
        tasks = tasks.filter(owner__email=email)
    task = tasks.select_for_update(skip_locked=True, of=("self",)).select_related("owner").order_by("due").first()
    if not task:
        return False
    user = task.owner
    if (user.is_active and task.fingerprint == fingerprint(user)
            and task.created > now - timedelta(minutes=30)
            and (task.purpose == "reset" or user.email_verified is False)):
        try:
            send(user, task.purpose)
        except Exception:
            task.attempts += 1
            task.due = now + timedelta(seconds=15 * 2 ** task.attempts)
            task.save(update_fields=["attempts", "due"])
            return True
    task.delete()
    return True

