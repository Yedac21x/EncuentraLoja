from datetime import date, timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from accounts.models import User
from notifications.models import Notification

from .models import Category, FoundReport, Item


def make_test_image(name="foto.png", fmt="PNG"):
    buffer = BytesIO()
    img = Image.new("RGB", (120, 120), color=(29, 99, 255))
    img.save(buffer, format=fmt)
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type=f"image/{fmt.lower()}")


class ItemsModuleTests(TestCase):
    def setUp(self):
        call_command("ensure_categories")
        self.cat_docs = Category.objects.get(name="Documentos")
        self.cat_tech = Category.objects.get(name="Celulares y dispositivos electrónicos")

        self.student_a = User.objects.create_user(
            username="est_a",
            email="esta@encuentraloja.edu.ec",
            password="Password123!",
            role=User.Role.STUDENT,
        )
        self.student_b = User.objects.create_user(
            username="est_b",
            email="estb@encuentraloja.edu.ec",
            password="Password123!",
            role=User.Role.STUDENT,
        )
        self.staff = User.objects.create_user(
            username="staff_1",
            email="staff1@encuentraloja.edu.ec",
            password="Password123!",
            role=User.Role.STAFF,
        )
        self.admin = User.objects.create_user(
            username="admin_1",
            email="admin1@encuentraloja.edu.ec",
            password="Password123!",
            role=User.Role.ADMIN,
            is_superuser=True,
            is_staff=True,
        )

    def test_create_item_with_valid_photo_and_reject_fake_image(self):
        self.client.force_login(self.student_a)
        valid_img = make_test_image()
        resp = self.client.post(
            reverse("items:create"),
            {
                "title": "Celular Samsung A54",
                "publication_type": Item.PublicationType.LOST,
                "category": self.cat_tech.pk,
                "description": "Celular negro con funda azul perdido en el patio central.",
                "location": "Patio Central",
                "incident_date": date.today().isoformat(),
                "contact_info": "0991234567",
                "photo": valid_img,
            },
        )
        item = Item.objects.get(title="Celular Samsung A54")
        self.assertRedirects(resp, reverse("items:detail", args=[item.pk]))
        self.assertTrue(bool(item.photo))

        # Intento con archivo falso disfrazado de jpg
        fake_img = SimpleUploadedFile("fake.jpg", b"not-an-image-content", content_type="image/jpeg")
        resp_invalid = self.client.post(
            reverse("items:create"),
            {
                "title": "Objeto con archivo invalido",
                "publication_type": Item.PublicationType.LOST,
                "category": self.cat_tech.pk,
                "description": "Prueba de validacion de archivo.",
                "location": "Biblioteca",
                "incident_date": date.today().isoformat(),
                "contact_info": "0991234567",
                "photo": fake_img,
            },
        )
        self.assertEqual(resp_invalid.status_code, 200)
        self.assertIn("photo", resp_invalid.context["form"].errors)
        self.assertFalse(Item.objects.filter(title="Objeto con archivo invalido").exists())

    def test_search_and_filters(self):
        yesterday = date.today() - timedelta(days=1)
        old_date = date.today() - timedelta(days=15)

        Item.objects.create(
            title="Cédula de ciudadanía",
            description="Documento extraviado cerca de secretaría.",
            publication_type=Item.PublicationType.LOST,
            category=self.cat_docs,
            location="Secretaría",
            incident_date=yesterday,
            contact_info="est@edu.ec",
            author=self.student_a,
            status=Item.Status.PUBLISHED,
        )
        Item.objects.create(
            title="Audífonos inalámbricos",
            description="Estuche blanco encontrado en laboratorio.",
            publication_type=Item.PublicationType.FOUND,
            category=self.cat_tech,
            location="Laboratorio 3",
            incident_date=old_date,
            contact_info="staff@edu.ec",
            author=self.staff,
            status=Item.Status.RECOVERED,
        )

        # Buscar por texto
        r1 = self.client.get(reverse("items:list"), {"q": "Cédula"})
        self.assertEqual(r1.context["total_results"], 1)

        # Filtrar por categoría y tipo encontrado
        r2 = self.client.get(
            reverse("items:list"),
            {"category": self.cat_tech.pk, "publication_type": Item.PublicationType.FOUND},
        )
        self.assertEqual(r2.context["total_results"], 1)

        # Filtrar por fecha y estado
        r3 = self.client.get(
            reverse("items:list"),
            {"date_from": (date.today() - timedelta(days=3)).isoformat(), "status": Item.Status.PUBLISHED},
        )
        self.assertEqual(r3.context["total_results"], 1)

    def test_ownership_protection_on_edit_and_delete(self):
        item = Item.objects.create(
            title="Calculadora Casio",
            description="Calculadora científica gris.",
            publication_type=Item.PublicationType.LOST,
            category=self.cat_tech,
            location="Aula 102",
            incident_date=date.today(),
            contact_info="0990001111",
            author=self.student_a,
        )

        # Estudiante B no puede editar ni eliminar publicación de Estudiante A
        self.client.force_login(self.student_b)
        self.assertEqual(self.client.get(reverse("items:edit", args=[item.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("items:delete", args=[item.pk])).status_code, 403)

        # Estudiante A sí puede editar su publicación
        self.client.force_login(self.student_a)
        resp_edit = self.client.post(
            reverse("items:edit", args=[item.pk]),
            {
                "title": "Calculadora Casio fx-991",
                "publication_type": Item.PublicationType.LOST,
                "category": self.cat_tech.pk,
                "description": "Actualizada con modelo exacto.",
                "location": "Aula 102",
                "incident_date": date.today().isoformat(),
                "contact_info": "0990001111",
            },
        )
        self.assertRedirects(resp_edit, reverse("items:detail", args=[item.pk]))
        item.refresh_from_db()
        self.assertEqual(item.title, "Calculadora Casio fx-991")

        # Admin puede editar cualquier publicación
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("items:edit", args=[item.pk])).status_code, 200)

    def test_report_found_on_lost_item_creates_report_and_notifications(self):
        lost_item = Item.objects.create(
            title="Carpeta de proyectos",
            description="Carpeta azul con documentos.",
            publication_type=Item.PublicationType.LOST,
            category=self.cat_docs,
            location="Cafetería",
            incident_date=date.today(),
            contact_info="0987654321",
            author=self.student_a,
        )
        self.client.force_login(self.student_b)
        resp = self.client.post(
            reverse("items:report_found", args=[lost_item.pk]),
            {
                "found_location": "Mesa 4 de cafetería",
                "found_date": date.today().isoformat(),
                "contact_info": "0992223334",
                "message": "La dejé encargada en recepción del bloque A.",
            },
        )
        self.assertRedirects(resp, reverse("items:detail", args=[lost_item.pk]))
        lost_item.refresh_from_db()
        self.assertEqual(lost_item.status, Item.Status.IN_REVIEW)
        self.assertEqual(FoundReport.objects.filter(item=lost_item, reporter=self.student_b).count(), 1)
        self.assertTrue(Notification.objects.filter(recipient=self.student_a).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.staff).exists())
