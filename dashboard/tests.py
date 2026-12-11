from datetime import date

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from items.models import Category, Item


class DashboardAndPublicHomeTests(TestCase):
    def setUp(self):
        call_command("ensure_categories")
        self.cat = Category.objects.get(name="Llaves")
        self.admin = User.objects.create_user(
            username="adm_dash",
            email="admdash@encuentraloja.edu.ec",
            password="Password123!",
            role=User.Role.ADMIN,
            is_superuser=True,
            is_staff=True,
        )
        self.student = User.objects.create_user(
            username="est_dash",
            email="estdash@encuentraloja.edu.ec",
            password="Password123!",
            role=User.Role.STUDENT,
        )
        Item.objects.create(
            title="Llavero metálico",
            description="Dos llaves con llavero azul.",
            publication_type=Item.PublicationType.LOST,
            category=self.cat,
            location="Parqueadero",
            incident_date=date.today(),
            contact_info="0994445566",
            author=self.student,
        )

    def test_public_home_displays_hero_title_and_real_stats(self):
        resp = self.client.get(reverse("dashboard:home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "¿Perdiste algo? ¡Estamos aquí para ayudarte!")
        self.assertEqual(resp.context["stats"]["lost_count"], 1)

    def test_admin_dashboard_and_csv_report(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse("dashboard:admin_dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["stats"]["total_items"], 1)

        csv_resp = self.client.get(reverse("dashboard:admin_reports"), {"export": "csv"})
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp["Content-Type"])
        self.assertIn("Llavero metálico", csv_resp.content.decode("utf-8"))
