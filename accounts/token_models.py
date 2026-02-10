from django.db import models
from django.utils import timezone


class BlacklistedToken(models.Model):
    token = models.TextField(unique=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "blacklisted_tokens"
