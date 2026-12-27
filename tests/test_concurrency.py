"""Real parallel transactions on separate MySQL connections."""
import threading

from django.db import connection
from django.test import TransactionTestCase

from booking import services
from core.models import Booking, Customer, Payment, Ticket
from core.sample_sql import load_sample_data

from .base import FrozenTimeMixin, passenger


def run_parallel(calls):
    barrier, results = threading.Barrier(len(calls)), []

    def worker(call):
        try:
            barrier.wait(timeout=10)
            call()
            results.append("ok")
        except services.BookingError:
            results.append("rejected")
        except Exception as exc:  # reported by the assertion
            results.append(repr(exc))
        finally:
            connection.close()

    threads = [threading.Thread(target=worker, args=(c,)) for c in calls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    return sorted(results)


class ConcurrencyTests(FrozenTimeMixin, TransactionTestCase):
    def tearDown(self):
        load_sample_data(connection)  # Django does not flush unmanaged tables
        super().tearDown()

    def booking_call(self, seat, national_id):
        customer = Customer.objects.get(pk=11)
        return lambda: services.create_booking(customer, 101, [passenger(seat, national_id)])

    def test_same_seat_only_one_wins(self):
        results = run_parallel([self.booking_call("5A", f"C-{i}") for i in range(8)])
        self.assertEqual(results, ["ok"] + ["rejected"] * 7)
        self.assertEqual(Ticket.objects.filter(flight_id=101, seat_number="5A").count(), 1)
        self.assertEqual(Booking.objects.count(), 15)

    def test_different_seats_all_succeed(self):
        results = run_parallel([self.booking_call(f"{i}A", f"C-{i}") for i in range(5, 11)])
        self.assertEqual(results, ["ok"] * 6)

    def test_same_passenger_different_seats_only_once(self):
        # No unique constraint covers this rule: only the flight row lock protects it.
        results = run_parallel([self.booking_call(f"{i}A", "SAME-1") for i in range(5, 13)])
        self.assertEqual(results, ["ok"] + ["rejected"] * 7)

    def test_double_payment_is_charged_once(self):
        customer = Customer.objects.get(pk=11)
        booking = services.create_booking(customer, 101, [passenger("5A")])
        results = run_parallel([lambda: services.pay_online(customer, booking.pk)] * 4)
        self.assertEqual(results, ["ok"] + ["rejected"] * 3)
        self.assertEqual(Payment.objects.filter(booking=booking).count(), 1)
