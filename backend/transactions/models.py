from django.db import models
from accounts.models import PrivateRecord
from .fields import MoneyField


class Posting(PrivateRecord):
    statement = models.ForeignKey("banking.Statement", on_delete=models.PROTECT)
    line = models.PositiveIntegerField()
    date = models.DateField()
    description = models.TextField()
    reference = models.CharField(max_length=200, blank=True)
    amount = MoneyField()
    balance = MoneyField(null=True)
    fingerprint = models.CharField(max_length=64, db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["statement", "line"], name="one_posting_per_line"
            ),
            models.CheckConstraint(
                condition=~models.Q(amount=0), name="nonzero_posting"
            ),
        ]
