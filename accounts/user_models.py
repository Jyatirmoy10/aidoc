from django.db import models
from django.utils import timezone


class UserDocument(models.Model):
    username = models.CharField(max_length=150, unique=True)
    full_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)

    company_name = models.CharField(max_length=255, blank=True, null=True)
    country_code = models.CharField(max_length=10, blank=True, null=True)
    phone_number = models.CharField(max_length=20, unique=True)

    gender = models.CharField(
        max_length=10,
        choices=[
            ("Male", "Male"),
            ("Female", "Female"),
            ("Other", "Other"),
        ],
        blank=True,
        null=True,
    )

    password_hash = models.CharField(max_length=255)

    profile_image = models.TextField(blank=True, null=True)
    profile_image_type = models.CharField(max_length=50, blank=True, null=True)

    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.full_name

    def has_role(self, role, category=None):
        qs = self.roles.filter(role=role)
        if category:
            qs = qs.filter(role_category=category)
        return qs.exists()

    def role_summary(self):
        return ", ".join(
            f"{r.role}({r.role_category})" for r in self.roles.all()
        )


class UserRole(models.Model):
    user = models.ForeignKey(
        UserDocument,
        on_delete=models.CASCADE,
        related_name="roles"
    )

    role = models.CharField(max_length=20)
    role_category = models.CharField(max_length=50)

    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "user_roles"
        unique_together = ("user", "role", "role_category")

    def __str__(self):
        return f"{self.role} ({self.role_category})"


class RegistrationCode(models.Model):
    code = models.CharField(max_length=50, unique=True)

    created_by = models.ForeignKey(
        UserDocument,
        on_delete=models.CASCADE,
        related_name="generated_codes",
    )

    used_by = models.ForeignKey(
        UserDocument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="used_codes",
    )

    allowed_roles = models.TextField()
    allowed_categories = models.TextField()

    is_used = models.BooleanField(default=False)

    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "registration_codes"

    def __str__(self):
        return self.code

    def roles_list(self):
        return [r.strip() for r in self.allowed_roles.split(",") if r.strip()]

    def categories_list(self):
        return [c.strip() for c in self.allowed_categories.split(",") if c.strip()]