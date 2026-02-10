import jwt
from functools import wraps
from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone


def jwt_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        auth_header = request.headers.get("Authorization")

        if not auth_header or not auth_header.startswith("Bearer "):
            return JsonResponse(
                {"message": "Authorization header missing"},
                status=401
            )

        token = auth_header.split(" ", 1)[1]

        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=["HS256"],
            )

            if payload.get("type") != "access":
                return JsonResponse(
                    {"message": "Invalid token type"},
                    status=401
                )

            exp = payload.get("exp")
            if not exp or timezone.now().timestamp() > exp:
                return JsonResponse(
                    {"message": "Token expired"},
                    status=401
                )

            request.user_id = int(payload.get("user_id"))

        except jwt.ExpiredSignatureError:
            return JsonResponse(
                {"message": "Token expired"},
                status=401
            )
        except jwt.InvalidTokenError:
            return JsonResponse(
                {"message": "Invalid token"},
                status=401
            )

        return view_func(request, *args, **kwargs)

    return wrapped
