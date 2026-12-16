from django.db import models

from accounts.models import PrivateRecord
from transactions.fields import MoneyField


class Budget(PrivateRecord):
    # A null limit suppresses one month or ends a recurring series.
    month = models.DateField()
    category = models.CharField(max_length=32)
    scope = models.CharField(max_length=12, choices=[
        ("monthly", "This month"), ("series", "From this month"), ("dismiss", "Dismiss suggestion")
    ])
    limit = MoneyField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "month", "category", "scope"], name="unique_budget_scope"
            ),
            models.CheckConstraint(condition=models.Q(limit__gte=0), name="nonnegative_budget"),
            models.CheckConstraint(condition=models.Q(month__day=1), name="budget_first_day"),
        ]
