from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import User


class AccountsAndRolesTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_test",
            email="admin@encuentraloja.edu.ec",
            password="Password123!",
            first_name="Admin",
            last_name="Principal",
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.staff = User.objects.create_user(
            username="personal_test",
            email="personal@encuentraloja.edu.ec",
            password="Password123!",
            first_name="Lucía",
            last_name="Personal",
            role=User.Role.STAFF,
        )
        self.student = User.objects.create_user(
            username="estudiante_test",
            email="estudiante@encuentraloja.edu.ec",
            password="Password123!",
            first_name="Carlos",
            last_name="Estudiante",
            role=User.Role.STUDENT,
        )

    def test_public_registration_assigns_student_role_even_if_role_injected(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "first_name": "María",
                "last_name": "Loja",
                "email": "maria.loja@encuentraloja.edu.ec",
                "username": "maria.loja",
                "password1": "SeguroPass2026!",
                "password2": "SeguroPass2026!",
                "role": User.Role.ADMIN,  # Intento de inyección de rol
            },
        )
        self.assertRedirects(response, reverse("dashboard:student_dashboard"))
        user = User.objects.get(username="maria.loja")
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)

    def test_duplicate_username_or_email_rejected_on_register(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "first_name": "Otro",
                "last_name": "Usuario",
                "email": "ESTUDIANTE@encuentraloja.edu.ec",
                "username": "estudiante_test",
                "password1": "SeguroPass2026!",
                "password2": "SeguroPass2026!",
            },
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("username", form.errors)
        self.assertIn("email", form.errors)

    def test_login_by_username_and_email_redirects_by_role(self):
        # Login estudiante por email
        resp = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "estudiante@encuentraloja.edu.ec", "password": "Password123!"},
        )
        self.assertRedirects(resp, reverse("dashboard:student_dashboard"))
        self.client.post(reverse("accounts:logout"))

        # Login personal institucional
        resp = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "personal_test", "password": "Password123!", "remember_me": "on"},
        )
        self.assertRedirects(resp, reverse("dashboard:staff_dashboard"))
        self.assertGreater(self.client.session.get_expiry_age(), 0)
        self.client.post(reverse("accounts:logout"))

        # Login administrador
        resp = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "admin_test", "password": "Password123!"},
        )
        self.assertRedirects(resp, reverse("dashboard:admin_dashboard"))

    def test_role_access_protection_on_backend(self):
        # Estudiante bloqueado de rutas de Admin y Personal
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("dashboard:staff_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:admin_user_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("items:category_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("recovery:staff_list")).status_code, 403)

        # Personal bloqueado de rutas exclusivas de Admin
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("dashboard:staff_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard:admin_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:admin_user_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("items:category_list")).status_code, 403)

    def test_profile_update_cannot_change_role_and_password_change_works(self):
        self.client.force_login(self.student)
        resp = self.client.post(
            reverse("accounts:profile"),
            {
                "first_name": "Carlos Actualizado",
                "last_name": "Estudiante",
                "email": "estudiante@encuentraloja.edu.ec",
                "phone": "0998887777",
                "institutional_id": "1104567890",
                "department": "Sistemas",
                "role": User.Role.ADMIN,
            },
        )
        self.assertRedirects(resp, reverse("accounts:profile"))
        self.student.refresh_from_db()
        self.assertEqual(self.student.first_name, "Carlos Actualizado")
        self.assertEqual(self.student.role, User.Role.STUDENT)

        resp_pw = self.client.post(
            reverse("accounts:password_change"),
            {
                "old_password": "Password123!",
                "new_password1": "NuevaClaveSegura2026!",
                "new_password2": "NuevaClaveSegura2026!",
            },
        )
        self.assertRedirects(resp_pw, reverse("accounts:profile"))
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password("NuevaClaveSegura2026!"))

    def test_create_admin_management_command(self):
        out = StringIO()
        call_command(
            "create_admin",
            username="super_loja",
            email="super@encuentraloja.edu.ec",
            password="AdminPassword2026!",
            stdout=out,
        )
        created = User.objects.get(username="super_loja")
        self.assertEqual(created.role, User.Role.ADMIN)
        self.assertTrue(created.is_superuser)
        self.assertIn("creado correctamente", out.getvalue())

    def test_admin_can_create_staff_and_toggle_user_status(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("accounts:admin_user_create"),
            {
                "username": "nuevo_staff",
                "email": "nuevostaff@encuentraloja.edu.ec",
                "first_name": "Ana",
                "last_name": "Guardia",
                "role": User.Role.STAFF,
                "phone": "0991112233",
                "institutional_id": "STAFF-01",
                "department": "Bienestar",
                "is_active": "on",
                "password1": "StaffPass2026!",
                "password2": "StaffPass2026!",
            },
        )
        self.assertRedirects(resp, reverse("accounts:admin_user_list"))
        staff_user = User.objects.get(username="nuevo_staff")
        self.assertEqual(staff_user.role, User.Role.STAFF)

        self.client.post(reverse("accounts:admin_user_toggle_active", args=[staff_user.pk]))
        staff_user.refresh_from_db()
        self.assertFalse(staff_user.is_active)


class EnsureRolesCommandTests(TestCase):
    def test_ensure_roles_command_creates_all_three_roles(self):
        out = StringIO()
        call_command("ensure_roles", stdout=out)
        self.assertEqual(User.objects.get(username="admin_loja").role, User.Role.ADMIN)
        self.assertEqual(User.objects.get(username="personal_loja").role, User.Role.STAFF)
        self.assertEqual(User.objects.get(username="estudiante_loja").role, User.Role.STUDENT)
        self.assertIn("Cuentas nuevas creadas: 3", out.getvalue())
