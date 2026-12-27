import hashlib
from decimal import Decimal

from django.test import TestCase

from booking import services
from core.models import Booking, Customer, Flight, Passenger, Payment, Ticket
from core.sample_sql import SQL_FILE
from staffarea.services import save_flight

from .base import FrozenTimeMixin, passenger

SQL_SHA256 = "0974866c7388e28035bb888f8aafbe28d43cb899e6fcbacbaf35e82ec6c7ee56"


class BookingBase(FrozenTimeMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.customer = Customer.objects.get(pk=11)

    def book(self, *passengers, flight=101):
        return services.create_booking(self.customer, flight, passengers)


class SourceTests(TestCase):
    def test_sql_file_is_unchanged(self):
        self.assertEqual(hashlib.sha256(SQL_FILE.read_bytes()).hexdigest(), SQL_SHA256)

    def test_sample_data_loaded(self):
        self.assertEqual((Flight.objects.count(), Ticket.objects.count(), Booking.objects.count()), (16, 33, 14))


class CreateBookingTests(BookingBase):
    def assert_nothing_created(self):
        self.assertEqual((Booking.objects.count(), Ticket.objects.count(), Passenger.objects.count()), (14, 33, 17))

    def test_multiple_passengers_and_class_prices(self):
        booking = self.book(passenger("1B", "T-1"), passenger("5A", "T-2", "Second"))
        self.assertEqual(booking.status, "Pending")
        prices = dict(booking.tickets.values_list("seat_number", "price"))
        self.assertEqual(prices, {"1B": Decimal("450.00"), "5A": Decimal("250.00")})
        self.assertEqual({t.aircraft_id for t in booking.tickets.all()}, {1})

    def test_first_class_price(self):
        booking = self.book(passenger("1B"), flight=105)
        self.assertEqual(booking.tickets.get().price, Decimal("775.00"))

    def test_taken_seat_rolls_back_everything(self):
        with self.assertRaises(services.SeatUnavailable):
            self.book(passenger("5A", "T-1"), passenger("4A", "T-2"))
        self.assert_nothing_created()

    def test_invalid_requests(self):
        cases = {
            "unknown seat": [passenger("99Z")],
            "same seat twice": [passenger("5A", "T-1"), passenger("5A", "T-2")],
            "same passenger twice": [passenger("5A", "T-1"), passenger("5B", "t-1")],
            "missing seat": [passenger("")],
            "no passengers": [],
        }
        for name, data in cases.items():
            with self.subTest(name), self.assertRaises(services.BookingError):
                services.create_booking(self.customer, 101, data)
        self.assert_nothing_created()

    def test_passenger_cannot_be_twice_on_a_flight(self):
        from datetime import date
        existing = services.PassengerData("Arman", "Farhadi", "PAX-000001", date(1998, 4, 12), "5A")
        with self.assertRaises(services.BookingError):
            services.create_booking(self.customer, 101, [existing])

    def test_existing_passenger_is_reused(self):
        self.book(passenger("5A"))
        self.book(passenger("5A"), flight=102)
        self.assertEqual(Passenger.objects.filter(national_id="T-1").count(), 1)

    def test_departed_or_cancelled_flight(self):
        Flight.objects.filter(pk=101).update(status="Cancelled")
        with self.assertRaises(services.BookingError):
            self.book(passenger("5A"))
        Flight.objects.filter(pk=102).update(departure_time="2026-12-01T00:00:00Z")
        with self.assertRaises(services.BookingError):
            self.book(passenger("5A"), flight=102)

    def test_integrity_error_becomes_seat_unavailable(self):
        with self.assertRaises(services.SeatUnavailable):
            with services.locked_transaction():
                Ticket.objects.create(flight_id=101, aircraft_id=1, seat_number="4A")


class PaymentAndCancelTests(BookingBase):
    def test_online_payment(self):
        booking = self.book(passenger("5A"))
        payment = services.pay_online(self.customer, booking.pk)
        booking.refresh_from_db()
        self.assertEqual((booking.status, payment.amount), ("Confirmed", Decimal("250.00")))
        self.assertTrue(payment.online.transaction_ref.startswith("SIM-"))
        with self.assertRaises(services.BookingError):
            services.pay_online(self.customer, booking.pk)

    def test_cannot_pay_another_customers_booking(self):
        booking = self.book(passenger("5A"))
        with self.assertRaises(services.BookingError):
            services.pay_online(Customer.objects.get(pk=1), booking.pk)

    def test_partial_cash_payments(self):
        booking = self.book(passenger("5A"))
        services.record_cash_payment(booking.pk, Decimal("100"), "Agency")
        booking.refresh_from_db()
        self.assertEqual(booking.status, "Pending")
        for bad in (Decimal("150.01"), Decimal("0"), Decimal("-1")):
            with self.assertRaises(services.BookingError):
                services.record_cash_payment(booking.pk, bad, "Agency")
        services.record_cash_payment(booking.pk, Decimal("150"), "Agency")
        booking.refresh_from_db()
        self.assertEqual(booking.status, "Confirmed")
        self.assertEqual(booking.payments.filter(cash__isnull=False).count(), 2)

    def test_cancel_frees_seats_and_keeps_history(self):
        booking = self.book(passenger("5A"))
        services.pay_online(self.customer, booking.pk)
        services.cancel_booking(booking.pk, customer=self.customer)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "Cancelled")
        self.assertFalse(booking.tickets.exists())
        self.assertEqual(Payment.objects.filter(booking=booking).count(), 1)
        self.book(passenger("5A", "T-9"))  # seat is free again
        with self.assertRaises(services.BookingError):
            services.cancel_booking(booking.pk)
        with self.assertRaises(services.BookingError):
            services.pay_online(self.customer, booking.pk)

    def test_cannot_cancel_after_departure(self):
        Flight.objects.filter(pk=101).update(departure_time="2026-12-01T00:00:00Z")
        with self.assertRaises(services.BookingError):
            services.cancel_booking(1)
        self.assertEqual(Ticket.objects.filter(booking_id=1).count(), 4)


