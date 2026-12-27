from django.test import Client, TestCase
from django.urls import reverse

from accounts.services import customer_for
from core.models import Booking, Customer, Flight

from .base import PASSWORD, FrozenTimeMixin, make_user


def formset(*passengers):
    data = {"p-TOTAL_FORMS": len(passengers), "p-INITIAL_FORMS": 0,
            "p-MIN_NUM_FORMS": 1, "p-MAX_NUM_FORMS": 9}
    for i, (seat, national_id) in enumerate(passengers):
        values = {"first_name": "Web", "last_name": "User", "national_id": national_id,
                  "birth_date": "1995-05-05", "seat_number": seat}
        data.update({f"p-{i}-{k}": v for k, v in values.items()})
    return data


class PermissionTests(FrozenTimeMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.other = make_user("other", customer_id=2)

    def test_anonymous_is_sent_to_login(self):
        for name, args in [("booking:mine", []), ("booking:detail", [1]), ("booking:book", [101]),
                           ("accounts:profile", []), ("staff:flights", []), ("reports:index", [])]:
            response = self.client.get(reverse(name, args=args))
            self.assertRedirects(response, f'{reverse("accounts:login")}?next={reverse(name, args=args)}',
                                 msg_prefix=name)

    def test_customer_cannot_touch_others_bookings(self):
        self.client.force_login(self.other)  # booking 1 belongs to customer 1
        self.assertEqual(self.client.get(reverse("booking:detail", args=[1])).status_code, 404)
        for name in ("booking:pay", "booking:cancel"):
            self.assertEqual(self.client.post(reverse(name, args=[1])).status_code, 404)
        self.assertEqual(Booking.objects.get(pk=1).status, "Confirmed")

    def test_customer_is_forbidden_from_staff_area(self):
        self.client.force_login(self.other)
        for name, args in [("staff:flights", []), ("staff:flight_new", []), ("staff:bookings", []),
                           ("staff:booking", [1]), ("reports:index", []), ("reports:detail", [5])]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 403, name)
        self.assertEqual(self.client.post(reverse("staff:cancel", args=[1])).status_code, 403)

    def test_csrf_and_method_checks(self):
        owner = make_user("owner", customer_id=1)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(owner)
        self.assertEqual(strict.post(reverse("booking:cancel", args=[1])).status_code, 403)
        self.client.force_login(owner)
        self.assertEqual(self.client.get(reverse("booking:cancel", args=[1])).status_code, 405)


class FlowTests(FrozenTimeMixin, TestCase):
    def test_register_search_book_pay_cancel(self):
        Customer.objects.filter(pk=1).update(email="claim@example.com")
        response = self.client.post(reverse("accounts:register"), {
            "username": "newbie", "first_name": "New", "last_name": "Bie", "email": "claim@example.com",
            "phone": "۰۹۱۲۳۴۵۶۷۸۹", "password1": PASSWORD, "password2": PASSWORD})
        self.assertRedirects(response, reverse("booking:search"))
        user = response.wsgi_request.user
        customer = customer_for(user)
        self.assertGreater(customer.pk, 13)  # never claims an existing customer
        self.assertEqual(customer.phone, "09123456789")

        response = self.client.get(reverse("booking:search"), {"origin": 1, "destination": 5, "day": "2027-01-10"})
        self.assertEqual([f.pk for f in response.context["flights"]], [101])
        self.assertContains(self.client.get(reverse("booking:flight", args=[101])), 'data-seat="4A"')
        self.assertContains(self.client.get(reverse("booking:book", args=[101])), "passenger-template")

        taken = self.client.post(reverse("booking:book", args=[101]), formset(("4A", "W-1")))
        self.assertEqual(taken.status_code, 200)
        self.assertFalse(customer.bookings.exists())

        response = self.client.post(reverse("booking:book", args=[101]), formset(("5A", "W-1"), ("5B", "W-2")))
        booking = customer.bookings.get()
        detail = reverse("booking:detail", args=[booking.pk])
        self.assertRedirects(response, detail)
        self.client.post(reverse("booking:pay", args=[booking.pk]))
        self.assertContains(self.client.get(detail), "SIM-")
        self.assertContains(self.client.get(reverse("booking:mine")), "Confirmed")
        self.client.post(reverse("booking:cancel", args=[booking.pk]))
        booking.refresh_from_db()
        self.assertEqual(booking.status, "Cancelled")

        self.client.post(reverse("accounts:profile"), {
            "first_name": "Changed", "last_name": "Bie", "email": "n@example.com", "phone": "09120000000"})
        customer.refresh_from_db()
        self.assertEqual(customer.first_name, "Changed")
        self.client.post(reverse("accounts:logout"))
        self.assertTrue(self.client.login(username="newbie", password=PASSWORD))

    def test_staff_pages_cash_and_flights(self):
        buyer = make_user("buyer", customer_id=11)
        self.client.force_login(buyer)
        self.client.post(reverse("booking:book", args=[101]), formset(("5A", "W-1")))
        booking = Booking.objects.order_by("-pk").first()

        self.client.force_login(make_user("boss", staff=True))
        for name, args in [("staff:flights", []), ("staff:flight_new", []), ("staff:flight_edit", [101]),
                           ("staff:bookings", []), ("staff:booking", [1]), ("accounts:profile", []),
                           ("booking:mine", [])]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)
        url = reverse("staff:booking", args=[booking.pk])
        self.assertRedirects(self.client.post(url, {"amount": "250.00", "agency_name": "Desk"}), url)
        self.assertContains(self.client.get(url), "CASH-")

        flight = {"flight_number": "IR900", "departure_airport": 1, "arrival_airport": 3,
                  "departure_time": "2027-03-01T08:00", "arrival_time": "2027-03-01T09:00",
                  "base_price": "0.01", "status": "Scheduled", "aircraft": 2}
        self.assertRedirects(self.client.post(reverse("staff:flight_new"), flight), reverse("staff:flights"))
        saved = Flight.objects.get(flight_number="IR900")
        self.assertEqual(saved.departure_time.isoformat(), "2027-03-01T08:00:00+00:00")
        bad = self.client.post(reverse("staff:flight_new"), {**flight, "flight_number": "IR901"})
        self.assertEqual(bad.status_code, 200)  # overlapping aircraft
        self.client.post(reverse("staff:cancel", args=[booking.pk]))
        booking.refresh_from_db()
        self.assertEqual(booking.status, "Cancelled")
