from datetime import date

from django.db import transaction
from rest_framework import serializers as s
from rest_framework.response import Response

from accounts.api import Endpoint
from accounts.models import User
from intelligence.analysis import shift

from .analysis import CATEGORIES, ZERO, overview, resolve
from .models import Budget


def parse_month(period):
    try:
        month = date.fromisoformat(period + "-01")
        if not 2 <= month.year <= 9998 or month.isoformat()[:7] != period:
            raise ValueError
        return month
    except ValueError:
        raise s.ValidationError("Choose a valid calendar month.")


class Change(s.Serializer):
    action = s.ChoiceField(choices=["create", "edit", "delete", "dismiss", "restore", "reset", "copy"])
    category = s.ChoiceField(choices=CATEGORIES, required=False)
    limit = s.DecimalField(max_digits=18, decimal_places=2, min_value=ZERO, required=False)
    recurring = s.BooleanField(default=False)

    def validate(self, data):
        if data["action"] != "copy" and "category" not in data:
            raise s.ValidationError("Choose a spending category or Overall.")
        if data["action"] in ("create", "edit") and (
            "limit" not in data or not isinstance(self.initial_data["limit"], str)
        ):
            raise s.ValidationError("Provide the INR limit as a decimal string.")
        return data


class Budgets(Endpoint):
    def get(self, request, period):
        return Response(overview(request.user, parse_month(period)))

    @transaction.atomic
    def post(self, request, period):
        month = parse_month(period)
        form = Change(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        user = User.objects.select_for_update().get(pk=request.user.pk)
        rows = Budget.objects.for_user(user).filter(month=month)
        limits, active = resolve(user, month)
        action = data["action"]

        def write(category, scope, amount):
            rows.update_or_create(
                owner=user, month=month, category=category, scope=scope, defaults={"limit": amount}
            )

        if action == "copy":
            previous, _ = resolve(user, shift(month, -1))
            for key in previous.keys() - limits.keys():
                write(key, "monthly", previous[key].limit)
            return Response({"saved": True})

        key = data["category"]
        target = rows.filter(category=key)
        if action == "dismiss":
            write(key, "dismiss", None)
        elif action == "restore":
            target.filter(scope="dismiss").delete()
        elif action == "reset":
            target.filter(scope="monthly").delete()
        else:
            if action == "create" and key in limits:
                raise s.ValidationError("This limit exists. Edit it instead.")
            if action != "create" and key not in limits:
                raise s.ValidationError("No matching budget for this month.")
            target.filter(scope="monthly").delete()
            if data["recurring"]:
                write(key, "series", data.get("limit") if action != "delete" else None)
            elif action != "delete" or key in active:
                write(key, "monthly", None if action == "delete" else data["limit"])
        return Response({"saved": True})
