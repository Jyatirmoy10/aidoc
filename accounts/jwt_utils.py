import jwt
from datetime import timedelta
from django.conf import settings
from django.utils import timezone

from .token_models import BlacklistedToken


def create_access_token(user_id: str):
    now = timezone.now().replace(tzinfo=None)
    payload = {
        "user_id": user_id,
        "type": "access",
        "exp": now + timedelta(minutes=15),
        "iat": now,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def create_refresh_token(user_id: str):
    now = timezone.now().replace(tzinfo=None)
    payload = {
        "user_id": user_id,
        "type": "refresh",
        "exp": now + timedelta(days=3650),
        "iat": now,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def decode_token(token: str):
    return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])


def is_token_blacklisted(token: str) -> bool:
    return BlacklistedToken.objects.filter(token=token).exists()


def blacklist_token(token: str):
    BlacklistedToken.objects.get_or_create(token=token)


def refresh_access_token(refresh_token: str):
    if is_token_blacklisted(refresh_token):
        raise Exception("Token is blacklisted")

    payload = decode_token(refresh_token)

    if payload.get("type") != "refresh":
        raise Exception("Invalid token type")

    user_id = payload.get("user_id")
    return create_access_token(user_id)
