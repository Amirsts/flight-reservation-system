from decimal import Decimal

from booking.services import BookingError, has_departed, locked_transaction
from core.models import Aircraft, Flight

FLIGHT_STATUSES = ["Scheduled", "Delayed", "Departed", "Cancelled"]
# Keeps 9 First-class tickets (x2.5) within the DECIMAL(10,2) price columns.
MAX_BASE_PRICE = Decimal("4000000")


def save_flight(data, flight_id=None):
    """Create or update a flight, enforcing rules the schema cannot express."""
    if data["departure_airport"] == data["arrival_airport"]:
        raise BookingError("فرودگاه مبدأ و مقصد باید متفاوت باشند.")
    if data["arrival_time"] <= data["departure_time"]:
        raise BookingError("زمان رسیدن باید بعد از زمان حرکت باشد.")
    if data["base_price"] <= 0:
        raise BookingError("قیمت پایه باید بیشتر از صفر باشد.")

    if data["base_price"] > MAX_BASE_PRICE:
        raise BookingError(f"قیمت پایه نمی‌تواند بیشتر از {MAX_BASE_PRICE} دلار باشد.")

    with locked_transaction():
        flight = Flight.objects.select_for_update().get(pk=flight_id) if flight_id else Flight()
        if flight_id is None and has_departed(Flight(departure_time=data["departure_time"])):
            raise BookingError("زمان حرکت پرواز جدید باید در آینده باشد.")
        if flight_id and flight.tickets.exists():
            locked = ("aircraft", "departure_airport", "arrival_airport")
            if any(getattr(flight, f"{name}_id") != data[name].pk for name in locked):
                raise BookingError("این پرواز بلیت دارد؛ هواپیما و مسیر آن قابل تغییر نیست.")
        Aircraft.objects.select_for_update().get(pk=data["aircraft"].pk)
        overlap = Flight.objects.filter(
            aircraft=data["aircraft"], departure_time__lt=data["arrival_time"],
            arrival_time__gt=data["departure_time"],
        ).exclude(status="Cancelled").exclude(pk=flight_id)
        if data["status"] != "Cancelled" and overlap.exists():
            raise BookingError(f"هواپیما در این بازه پرواز دیگری دارد ({overlap.first()}).")
        for name, value in data.items():
            setattr(flight, name, value)
        flight.save()
    return flight
