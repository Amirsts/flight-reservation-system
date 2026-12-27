from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from booking import services as booking_services
from booking.views import ticket_context
from core.models import Booking, Flight

from . import services
from .decorators import staff_required
from .forms import CashPaymentForm, FlightForm


@staff_required
def flights(request):
    items = Flight.objects.select_related("departure_airport", "arrival_airport", "aircraft").order_by(
        "departure_time")
    return render(request, "staffarea/flights.html",
                  {"page": Paginator(items, 25).get_page(request.GET.get("page"))})


@staff_required
def flight_form(request, pk=None):
    flight = get_object_or_404(Flight, pk=pk) if pk else None
    initial = {name: getattr(flight, name) for name in FlightForm.base_fields} if flight else {"status": "Scheduled"}
    form = FlightForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            services.save_flight(form.cleaned_data, flight_id=pk)
        except booking_services.BookingError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "پرواز ذخیره شد.")
            return redirect("staff:flights")
    return render(request, "staffarea/flight_form.html", {"form": form, "flight": flight})


@staff_required
def bookings(request):
    items = Booking.objects.select_related("customer")
    status = request.GET.get("status", "")
    if status:
        items = items.filter(status=status)
    page = Paginator(booking_services.bookings_with_totals(items), 25).get_page(request.GET.get("page"))
    return render(request, "staffarea/bookings.html", {
        "page": page, "status": status,
        "statuses": [Booking.PENDING, Booking.CONFIRMED, Booking.CANCELLED]})


@staff_required
def booking_detail(request, pk):
    booking = get_object_or_404(Booking.objects.select_related("customer"), pk=pk)
    context = ticket_context(booking)
    form = CashPaymentForm(request.POST or None, initial={"amount": context["due"]})
    if request.method == "POST" and form.is_valid():
        try:
            booking_services.record_cash_payment(pk, **form.cleaned_data)
        except booking_services.BookingError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "پرداخت حضوری ثبت شد.")
            return redirect("staff:booking", pk=pk)
    return render(request, "staffarea/booking_detail.html", {**context, "form": form})


@staff_required
@require_POST
def cancel(request, pk):
    try:
        booking_services.cancel_booking(pk)
        messages.success(request, "رزرو لغو شد.")
    except booking_services.BookingError as exc:
        messages.error(request, str(exc))
    return redirect("staff:booking", pk=pk)
