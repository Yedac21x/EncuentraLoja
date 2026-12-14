
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db.models import Q

User = get_user_model()


class Command(BaseCommand):
    help = (
        "Verifica y crea las cuentas iniciales para los tres roles: "
        "Administrador, Personal Institucional y Estudiante."
    )

    def handle(self, *args, **options):

        accounts_spec = [
            {
                "username": "admin_loja",
                "email": "admin@encuentraloja.edu.ec",
                "password": "AdminLoja2026!",
                "first_name": "Administrador",
                "last_name": "Institucional",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "department": "Dirección General",
            },
            {
                "username": "personal_loja",
                "email": "personal@encuentraloja.edu.ec",
                "password": "PersonalLoja2026!",
                "first_name": "Lucía",
                "last_name": "Personal",
                "role": User.Role.STAFF,
                "is_staff": False,
                "is_superuser": False,
                "department": "Bienestar Estudiantil",
            },
            {
                "username": "estudiante_loja",
                "email": "estudiante@encuentraloja.edu.ec",
                "password": "EstudianteLoja2026!",
                "first_name": "Carlos",
                "last_name": "Estudiante",
                "role": User.Role.STUDENT,
                "is_staff": False,
                "is_superuser": False,
                "department": "Ingeniería en Sistemas",
            },
        ]

        created_count = 0
        existing_count = 0

        for spec in accounts_spec:

            user = User.objects.filter(
                Q(username__iexact=spec["username"])
                | Q(email__iexact=spec["email"])
            ).first()

            if user:
                existing_count += 1
                self.stdout.write(
                    self.style.WARNING(
                        f"La cuenta {spec['username']} ya existe. "
                        "Se conserva su contraseña."
                    )
                )
                continue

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
                self.style.SUCCESS(
                    f"Cuenta creada: {spec['username']}"
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Proceso terminado. Creadas: {created_count}, "
                f"Ya existentes: {existing_count}."
            )
        )
