import re
import phonenumbers
from email_validator import validate_email, EmailNotValidError
from rest_framework.exceptions import ValidationError

ALLOWED_EMAIL_DOMAINS = ["gmail.com"]


def validate_email_domain(email: str):
    email = (email or "").strip().lower()

    try:
        result = validate_email(email, check_deliverability=False)
        email = result.email
    except EmailNotValidError:
        raise ValidationError("Invalid email format")

    domain = email.split("@")[-1]
    if domain not in ALLOWED_EMAIL_DOMAINS:
        raise ValidationError("Only gmail.com emails are allowed")


def validate_phone(phone: str, country_code: str = "+91"):
    phone = (phone or "").strip()
    country_code = (country_code or "+91").strip()

    if not phone.isdigit():
        raise ValidationError("Phone number must contain only digits")

    if len(set(phone)) == 1:
        raise ValidationError("Invalid phone number")

    if phone in ["1234567890", "0123456789"]:
        raise ValidationError("Invalid phone number")

    full_number = f"{country_code}{phone}"

    try:
        parsed = phonenumbers.parse(full_number, None)
    except Exception:
        raise ValidationError("Invalid phone number format")

    if not phonenumbers.is_valid_number(parsed):
        raise ValidationError("Invalid phone number")