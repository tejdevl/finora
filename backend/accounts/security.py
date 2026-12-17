from datetime import timedelta
from hashlib import sha256
import secrets
from uuid import uuid4

import jwt
from django.conf import settings
from django.utils import timezone
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.response import Response

from .models import LoginSession

COOKIE = "finora_refresh"
PATH = "/api/auth/"


def digest(value):
    return sha256(value.encode()).hexdigest()


class Access(BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get("Authorization")
        if not header:
            return None
        try:
            scheme, token = header.split()
            if scheme != "Bearer":
                raise ValueError
            claims = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"],
                                options={"require": ["exp", "sid"]})
            session = LoginSession.objects.select_related("owner").get(
                pk=claims["sid"], revoked=False, expires__gt=timezone.now(), owner__is_active=True)
            if session.owner.email_verified is False:
                raise AuthenticationFailed("Session expired.")
            return session.owner, session
        except (ValueError, jwt.InvalidTokenError, LoginSession.DoesNotExist):
            raise AuthenticationFailed("Session expired.")


def issue(user, expires=None, family=None):
    now = timezone.now()
    secret = secrets.token_urlsafe(48)
    session = LoginSession.objects.create(owner=user, family=family or uuid4(), digest=digest(secret),
                                          expires=expires or now + timedelta(days=7))
    token = jwt.encode({"sid": session.pk, "exp": now + timedelta(minutes=5)},
                       settings.SECRET_KEY, algorithm="HS256")
    response = Response({"access": token, "user_id": user.pk})
    response.set_cookie(COOKIE, secret, path=PATH, httponly=True, samesite="Strict",
                        secure=settings.CSRF_COOKIE_SECURE, max_age=int((session.expires-now).total_seconds()))
    return response


def clear():
    response = Response(status=204)
    response.delete_cookie(COOKIE, path=PATH, samesite="Strict")
    return response
