from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from . import services
from .forms import ProfileForm, RegisterForm


def register(request):
    if request.user.is_authenticated:
        return redirect("booking:search")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, services.register_customer(form))
        messages.success(request, "حساب شما ساخته شد.")
        return redirect("booking:search")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    customer = services.customer_for(request.user)
    form = None
    if customer:
        initial = {f: getattr(customer, f) for f in ("first_name", "last_name", "email", "phone")}
        form = ProfileForm(request.POST or None, initial=initial)
        if request.method == "POST" and form.is_valid():
            services.update_profile(request.user, customer, form.cleaned_data)
            messages.success(request, "پروفایل ذخیره شد.")
            return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form, "customer": customer})
