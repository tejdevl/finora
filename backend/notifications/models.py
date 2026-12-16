from django.db import models

from accounts.models import PrivateRecord, User


class Preferences(PrivateRecord):
    owner = models.OneToOneField(User, on_delete=models.CASCADE)
    budget = models.BooleanField(default=True)
    income = models.BooleanField(default=True)
    payment = models.BooleanField(default=True)
    price = models.BooleanField(default=True)
    milestone = models.BooleanField(default=True)
    deadline = models.BooleanField(default=True)
    statement = models.BooleanField(default=True)
    summary = models.BooleanField(default=True)
    spending = models.BooleanField(default=True)
    threshold = models.PositiveSmallIntegerField(default=80)
    days = models.PositiveSmallIntegerField(default=3)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(threshold__in=[70, 80, 90]), name="alert_threshold"),
            models.CheckConstraint(condition=models.Q(days__in=[1, 3, 7]), name="alert_days"),
        ]


class Notification(PrivateRecord):
    event = models.CharField(max_length=64)
    kind = models.CharField(max_length=16)
    severity = models.CharField(max_length=12)
    title = models.CharField(max_length=120)
    message = models.CharField(max_length=500)
    created = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)
    deleted = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["owner", "event"], name="unique_owner_alert")]
        indexes = [models.Index(fields=["owner", "deleted", "-id"])]
