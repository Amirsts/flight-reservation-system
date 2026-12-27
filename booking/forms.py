from django import forms
from django.utils import timezone

from core.models import Airport

from .services import MAX_PASSENGERS, PassengerData

DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "0123456789" * 2)


class BootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs.setdefault("class", css)


class SearchForm(BootstrapMixin, forms.Form):
    origin = forms.ModelChoiceField(Airport.objects.order_by("city", "name"), required=False,
                                    label="مبدأ", empty_label="همه فرودگاه‌ها")
    destination = forms.ModelChoiceField(Airport.objects.order_by("city", "name"), required=False,
                                         label="مقصد", empty_label="همه فرودگاه‌ها")
    day = forms.DateField(required=False, label="تاریخ پرواز (UTC)",
                          widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        data = super().clean()
        if data.get("origin") and data.get("origin") == data.get("destination"):
            raise forms.ValidationError("مبدأ و مقصد باید متفاوت باشند.")
        return data


class PassengerForm(BootstrapMixin, forms.Form):
    first_name = forms.CharField(max_length=50, label="نام")
    last_name = forms.CharField(max_length=50, label="نام خانوادگی")
    national_id = forms.CharField(max_length=20, label="کد ملی / شماره گذرنامه")
    birth_date = forms.DateField(label="تاریخ تولد (میلادی)", widget=forms.DateInput(attrs={"type": "date"}))
    seat_number = forms.ChoiceField(label="صندلی")

    def __init__(self, *args, seat_choices=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["seat_number"].choices = [("", "انتخاب صندلی")] + list(seat_choices)

    def clean_national_id(self):
        value = self.cleaned_data["national_id"].translate(DIGITS).strip().upper()
        if not all(c.isascii() and (c.isalnum() or c == "-") for c in value):
            raise forms.ValidationError("فقط حروف لاتین، رقم و خط تیره مجاز است.")
        return value

    def clean_birth_date(self):
        value = self.cleaned_data["birth_date"]
        if value > timezone.now().date() or value.year < 1900:
            raise forms.ValidationError("تاریخ تولد معتبر نیست.")
        return value


class BasePassengerFormSet(forms.BaseFormSet):
    def passengers(self):
        return [PassengerData(**form.cleaned_data) for form in self.forms if form.cleaned_data]


PassengerFormSet = forms.formset_factory(
    PassengerForm, formset=BasePassengerFormSet, extra=0, min_num=1, validate_min=True,
    max_num=MAX_PASSENGERS, validate_max=True)
