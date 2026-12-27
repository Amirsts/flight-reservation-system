"""Business rules for search, seat maps, booking, payment and cancellation."""
import re
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, time, timezone as dt_timezone
from decimal import Decimal

from django.db import IntegrityError, OperationalError, transaction
from django.db.models import Count, Sum
from django.utils import timezone

from core.models import Booking, CashPayment, Flight, OnlinePayment, Passenger, Payment, Seat, Ticket

CLASS_MULTIPLIERS = {"Economy": Decimal("1"), "Business": Decimal("1.8"), "First": Decimal("2.5")}
CLASS_ORDER = ["First", "Business", "Economy"]
BOOKABLE_STATUSES = ("Scheduled", "Delayed")
MAX_PASSENGERS = 9
ONLINE_GATEWAY = "SimulatedGateway"
RETRYABLE_MYSQL_ERRORS = (1205, 1213)  # lock wait timeout, deadlock


class BookingError(Exception):
    """A rule was broken; the message is safe to show to the user."""


class SeatUnavailable(BookingError):
    pass


@dataclass(frozen=True)
class PassengerData:
    first_name: str
    last_name: str
    national_id: str
    birth_date: date
    seat_number: str


@contextmanager
def locked_transaction():
    """transaction.atomic that turns database lock/uniqueness failures into BookingError."""
    try:
        with transaction.atomic():
            yield
    except IntegrityError as exc:
        if "uq_ticket_flight_seat" in str(exc):
            raise SeatUnavailable("این صندلی همین حالا توسط شخص دیگری رزرو شد.") from exc
        raise BookingError("ثبت اطلاعات به‌دلیل ناسازگاری داده انجام نشد.") from exc
    except OperationalError as exc:
        if exc.args and exc.args[0] in RETRYABLE_MYSQL_ERRORS:
            raise BookingError("سامانه مشغول است؛ لطفاً دوباره تلاش کنید.") from exc
        raise


def seat_price(flight, seat_class):
    if seat_class not in CLASS_MULTIPLIERS or flight.base_price is None:
        raise BookingError("قیمت این صندلی قابل محاسبه نیست.")
    return (flight.base_price * CLASS_MULTIPLIERS[seat_class]).quantize(Decimal("0.01"))


def has_departed(flight):
    return flight.departure_time is None or flight.departure_time <= timezone.now()


def is_bookable(flight):
    return (
        flight.status in BOOKABLE_STATUSES
        and not has_departed(flight)
        and flight.aircraft_id is not None
        and flight.base_price is not None
    )


def search_flights(origin=None, destination=None, day=None):
    flights = Flight.objects.filter(
        status__in=BOOKABLE_STATUSES, departure_time__gt=timezone.now(),
        aircraft__isnull=False, base_price__isnull=False,
    )
    if origin:
        flights = flights.filter(departure_airport=origin)
    if destination:
        flights = flights.filter(arrival_airport=destination)
    if day:
        start = datetime.combine(day, time.min, tzinfo=dt_timezone.utc)
        flights = flights.filter(departure_time__gte=start,
                                 departure_time__lte=datetime.combine(day, time.max, tzinfo=dt_timezone.utc))
    return flights.select_related(
        "departure_airport", "arrival_airport", "aircraft__airline"
    ).order_by("departure_time")


def _seat_sort_key(seat_number):
    match = re.match(r"(\d+)(.*)", seat_number)
    return (int(match[1]), match[2]) if match else (0, seat_number)


def seat_map(flight):
    """[{name, price, free, rows: [(row, [{number, taken}])]}] ordered First → Economy."""
    taken = set(Ticket.objects.filter(flight=flight).values_list("seat_number", flat=True))
    seats = sorted(Seat.objects.filter(aircraft_id=flight.aircraft_id),
                   key=lambda s: _seat_sort_key(s.seat_number))
    sections = []
    for name in CLASS_ORDER:
        rows, free = {}, 0
        for seat in seats:
            if seat.seat_class != name:
                continue
            is_taken = seat.seat_number in taken
            free += not is_taken
            rows.setdefault(_seat_sort_key(seat.seat_number)[0], []).append(
                {"number": seat.seat_number, "taken": is_taken})
        if rows:
            sections.append({"name": name, "price": seat_price(flight, name),
                             "free": free, "rows": list(rows.items())})
    return sections


def _get_or_create_passenger(data):
    # Reuse only on an exact identity match; never overwrite another passenger's row.
    identity = {
        "national_id": data.national_id, "first_name": data.first_name,
        "last_name": data.last_name, "birth_date": data.birth_date,
    }
    return Passenger.objects.filter(**identity).order_by("pk").first() or Passenger.objects.create(**identity)


