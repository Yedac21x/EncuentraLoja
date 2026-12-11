from django.conf import settings
from django.db import models

from items.models import Item
from items.validators import validate_image_file


class RecoveryRequest(models.Model):
    """Solicitud de recuperación presentada por un estudiante sobre un objeto."""

    class RequestStatus(models.TextChoices):
        PENDING = "PENDING", "Pendiente"
        APPROVED = "APPROVED", "Aprobada"
        REJECTED = "REJECTED", "Rechazada"
        COMPLETED = "COMPLETED", "Entregada"

    item = models.ForeignKey(
        Item,
        verbose_name="Objeto",
        on_delete=models.CASCADE,
        related_name="recovery_requests",
    )
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Solicitante",
        on_delete=models.CASCADE,
        related_name="recovery_requests",
    )
    ownership_reason = models.TextField(
        "¿Por qué consideras que este objeto te pertenece?"
    )
    identifying_details = models.TextField(
        "Características o señas particulares",
        blank=True,
    )
    contact_phone = models.CharField("Teléfono / Contacto", max_length=40)
    evidence_image = models.ImageField(
        "Imagen o comprobante de respaldo (opcional)",
        upload_to="recovery/evidence/%Y/%m/",
        validators=[validate_image_file],
        blank=True,
        null=True,
    )
    status = models.CharField(
        "Estado de solicitud",
        max_length=20,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Revisado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_requests",
    )
    review_notes = models.TextField("Observaciones de revisión", blank=True)
    reviewed_at = models.DateTimeField("Fecha de revisión", null=True, blank=True)
    created_at = models.DateTimeField("Fecha de solicitud", auto_now_add=True)
    updated_at = models.DateTimeField("Última actualización", auto_now=True)

    class Meta:
        verbose_name = "Solicitud de recuperación"
        verbose_name_plural = "Solicitudes de recuperación"
        ordering = ["-created_at"]

    @property
    def status_badge_class(self) -> str:
        mapping = {
            self.RequestStatus.PENDING: "bg-warning-subtle text-warning-emphasis",
            self.RequestStatus.APPROVED: "bg-info-subtle text-info-emphasis",
            self.RequestStatus.REJECTED: "bg-danger-subtle text-danger",
            self.RequestStatus.COMPLETED: "bg-success text-white",
        }
        return mapping.get(self.status, "bg-secondary-subtle text-secondary")

    def __str__(self) -> str:
        return f"Solicitud #{self.pk} - {self.item.title} ({self.requester.display_name})"


class RecoveryRequestHistory(models.Model):
    """Historial de cambios de estado de cada solicitud de recuperación."""

    recovery_request = models.ForeignKey(
        RecoveryRequest,
        verbose_name="Solicitud",
        on_delete=models.CASCADE,
        related_name="history",
    )
    previous_status = models.CharField("Estado anterior", max_length=20, blank=True)
    new_status = models.CharField("Nuevo estado", max_length=20)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Realizado por",
        on_delete=models.SET_NULL,
        null=True,
    )
    comment = models.TextField("Comentario", blank=True)
    created_at = models.DateTimeField("Fecha", auto_now_add=True)

    class Meta:
        verbose_name = "Historial de solicitud"
        verbose_name_plural = "Historial de solicitudes"
        ordering = ["-created_at"]

    def get_previous_display(self) -> str:
        if not self.previous_status:
            return "Creación"
        return dict(RecoveryRequest.RequestStatus.choices).get(
            self.previous_status, self.previous_status
        )

    def get_new_display(self) -> str:
        return dict(RecoveryRequest.RequestStatus.choices).get(
            self.new_status, self.new_status
        )

    def __str__(self) -> str:
        return f"Solicitud #{self.recovery_request_id}: {self.previous_status or 'Inicio'} -> {self.new_status}"


class DeliveryRecord(models.Model):
    """Acta / registro oficial de entrega o recuperación de un objeto."""

    class FinalStatus(models.TextChoices):
        DELIVERED = Item.Status.DELIVERED, "Entregado"
        RECOVERED = Item.Status.RECOVERED, "Recuperado"

    item = models.ForeignKey(
        Item,
        verbose_name="Objeto",
        on_delete=models.CASCADE,
        related_name="deliveries",
    )
    recovery_request = models.OneToOneField(
        RecoveryRequest,
        verbose_name="Solicitud asociada",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delivery_record",
    )
    delivered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Entregado por (personal)",
        on_delete=models.PROTECT,
        related_name="deliveries_made",
    )
    recipient_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Usuario receptor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deliveries_received",
    )
    recipient_name = models.CharField("Nombre completo de quien retira", max_length=150)
    recipient_document = models.CharField("Cédula / Carné estudiantil", max_length=40)
    final_status = models.CharField(
        "Estado final del objeto",
        max_length=20,
        choices=FinalStatus.choices,
        default=FinalStatus.DELIVERED,
    )
    notes = models.TextField("Observaciones de entrega", blank=True)
    delivered_at = models.DateTimeField("Fecha y hora de entrega", auto_now_add=True)

    class Meta:
        verbose_name = "Registro de entrega"
        verbose_name_plural = "Historial de entregas"
        ordering = ["-delivered_at"]

    def __str__(self) -> str:
        return f"Entrega de {self.item.title} a {self.recipient_name}"
