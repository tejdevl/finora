from hashlib import sha256

from .models import Notification, Preferences

LINKS = {
    "budget": "/dashboard/budgets",
    "income": "/dashboard/income",
    "payment": "/dashboard/recurring",
    "price": "/dashboard/recurring",
    "milestone": "/dashboard/goals",
    "deadline": "/dashboard/goals",
    "statement": "/dashboard/banking",
    "summary": "/dashboard/reports",
    "spending": "/dashboard/reports",
    "security": "/settings",
}


def preferences(user):
    return Preferences.objects.for_user(user).first() or Preferences(owner=user)


def emit(user, kind, key, title, message, severity="info", prefs=None):
    if kind != "security" and not getattr(prefs or preferences(user), kind):
        return False
    event = sha256(f"{kind}:{key}".encode()).hexdigest()
    _, created = Notification.objects.for_user(user).get_or_create(
        owner=user, event=event,
        defaults=dict(kind=kind, severity=severity, title=title, message=message),
    )
    return created
