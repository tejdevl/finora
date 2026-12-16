from decimal import Decimal
import re

from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers as s
from rest_framework.response import Response

from accounts.api import Endpoint
from accounts.models import User
from intelligence.analysis import ZERO, postings_for
from .models import Allocation, Goal

CATEGORIES = ["Emergency Fund", "Vehicle", "Home", "Education", "Travel",
              "Electronics", "Investment", "Wedding", "Custom"]
PRIORITIES = ["High", "Medium", "Low"]
ICONS = ["Target", "Shield", "Car", "House", "Book", "Plane", "Laptop", "Chart", "Heart"]


class INR(s.DecimalField):
    def __init__(self, **kwargs):
        super().__init__(18, 2, min_value=kwargs.pop("minimum", Decimal("0.01")), **kwargs)

    def to_internal_value(self, value):
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,2})?", value):
            raise s.ValidationError("Use an INR string with at most two decimal places.")
        return super().to_internal_value(value)


class Details(s.Serializer):
    name = s.CharField(max_length=80)
    description = s.CharField(max_length=400, allow_blank=True, default="")
    target = INR()
    initial = INR(minimum=ZERO, default=ZERO)
    monthly = INR(allow_null=True, default=None)
    deadline = s.DateField(allow_null=True, default=None)
    category = s.ChoiceField(choices=CATEGORIES, default="Custom")
    priority = s.ChoiceField(choices=PRIORITIES, default="Medium")
    icon = s.ChoiceField(choices=ICONS, default="Target")


def identifier(**kwargs):
    return s.IntegerField(min_value=1, max_value=2**63-1, **kwargs)


class Entry(s.Serializer):
    date = s.DateField()
    amount = INR()
    note = s.CharField(max_length=250, allow_blank=True, default="")
    posting = identifier(allow_null=True, default=None)
    kind = s.ChoiceField(choices=["save", "withdraw"])

    def validate_date(self, value):
        if value > timezone.localdate():
            raise s.ValidationError("Choose today or an earlier date.")
        return value


class Action(s.Serializer):
    action = s.ChoiceField(choices=["create", "edit", "archive", "restore", "delete",
                                    "add", "change", "remove"])
    goal = identifier(required=False)
    version = identifier(required=False)
    entry = identifier(required=False)


def validate(form, body, **kwargs):
    serializer = form(data=body, **kwargs)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def record(user, goal, body, existing):
    data = validate(Entry, body)
    amount = data["amount"]
    posting = data["posting"]
    if data["kind"] == "withdraw":
        if posting:
            raise s.ValidationError("Only savings contributions can link to postings.")
        amount = -amount
    if posting:
        source = get_object_or_404(postings_for(user), pk=posting)
        linked = Allocation.objects.for_user(user).filter(posting=source)
        if existing:
            linked = linked.exclude(pk=existing.pk)
        used = linked.aggregate(total=Sum("amount"))["total"] or ZERO
        if used + amount > abs(source.amount):
            raise s.ValidationError("This exceeds the unallocated transaction amount.")
    row = existing or Allocation(owner=user, goal=goal)
    row.amount, row.posting_id = amount, posting
    row.date, row.note = data["date"], data["note"]
    row.save()


class Goals(Endpoint):
    def get(self, request):
        from .analysis import overview
        return Response(dict(overview(request.user), categories=CATEGORIES,
                             priorities=PRIORITIES, icons=ICONS))

    @transaction.atomic
    def post(self, request):
        body = request.data
        data = validate(Action, body)
        action = data["action"]
        user = User.objects.select_for_update().get(pk=request.user.pk)
        if action == "create":
            goal = Goal.objects.create(owner=user, **validate(Details, body))
            return Response({"id": goal.pk})

        goal = get_object_or_404(Goal.objects.for_user(user), pk=data.get("goal"))
        if goal.version != data.get("version"):
            return Response({"detail": "Goal changed. Reload before editing."}, status=409)
        if action in ("delete", "change", "remove") and body.get("confirm") is not True:
            raise s.ValidationError("Explicit confirmation required.")
        if action == "delete":
            goal.delete()
            return Response({"saved": True})
        entries = Allocation.objects.for_user(user).filter(goal=goal)
        if action in ("archive", "restore"):
            goal.archived = action == "archive"
        elif goal.archived:
            raise s.ValidationError("Restore this goal before editing it.")
        elif action == "edit":
            for field, value in validate(Details, body, partial=True).items():
                setattr(goal, field, value)
        else:
            existing = None if action == "add" else get_object_or_404(entries, pk=data.get("entry"))
            if action == "remove":
                existing.delete()
            else:
                record(user, goal, body, existing)

        balance = goal.initial
        for amount in entries.order_by("date", "pk").values_list("amount", flat=True):
            balance += amount
            if balance < 0:
                raise s.ValidationError("This change would overdraw the goal on a recorded date.")
        goal.version += 1
        goal.save()
        return Response({"saved": True})
