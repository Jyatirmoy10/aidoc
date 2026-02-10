from rest_framework import serializers
from .validators import validate_email_domain, validate_phone


# OTP
class OTPRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        value = (value or "").strip().lower()
        validate_email_domain(value)
        return value


class OTPResendSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        value = (value or "").strip().lower()
        validate_email_domain(value)
        return value



# Common Validators
class BaseUserValidator(serializers.Serializer):
    full_name = serializers.CharField()
    email = serializers.EmailField()
    company_name = serializers.CharField()
    country_code = serializers.CharField()
    phone_number = serializers.CharField()
    password = serializers.CharField(min_length=6, write_only=True)

    def validate_email(self, value):
        value = (value or "").strip().lower()
        validate_email_domain(value)
        return value

    def validate_country_code(self, value):
        value = (value or "").strip()
        if not value.startswith("+"):
            raise serializers.ValidationError("Country code must start with +")
        return value

    def validate_phone_number(self, value):
        country_code = (self.initial_data.get("country_code") or "+91").strip()
        validate_phone(value, country_code)
        return value


# Auth
class RegisterSerializer(BaseUserValidator):
    """Basic self registration (no role assignment)"""
    pass


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        value = (value or "").strip().lower()
        validate_email_domain(value)
        return value


class RefreshTokenSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()



# Profile
class ProfileUpdateSerializer(serializers.Serializer):
    company_name = serializers.CharField(required=False)
    country_code = serializers.CharField(required=False)
    phone_number = serializers.CharField(required=False)

    def validate_country_code(self, value):
        value = (value or "").strip()
        if not value.startswith("+"):
            raise serializers.ValidationError("Country code must start with +")
        return value

    def validate_phone_number(self, value):
        country_code = (self.initial_data.get("country_code") or "+91").strip()
        validate_phone(value, country_code)
        return value



# Admin Registration
class AdminRegisterSerializer(BaseUserValidator):
    """
    Creates the first admin user
    Admin always has:
    role = admin
    category = provided category
    """

    role_category = serializers.CharField()

    otp_code = serializers.CharField(
        min_length=6,
        max_length=6,
        required=False
    )


# User Registration (via code)
class UserRegisterSerializer(BaseUserValidator):
    """
    User registers using a registration code.
    Role & category are derived from the code.
    """

    registration_code = serializers.CharField()

    otp_code = serializers.CharField(
        min_length=6,
        max_length=6,
        required=False
    )


# Generate Registration Code
class GenerateRegistrationCodeSerializer(serializers.Serializer):
    allowed_roles = serializers.CharField()
    allowed_categories = serializers.CharField()

    def validate_allowed_roles(self, value):
        roles = [r.strip() for r in value.split(",") if r.strip()]
        if not roles:
            raise serializers.ValidationError("At least one role is required")
        return ",".join(roles)

    def validate_allowed_categories(self, value):
        categories = [c.strip() for c in value.split(",") if c.strip()]
        if not categories:
            raise serializers.ValidationError("At least one category is required")
        return ",".join(categories)