class FlightRuleTests(FrozenTimeMixin, TestCase):
    def data(self, **changes):
        flight = Flight.objects.get(pk=101)
        fields = ("flight_number", "departure_airport", "arrival_airport", "departure_time",
                  "arrival_time", "base_price", "status", "aircraft")
        return {**{f: getattr(flight, f) for f in fields}, **changes}

    def test_rules(self):
        flight = Flight.objects.get(pk=101)
        cases = {
            "same airports": self.data(arrival_airport=flight.departure_airport),
            "bad times": self.data(arrival_time=flight.departure_time),
            "route locked": self.data(arrival_airport_id=None,
                                      arrival_airport=Flight.objects.get(pk=105).arrival_airport),
        }
        cases["route locked"].pop("arrival_airport_id")
        for name, data in cases.items():
            with self.subTest(name), self.assertRaises(services.BookingError):
                save_flight(data, flight_id=101)
        with self.assertRaises(services.BookingError):  # aircraft already flying then
            save_flight(self.data(flight_number="IR999"))

    def test_price_change_keeps_old_ticket_prices(self):
        save_flight(self.data(base_price=Decimal("999")), flight_id=101)
        self.assertEqual(Ticket.objects.get(pk=1).price, Decimal("260.00"))

    def test_base_price_upper_limit(self):
        with self.assertRaises(services.BookingError):
            save_flight(self.data(base_price=Decimal("4000000.01")), flight_id=101)


class SearchEdgeTests(FrozenTimeMixin, TestCase):
    def test_last_possible_date_does_not_crash(self):
        from datetime import date
        self.assertEqual(list(services.search_flights(day=date.max)), [])
        self.assertEqual([f.pk for f in services.search_flights(day=date(2027, 1, 10))], [101])
