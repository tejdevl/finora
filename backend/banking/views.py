from functools import wraps
import hashlib

from notifications.events import emit
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from threading import BoundedSemaphore

from django.core import signing
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.utils.crypto import salted_hmac, constant_time_compare
from rest_framework import serializers as s
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from accounts.api import Endpoint
from accounts.models import User
from django.utils import timezone
from recurring.analysis import capture
from accounts.views import PrivateViewSet
from transactions.models import Posting
from .models import BankAccount, Statement
from .review import review, suggest

slots = BoundedSemaphore(2)
SALT = "banking.table.v1"


class UploadLimit(UserRateThrottle):
    rate = "12/min"


class AccountSerializer(s.ModelSerializer):
    bank = s.CharField(max_length=80)
    kind = s.ChoiceField(choices=["savings", "current", "other"])
    last_four = s.RegexField(r"^[0-9]{4}$", allow_blank=True, required=False)

    class Meta:
        model = BankAccount
        fields = ["id", "bank", "alias", "kind", "last_four"]

    def validate(self, attrs):
        if any(re.search(r"\d(?:[\s-]*\d){5}", v) for v in attrs.values()):
            raise s.ValidationError("Keep account numbers out of names.")
        return attrs


class Edit(s.Serializer):
    choice = s.ChoiceField(choices=["auto", "exclude", "keep", "skip"], default="auto")
    values = s.DictField(
        child=s.CharField(allow_blank=True, max_length=2000), default=dict
    )


class Options(s.Serializer):
    header = s.IntegerField(min_value=0)
    mapping = s.DictField(child=s.IntegerField(min_value=0))
    edits = s.DictField(child=Edit(), default=dict)
    opening = s.CharField(max_length=48, allow_blank=True, default="")
    closing = s.CharField(max_length=48, allow_blank=True, default="")
    reverse = s.BooleanField(default=False)


