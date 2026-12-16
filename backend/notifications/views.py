from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers as s
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from accounts.api import Endpoint
from accounts.models import User
from .checks import check
from .events import LINKS, preferences
from .models import Notification


class InboxLimit(UserRateThrottle):
    scope = "notifications"
    rate = "90/min"


class CheckLimit(UserRateThrottle):
    scope = "notification_checks"
    rate = "3/min"


class Settings(s.Serializer):
    threshold = s.ChoiceField(choices=(70, 80, 90))
    days = s.ChoiceField(choices=(1, 3, 7))

    def get_fields(self):
        return {**super().get_fields(), **{
            kind: s.BooleanField() for kind in LINKS if kind != "security"
        }}


class Action(s.Serializer):
    action = s.ChoiceField(choices=("list", "read", "unread", "all", "delete", "preferences"))
    id = s.IntegerField(min_value=1, max_value=2**63-1, required=False)
    confirm = s.BooleanField(required=False)
    settings = Settings(required=False)
    status = s.ChoiceField(choices=("all", "read", "unread"), default="all")
    kind = s.ChoiceField(choices=["all", *LINKS], default="all")
    search = s.CharField(max_length=100, default="", allow_blank=True)
    page = s.IntegerField(min_value=1, max_value=1000000, default=1)


def inbox(user):
    return Notification.objects.for_user(user).filter(deleted=False).order_by("-id")


def serialize(rows):
    return [dict(id=n.pk, kind=n.kind, severity=n.severity, title=n.title,
                 message=n.message, created=n.created, read=n.read, link=LINKS[n.kind])
            for n in rows]


class Inbox(Endpoint):
    throttle_classes = [InboxLimit]

    def get(self, request):
        unread = inbox(request.user).filter(read=False)
        return Response(dict(unread=unread.count(), items=serialize(unread[:4])))

    @transaction.atomic
    def post(self, request):
        form = Action(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        action = data["action"]
        user = request.user
        rows = inbox(user)
        if action != "list":
            user = User.objects.select_for_update().get(pk=user.pk)
            if action == "preferences":
                if "settings" not in data or set(request.data["settings"]) - set(Settings().fields):
                    raise s.ValidationError("Choose valid notification preferences.")
                prefs = preferences(user)
                for field, value in data["settings"].items():
                    setattr(prefs, field, value)
                prefs.save()
            elif action == "all":
                rows.filter(read=False).update(read=True)
            else:
                item = get_object_or_404(rows, pk=data.get("id"))
                if action == "delete":
                    if request.data.get("confirm") is not True:
                        raise s.ValidationError("Confirm deletion.")
                    item.deleted = True
                    item.title = item.message = ""
                item.read = action != "unread"
                item.save()
        unread = rows.filter(read=False).count()
        if data["kind"] != "all":
            rows = rows.filter(kind=data["kind"])
        if data["status"] != "all":
            rows = rows.filter(read=data["status"] == "read")
        if query := data["search"]:
            rows = rows.filter(Q(title__icontains=query) | Q(message__icontains=query))
        count = rows.count()
        page = min(data["page"], max(1, (count + 9) // 10))
        return Response(dict(unread=unread, total=count, page=page,
                             items=serialize(rows[(page-1)*10:page*10]),
                             settings=Settings(preferences(user)).data))


class CheckNow(Endpoint):
    throttle_classes = [CheckLimit]

    def post(self, request):
        return Response({"created": check(request.user)})
