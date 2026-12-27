"""ORM versions of the report queries Q1–Q15.

Relational algebra uses set semantics, so every result is DISTINCT.
Each function returns a list of tuples.
"""
from django.db.models import Exists, F, OuterRef, Q

from core.models import (Aircraft, CashPayment, Customer, Flight, OnlinePayment, Passenger, Seat,
                         Ticket)

DESTINATION_CITY_Q1 = "Tehran"  # the report says 'تهران'; the data is in English


def _rows(queryset, *fields):
    return list(queryset.values_list(*fields).distinct().order_by(*fields))


def _tickets():
    """Ticket ⋈ Flight on the composite key (FlightID, AircraftID)."""
    return Ticket.objects.filter(aircraft_id=F("flight__aircraft_id"))


def q1():
    return _rows(
        _tickets().filter(flight__arrival_airport__city=DESTINATION_CITY_Q1, booking__customer__isnull=False),
        "booking__customer_id", "booking__customer__first_name", "booking__customer__last_name",
        "booking__customer__email", "booking__booking_date", "flight__flight_number")


def q2():
    origin, destination = "flight__departure_airport__country", "flight__arrival_airport__country"
    international = Q(**{f"{origin}__lt": F(destination)}) | Q(**{f"{origin}__gt": F(destination)})
    return _rows(
        _tickets().filter(international, passenger__isnull=False, flight__aircraft__airline__isnull=False),
        "passenger_id", "passenger__first_name", "passenger__last_name", "flight__flight_number",
        "flight__aircraft__airline__name", "flight__departure_airport__city", "flight__arrival_airport__city")


def q3(airline_code, origin_city):
    return _rows(
        Flight.objects.filter(aircraft__airline__code=airline_code, departure_airport__city=origin_city),
        "id", "flight_number", "departure_time", "arrival_time", "aircraft__model",
        "aircraft__airline__name", "departure_airport__city")


def q4():
    return _rows(
        OnlinePayment.objects.filter(payment__booking__customer__isnull=False),
        "payment__booking__customer_id", "payment__booking__customer__first_name",
        "payment__booking__customer__last_name", "payment__booking_id", "payment__booking__booking_date",
        "payment_id", "payment__amount", "payment__payment_date", "gateway_name", "transaction_ref")


def q5():
    ticket = "payment__booking__tickets"
    return _rows(
        CashPayment.objects.filter(**{f"{ticket}__passenger__isnull": False}),
        f"{ticket}__passenger_id", f"{ticket}__passenger__first_name", f"{ticket}__passenger__last_name",
        f"{ticket}__id", "payment__booking_id", "payment__booking__booking_date", "payment__amount",
        "payment__payment_date", "receipt_number", "agency_name")


def _online_customers():
    return OnlinePayment.objects.filter(payment__booking__customer__isnull=False).values(
        "payment__booking__customer_id")


def _cash_customers():
    return CashPayment.objects.filter(payment__booking__customer__isnull=False).values(
        "payment__booking__customer_id")


def q6():
    return _rows(Customer.objects.filter(pk__in=_online_customers()).exclude(pk__in=_cash_customers()),
                 "id", "first_name", "last_name")


def q7():
    return _rows(
        Flight.objects.filter(aircraft__flights__id__gt=F("id"), aircraft__airline__isnull=False),
        "flight_number", "aircraft__flights__flight_number", "aircraft__model", "aircraft__airline__name")


def q8():
    back = "departure_airport__arriving_flights"  # flights landing where this one took off
    return _rows(
        Flight.objects.filter(**{
            f"{back}__departure_airport_id": F("arrival_airport_id"),
            f"{back}__id__gt": F("id"),
            "arrival_airport__isnull": False,
        }),
        "flight_number", f"{back}__flight_number", "departure_airport__city", "arrival_airport__city")


def q9():
    ticketed = Ticket.objects.filter(booking__customer__isnull=False).values("booking__customer_id")
    return _rows(Customer.objects.exclude(pk__in=ticketed), "id", "first_name", "last_name")


def q10():
    business = Seat.objects.filter(seat_class="Business").values("aircraft_id")
    return _rows(Flight.objects.filter(aircraft_id__in=business),
                 "id", "flight_number", "departure_time", "arrival_time",
                 "aircraft__model", "aircraft__capacity")


def q11():
    business_seat = Seat.objects.filter(
        aircraft_id=OuterRef("aircraft_id"), seat_number=OuterRef("seat_number"), seat_class="Business")
    return _rows(
        _tickets().filter(Exists(business_seat), price__gt=F("flight__base_price"), passenger__isnull=False),
        "passenger_id", "passenger__first_name", "passenger__last_name", "flight__flight_number",
        "seat_number", "price", "flight__base_price")


def target_flights(airline_code):
    return Flight.objects.filter(aircraft__airline__code=airline_code)


def q12(airline_code):
    """Division: no target flight exists for which the passenger lacks a ticket."""
    has_ticket = Ticket.objects.filter(passenger_id=OuterRef(OuterRef("pk")), flight_id=OuterRef("pk"))
    missing = target_flights(airline_code).filter(~Exists(has_ticket))
    any_flight = Ticket.objects.filter(passenger_id=OuterRef("pk"), flight__isnull=False)
    return _rows(Passenger.objects.filter(Exists(any_flight), ~Exists(missing)),
                 "id", "first_name", "last_name")


def q13(country):
    aircraft = Flight.objects.filter(
        arrival_airport__country=country, aircraft__isnull=False).values("aircraft_id")
    return _rows(Aircraft.objects.filter(pk__in=aircraft, airline__isnull=False),
                 "airline__name", "airline__code", "model", "capacity")


def q14():
    return _rows(Customer.objects.filter(Q(pk__in=_online_customers()) | Q(pk__in=_cash_customers())),
                 "id", "first_name", "last_name")


def q15(country):
    online = OnlinePayment.objects.filter(payment__booking_id=OuterRef("booking_id"))
    return _rows(
        _tickets().filter(Exists(online), flight__arrival_airport__country=country,
                          passenger__isnull=False, booking__isnull=False),
        "passenger_id", "passenger__first_name", "passenger__last_name", "booking_id")


