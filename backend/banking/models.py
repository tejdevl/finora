from django.db import models
from accounts.models import PrivateRecord


class BankAccount(PrivateRecord):
    alias = models.CharField(max_length=80)
    bank = models.CharField(max_length=80, default="")
    kind = models.CharField(max_length=12, default="savings")
    last_four = models.CharField(max_length=4, default="")


class Statement(PrivateRecord):
    account = models.ForeignKey(BankAccount, on_delete=models.PROTECT)
    digest = models.CharField(max_length=64)
    format = models.CharField(max_length=4)
    created = models.DateTimeField(auto_now_add=True)
    count = models.PositiveIntegerField()
    audit = models.JSONField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["account", "digest"], name="one_file_per_account"
            )
        ]
