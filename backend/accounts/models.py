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
