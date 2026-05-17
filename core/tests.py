from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from .models import Farmer, Field
from .solver import optimize_fertilizer


class SolverTests(TestCase):
    def test_red_zone_needs_more_fertilizer_than_green_zone(self):
        red_zone = optimize_fertilizer(0.4, 0.2, 850000, 12000, "cotton")
        green_zone = optimize_fertilizer(0.7, 0.1, 850000, 12000, "cotton")

        self.assertEqual(red_zone["status"], "Muvaffaqiyatli")
        self.assertGreater(
            red_zone["optimal_sepish_miqdori_kg_ga"],
            green_zone["optimal_sepish_miqdori_kg_ga"],
        )


class DashboardTests(TestCase):
    def setUp(self):
        self.farmer = Farmer.objects.create(
            user=User.objects.create_user("farmer-test", password="pass12345"),
            full_name="Aliyev Jahongir",
            farm_name="Baraka Agro",
            phone="+998901234567",
            region="Samarqand",
            district="Pastdarg'om",
        )
        self.field = Field.objects.create(
            farmer=self.farmer,
            name="12-kontur",
            area_hectare=18.5,
            crop_type="cotton",
            soil_type="loam",
            irrigation_type="drip",
        )

    def test_dashboard_opens(self):
        self.client.force_login(self.farmer.user)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "AgroFlux AI")

    def test_map_opens_for_logged_in_farmer(self):
        self.client.force_login(self.farmer.user)
        response = self.client.get(reverse("map"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Xarita bo'ylab suring")

    def test_science_page_opens_for_logged_in_farmer(self):
        self.client.force_login(self.farmer.user)
        response = self.client.get(reverse("science"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mitscherlich-Baule")

    def test_map_data_api_opens_for_logged_in_farmer(self):
        self.client.force_login(self.farmer.user)
        response = self.client.get(reverse("map_data"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("fields", response.json())

    def test_spatial_optimizer_opens_for_logged_in_farmer(self):
        self.client.force_login(self.farmer.user)
        response = self.client.get(reverse("spatial_optimizer"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Spatial")

    def test_django_spatial_api_returns_grid(self):
        self.client.force_login(self.farmer.user)
        response = self.client.post(
            reverse("django_spatial_optimize"),
            data={
                "nir_band": [[0.4, 0.44], [0.7, 0.72]],
                "red_band": [[0.2, 0.18], [0.1, 0.1]],
                "soil_type": "loamy",
                "crop_variety": "cotton",
                "p_crop": 850000,
                "c_n": 12000,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("optimal_fertilizer_grid", response.json())

    def test_calculation_is_saved_when_field_selected(self):
        self.client.force_login(self.farmer.user)
        response = self.client.post(
            reverse("dashboard"),
            {
                "field": self.field.id,
                "crop_type": "cotton",
                "nir": 0.4,
                "red": 0.2,
                "crop_price": 850000,
                "nitrogen_cost": 12000,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.field.calculations.count(), 1)

# Create your tests here.
