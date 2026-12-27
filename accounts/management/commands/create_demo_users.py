import os
from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import CustomerProfile
from core.models import Customer


class Command(BaseCommand):
    help = "Create demo users: 'demo_staff' (staff) and 'demo_customer' (linked to an existing Customer)."

    def add_arguments(self, parser):
        parser.add_argument("--customer-id", type=int, default=1)

    def password(self, variable, username):
        value = os.environ.get(variable) or getpass(f"Password for {username}: ")
        try:
            validate_password(value)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages))
        return value

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        customer = Customer.objects.filter(pk=options["customer_id"]).first()
        if customer is None:
            raise CommandError("Customer not found.")
        for username, variable, is_staff in (
            ("demo_staff", "DEMO_STAFF_PASSWORD", True),
            ("demo_customer", "DEMO_CUSTOMER_PASSWORD", False),
        ):
            if User.objects.filter(username=username).exists():
                self.stdout.write(f"{username} already exists, skipped.")
                continue
            if not is_staff and CustomerProfile.objects.filter(customer=customer).exists():
                raise CommandError("That customer is already linked to another user.")
            user = User.objects.create_user(username, password=self.password(variable, username), is_staff=is_staff)
            if not is_staff:
                CustomerProfile.objects.create(user=user, customer=customer)
            self.stdout.write(self.style.SUCCESS(f"Created {username}"))
