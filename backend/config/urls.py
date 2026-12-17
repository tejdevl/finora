from django.urls import path
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})


urlpatterns = [path("api/health/", health)]

from accounts import api
from accounts.admin import site
from .status import ready

urlpatterns += [path("admin/", site.urls), path("api/ready/", ready)]

urlpatterns += [
    path(f"api/auth/{name}/", view.as_view())
    for name, view in {
        "csrf": api.Csrf, "register": api.Register, "login": api.Login,
        "refresh": api.Refresh, "logout": api.Logout, "forgot": api.Forgot,
        "verify": api.Verify, "resend": api.Resend, "reset": api.Reset, "change": api.Change, "me": api.Me, "avatar": api.Avatar,
    }.items()
]

from rest_framework.routers import SimpleRouter
from banking.views import Accounts, History, Ledger

router = SimpleRouter()
router.register("api/banking/accounts", Accounts)
urlpatterns += router.urls + [
    path("api/banking/history/", History.as_view()),
    path("api/banking/postings/", Ledger.as_view()),
]

from intelligence.views import Analysis

urlpatterns += [
    path("api/intelligence/<str:period>/<int:account>/", Analysis.as_view()),
]

from budgets.views import Budgets

urlpatterns += [path("api/budgets/<str:period>/", Budgets.as_view())]

from goals.views import Goals

urlpatterns += [path("api/goals/", Goals.as_view())]

from recurring.views import Recurring

urlpatterns += [path("api/recurring/", Recurring.as_view())]

from reports.views import Reports

urlpatterns += [
    path("api/reports/", Reports.as_view()),
    path("api/reports/export/", Reports.as_view(export=True)),
]

from notifications.views import Inbox, CheckNow

urlpatterns += [
    path("api/notifications/", Inbox.as_view()),
    path("api/notifications/check/", CheckNow.as_view()),
]
