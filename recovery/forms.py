from django import forms

from .models import DeliveryRecord, RecoveryRequest


class RecoveryRequestForm(forms.ModelForm):
    """Formulario para que un estudiante solicite la recuperación de un objeto."""

    class Meta:
        model = RecoveryRequest
        fields = ("ownership_reason", "identifying_details", "contact_phone", "evidence_image")
        widgets = {
            "ownership_reason": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Explica cuándo y dónde lo perdiste, y por qué este objeto te pertenece...",
                }
            ),
            "identifying_details": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Marca, modelo, stickers, contenido interno, número de serie, contraseña o marcas...",
                }
            ),
            "contact_phone": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Ej. 099XXXXXXX / correo"}
            ),
            "evidence_image": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/jpeg,image/png,image/webp"}
            ),
        }


class RecoveryReviewForm(forms.Form):
    """Formulario del personal institucional o administrador para aprobar o rechazar una solicitud."""

    decision = forms.ChoiceField(
        label="Decisión",
        choices=[
            (RecoveryRequest.RequestStatus.APPROVED, "Aprobar solicitud"),
            (RecoveryRequest.RequestStatus.REJECTED, "Rechazar solicitud"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    review_notes = forms.CharField(
        label="Observaciones / Motivo",
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Indica instrucciones para retiro o el motivo de la decisión...",
            }
        ),
    )


class DeliveryRecordForm(forms.ModelForm):
    """Formulario para registrar la entrega física oficial de un objeto."""

    class Meta:
        model = DeliveryRecord
        fields = ("recipient_name", "recipient_document", "final_status", "notes")
        widgets = {
            "recipient_name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Nombre completo de quien retira el objeto"}
            ),
            "recipient_document": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Número de cédula o carné institucional"}
            ),
            "final_status": forms.Select(attrs={"class": "form-select"}),
            "notes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Observaciones de la entrega, verificación de identidad o estado del objeto...",
                }
            ),
        }
