from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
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
    digest = models.CharField(max_length=64, unique=True)
    expires = models.DateTimeField()
    revoked = models.BooleanField(default=False)
