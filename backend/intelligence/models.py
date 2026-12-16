from django.db import models

from accounts.models import PrivateRecord
from transactions.fields import MoneyField


class Decision(PrivateRecord):
    posting = models.OneToOneField("transactions.Posting", on_delete=models.CASCADE)
    category = models.CharField(max_length=32, blank=True)
    rejected = models.BooleanField(default=False)


class Rule(PrivateRecord):
    keyword = models.CharField(max_length=80)
    direction = models.CharField(max_length=6)
    category = models.CharField(max_length=32)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "direction", "keyword"], name="unique_personal_keyword"
            )
        ]


class Income(PrivateRecord):
    posting = models.OneToOneField(
        "transactions.Posting", null=True, on_delete=models.PROTECT
    )
    month = models.DateField()
    date = models.DateField()
    amount = MoneyField()
    kind = models.CharField(max_length=16)
    description = models.CharField(max_length=200)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="positive_income"
            ),
            models.UniqueConstraint(
                fields=["owner", "month"],
                condition=models.Q(kind="Salary"),
                name="one_salary_per_month",
            ),
            models.UniqueConstraint(
                fields=["owner", "date", "amount"],
                condition=models.Q(posting__isnull=True),
                name="unique_external_receipt",
            ),
        ]
