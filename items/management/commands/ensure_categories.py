from django.core.management.base import BaseCommand

from items.models import DEFAULT_CATEGORIES, Category


class Command(BaseCommand):
    help = "Crea las categorías iniciales requeridas por EncuentraLoja si no existen."

    def handle(self, *args, **options):
        created_count = 0
        for name, icon, description in DEFAULT_CATEGORIES:
            _, created = Category.objects.get_or_create(
                name=name,
                defaults={
                    "icon": icon,
                    "description": description,
                    "is_active": True,
                },
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Categorías verificadas. Nuevas creadas: {created_count}. Total: {Category.objects.count()}"
            )
        )
