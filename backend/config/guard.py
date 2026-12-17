import ipaddress

from django.conf import settings
from django.http import JsonResponse


class Boundary:
    def __init__(self, get_response):
        self.next = get_response

    def __call__(self, request):
        meta = request.META
        if settings.PRODUCTION:
            if meta.get("REMOTE_ADDR") != settings.TRUSTED_PROXY:
                return JsonResponse({"detail": "Forbidden"}, status=403)
            try:
                meta["REMOTE_ADDR"] = str(ipaddress.ip_address(meta.get("HTTP_X_REAL_IP", "")))
            except ValueError:
                meta["REMOTE_ADDR"] = "unknown"
            request.get_host()
        length = meta.get("CONTENT_LENGTH") or "0"
        limit = 2200000 if request.content_type == "multipart/form-data" else (
            4 << 20 if request.path.endswith(("/review/", "/confirm/")) else 256 << 10)
        if not length.isdecimal() or len(length) > 9 or int(length) > limit:
            return JsonResponse({"detail": "Request too large."}, status=413)
        if settings.PRODUCTION and request.path.startswith("/admin/") and request.method == "POST":
            from accounts.throttles import consume
            if consume("staff:" + meta["REMOTE_ADDR"], 10, 60):
                return JsonResponse({"detail": "Retry later."}, status=429)
        response = self.next(request)
        if request.path.startswith(("/api/", "/admin/")):
            response["Cache-Control"] = "private, no-store" if settings.PRODUCTION else "no-store"
            response["X-Content-Type-Options"] = "nosniff"
        if settings.PRODUCTION and "Content-Security-Policy" not in response:
            response["Content-Security-Policy"] = settings.CONTENT_POLICY
        return response
