from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.services import customer_for
from core.models import Booking, Flight

from . import services
from .forms import PassengerFormSet, SearchForm


def _flight_or_404(pk):
    return get_object_or_404(
        Flight.objects.select_related("departure_airport", "arrival_airport", "aircraft__airline"), pk=pk)


def search(request):
    form = SearchForm(request.GET or None)
    if not form.is_bound:
        flights = services.search_flights()
    elif form.is_valid():
        flights = services.search_flights(**form.cleaned_data)
    else:
        flights = []
    return render(request, "booking/search.html", {"form": form, "flights": flights})


def flight_detail(request, pk):
    flight = _flight_or_404(pk)
    bookable = services.is_bookable(flight)
    return render(request, "booking/flight_detail.html", {
        "flight": flight, "bookable": bookable,
        "sections": services.seat_map(flight) if bookable else [],
    })


@login_required
def book(request, pk):
    flight = _flight_or_404(pk)
    customer = customer_for(request.user)
    if customer is None:
        messages.error(request, "این حساب به مشتری متصل نیست. با حساب مشتری وارد شوید.")
        return redirect("booking:flight", pk=pk)
    if not services.is_bookable(flight):
        messages.error(request, "این پرواز قابل رزرو نیست.")
        return redirect("booking:flight", pk=pk)

    sections = services.seat_map(flight)
    choices = [(s["number"], f'{s["number"]} - {section["name"]} - {section["price"]}')
               for section in sections for _, row in section["rows"] for s in row if not s["taken"]]
    formset = PassengerFormSet(request.POST or None, prefix="p", form_kwargs={"seat_choices": choices})
    if request.method == "POST" and formset.is_valid():
        try:
            booking = services.create_booking(customer, flight.pk, formset.passengers())
        except services.BookingError as exc:
            messages.error(request, str(exc))
            sections = services.seat_map(flight)
        else:
            messages.success(request, "رزرو ثبت شد. برای قطعی شدن، پرداخت را انجام دهید.")
            return redirect("booking:detail", pk=booking.pk)
    return render(request, "booking/book.html", {"flight": flight, "formset": formset, "sections": sections})


def _own_booking_or_404(request, pk):
    customer = customer_for(request.user)
    return get_object_or_404(Booking, pk=pk, customer=customer, customer__isnull=False), customer


def ticket_context(booking):
    return {
        "booking": booking,
        "tickets": booking.tickets.select_related(
            "passenger", "flight__departure_airport", "flight__arrival_airport", "flight__aircraft__airline"
        ).order_by("flight__departure_time", "pk"),
        "payments": booking.payments.select_related("online", "cash").order_by("payment_date", "pk"),
        **services.booking_totals(booking),
    }


@login_required
def my_bookings(request):
    customer = customer_for(request.user)
    bookings = services.bookings_with_totals(customer.bookings.all()) if customer else []
    return render(request, "booking/my_bookings.html", {"bookings": bookings})


@login_required
def booking_detail(request, pk):
    booking, _ = _own_booking_or_404(request, pk)
    return render(request, "booking/booking_detail.html", ticket_context(booking))


@login_required
@require_POST
def pay(request, pk):
    booking, customer = _own_booking_or_404(request, pk)
    try:
        services.pay_online(customer, booking.pk)
        messages.success(request, "پرداخت آنلاین (شبیه‌سازی‌شده) انجام شد.")
    except services.BookingError as exc:
        messages.error(request, str(exc))
    return redirect("booking:detail", pk=pk)


@login_required
@require_POST
def cancel(request, pk):
    booking, customer = _own_booking_or_404(request, pk)
    try:
        services.cancel_booking(booking.pk, customer=customer)
        messages.success(request, "رزرو لغو شد و صندلی‌ها آزاد شدند.")
    except services.BookingError as exc:
        messages.error(request, str(exc))
    return redirect("booking:detail", pk=pk)
