from django.db import models
from accounts.models import PrivateRecord
from transactions.fields import MoneyField


class Bill(PrivateRecord):
    name = models.CharField(max_length=100)
    merchant = models.CharField(max_length=160)
    account = models.ForeignKey("banking.BankAccount", null=True, on_delete=models.PROTECT)
    category = models.CharField(max_length=24)
    amount = MoneyField()
    low = MoneyField(null=True)
    high = MoneyField(null=True)
    frequency = models.CharField(max_length=12)
    days = models.PositiveSmallIntegerField(null=True)
    anchor = models.DateField()
    since = models.DateField()
    notes = models.CharField(max_length=500, blank=True)
    reminder = models.BooleanField(default=False)
    status = models.CharField(max_length=12, default="Active")
    version = models.PositiveBigIntegerField(default=1)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="positive_bill"),
            models.CheckConstraint(
                condition=~models.Q(frequency="Custom") | models.Q(days__isnull=False, days__gte=1),
                name="custom_bill_interval",
            ),
        ]


class Review(PrivateRecord):
    key = models.CharField(max_length=64)
    decision = models.CharField(max_length=12)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["owner", "key"], name="one_bill_review")]


class Payment(PrivateRecord):
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE)
    posting = models.OneToOneField("transactions.Posting", on_delete=models.PROTECT)
    due = models.DateField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["bill", "due"], name="one_bill_payment")]
