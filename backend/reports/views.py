from datetime import timedelta
from decimal import localcontext

from rest_framework import serializers as s
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from accounts.api import Endpoint
from intelligence.analysis import shift
from .analysis import build
from .exports import download


class ReportLimit(UserRateThrottle):
    scope = "report"
    rate = "30/min"


class Filters(s.Serializer):
    period = s.ChoiceField(choices=("monthly", "quarterly", "yearly", "custom"))
    account = s.IntegerField(min_value=0, max_value=2**63 - 1, default=0)
    start = s.DateField()
    end = s.DateField(required=False)

    def validate(self, data):
        day = data["start"]
        kind = data["period"]
        if not 1900 <= day.year <= 9998:
            raise s.ValidationError("Choose a year from 1900 to 9998.")
        if kind == "custom":
            end = data.get("end")
            if not end or end.year > 9998 or not 0 <= (end - day).days < 366:
                raise s.ValidationError("Choose 1 to 366 consecutive calendar days through 9998.")
            previous = day - timedelta(days=(end - day).days + 1)
        else:
            if "end" in data:
                raise s.ValidationError("Only custom ranges accept an end date.")
            length = {"monthly": 1, "quarterly": 3, "yearly": 12}[kind]
            day = shift(day, -((day.month - 1) % length))
            end = shift(day, length) - timedelta(days=1)
            previous = shift(day, -length)
        return dict(period=kind, account=data["account"], start=day, end=end, previous=previous)


class ExportFilters(Filters):
    file = s.ChoiceField(choices=("csv", "xlsx", "pdf"))


class Reports(Endpoint):
    throttle_classes = [ReportLimit]
    export = False

    def post(self, request):
        form = (ExportFilters if self.export else Filters)(data=request.data)
        if request.data.keys() - form.fields.keys():
            raise s.ValidationError("Unknown report filter.")
        form.is_valid(raise_exception=True)
        with localcontext() as context:
            context.prec = 38
            report = build(request.user, **form.validated_data)
        if self.export:
            return download(report, request.data["file"])
        return Response(report)
