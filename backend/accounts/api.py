import base64
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator as reset
from .delivery import enqueue, process_one, send, verification
from .operations import audit
from django.db import connection, connections, transaction
from django.middleware.csrf import get_token
from django.utils import timezone
from PIL import Image
from rest_framework import serializers as s
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .throttles import AddressBase, Standard
from rest_framework.views import APIView

from .models import User, Profile, IncomeSource, LoginSession
from notifications.events import emit
from .security import COOKIE, clear, digest, issue

pool = ThreadPoolExecutor(max_workers=2)
error = s.ValidationError


class Limit(AddressBase):
    scope = "auth"

    def get_cache_key(self, request, view):
        return self.scope + view.__class__.__name__ + self.get_ident(request)


class AddressLimit(Limit):
    scope = "email"

    def get_cache_key(self, request, view):
        return self.scope + view.__class__.__name__ + digest(str(request.data.get("email", "")).strip().lower())


class Endpoint(APIView):
    throttle_classes = [Standard]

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
            if settings.VERIFY_EMAIL:
                user.email_verified = False
            user.save()
            audit("registered", user)
            if settings.VERIFY_EMAIL:
                enqueue(user, "verify")
                if not settings.PRODUCTION:
                    transaction.on_commit(lambda: pool.submit(deliver, user.email))
        if settings.VERIFY_EMAIL:
            return Response({"detail": "If eligible, check your email to verify your account before signing in."})
        return Response({"detail": "If eligible, your account is ready. Please sign in."})


class Login(Public):
    throttle_classes = [Limit, AddressLimit]

    @transaction.atomic
    def post(self, request):
        email, value = address(request.data), password(request.data)
        user = User.objects.select_for_update().filter(email__iexact=email, is_active=True).first()
        if not user:
            User().set_password(value)
        if not user or not user.check_password(value) or user.email_verified is False:
            audit("login_denied")
            return Response({"detail": "Incorrect credentials or email verification required."}, status=400)
        audit("login", user)
        LoginSession.objects.filter(digest=digest(request.COOKIES.get(COOKIE, ""))).update(revoked=True)
        return issue(user)


def locked_session(request):
    key = digest(request.COOKIES.get(COOKIE, ""))
    owner = LoginSession.objects.filter(digest=key).values_list("owner_id", flat=True).first()
    if owner is not None:
        User.objects.select_for_update().get(pk=owner)
        return LoginSession.objects.select_for_update().filter(owner_id=owner, digest=key).first()


class Refresh(Public):
    @transaction.atomic
    def post(self, request):
        session = locked_session(request)
        if (not session or session.revoked or session.expires <= timezone.now()
                or not session.owner.is_active or session.owner.email_verified is False):
            return Response({"detail": "Please sign in."}, status=401)
        session.revoked = True
        session.family = session.family or uuid4()
        session.save(update_fields=["revoked", "family"])
        return issue(session.owner, session.expires, session.family)


class Logout(Public):
    throttle_classes = [Limit]

    @transaction.atomic
    def post(self, request):
        session = locked_session(request)
        if session:
            related = LoginSession.objects.for_user(session.owner)
            if session.family:
                related.filter(family=session.family).update(revoked=True)
            else:
                related.filter(pk=session.pk).update(revoked=True)
            audit("logout", session.owner)
        return clear()


def deliver(email):
    try:
        process_one(email)
    finally:
        connections.close_all()


def send_reset(email):
    user = lookup(email)
    if user:
        send(user, "reset")


def queue(user, purpose):
    enqueue(user, purpose)
    if not settings.PRODUCTION:
        pool.submit(deliver, user.email)


class Resend(Public):
    throttle_classes = [Limit, AddressLimit]

    def post(self, request):
        user = lookup(address(request.data))
        if user and user.email_verified is False:
            queue(user, "verify")
        return Response({"detail": "If verification is pending, check your inbox."})


class Verify(Public):
    @transaction.atomic
    def post(self, request):
        uid = s.IntegerField(min_value=1, max_value=2**63-1).run_validation(request.data.get("uid"))
        user = User.objects.select_for_update().filter(pk=uid, is_active=True, email_verified=False).first()
        if not user or not verification.check_token(user, str(request.data.get("token", ""))):
            raise error("Invalid or expired link.")
        if not user.check_password(password(request.data)):
            raise error("Check your password or request a password reset.")
        user.email_verified = True
        user.save(update_fields=["email_verified"])
        audit("verified", user)
        return Response({"detail": "Email verified. Sign in to continue."})


class Forgot(Public):
    throttle_classes = [Limit, AddressLimit]

    def post(self, request):
        user = lookup(address(request.data))
        if user:
            queue(user, "reset")
        return Response({"detail": "If an account matches, a reset link will arrive shortly."})


def replace_password(user, data):
    value = password(data)
    s.CharField(validators=[lambda p: validate_password(p, user)], trim_whitespace=False).run_validation(value)
    user.set_password(value)
    user.save(update_fields=["password"])
    audit("password_changed", user)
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
        if user.email_verified is False:
            user.email_verified = True
            user.save(update_fields=["email_verified"])
            audit("verified_by_reset", user)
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
