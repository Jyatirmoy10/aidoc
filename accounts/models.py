from django.db import models
from django.utils import timezone
from datetime import timedelta


def otp_expiry_time():
    return timezone.now() + timedelta(minutes=10)


class OTPDocument(models.Model):
    channel = models.CharField(max_length=10, choices=[("email", "email"), ("sms", "sms")])
    email = models.EmailField(blank=False, null=False)
    phone_number = models.CharField(max_length=10, blank=False, null=False)

    otp_code = models.CharField(max_length=6)
    is_verified = models.BooleanField(default=False)

    resend_count = models.IntegerField(default=0)
    attempt_count = models.IntegerField(default=0)

    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(default=otp_expiry_time)

    class Meta:
        db_table = "otp_logs"
