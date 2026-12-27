from django.test import TestCase
from django.urls import reverse

from booking import services as booking_services
from core.models import Airline, Customer
from reports import services

from .base import FrozenTimeMixin, make_user, passenger

PARAMS = {
    3: {"airline_code": "IR", "origin_city": "Tehran"},
    12: {"airline_code": "IR"},
    13: {"country": "Turkey"},
    15: {"country": "United Arab Emirates"},
}
ROW_COUNTS = {1: 8, 2: 25, 3: 3, 4: 6, 5: 19, 6: 4, 7: 28, 8: 14, 9: 3, 10: 14, 11: 9, 12: 1,
              13: 2, 14: 10, 15: 4}


class ReportTests(FrozenTimeMixin, TestCase):
    def check(self, number):
        params = PARAMS.get(number, {})
        orm, sql = services.run_orm(number, params), services.run_sql(number, params)
        self.assertTrue(services.same_result(orm, sql), f"Q{number}: ORM {orm} != SQL {sql}")
        self.assertEqual(len(orm), ROW_COUNTS[number])

    def test_known_answers(self):
        self.assertEqual([r[0] for r in services.run_orm(6, {})], [1, 5, 8, 10])
        self.assertEqual([r[0] for r in services.run_orm(9, {})], [11, 12, 13])
        self.assertEqual([r[0] for r in services.run_orm(12, {"airline_code": "IR"})], [1])

    def test_division_by_empty_set(self):
        Airline.objects.create(name="Empty", code="ZZ")
        orm = services.run_orm(12, {"airline_code": "ZZ"})
        self.assertEqual(len(orm), 17)
        self.assertTrue(services.same_result(orm, services.run_sql(12, {"airline_code": "ZZ"})))

    def test_orm_matches_sql_after_changes(self):
        customer = Customer.objects.get(pk=11)
        booking = booking_services.create_booking(customer, 101, [passenger("1B")])
        booking_services.pay_online(customer, booking.pk)
        booking_services.cancel_booking(1)
        for number in services.REPORTS:
            params = PARAMS.get(number, {})
            with self.subTest(number=number):
                self.assertTrue(services.same_result(
                    services.run_orm(number, params), services.run_sql(number, params)))

    def test_report_pages(self):
        self.client.force_login(make_user("boss", staff=True))
        self.assertContains(self.client.get(reverse("reports:index")), "Q15")
        for number in services.REPORTS:
            with self.subTest(number=number):
                response = self.client.get(reverse("reports:detail", args=[number]), PARAMS.get(number, {}))
                self.assertTrue(response.context["matches"])
        self.assertEqual(self.client.get(reverse("reports:detail", args=[99])).status_code, 404)


for _number in range(1, 16):
    setattr(ReportTests, f"test_q{_number:02d}", lambda self, n=_number: self.check(n))
