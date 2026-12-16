from django.db import models
from accounts.models import PrivateRecord
from transactions.fields import MoneyField


class Goal(PrivateRecord):
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=400, blank=True)
    category = models.CharField(max_length=24)
    icon = models.CharField(max_length=20)
    priority = models.CharField(max_length=10)
    target = MoneyField()
    initial = MoneyField(default=0)
    monthly = MoneyField(null=True)
    deadline = models.DateField(null=True)
    archived = models.BooleanField(default=False)
    version = models.PositiveBigIntegerField(default=1)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(target__gt=0, initial__gte=0, monthly__gt=0),
                name="valid_goal_amounts",
            )
        ]


class Allocation(PrivateRecord):
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE)
    posting = models.ForeignKey("transactions.Posting", null=True, on_delete=models.PROTECT)
    date = models.DateField()
    note = models.CharField(max_length=250, blank=True)
    amount = MoneyField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0) | models.Q(amount__lt=0, posting=None),
                name="valid_goal_allocation",
            )
        ]
