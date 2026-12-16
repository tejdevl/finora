import base64
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator as reset
from django.core.mail import send_mail
from django.db import connection, connections, transaction
from django.middleware.csrf import get_token
from django.utils import timezone
from PIL import Image
from rest_framework import serializers as s
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from .models import User, Profile, IncomeSource, LoginSession
from notifications.events import emit
from .security import COOKIE, clear, digest, issue

pool = ThreadPoolExecutor(max_workers=2)
error = s.ValidationError


class Limit(SimpleRateThrottle):
    scope = "auth"

    def get_cache_key(self, request, view):
        return self.scope + view.__class__.__name__ + self.get_ident(request)


class AddressLimit(Limit):
    scope = "email"

    def get_cache_key(self, request, view):
        return self.scope + view.__class__.__name__ + digest(str(request.data.get("email", "")).strip().lower())


class Endpoint(APIView):
    def initial(self, request, *args, **kwargs):
        SessionAuthentication().enforce_csrf(request)
        if request.method in ('PATCH', 'POST') and not isinstance(request.data, dict):
            raise error('Expected a JSON object.')
        super().initial(request, *args, **kwargs)

    def finalize_response(self, *args, **kwargs):
        response = super().finalize_response(*args, **kwargs)
        response["Cache-Control"] = "no-store"
        return response


class Public(Endpoint):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [Limit]


class Csrf(Public):
    throttle_classes = []

    def get(self, request):
        return Response({"csrf": get_token(request)})


def password(data, key="password"):
    return s.CharField(trim_whitespace=False, max_length=256).run_validation(data.get(key))


def address(data):
    return s.EmailField(max_length=254).run_validation(data.get("email")).lower()


def lookup(email):
    return User.objects.filter(email__iexact=email, is_active=True).first()


class Register(Public):
    throttle_classes = [Limit, AddressLimit]

    @transaction.atomic
    def post(self, request):
        email = address(request.data)
        value = password(request.data)
        user = User(username=uuid4().hex, email=email)
        s.CharField(validators=[lambda p: validate_password(p, user)], trim_whitespace=False).run_validation(value)
        user.set_password(value)
        # Serialize registration per normalized email without changing legacy rows.
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [email])
        if not User.objects.filter(email__iexact=email).exists():
            user.save()
        return Response({"detail": "If eligible, your account is ready. Please sign in."})


class Login(Public):
    throttle_classes = [Limit, AddressLimit]

    @transaction.atomic
    def post(self, request):
        email, value = address(request.data), password(request.data)
        user = User.objects.select_for_update().filter(email__iexact=email, is_active=True).first()
        if not user:
            User().set_password(value)
        if not user or not user.check_password(value):
            raise error("Incorrect email or password.")
        LoginSession.objects.filter(digest=digest(request.COOKIES.get(COOKIE, ""))).update(revoked=True)
        return issue(user)


class Refresh(Public):
    @transaction.atomic
    def post(self, request):
        session = LoginSession.objects.select_for_update().select_related("owner").filter(
            digest=digest(request.COOKIES.get(COOKIE, "")), revoked=False,
            expires__gt=timezone.now(), owner__is_active=True).first()
        if not session:
            return Response({"detail": "Please sign in."}, status=401)
        session.revoked = True
        session.save(update_fields=["revoked"])
        return issue(session.owner, session.expires)


class Logout(Public):
    throttle_classes = []

    def post(self, request):
        LoginSession.objects.filter(digest=digest(request.COOKIES.get(COOKIE, ""))).update(revoked=True)
        return clear()


def deliver(email):
    try:
        send_reset(email)
    finally:
        connections.close_all()


def send_reset(email):
    user = lookup(email)
    if user:
        link = f"{settings.FRONTEND_URL}/reset#{user.pk}/{reset.make_token(user)}"
        send_mail("Reset your Finora password", f"Open within 30 minutes:\n{link}",
                  settings.DEFAULT_FROM_EMAIL, [user.email])


