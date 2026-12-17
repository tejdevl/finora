from django.core.exceptions import PermissionDenied
from django.db import connection, transaction

from .models import LoginSession, SecurityEvent, User


def audit(action, user=None, actor=None):
    SecurityEvent.objects.create(action=action, subject_id=getattr(user, "pk", None),
                                 actor_id=getattr(actor, "pk", None))


@transaction.atomic
def operate(actor, ids, action):
    if action not in {"activate", "suspend", "revoke"}:
        raise PermissionDenied
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(7128001)")
    actor = User.objects.select_for_update().get(pk=actor.pk)
    if not (actor.is_active and actor.is_staff and actor.has_perm("accounts.change_user")):
        raise PermissionDenied
    targets = list(User.objects.select_for_update().filter(pk__in=ids).order_by("pk"))
    if action == "suspend" and any(u.is_superuser and u.is_active for u in targets):
        if not User.objects.filter(is_superuser=True, is_active=True, is_staff=True).exclude(pk__in=ids).exists():
            raise PermissionDenied
    for target in targets:
        if (target.is_staff or target.is_superuser) and not actor.is_superuser:
            raise PermissionDenied
        if action != "revoke":
            target.is_active = action == "activate"
        target.session_epoch = (target.session_epoch or 0) + 1
        target.save(update_fields=["is_active", "session_epoch"])
        LoginSession.objects.for_user(target).update(revoked=True)
        audit(action, target, actor)

