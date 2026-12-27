"""Models for the 12 existing tables (managed=False: Django never alters them).

Started from `inspectdb`, then corrected by hand. Ticket has two composite
foreign keys that Django cannot express:
    (FlightID, AircraftID)   -> Flight
    (AircraftID, SeatNumber) -> Seat
so Ticket maps FlightID and AircraftID to Flight and Aircraft, keeps SeatNumber
as a plain column, and booking.services enforces the combinations.
"""
from django.db import models


def fk(to, column, related_name, **kwargs):
    return models.ForeignKey(
        to, models.DO_NOTHING, db_column=column, related_name=related_name,
        blank=True, null=True, **kwargs,
    )


class Airline(models.Model):
    id = models.AutoField(db_column="AirlineID", primary_key=True)
    name = models.CharField(db_column="Name", max_length=100)
    code = models.CharField(db_column="Code", max_length=5, unique=True, blank=True, null=True)
    country = models.CharField(db_column="Country", max_length=50, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "Airline"

    def __str__(self):
        return f"{self.name} ({self.code})"


class Airport(models.Model):
    id = models.AutoField(db_column="AirportID", primary_key=True)
    name = models.CharField(db_column="Name", max_length=100)
    city = models.CharField(db_column="City", max_length=50, blank=True, null=True)
    country = models.CharField(db_column="Country", max_length=50, blank=True, null=True)
    iata_code = models.CharField(db_column="IATACode", max_length=3, unique=True, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "Airport"

    def __str__(self):
        return f"{self.city} - {self.name} ({self.iata_code})"


class Customer(models.Model):
    id = models.AutoField(db_column="CustomerID", primary_key=True)
    first_name = models.CharField(db_column="FirstName", max_length=50)
    last_name = models.CharField(db_column="LastName", max_length=50)
    email = models.CharField(db_column="Email", max_length=100, blank=True, null=True)
    phone = models.CharField(db_column="Phone", max_length=20, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "Customer"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Passenger(models.Model):
    id = models.AutoField(db_column="PassengerID", primary_key=True)
    first_name = models.CharField(db_column="FirstName", max_length=50)
    last_name = models.CharField(db_column="LastName", max_length=50)
    national_id = models.CharField(db_column="NationalID", max_length=20, blank=True, null=True)
    birth_date = models.DateField(db_column="BirthDate", blank=True, null=True)

    class Meta:
        managed = False
        db_table = "Passenger"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Aircraft(models.Model):
    id = models.AutoField(db_column="AircraftID", primary_key=True)
    model = models.CharField(db_column="Model", max_length=50, blank=True, null=True)
    capacity = models.IntegerField(db_column="Capacity", blank=True, null=True)
    airline = fk(Airline, "AirlineID", "aircraft")

    class Meta:
        managed = False
        db_table = "Aircraft"

    def __str__(self):
        airline = self.airline.name if self.airline else "-"
        return f"{self.model} #{self.id} ({airline})"


class Seat(models.Model):
    pk = models.CompositePrimaryKey("aircraft_id", "seat_number")
    aircraft = models.ForeignKey(Aircraft, models.DO_NOTHING, db_column="AircraftID", related_name="seats")
    seat_number = models.CharField(db_column="SeatNumber", max_length=5)
    seat_class = models.CharField(db_column="Class", max_length=20, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "Seat"


class Flight(models.Model):
    id = models.AutoField(db_column="FlightID", primary_key=True)
    flight_number = models.CharField(db_column="FlightNumber", max_length=10, blank=True, null=True)
    departure_time = models.DateTimeField(db_column="DepartureTime", blank=True, null=True)
    arrival_time = models.DateTimeField(db_column="ArrivalTime", blank=True, null=True)
    base_price = models.DecimalField(db_column="BasePrice", max_digits=10, decimal_places=2, blank=True, null=True)
    status = models.CharField(db_column="Status", max_length=20, blank=True, null=True)
    aircraft = fk(Aircraft, "AircraftID", "flights")
    departure_airport = fk(Airport, "DepartureAirportID", "departing_flights")
    arrival_airport = fk(Airport, "ArrivalAirportID", "arriving_flights")

    class Meta:
        managed = False
        db_table = "Flight"

    def __str__(self):
        return self.flight_number or f"Flight {self.id}"


class Booking(models.Model):
    PENDING = "Pending"
    CONFIRMED = "Confirmed"
    CANCELLED = "Cancelled"

    id = models.AutoField(db_column="BookingID", primary_key=True)
    booking_date = models.DateTimeField(db_column="BookingDate", blank=True, null=True)
    status = models.CharField(db_column="Status", max_length=20, blank=True, null=True)
    customer = fk(Customer, "CustomerID", "bookings")

    class Meta:
        managed = False
        db_table = "Booking"


class Payment(models.Model):
    id = models.AutoField(db_column="PaymentID", primary_key=True)
    amount = models.DecimalField(db_column="Amount", max_digits=10, decimal_places=2, blank=True, null=True)
    payment_date = models.DateTimeField(db_column="PaymentDate", blank=True, null=True)
    booking = fk(Booking, "BookingID", "payments")

    class Meta:
        managed = False
        db_table = "Payment"


class OnlinePayment(models.Model):
    payment = models.OneToOneField(Payment, models.DO_NOTHING, db_column="PaymentID",
                                   primary_key=True, related_name="online")
    gateway_name = models.CharField(db_column="GatewayName", max_length=50, blank=True, null=True)
    transaction_ref = models.CharField(db_column="TransactionRef", max_length=50, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "OnlinePayment"


class CashPayment(models.Model):
    payment = models.OneToOneField(Payment, models.DO_NOTHING, db_column="PaymentID",
                                   primary_key=True, related_name="cash")
    receipt_number = models.CharField(db_column="ReceiptNumber", max_length=30, blank=True, null=True)
    agency_name = models.CharField(db_column="AgencyName", max_length=100, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "CashPayment"


class Ticket(models.Model):
    id = models.AutoField(db_column="TicketID", primary_key=True)
    price = models.DecimalField(db_column="Price", max_digits=10, decimal_places=2, blank=True, null=True)
    booking = fk(Booking, "BookingID", "tickets")
    passenger = fk(Passenger, "PassengerID", "tickets")
    flight = fk(Flight, "FlightID", "tickets")
    aircraft = fk(Aircraft, "AircraftID", "tickets")
    seat_number = models.CharField(db_column="SeatNumber", max_length=5, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "Ticket"
        unique_together = (("flight", "seat_number"),)