class Forgot(Public):
    throttle_classes = [Limit, AddressLimit]

    def post(self, request):
        pool.submit(deliver, address(request.data))
        return Response({"detail": "If an account matches, a reset link will arrive shortly."})


def replace_password(user, data):
    value = password(data)
    s.CharField(validators=[lambda p: validate_password(p, user)], trim_whitespace=False).run_validation(value)
    user.set_password(value)
    user.save(update_fields=["password"])
    emit(user, "security", uuid4(), "Password changed",
         "Your Finora password changed successfully. If this was unexpected, reset it immediately.", "important")
    LoginSession.objects.for_user(user).update(revoked=True)
    return clear()


class Reset(Public):
    @transaction.atomic
    def post(self, request):
        uid = s.IntegerField(min_value=1, max_value=2**63-1).run_validation(request.data.get("uid"))
        user = User.objects.select_for_update().filter(pk=uid, is_active=True).first()
        if not user or not reset.check_token(user, str(request.data.get("token", ""))):
            raise error("Invalid or expired link.")
        return replace_password(user, request.data)


class Change(Endpoint):
    throttle_classes = [Limit]

    @transaction.atomic
    def post(self, request):
        user = User.objects.select_for_update().get(pk=request.user.pk)
        if not user.check_password(password(request.data, "current")):
            raise error("Check your current password.")
        return replace_password(user, request.data)


money = dict(max_digits=18, decimal_places=2, min_value=0, allow_null=True, required=False)


class Source(s.Serializer):
    name = s.CharField(max_length=80, allow_blank=True, required=False)
    amount = s.DecimalField(**money)
    frequency = s.ChoiceField(["weekly", "monthly", "quarterly", "yearly", "variable"], required=False)


class Details(s.Serializer):
    name = s.CharField(max_length=150, required=False, allow_blank=True)
    theme = s.ChoiceField(["light", "dark", "system"], required=False)
    occupation = s.ChoiceField(["salaried", "student", "freelancer", "business", "variable", "none"],
                               required=False, allow_blank=True)
    salary = s.DecimalField(**money)
    savings_target = s.DecimalField(**money)
    completed = s.BooleanField(required=False)
    sources = Source(many=True, required=False, max_length=25)


class Me(Endpoint):
    def get(self, request):
        user = request.user
        profile, _ = Profile.objects.get_or_create(owner=user)
        data = Details(profile).data
        return Response(dict(data, email=user.email, name=user.first_name, currency=user.currency,
                             avatar=base64.b64encode(profile.avatar or b"").decode(),
                             sources=Source(IncomeSource.objects.for_user(user).order_by("id"), many=True).data))

    @transaction.atomic
    def patch(self, request):
        user = request.user
        User.objects.select_for_update().get(pk=user.pk)
        form = Details(data=request.data)
        form.is_valid(raise_exception=True)
        fields = form.validated_data
        if "name" in fields:
            user.first_name = fields.pop("name")
            user.save(update_fields=["first_name"])
        if "sources" in fields:
            IncomeSource.objects.for_user(user).delete()
            IncomeSource.objects.bulk_create([IncomeSource(owner=user, **item) for item in fields.pop("sources")])
        Profile.objects.update_or_create(owner=user, defaults=fields)
        return self.get(request)


class Avatar(Me):
    http_method_names = ["post", "options"]
    throttle_classes = [Limit]

    def post(self, request):
        file = request.FILES.get("avatar")
        if not file or file.size > 2097152:
            raise error("Choose a JPEG or PNG up to 2 MB.")
        try:
            with Image.open(file, formats=["JPEG", "PNG"]) as image:
                if image.width * image.height > 12000000 or getattr(image, "is_animated", False):
                    raise ValueError
                image.thumbnail((320, 320))
                clean = image.convert("RGB")
                clean.info.clear()
                output = BytesIO()
                clean.save(output, "JPEG", quality=85)
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            raise error("Choose a valid still JPEG or PNG under 12 megapixels.")
        Profile.objects.update_or_create(owner=request.user, defaults={"avatar": output.getvalue()})
        return self.get(request)