def extract(file, password):
    fmt = Path(file.name).suffix.lower()[1:]
    if fmt not in ("pdf", "csv", "xlsx") or not 0 < file.size <= 2 << 20:
        raise s.ValidationError("Choose a PDF, CSV or XLSX up to 2 MiB.")
    if not isinstance(password, str) or len(password) > 256:
        raise s.ValidationError("Invalid PDF password.")
    data = file.read()
    if not slots.acquire(blocking=False):
        raise s.ValidationError("Parser busy. Try again shortly.")
    try:
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper() in {"SYSTEMROOT", "PATH", "TEMP", "TMP", "WINDIR"}
        }
        result = subprocess.run(
            [sys.executable, "-I", str(Path(__file__).with_name("worker.py")), fmt],
            input=json.dumps(password).encode() + b"\n" + data,
            timeout=20,
            env={**env, "OPENBLAS_NUM_THREADS": "1"},
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        table = json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        raise s.ValidationError(
            "Parsing failed or exceeded resource limits. Try a smaller export."
        ) from None
    finally:
        slots.release()
    if isinstance(table, str):
        raise s.ValidationError(table)
    return dict(format=fmt, digest=hashlib.sha256(data).hexdigest(), table=table)


def summary(item):
    return dict(
        id=item.pk,
        account=item.account_id,
        created=item.created,
        count=item.count,
        format=item.format,
        warnings=item.warnings
        if hasattr(item, "warnings")
        else item.audit["report"]["warnings"],
    )


def track_failure(handler):
    # Outside confirm's atomic block so a failed import can roll back first.
    @wraps(handler)
    def wrapped(self, request, *args, **kwargs):
        def failed():
            if hasattr(self, "attempt"):
                emit(request.user, "statement", self.attempt, "Statement import failed",
                     "No entries were added by this attempt. Review the file and try again.", "warning")

        try:
            response = handler(self, request, *args, **kwargs)
        except Exception:
            failed()
            raise
        if response.status_code >= 400:
            failed()
        return response
    return wrapped


class Accounts(PrivateViewSet, Endpoint):
    queryset = BankAccount.objects.order_by("id")
    serializer_class = AccountSerializer
    http_method_names = ["get", "post", "patch", "options", "head"]

    def get_throttles(self):
        return [UploadLimit()] if self.action == "extract" else []

    @action(detail=True, methods=["post"])
    @track_failure
    def extract(self, request, pk=None):
        account = self.get_object()
        file = request.FILES.get("file")
        if not file:
            raise s.ValidationError("Missing file or request too large.")
        digest = hashlib.sha256()
        for chunk in file.chunks():
            digest.update(chunk)
        file.seek(0)
        self.attempt = f"extract:{account.pk}:{digest.hexdigest()}"
        source = extract(file, request.data.get("password", ""))
        existing = (
            Statement.objects.for_user(request.user)
            .filter(account=account, digest=source["digest"])
            .first()
        )
        if existing:
            return Response({"imported": summary(existing)})
        table = source["table"]
        ticket = signing.dumps(
            {**source, "user": request.user.pk, "account": account.pk},
            salt=SALT,
            compress=True,
        )
        return Response(
            dict(ticket=ticket, headers=table[:30], **suggest(account.bank, table))
        )

    def unpack(self, request, account):
        try:
            source = signing.loads(
                str(request.data.get("ticket", "")), salt=SALT, max_age=1800
            )
        except signing.BadSignature:
            raise s.ValidationError(
                "Preview invalid or expired. Upload again."
            ) from None
        if source["user"] != request.user.pk or source["account"] != account.pk:
            raise s.ValidationError("Invalid preview.")
        serializer = Options(data=request.data.get("options"))
        serializer.is_valid(raise_exception=True)
        options = serializer.validated_data
        if len(options["edits"]) > 1000 or any(
            not re.fullmatch("[0-9]{1,4}", k) for k in options["edits"]
        ):
            raise s.ValidationError("Invalid row identifier.")
        return source, options

    def preview(self, account, source, options):
        report = review(account, source, options)
        report["revision"] = salted_hmac(
            "statement.review", report["revision"], algorithm="sha256"
        ).hexdigest()
        return report

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        account = self.get_object()
        return Response(self.preview(account, *self.unpack(request, account)))

    @action(detail=True, methods=["post"])
    @track_failure
    @transaction.atomic
    def confirm(self, request, pk=None):
        # Same lock order as recurring writes. Serialize cross-account matches.
        owner = User.objects.select_for_update().get(pk=request.user.pk)
        account = get_object_or_404(
            self.get_queryset().select_for_update(), pk=self.get_object().pk
        )
        self.attempt = f"confirm:{account.pk}:" + hashlib.sha256(
            str(request.data.get("ticket", "")).encode()
        ).hexdigest()
        source, options = self.unpack(request, account)
        self.attempt = f"confirm:{account.pk}:" + source["digest"]
        previous = (
            Statement.objects.for_user(request.user)
            .filter(account=account, digest=source["digest"])
            .first()
        )
        if previous:
            return Response(summary(previous))
        report = self.preview(account, source, options)
        if not constant_time_compare(
            report["revision"], str(request.data.get("revision", ""))
        ):
            return Response(
                {"detail": "Statement or matches changed. Review again."}, status=409
            )
        if not report["ready"] or (
            report["warnings"] and request.data.get("acknowledge") is not True
        ):
            raise s.ValidationError(
                "Resolve row issues and acknowledge balance warnings."
            )
        statement = Statement.objects.create(
            owner=request.user,
            account=account,
            digest=source["digest"],
            format=source["format"],
            count=report["count"],
            audit=dict(
                table=source["table"][options["header"] :],
                options=options,
                report=report,
            ),
        )
        Posting.objects.bulk_create(
            [
                Posting(
                    owner=request.user,
                    statement=statement,
                    line=r["line"],
                    date=r["date"],
                    description=r["values"]["description"],
                    reference=r["values"].get("reference", ""),
                    amount=r["amount"],
                    balance=r["balance"],
                    fingerprint=r["fingerprint"],
                )
                for r in report["rows"]
                if r["choice"] in ("auto", "keep")
            ]
        )
        capture(owner, timezone.localdate())
        emit(owner, "statement", f"success:{statement.pk}", "Statement imported",
             f"{statement.count} postings added. Review your transactions in Banking.", "success")
        return Response(summary(statement), status=201)


class History(Endpoint):
    def get(self, request):
        return Response(
            [
                summary(s)
                for s in Statement.objects.for_user(request.user)
                .defer("audit")
                .annotate(warnings=F("audit__report__warnings"))
                .order_by("-id")
            ]
        )


class Ledger(Endpoint):
    def get(self, request):
        from intelligence.analysis import postings_for
        from intelligence.rules import classified
        from intelligence.models import Income

        postings = postings_for(request.user).order_by("-date", "-id")[:100]
        links = {
            i.posting_id: "Salary" if i.kind == "Salary" else "Other Income"
            for i in Income.objects.for_user(request.user).filter(posting__in=postings)
        }
        return Response(
            [
                dict(
                    category=links.get(p.pk, p.category),
                    account=p.statement.account_id,
                    statement=p.statement_id,
                    line=p.line,
                    date=p.date,
                    description=p.description,
                    reference=p.reference,
                    amount=str(p.amount),
                    balance=str(p.balance) if p.balance is not None else None,
                )
                for p in classified(request.user, postings)
            ]
        )
