from django.urls import path
from .views import (
    super_admin_send_otp,
    super_admin_verify_otp_login,
    resend_otp,

    login_user,
    refresh_token,
    logout_user,

    add_user_by_admin,
    list_users,

    get_profile,
    update_profile,
    delete_profile,
    upload_profile_image,
)

urlpatterns = [
    # Super admin OTP login
    path("auth/super-admin/send-otp/", super_admin_send_otp),
    path("auth/super-admin/verify-otp/", super_admin_verify_otp_login),
    path("resend-otp/", resend_otp),

    # Authentication
    path("login/", login_user),
    path("refresh-token/", refresh_token),
    path("logout/", logout_user),

    # Users (dashboard)
    path("users/add/", add_user_by_admin),
    path("users/list/", list_users),

    # Profile
    path("profile/<int:user_id>/", get_profile),
    path("profile/<int:user_id>/update/", update_profile),
    path("profile/<int:user_id>/delete/", delete_profile),
    path("profile/<int:user_id>/upload-image/", upload_profile_image),
]
