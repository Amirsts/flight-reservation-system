from django.db import transaction

from core.models import Customer

from .models import CustomerProfile


def customer_for(user):
    if not user.is_authenticated:
        return None
    profile = CustomerProfile.objects.select_related("customer").filter(user=user).first()
    return profile.customer if profile else None


@transaction.atomic
def register_customer(user_form):
    """Always create a new Customer: matching by email would let anyone claim another's bookings."""
    user = user_form.save()
    data = user_form.cleaned_data
    customer = Customer.objects.create(
        first_name=data["first_name"], last_name=data["last_name"],
        email=data["email"], phone=data["phone"])
    CustomerProfile.objects.create(user=user, customer=customer)
    return user


@transaction.atomic
def update_profile(user, customer, data):
    for field in ("first_name", "last_name", "email", "phone"):
        setattr(customer, field, data[field])
    customer.save()
    user.first_name, user.last_name, user.email = data["first_name"], data["last_name"], data["email"]
    user.save(update_fields=["first_name", "last_name", "email"])
