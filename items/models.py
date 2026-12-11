from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .validators import validate_image_file

DEFAULT_CATEGORIES = [
    ("Documentos", "bi-file-earmark-person", "Cédulas, carnés, certificados, carpetas y documentos personales."),
    ("Mochilas y bolsos", "bi-backpack", "Mochilas, maletines, bolsos y estuches."),
    ("Celulares y dispositivos electrónicos", "bi-phone", "Teléfonos, laptops, tablets, cargadores, audífonos y USB."),
    ("Ropa y accesorios", "bi-bag-heart", "Chompas, gorras, bufandas, gafas y prendas de vestir."),
    ("Llaves", "bi-key", "Llaveros, llaves de vehículos, candados y tarjetas de acceso."),
    ("Útiles escolares", "bi-journal-bookmark", "Cuadernos, libros, calculadoras, cartucheras y material académico."),
    ("Accesorios personales", "bi-watch", "Relojes, billeteras, termos, joyas y artículos de uso diario."),
    ("Otros", "bi-box-seam", "Otros objetos no clasificados en las categorías anteriores."),
]


class Category(models.Model):
    """Categoría para clasificar objetos perdidos y encontrados."""

    name = models.CharField("Nombre", max_length=80, unique=True)
    slug = models.SlugField("Slug", max_length=90, unique=True, blank=True)
    icon = models.CharField("Icono Bootstrap", max_length=50, default="bi-tag")
    description = models.CharField("Descripción", max_length=220, blank=True)
    is_active = models.BooleanField("Activa", default=True)
    created_at = models.DateTimeField("Fecha de creación", auto_now_add=True)

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Item(models.Model):
    """Publicación de un objeto perdido o encontrado dentro de la institución."""

    class PublicationType(models.TextChoices):
        LOST = "LOST", "Perdido"
        FOUND = "FOUND", "Encontrado"

    class Status(models.TextChoices):
        PUBLISHED = "PUBLISHED", "Publicado"
        IN_REVIEW = "IN_REVIEW", "En revisión"
        IN_RECOVERY = "IN_RECOVERY", "En proceso de recuperación"
        RECOVERED = "RECOVERED", "Recuperado"
        DELIVERED = "DELIVERED", "Entregado"

    title = models.CharField("Título del objeto", max_length=150)
    description = models.TextField("Descripción detallada")
    publication_type = models.CharField(
        "Tipo de publicación",
        max_length=10,
        choices=PublicationType.choices,
    )
    category = models.ForeignKey(
        Category,
        verbose_name="Categoría",
        on_delete=models.PROTECT,
        related_name="items",
    )
    photo = models.ImageField(
        "Fotografía principal",
        upload_to="items/photos/%Y/%m/",
        validators=[validate_image_file],
        blank=True,
        null=True,
    )
    location = models.CharField("Lugar del incidente", max_length=180)
    incident_date = models.DateField("Fecha del incidente")
    contact_info = models.CharField("Información de contacto", max_length=160)
    status = models.CharField(
        "Estado",
        max_length=20,
        choices=Status.choices,
        default=Status.PUBLISHED,
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Publicado por",
        on_delete=models.CASCADE,
        related_name="items",
    )
    is_verified = models.BooleanField("Verificado por personal", default=False)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Verificado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_items",
    )
    verified_at = models.DateTimeField("Fecha de verificación", null=True, blank=True)
    created_at = models.DateTimeField("Fecha de publicación", auto_now_add=True)
    updated_at = models.DateTimeField("Última actualización", auto_now=True)

    class Meta:
        verbose_name = "Publicación de objeto"
        verbose_name_plural = "Publicaciones de objetos"
        ordering = ["-created_at"]

    def get_absolute_url(self) -> str:
        return reverse("items:detail", kwargs={"pk": self.pk})

    @property
    def is_closed(self) -> bool:
        return self.status in {self.Status.RECOVERED, self.Status.DELIVERED}

    @property
    def status_badge_class(self) -> str:
        mapping = {
            self.Status.PUBLISHED: "bg-primary-subtle text-primary",
            self.Status.IN_REVIEW: "bg-warning-subtle text-warning-emphasis",
            self.Status.IN_RECOVERY: "bg-info-subtle text-info-emphasis",
            self.Status.RECOVERED: "bg-success-subtle text-success",
            self.Status.DELIVERED: "bg-success text-white",
        }
        return mapping.get(self.status, "bg-secondary-subtle text-secondary")

    def __str__(self) -> str:
        return f"[{self.get_publication_type_display()}] {self.title}"


class ItemPhoto(models.Model):
    """Fotografías adicionales asociadas a una publicación de objeto."""

    item = models.ForeignKey(
        Item,
        verbose_name="Objeto",
        on_delete=models.CASCADE,
        related_name="photos",
    )
    image = models.ImageField(
        "Imagen",
        upload_to="items/gallery/%Y/%m/",
        validators=[validate_image_file],
    )
    caption = models.CharField("Descripción corta", max_length=140, blank=True)
    uploaded_at = models.DateTimeField("Subida el", auto_now_add=True)

    class Meta:
        verbose_name = "Fotografía adicional"
        verbose_name_plural = "Fotografías adicionales"
        ordering = ["uploaded_at"]

    def __str__(self) -> str:
        return f"Foto de {self.item.title}"


class FoundReport(models.Model):
    """Reporte cuando un usuario encuentra un objeto que otro usuario publicó como perdido."""

    class ReportStatus(models.TextChoices):
        PENDING = "PENDING", "Pendiente de revisión"
        REVIEWED = "REVIEWED", "En coordinación"
        RESOLVED = "RESOLVED", "Resuelto"

    item = models.ForeignKey(
        Item,
        verbose_name="Objeto perdido",
        on_delete=models.CASCADE,
        related_name="found_reports",
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Reportado por",
        on_delete=models.CASCADE,
        related_name="found_reports",
    )
    found_location = models.CharField("Dónde lo encontró", max_length=180)
    found_date = models.DateField("Fecha del hallazgo")
    message = models.TextField("Detalles del hallazgo")
    contact_info = models.CharField("Contacto del reportante", max_length=160)
    photo = models.ImageField(
        "Fotografía de respaldo",
        upload_to="items/found_reports/%Y/%m/",
        validators=[validate_image_file],
        blank=True,
        null=True,
    )
    status = models.CharField(
        "Estado del reporte",
        max_length=20,
        choices=ReportStatus.choices,
        default=ReportStatus.PENDING,
    )
    created_at = models.DateTimeField("Fecha de reporte", auto_now_add=True)

    class Meta:
        verbose_name = "Reporte de hallazgo"
        verbose_name_plural = "Reportes de hallazgo"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Hallazgo reportado para {self.item.title} por {self.reporter.display_name}"
