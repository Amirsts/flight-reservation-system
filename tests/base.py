from datetime import date, datetime, timezone
from unittest import mock

from django.contrib.auth import get_user_model

from accounts.models import CustomerProfile
from booking.services import PassengerData
from core.models import Customer

# Sample flights are in January 2027; freeze "now" so the tests never expire.
NOW = datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc)
PASSWORD = "S3cure-test-pass!"


class FrozenTimeMixin:
    def setUp(self):
        super().setUp()
        patcher = mock.patch("django.utils.timezone.now", return_value=NOW)
        patcher.start()
        self.addCleanup(patcher.stop)


def passenger(seat, national_id="T-1", first="Test", last="Person"):
    return PassengerData(first, last, national_id, date(1990, 1, 1), seat)


def make_user(username, customer_id=None, staff=False):
    user = get_user_model().objects.create_user(username, password=PASSWORD, is_staff=staff)
    if customer_id:
        CustomerProfile.objects.create(user=user, customer=Customer.objects.get(pk=customer_id))
    return user