def create_booking(customer, flight_id, passengers):
    """Create a Pending booking with one ticket per passenger, all or nothing."""
    passengers = list(passengers)
    if not 1 <= len(passengers) <= MAX_PASSENGERS:
        raise BookingError(f"تعداد مسافران باید بین ۱ تا {MAX_PASSENGERS} باشد.")
    # Ticket's nullable columns would bypass the composite FKs, so require every value here.
    if any(not all([p.first_name, p.last_name, p.national_id, p.birth_date, p.seat_number]) for p in passengers):
        raise BookingError("اطلاعات همه مسافران و صندلی آن‌ها الزامی است.")
    seat_numbers = [p.seat_number for p in passengers]
    national_ids = [p.national_id.upper() for p in passengers]
    if len(set(seat_numbers)) != len(seat_numbers):
        raise BookingError("یک صندلی برای بیش از یک مسافر انتخاب شده است.")
    if len(set(national_ids)) != len(national_ids):
        raise BookingError("یک مسافر دو بار وارد شده است.")

    with locked_transaction():
        # Locking the flight row serializes all bookings of this flight.
        flight = Flight.objects.select_for_update().filter(pk=flight_id).first()
        if flight is None or not is_bookable(flight):
            raise BookingError("این پرواز قابل رزرو نیست.")
        seats = {
            s.seat_number: s
            for s in Seat.objects.filter(aircraft_id=flight.aircraft_id, seat_number__in=seat_numbers)
        }
        if set(seat_numbers) - seats.keys():
            raise BookingError("صندلی انتخاب‌شده در این هواپیما وجود ندارد.")
        taken = Ticket.objects.filter(flight=flight, seat_number__in=seat_numbers)
        if taken.exists():
            numbers = "، ".join(taken.values_list("seat_number", flat=True))
            raise SeatUnavailable(f"صندلی {numbers} قبلاً رزرو شده است.")
        if Ticket.objects.filter(flight=flight, passenger__national_id__in=national_ids).exists():
            raise BookingError("یکی از مسافران قبلاً برای این پرواز بلیت دارد.")

        booking = Booking.objects.create(
            customer=customer, status=Booking.PENDING, booking_date=timezone.now().replace(microsecond=0))
        for data in passengers:
            Ticket.objects.create(
                booking=booking, passenger=_get_or_create_passenger(data), flight=flight,
                aircraft_id=flight.aircraft_id, seat_number=data.seat_number,
                price=seat_price(flight, seats[data.seat_number].seat_class),
            )
    return booking


def booking_totals(booking):
    total = booking.tickets.aggregate(v=Sum("price"))["v"] or Decimal("0.00")
    paid = booking.payments.aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
    due = Decimal("0.00") if booking.status == Booking.CANCELLED else max(total - paid, Decimal("0.00"))
    return {"total": total, "paid": paid, "due": due}


def _lock_booking(booking_id, customer=None):
    bookings = Booking.objects.select_for_update().filter(pk=booking_id)
    if customer is not None:
        bookings = bookings.filter(customer=customer)
    booking = bookings.first()
    if booking is None:
        raise BookingError("رزرو پیدا نشد.")
    return booking


def _locked_flights(booking):
    ids = booking.tickets.values_list("flight_id", flat=True)
    return list(Flight.objects.select_for_update().filter(pk__in=list(ids)).order_by("pk"))


def _prepare_payment(booking):
    if booking.status == Booking.CANCELLED:
        raise BookingError("این رزرو لغو شده است.")
    flights = _locked_flights(booking)
    if not flights:
        raise BookingError("این رزرو بلیتی ندارد.")
    if any(f.status == "Cancelled" or has_departed(f) for f in flights):
        raise BookingError("پرواز این رزرو لغو شده یا انجام شده است.")
    totals = booking_totals(booking)
    if totals["due"] <= 0:
        raise BookingError("این رزرو بدهی ندارد.")
    return totals["due"]


def _add_payment(booking, amount, due):
    payment = Payment.objects.create(
        booking=booking, amount=amount, payment_date=timezone.now().replace(microsecond=0))
    if amount == due:
        booking.status = Booking.CONFIRMED
        booking.save(update_fields=["status"])
    return payment


def pay_online(customer, booking_id):
    """Simulated gateway: always succeeds and pays the whole balance."""
    with locked_transaction():
        booking = _lock_booking(booking_id, customer)
        due = _prepare_payment(booking)
        payment = _add_payment(booking, due, due)
        OnlinePayment.objects.create(
            payment=payment, gateway_name=ONLINE_GATEWAY,
            transaction_ref=f"SIM-{uuid.uuid4().hex[:20].upper()}")
    return payment


def record_cash_payment(booking_id, amount, agency_name):
    agency_name = (agency_name or "").strip()
    with locked_transaction():
        booking = _lock_booking(booking_id)
        due = _prepare_payment(booking)
        if not agency_name:
            raise BookingError("نام آژانس الزامی است.")
        if amount is None or not Decimal("0") < amount <= due:
            raise BookingError(f"مبلغ باید بیشتر از صفر و حداکثر {due} باشد.")
        payment = _add_payment(booking, amount, due)
        CashPayment.objects.create(
            payment=payment, agency_name=agency_name[:100],
            receipt_number=f"CASH-{timezone.now().year}-{uuid.uuid4().hex[:12].upper()}")
    return payment


def cancel_booking(booking_id, customer=None):
    """Delete the tickets (frees the seats); keep the Booking and its Payments."""
    with locked_transaction():
        booking = _lock_booking(booking_id, customer)
        if booking.status == Booking.CANCELLED:
            raise BookingError("این رزرو قبلاً لغو شده است.")
        if any(f.status != "Cancelled" and has_departed(f) for f in _locked_flights(booking)):
            raise BookingError("پس از زمان حرکت، لغو رزرو ممکن نیست.")
        booking.tickets.all().delete()
        booking.status = Booking.CANCELLED
        booking.save(update_fields=["status"])
    return booking


def bookings_with_totals(bookings):
    """Attach ticket_count to a Booking queryset for list pages."""
    return bookings.annotate(ticket_count=Count("tickets")).order_by("-booking_date", "-pk")
