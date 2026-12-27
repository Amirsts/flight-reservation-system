from django.conf import settings
from django.db import models


class CustomerProfile(models.Model):
    """Links a Django user to a row of the existing Customer table."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.CASCADE, related_name="profile")
    customer = models.OneToOneField("core.Customer", models.PROTECT, related_name="profile")

    class Meta:
        db_table = "CustomerProfile"
