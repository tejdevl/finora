from datetime import date
from decimal import Decimal
import re

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers as s
from rest_framework.response import Response

from accounts.api import Endpoint
from accounts.models import User
from banking.models import BankAccount

from .analysis import capture, describe, overview, payments, suggestions
from .detection import CATEGORIES, FREQUENCIES, history, normalize
from .models import Bill, Payment, Review


class Price(s.DecimalField):
    def __init__(self, **kwargs):
        super().__init__(18, 2, min_value=Decimal("0.01"), **kwargs)

    def to_internal_value(self, value):
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,2})?", value):
            raise s.ValidationError("Enter a positive INR decimal string.")
        return super().to_internal_value(value)


class Plan(s.Serializer):
    name = s.CharField(max_length=100)
    merchant = s.CharField(max_length=160, required=False)
    account = s.IntegerField(min_value=1, max_value=2**63-1, allow_null=True, default=None)
    category = s.ChoiceField(choices=CATEGORIES)
    amount = Price()
    low = Price(allow_null=True, default=None)
    high = Price(allow_null=True, default=None)
    frequency = s.ChoiceField(choices=FREQUENCIES)
    days = s.IntegerField(min_value=1, max_value=730, allow_null=True, default=None)
    due = s.DateField()
    reminder = s.BooleanField(default=False)
    notes = s.CharField(max_length=500, allow_blank=True, default="")

    def validate(self, data):
        data["merchant"] = normalize(data.get("merchant", data["name"]))
        if not data["merchant"]:
            raise s.ValidationError("Include a recognizable merchant name.")
        if data["account"]:
            get_object_or_404(BankAccount.objects.for_user(self.context["user"]), pk=data["account"])
        if not date(1900, 1, 1) <= data["due"] <= date(9900, 12, 31):
            raise s.ValidationError("Choose a date between 1900 and 9900.")
        if (data["frequency"] == "Custom") != (data["days"] is not None):
            raise s.ValidationError("Supply a day interval only for Custom.")
        if data["low"] or data["high"]:
            if not (data["low"] and data["high"] and data["low"] <= data["amount"] <= data["high"]):
                raise s.ValidationError("The estimate must fall within both range limits.")
        return data


class Change(s.Serializer):
    action = s.ChoiceField(choices=["create", "confirm", "reject", "dismiss",
                                    "edit", "pause", "resume", "cancel"])
    id = s.IntegerField(min_value=1, max_value=2**63-1, required=False)
    version = s.IntegerField(min_value=1, max_value=2**63-1, required=False)
    key = s.CharField(max_length=64, required=False)


def apply_plan(user, bill, body, previous=None):
    form = Plan(data=body, context={"user": user})
    form.is_valid(raise_exception=True)
    fields = form.validated_data
    due = fields.pop("due")
    if not previous or (due, fields["frequency"], fields["days"]) != (
            previous, bill.frequency, bill.days):
        bill.anchor = bill.since = due
    bill.account_id = fields.pop("account")
    for field, value in fields.items():
        setattr(bill, field, value)


class Recurring(Endpoint):
    def get(self, request):
        return Response(dict(overview(request.user, timezone.localdate()),
                             categories=CATEGORIES, frequencies=FREQUENCIES))

    @transaction.atomic
    def post(self, request):
        form = Change(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        action = data["action"]
        today = timezone.localdate()
        user = User.objects.select_for_update().get(pk=request.user.pk)
        owned = Bill.objects.for_user(user)
        bills = list(owned.order_by("pk"))
        groups = history(user, today)
        paid, pending, fresh, warnings, used = payments(user, bills, groups, today)
        candidate = None
        if action in ("confirm", "reject", "dismiss"):
            candidate = next((c for c in suggestions(user, groups, bills, used)
                              if c["key"] == data.get("key")), None)
            if not candidate:
                return Response({"detail": "Suggestion changed. Reload to review."}, status=409)
            Review.objects.create(owner=user, key=candidate["series"], decision=action)
            if action != "confirm":
                return Response({"saved": True})

        if action in ("create", "confirm"):
            bill = Bill(owner=user)
            payload = request.data
            if candidate:
                defaults = {**candidate, "due": candidate["due"].isoformat()}
                payload = {**defaults, **request.data}
                payload.update(merchant=candidate["merchant"], account=candidate["account"])
            apply_plan(user, bill, payload)
            if candidate and (bill.anchor, bill.frequency, bill.days) == (
                    candidate["due"], candidate["frequency"], candidate["days"]):
                # A February due date may have been clamped from the 29th–31st.
                bill.anchor = candidate["matches"][0]["date"]
        else:
            bill = get_object_or_404(owned, pk=data.get("id"))
            if bill.version != data.get("version"):
                return Response({"detail": "Plan changed. Reload before editing."}, status=409)
            if bill.status == "Cancelled":
                raise s.ValidationError("Cancelled plans are closed.")
            if action == "edit":
                current = describe(bill, paid[bill.pk], pending[bill.pk], warnings, bills, today)
                apply_plan(user, bill, request.data, current["due"])
            elif action == "pause" and bill.status == "Active":
                bill.status = "Paused"
            elif action == "resume" and bill.status == "Paused":
                bill.status = "Active"
                bill.since = max(today, bill.since)
            elif action == "cancel":
                bill.status = "Cancelled"
            else:
                raise s.ValidationError("Invalid status transition.")
            bill.version += 1

        bill.save()
        if candidate:
            for item in candidate["matches"]:
                fresh.append(Payment(owner=user, bill=bill, due=item["date"], posting_id=item["id"]))
        Payment.objects.bulk_create(fresh)
        if bill.status == "Active":
            capture(user, today)
        return Response({"id": bill.pk, "version": bill.version})
