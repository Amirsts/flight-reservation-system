from decimal import Decimal

from django import forms

from booking.forms import BootstrapMixin
from core.models import Aircraft, Airport

from .services import FLIGHT_STATUSES


class FlightForm(BootstrapMixin, forms.Form):
    flight_number = forms.RegexField(r"^[A-Za-z0-9]{3,10}$", label="شماره پرواز")
    departure_airport = forms.ModelChoiceField(Airport.objects.order_by("city"), label="مبدأ")
    arrival_airport = forms.ModelChoiceField(Airport.objects.order_by("city"), label="مقصد")
    departure_time = forms.DateTimeField(label="حرکت (UTC)", widget=forms.DateTimeInput(
        attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"))
    arrival_time = forms.DateTimeField(label="رسیدن (UTC)", widget=forms.DateTimeInput(
        attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"))
    base_price = forms.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"), label="قیمت پایه")
    status = forms.ChoiceField(choices=[(s, s) for s in FLIGHT_STATUSES], label="وضعیت")
    aircraft = forms.ModelChoiceField(Aircraft.objects.select_related("airline").order_by("pk"), label="هواپیما")


class CashPaymentForm(BootstrapMixin, forms.Form):
    amount = forms.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"), label="مبلغ")
    agency_name = forms.CharField(max_length=100, label="نام آژانس")
