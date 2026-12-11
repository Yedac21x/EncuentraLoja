import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db.models import Q

User = get_user_model()


class Command(BaseCommand):
    help = "Crea cuentas iniciales para los 3 roles (Administrador, Personal Institucional y Estudiante) si no existen."

    def handle(self, *args, **options):
        accounts_spec = [
            {
                "username": os.environ.get("INITIAL_ADMIN_USER", "admin_loja"),
                "email": os.environ.get("INITIAL_ADMIN_EMAIL", "admin@encuentraloja.edu.ec"),
                "password": os.environ.get("INITIAL_ADMIN_PASSWORD", "AdminLoja2026!"),
                "first_name": "Administrador",
                "last_name": "Institucional",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "department": "Dirección General",
            },
            {
                "username": os.environ.get("INITIAL_STAFF_USER", "personal_loja"),
                "email": os.environ.get("INITIAL_STAFF_EMAIL", "personal@encuentraloja.edu.ec"),
                "password": os.environ.get("INITIAL_STAFF_PASSWORD", "PersonalLoja2026!"),
                "first_name": "Lucía",
                "last_name": "Personal",
                "role": User.Role.STAFF,
                "is_staff": False,
                "is_superuser": False,
                "department": "Bienestar Estudiantil",
            },
            {
                "username": os.environ.get("INITIAL_STUDENT_USER", "estudiante_loja"),
                "email": os.environ.get("INITIAL_STUDENT_EMAIL", "estudiante@encuentraloja.edu.ec"),
                "password": os.environ.get("INITIAL_STUDENT_PASSWORD", "EstudianteLoja2026!"),
                "first_name": "Carlos",
                "last_name": "Estudiante",
                "role": User.Role.STUDENT,
                "is_staff": False,
                "is_superuser": False,
                "department": "Ingeniería en Sistemas",
            },
        ]

        created_count = 0
        for spec in accounts_spec:
            user = User.objects.filter(
                Q(username__iexact=spec["username"]) | Q(email__iexact=spec["email"])
            ).first()
            if not user:
                user = User(
                    username=spec["username"],
                    email=spec["email"],
                    first_name=spec["first_name"],
                    last_name=spec["last_name"],
                    role=spec["role"],
                    is_staff=spec["is_staff"],
                    is_superuser=spec["is_superuser"],
                    is_active=True,
                    department=spec["department"],
                )
                user.set_password(spec["password"])
                user.save()
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"Roles iniciales verificados. Cuentas nuevas creadas: {created_count}.")
        )
