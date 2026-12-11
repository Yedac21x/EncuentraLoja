from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

User = get_user_model()


class Command(BaseCommand):
    help = "Crea o promueve de forma segura una cuenta de Administrador para EncuentraLoja."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True, help="Nombre de usuario del administrador")
        parser.add_argument("--email", required=True, help="Correo electrónico institucional")
        parser.add_argument("--password", required=True, help="Contraseña segura (mínimo 8 caracteres)")
        parser.add_argument("--first-name", default="Administrador", help="Nombre")
        parser.add_argument("--last-name", default="EncuentraLoja", help="Apellido")

    def handle(self, *args, **options):
        username = options["username"].strip()
        email = options["email"].strip().lower()
        password = options["password"]

        if len(password) < 8:
            raise CommandError("La contraseña debe tener al menos 8 caracteres.")

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "first_name": options["first_name"],
                "last_name": options["last_name"],
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )
        if not created:
            if User.objects.filter(email=email).exclude(pk=user.pk).exists():
                raise CommandError(f"El correo {email} ya pertenece a otro usuario.")
            user.email = email
            user.first_name = options["first_name"]
            user.last_name = options["last_name"]
            user.role = User.Role.ADMIN
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True

        user.set_password(password)
        user.save()

        action = "creado" if created else "actualizado"
        self.stdout.write(
            self.style.SUCCESS(f"Administrador '{user.username}' ({user.email}) {action} correctamente.")
        )
