from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from booking.forms import DIGITS, BootstrapMixin


class CustomerFields(forms.Form):
    first_name = forms.CharField(max_length=50, label="نام")
    last_name = forms.CharField(max_length=50, label="نام خانوادگی")
    email = forms.EmailField(max_length=100, label="ایمیل")
    phone = forms.RegexField(r"^\+?[0-9]{8,15}$", max_length=20, label="تلفن",
                             error_messages={"invalid": "شماره را با ۸ تا ۱۵ رقم وارد کنید."})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.data and "phone" in self.fields:
            self.data = self.data.copy()
            key = self.add_prefix("phone")
            self.data[key] = self.data.get(key, "").translate(DIGITS).replace(" ", "")


class RegisterForm(BootstrapMixin, CustomerFields, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ("username", "first_name", "last_name", "email")


class ProfileForm(BootstrapMixin, CustomerFields):
    pass


class LoginForm(BootstrapMixin, AuthenticationForm):
    pass
