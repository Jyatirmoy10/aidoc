from datetime import timedelta
import base64
import secrets

from django.utils import timezone
from django.db import transaction, IntegrityError
from django.db.models import Q
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import OTPDocument
from .user_models import UserDocument, RegistrationCode, UserRole
from .serializers import (
    OTPResendSerializer,
    LoginSerializer,
    ProfileUpdateSerializer,
    RefreshTokenSerializer,
    AdminRegisterSerializer,
    GenerateRegistrationCodeSerializer,
)
from .auth import jwt_required
from .utils import generate_otp, hash_password, verify_password, send_otp_email
from .jwt_utils import (
    create_access_token,
    create_refresh_token,
    refresh_access_token,
    blacklist_token,
)

# Super admin sends OTP
@api_view(["POST"])
def super_admin_send_otp(request):
    email = request.data.get("email")

    if not email:
        return Response({"message": "Email required"}, status=400)

    user = UserDocument.objects.filter(email=email).first()
    if not user:
        return Response({"message": "User not found"}, status=404)

    if not UserRole.objects.filter(user=user, role="admin").exists():
        return Response({"message": "Not authorized"}, status=403)

    OTPDocument.objects.filter(email=email).delete()

    otp = generate_otp()
    OTPDocument.objects.create(
        email=email,
        otp_code=otp,
        expires_at=timezone.now() + timedelta(minutes=5),
    )

    send_otp_email(email, otp)
    return Response({"message": "OTP sent successfully"})

# Super admin verifies OTP and logs in
@api_view(["POST"])
def super_admin_verify_otp_login(request):
    email = request.data.get("email")
    otp_code = request.data.get("otp")

    if not email or not otp_code:
        return Response({"message": "Email and OTP required"}, status=400)

    otp_obj = OTPDocument.objects.filter(
        email=email, is_verified=False
    ).order_by("-created_at").first()

    if not otp_obj or otp_obj.expires_at < timezone.now():
        return Response({"message": "OTP expired or invalid"}, status=400)

    if otp_obj.otp_code != otp_code:
        return Response({"message": "Invalid OTP"}, status=400)

    otp_obj.is_verified = True
    otp_obj.save()

    user = UserDocument.objects.get(email=email)

    return Response({
        "access": create_access_token(str(user.id)),
        "refresh": create_refresh_token(str(user.id)),
        "message": "Login successful",
    })

# Resend OTP
@api_view(["POST"])
def resend_otp(request):
    serializer = OTPResendSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"]

    otp_obj = OTPDocument.objects.filter(
        email=email, is_verified=False
    ).order_by("-created_at").first()

    if not otp_obj:
        return Response({"message": "OTP not found"}, status=404)

    if otp_obj.created_at + timedelta(minutes=1) > timezone.now():
        return Response({"message": "Wait before resending OTP"}, status=400)

    otp_obj.otp_code = generate_otp()
    otp_obj.expires_at = timezone.now() + timedelta(minutes=5)
    otp_obj.save()

    send_otp_email(email, otp_obj.otp_code)
    return Response({"message": "OTP resent successfully"})

# Admin register (kept for compatibility)
@api_view(["POST"])
def admin_register(request):
    serializer = AdminRegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    return Response({"message": "Admin registration disabled"}, status=400)

# Generate registration code
@api_view(["POST"])
@jwt_required
def generate_registration_code(request):
    serializer = GenerateRegistrationCodeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    admin = UserDocument.objects.filter(id=request.user_id).first()
    if not admin:
        return Response({"message": "Unauthorized"}, status=401)

    if not UserRole.objects.filter(user=admin, role="admin").exists():
        return Response({"message": "Only admin allowed"}, status=403)

    code = secrets.token_urlsafe(20)

    RegistrationCode.objects.create(
        code=code,
        created_by=admin,
        allowed_roles=serializer.validated_data["allowed_roles"],
        allowed_categories=serializer.validated_data["allowed_categories"],
        expires_at=timezone.now() + timedelta(days=1),
    )

    return Response({"registration_code": code}, status=201)

