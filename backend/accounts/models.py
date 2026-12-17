from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    # Null is a grandfathered account. Only explicit False blocks access.
    email_verified = models.BooleanField(null=True)
    session_epoch = models.PositiveIntegerField(null=True, editable=False)

    def get_session_auth_hash(self):
        from django.utils.crypto import salted_hmac
        return salted_hmac("finora.admin", f"{self.password}:{self.session_epoch}", algorithm="sha256").hexdigest()

    currency = models.CharField(max_length=3, default=settings.DEFAULT_CURRENCY)


class OwnedQuerySet(models.QuerySet):
    def for_user(self, user):
        if not user.is_authenticated or user.pk is None:
            return self.none()
        return self.filter(owner_id=user.pk)


class PrivateRecord(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    objects = OwnedQuerySet.as_manager()

    class Meta:
        abstract = True

from transactions.fields import MoneyField


class Profile(PrivateRecord):
    owner = models.OneToOneField(User, on_delete=models.CASCADE)
    theme = models.CharField(max_length=10, default="system")
    occupation = models.CharField(max_length=20, blank=True)
    salary = MoneyField(null=True, blank=True)
    savings_target = MoneyField(null=True, blank=True)
    completed = models.BooleanField(default=False)
    avatar = models.BinaryField(null=True)


class IncomeSource(PrivateRecord):
    name = models.CharField(max_length=80, blank=True)
    amount = MoneyField(null=True, blank=True)
    frequency = models.CharField(max_length=20, default="variable")


class LoginSession(PrivateRecord):
    family = models.UUIDField(null=True, db_index=True)
    digest = models.CharField(max_length=64, unique=True)
    expires = models.DateTimeField()
    revoked = models.BooleanField(default=False)



class SecurityEvent(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=32)
    actor_id = models.BigIntegerField(null=True)
    subject_id = models.BigIntegerField(null=True)


class MailTask(PrivateRecord):
    from django.utils.timezone import now
    purpose = models.CharField(max_length=12)
    fingerprint = models.CharField(max_length=64)
    created = models.DateTimeField(auto_now_add=True)
    due = models.DateTimeField(default=now, db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)


class JobPulse(models.Model):
    name = models.CharField(primary_key=True, max_length=32)
    succeeded = models.DateTimeField(null=True)
    failed = models.BooleanField(default=False)
