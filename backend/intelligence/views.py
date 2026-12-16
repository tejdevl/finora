from datetime import date
from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers as s
from rest_framework.response import Response

from accounts.api import Endpoint
from accounts.models import User
from banking.models import BankAccount

from .analysis import postings_for, report
from .models import Decision, Income, Rule
from .rules import CREDIT, DEBIT, KINDS, classified, eligible


def identifier(**kwargs):
    return s.IntegerField(min_value=1, max_value=2**63 - 1, **kwargs)


class RuleInput(s.Serializer):
    keyword = s.CharField(min_length=2, max_length=80)
    direction = s.ChoiceField(choices=["credit", "debit"])
    category = s.CharField()


class DecisionInput(s.Serializer):
    posting = identifier()
    category = s.CharField(allow_blank=True, required=False)
    rejected = s.BooleanField(required=False)


class IncomeInput(s.Serializer):
    id = identifier(required=False)
    posting = identifier(required=False, allow_null=True)
    kind = s.ChoiceField(choices=KINDS)
    description = s.CharField(max_length=200, required=False, allow_blank=True)
    date = s.DateField(required=False)
    amount = s.DecimalField(
        max_digits=18, decimal_places=2, min_value=Decimal("0.01"), required=False
    )


class RemoveInput(s.Serializer):
    id = identifier()


def validate_category(category, credit):
    if category not in (CREDIT if credit else DEBIT):
        raise s.ValidationError("Choose a category matching the direction.")


def save_income(user, month, data):
    records = Income.objects.for_user(user)
    item = (
        get_object_or_404(records, pk=data["id"], month=month)
        if "id" in data
        else Income(owner=user, month=month)
    )
    others = records.exclude(pk=item.pk)
    item.kind = data["kind"]
    if item.kind == "Salary" and others.filter(month=month, kind="Salary").exists():
        raise s.ValidationError("Edit the existing salary for this month.")
    item.description = data.get("description", "")
    if data.get("posting"):
        rows = postings_for(user).filter(pk=data["posting"])
        p = next(classified(user, rows), None)
        if (
            not p
            or (not eligible(p) and item.posting_id != p.pk)
            or p.date.replace(day=1) != month
        ):
            raise s.ValidationError("Choose an eligible deposit from this month.")
        if (
            others.filter(posting=p).exists()
            or others.filter(posting=None, date=p.date, amount=p.amount).exists()
        ):
            raise s.ValidationError("Receipt already recorded. Edit it instead.")
        item.posting, item.date, item.amount = p, p.date, p.amount
        item.description = item.description or p.description[:200]
    else:
        if (
            not all(data.get(k) for k in ["date", "amount", "description"])
            or data["date"].replace(day=1) != month
        ):
            raise s.ValidationError(
                "Enter an amount, description and date in this month."
            )
        item.posting, item.date, item.amount = None, data["date"], data["amount"]
        if (
            postings_for(user).filter(date=item.date, amount=item.amount).exists()
            or others.filter(date=item.date, amount=item.amount).exists()
        ):
            raise s.ValidationError(
                "Matching receipt found. Link the deposit or edit the existing entry."
            )
    item.save()


class Analysis(Endpoint):
    def scope(self, request, period, account):
        try:
            month = date.fromisoformat(period + "-01")
            if (
                not 2 <= month.year <= 9998
                or month.isoformat()[:7] != period
                or account > 2**63 - 1
            ):
                raise ValueError
        except ValueError:
            raise s.ValidationError("Invalid month or account.")
        if account:
            get_object_or_404(BankAccount.objects.for_user(request.user), pk=account)
        return month

    def get(self, request, period, account):
        return Response(
            report(request.user, self.scope(request, period, account), account)
        )

    @transaction.atomic
    def post(self, request, period, account):
        month = self.scope(request, period, account)
        user = User.objects.select_for_update().get(pk=request.user.pk)
        action = request.data.get("action")
        forms = {
            "income": IncomeInput,
            "decision": DecisionInput,
            "rule": RuleInput,
            "remove_income": RemoveInput,
            "remove_rule": RemoveInput,
        }
        if not isinstance(action, str) or action not in forms:
            raise s.ValidationError("Unknown action.")
        form = forms[action](data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        if action == "income":
            save_income(user, month, data)
        elif action == "decision":
            p = get_object_or_404(
                postings_for(user),
                pk=data["posting"],
                date__year=month.year,
                date__month=month.month,
            )
            if Income.objects.for_user(user).filter(posting=p).exists():
                raise s.ValidationError("Edit or remove the linked income first.")
            if data.get("category"):
                validate_category(data["category"], p.amount > 0)
            Decision.objects.for_user(user).update_or_create(
                owner=user,
                posting=p,
                defaults={k: v for k, v in data.items() if k != "posting"},
            )
        elif action == "rule":
            validate_category(data["category"], data["direction"] == "credit")
            keyword = data["keyword"].casefold()
            if len(keyword) > 80:
                raise s.ValidationError("Keyword too long.")
            Rule.objects.for_user(user).filter(
                keyword=keyword, direction=data["direction"]
            ).delete()
            Rule.objects.create(owner=user, **{**data, "keyword": keyword})
        elif action == "remove_rule":
            get_object_or_404(Rule.objects.for_user(user), pk=data["id"]).delete()
        else:
            get_object_or_404(
                Income.objects.for_user(user), pk=data["id"], month=month
            ).delete()
        return Response({"saved": True})
