from django.db import models

from accounts.models import PrivateRecord


class BankAccount(PrivateRecord):
    """A private display alias only. No bank credentials or account numbers."""

    alias = models.CharField(max_length=80)
