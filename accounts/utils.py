import random
from django.contrib.auth.hashers import make_password, check_password


def generate_otp():
    return str(random.randint(100000, 999999))


def hash_password(password: str) -> str:
    return make_password(password)


def verify_password(password: str, password_hash: str) -> bool:
    return check_password(password, password_hash)


from django.core.mail import send_mail
from django.conf import settings


def send_otp_email(email: str, otp: str):
    subject = "Your OTP Code"
    message = f"Your OTP is: {otp}"
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email])

