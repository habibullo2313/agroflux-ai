from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand

from core.models import Farmer
from core.views import import_registry_csv


class Command(BaseCommand):
    help = "Create demo users and import demo farm registry for AgroFlux AI."

    def handle(self, *args, **options):
        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@agroflux.local"},
        )
        admin.is_staff = True
        admin.is_superuser = True
        admin.set_password("Admin12345!")
        admin.save()

        farmer_user, _ = User.objects.get_or_create(
            username="fermer",
            defaults={"email": "fermer@agroflux.local"},
        )
        farmer_user.is_staff = False
        farmer_user.is_superuser = False
        farmer_user.set_password("Fermer12345!")
        farmer_user.save()

        farmer = Farmer.objects.filter(user=farmer_user).first() or Farmer.objects.first()
        if farmer:
            farmer.user = farmer_user
            farmer.save(update_fields=["user"])

        registry_path = Path("demo_data/farm_registry_by_region/all_regions_farm_registry.csv")
        if registry_path.exists():
            upload = SimpleUploadedFile(
                "all_regions_farm_registry.csv",
                registry_path.read_bytes(),
                content_type="text/csv",
            )
            result = import_registry_csv(upload)
            self.stdout.write(
                self.style.SUCCESS(
                    f"Demo registry ready: {result['created_fields']} created, {result['updated_fields']} updated."
                )
            )
        else:
            self.stdout.write(self.style.WARNING("Demo registry file not found. Skipped registry import."))

        self.stdout.write(self.style.SUCCESS("Demo users ready: admin/Admin12345!, fermer/Fermer12345!"))
