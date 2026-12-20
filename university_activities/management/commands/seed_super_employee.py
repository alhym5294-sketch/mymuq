import os

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction

from university_activities.models import UniversityUser as User


class Command(BaseCommand):
    help = "Seed a single super employee (if none exists)"

    def handle(self, *args, **options):
        existing = User.objects.filter(role="super_employee").first()
        if existing:
            self.stdout.write(
                self.style.WARNING(
                    "Super employee already exists: %s" % existing.username
                )
            )
            return

        username = os.getenv("SUPER_EMPLOYEE_USERNAME")
        email = os.getenv("SUPER_EMPLOYEE_EMAIL")
        full_name = os.getenv("SUPER_EMPLOYEE_FULL_NAME", "المسؤول الرئيسي")
        password = os.getenv("SUPER_EMPLOYEE_PASSWORD")

        # Validate required environment variables
        if not all([username, email, full_name, password]):
            self.stdout.write(
                self.style.ERROR(
                    "Missing required environment variables: "
                    "SUPER_EMPLOYEE_USERNAME, SUPER_EMPLOYEE_EMAIL, "
                    "SUPER_EMPLOYEE_FULL_NAME, SUPER_EMPLOYEE_PASSWORD"
                )
            )
            return

        with transaction.atomic():
            user = User.objects.create(
                full_name=full_name,
                username=username,
                email=email,
                password_hash=make_password(password),
                role="super_employee",
            )

        self.stdout.write(
            self.style.SUCCESS("Super employee created: %s" % user.username)
        )
