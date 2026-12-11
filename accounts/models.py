from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Modelo de usuario personalizado con soporte de roles institucionales."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrador"
        STUDENT = "STUDENT", "Estudiante"
        STAFF = "STAFF", "Personal Institucional"

    email = models.EmailField("Correo electrónico", unique=True)
    role = models.CharField(
        "Rol",
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
    )
    phone = models.CharField("Teléfono", max_length=20, blank=True)
    institutional_id = models.CharField("Cédula / Código institucional", max_length=30, blank=True)
    department = models.CharField("Carrera / Área", max_length=120, blank=True)
    created_at = models.DateTimeField("Fecha de registro", auto_now_add=True)

    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"
        ordering = ["-date_joined"]

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_student_role(self) -> bool:
        return self.role == self.Role.STUDENT and not self.is_superuser

    @property
    def is_staff_role(self) -> bool:
        return self.role == self.Role.STAFF and not self.is_superuser

    @property
    def display_name(self) -> str:
        full = self.get_full_name().strip()
        return full if full else self.username

    def __str__(self) -> str:
        return f"{self.display_name} ({self.get_role_display()})"