# Login
@api_view(["POST"])
def login_user(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    user = UserDocument.objects.filter(
        email=serializer.validated_data["email"]
    ).first()

    if not user or not verify_password(
        serializer.validated_data["password"], user.password_hash
    ):
        return Response({"message": "Invalid credentials"}, status=400)

    return Response({
        "access": create_access_token(str(user.id)),
        "refresh": create_refresh_token(str(user.id)),
    })

# Refresh token
@api_view(["POST"])
def refresh_token(request):
    serializer = RefreshTokenSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        access = refresh_access_token(serializer.validated_data["refresh"])
        return Response({"access": access})
    except Exception:
        return Response({"message": "Invalid refresh token"}, status=401)

# Logout
@api_view(["POST"])
@jwt_required
def logout_user(request):
    refresh = request.data.get("refresh")
    if not refresh:
        return Response({"message": "Refresh token required"}, status=400)

    blacklist_token(refresh)
    return Response({"message": "Logged out successfully"})

# Add user from dashboard


@api_view(["POST"])
@jwt_required
def add_user_by_admin(request):
    logged_in_user = UserDocument.objects.filter(id=request.user_id).first()
    if not logged_in_user:
        return Response({"message": "Unauthorized"}, status=401)

    data = request.data

    required_fields = [
        "username",
        "full_name",
        "email",
        "phone_number",
        "password",
        "gender",
        "role",
        "wing",
    ]

    for field in required_fields:
        if not data.get(field):
            return Response(
                {"message": f"{field} is required"},
                status=400
            )

    # Check role of logged-in user
    is_admin = UserRole.objects.filter(
        user=logged_in_user,
        role="admin"
    ).exists()

    if not is_admin:
        return Response(
            {"message": "Only admin can add users"},
            status=403
        )

    # Admin restriction: admin cannot create another admin
    if data["role"] == "admin":
        is_super_admin = UserRole.objects.filter(
            user=logged_in_user,
            role="admin",
            role_category="super"
        ).exists()

        if not is_super_admin:
            return Response(
                {"message": "Admin cannot create another admin"},
                status=403
            )

    if UserDocument.objects.filter(email=data["email"].strip().lower()).exists():
        return Response({"message": "Email already exists"}, status=400)

    if UserDocument.objects.filter(phone_number=data["phone_number"].strip()).exists():
        return Response({"message": "Phone number already exists"}, status=400)

    try:
        with transaction.atomic():
            user = UserDocument.objects.create(
                username=data["username"].strip(),
                full_name=data["full_name"].strip(),
                email=data["email"].strip().lower(),
                phone_number=data["phone_number"].strip(),
                gender=data["gender"],
                password_hash=hash_password(data["password"]),
            )

            UserRole.objects.create(
                user=user,
                role=data["role"],
                role_category=data["wing"],
            )

    except IntegrityError:
        return Response(
            {"message": "User with this email or phone already exists"},
            status=400
        )

    return Response(
        {"message": "User added successfully", "user_id": user.id},
        status=201
    )


# List users with pagination and search
@api_view(["GET"])
@jwt_required
def list_users(request):
    admin = UserDocument.objects.filter(id=request.user_id).first()
    if not admin:
        return Response({"message": "Unauthorized"}, status=401)

    limit = int(request.GET.get("limit", 10))
    page = int(request.GET.get("page", 1))
    search = request.GET.get("search", "")

    offset = (page - 1) * limit

    qs = UserDocument.objects.all()

    if search:
        qs = qs.filter(
            Q(username__icontains=search) |
            Q(full_name__icontains=search) |
            Q(email__icontains=search)
        )

    total = qs.count()
    users = qs.order_by("-id")[offset: offset + limit]

    data = []
    for user in users:
        role = UserRole.objects.filter(user=user).first()
        data.append({
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "email": user.email,
            "role": role.role if role else None,
            "wing": role.role_category if role else None,
        })

    return Response({"total": total, "results": data})

# Get profile
@api_view(["GET"])
@jwt_required
def get_profile(request, user_id):
    if int(request.user_id) != user_id:
        return Response({"message": "Unauthorized"}, status=403)

    user = UserDocument.objects.get(id=user_id)
    role = UserRole.objects.filter(user=user).first()

    return Response({
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": role.role if role else None,
        "wing": role.role_category if role else None,
    })

# Update profile
@api_view(["PUT"])
@jwt_required
def update_profile(request, user_id):
    if int(request.user_id) != user_id:
        return Response({"message": "Unauthorized"}, status=403)

    serializer = ProfileUpdateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    user = UserDocument.objects.get(id=user_id)
    for k, v in serializer.validated_data.items():
        setattr(user, k, v)
    user.save()

    return Response({"message": "Profile updated"})

# Delete profile
@api_view(["DELETE"])
@jwt_required
def delete_profile(request, user_id):
    if int(request.user_id) != user_id:
        return Response({"message": "Unauthorized"}, status=403)

    UserRole.objects.filter(user_id=user_id).delete()
    UserDocument.objects.filter(id=user_id).delete()

    return Response({"message": "User deleted"})

# Upload profile image
@api_view(["POST"])
@jwt_required
def upload_profile_image(request, user_id):
    if int(request.user_id) != user_id:
        return Response({"message": "Unauthorized"}, status=403)

    image = request.FILES.get("image")
    if not image:
        return Response({"message": "Image required"}, status=400)

    user = UserDocument.objects.get(id=user_id)
    user.profile_image = base64.b64encode(image.read()).decode()
    user.profile_image_type = image.content_type
    user.save()

    return Response({"message": "Profile image uploaded"})
