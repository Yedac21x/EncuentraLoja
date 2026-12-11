from django.conf import settings
from django.db import models


class Notification(models.Model):
    """Notificaciones internas del sistema para usuarios, personal y administradores."""

    class NotificationType(models.TextChoices):
        RECOVERY_NEW = "RECOVERY_NEW", "Nueva solicitud de recuperación"
        RECOVERY_APPROVED = "RECOVERY_APPROVED", "Solicitud aprobada"
        RECOVERY_REJECTED = "RECOVERY_REJECTED", "Solicitud rechazada"
        ITEM_DELIVERED = "ITEM_DELIVERED", "Objeto entregado / recuperado"
        STATUS_CHANGED = "STATUS_CHANGED", "Cambio de estado de publicación"
        FOUND_REPORT = "FOUND_REPORT", "Nuevo reporte de hallazgo"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Destinatario",
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    notification_type = models.CharField(
        "Tipo",
        max_length=30,
        choices=NotificationType.choices,
    )
    title = models.CharField("Título", max_length=160)
    message = models.TextField("Mensaje")
    link = models.CharField("Enlace", max_length=255, blank=True)
    is_read = models.BooleanField("Leída", default=False)
    created_at = models.DateTimeField("Fecha", auto_now_add=True)

    class Meta:
        verbose_name = "Notificación"
        verbose_name_plural = "Notificaciones"
        ordering = ["-created_at"]

    @property
    def icon_class(self) -> str:
        mapping = {
            self.NotificationType.RECOVERY_NEW: "bi-inbox-fill text-primary",
            self.NotificationType.RECOVERY_APPROVED: "bi-check-circle-fill text-success",
            self.NotificationType.RECOVERY_REJECTED: "bi-x-circle-fill text-danger",
            self.NotificationType.ITEM_DELIVERED: "bi-box2-heart-fill text-success",
            self.NotificationType.STATUS_CHANGED: "bi-arrow-repeat text-info",
            self.NotificationType.FOUND_REPORT: "bi-geo-alt-fill text-warning",
        }
        return mapping.get(self.notification_type, "bi-bell-fill text-primary")

    def __str__(self) -> str:
        return f"{self.title} -> {self.recipient.username}"
