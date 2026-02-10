from django.contrib import admin
from .models import OTPDocument
from .user_models import UserDocument, RegistrationCode, UserRole


class UserRoleInline(admin.TabularInline):
    model = UserRole
    extra = 0
    can_delete = False
    readonly_fields = ("role", "role_category", "created_at")


@admin.register(UserDocument)
class UserDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "username",
        "full_name",
        "email",
        "phone_number",
        "gender",
        "roles_display",
        "created_at",
    )

    list_filter = ("gender", "created_at")
    search_fields = ("username", "full_name", "email", "phone_number")
    readonly_fields = ("id", "created_at", "password_hash")

    inlines = [UserRoleInline]

    fieldsets = (
        ("Basic Information", {
            "fields": (
                "id",
                "username",
                "full_name",
                "email",
                "phone_number",
                "gender",
            )
        }),
        ("Company & Location", {
            "fields": (
                "company_name",
                "country_code",
            )
        }),
        ("Security", {
            "fields": ("password_hash",)
        }),
        ("Profile", {
            "fields": (
                "profile_image",
                "profile_image_type",
            )
        }),
        ("Timestamps", {
            "fields": ("created_at",),
            "classes": ("collapse",),
        }),
    )

    def roles_display(self, obj):
        roles = obj.roles.all()
        return ", ".join(f"{r.role} ({r.role_category})" for r in roles)

    roles_display.short_description = "Roles"


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "role",
        "role_category",
        "created_at",
    )
    list_filter = ("role", "role_category", "created_at")
    search_fields = (
        "user__username",
        "user__full_name",
        "user__email",
        "role",
        "role_category",
    )
    readonly_fields = ("created_at",)


@admin.register(OTPDocument)
class OTPDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "is_verified",
        "attempt_count",
        "created_at",
        "expires_at",
    )
    list_filter = ("is_verified", "created_at")
    search_fields = ("email",)
    readonly_fields = (
        "email",
        "otp_code",
        "created_at",
        "expires_at",
    )


@admin.register(RegistrationCode)
class RegistrationCodeAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "is_used",
        "created_by",
        "used_by",
        "created_at",
        "expires_at",
    )
    list_filter = ("is_used", "created_at", "expires_at")
    search_fields = ("code",)
    readonly_fields = (
        "code",
        "created_at",
        "expires_at",
    )
