from django.conf import settings
from django.db import models


class ActivityLog(models.Model):
    """Registro de actividad del sistema para supervisión administrativa y actividad reciente."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs",
    )
    action = models.CharField("Acción", max_length=120)
    detail = models.TextField("Detalle", blank=True)
    target_url = models.CharField("Enlace", max_length=255, blank=True)
    created_at = models.DateTimeField("Fecha", auto_now_add=True)

    class Meta:
        verbose_name = "Registro de actividad"
        verbose_name_plural = "Registros de actividad"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        actor_name = self.actor.display_name if self.actor else "Sistema"
        return f"{actor_name}: {self.action}"
