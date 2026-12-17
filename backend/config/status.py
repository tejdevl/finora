from django.conf import settings
from django.db import connection
from django.http import JsonResponse


def ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT email_verified FROM accounts_user LIMIT 0")
        if settings.PRODUCTION:
            from accounts.throttles import client
            if not client().ping():
                raise RuntimeError
    except Exception:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ready"})

