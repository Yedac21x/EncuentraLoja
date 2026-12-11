from django import forms
from django.utils import timezone

from .models import Category, FoundReport, Item
from .validators import validate_image_file


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.FileField):
    """Campo opcional para subir múltiples imágenes adicionales validadas."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={"class": "form-control", "accept": "image/*"}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if not data:
            return []
        files = data if isinstance(data, (list, tuple)) else [data]
        cleaned_files = []
        for f in files:
            validate_image_file(f)
            cleaned_files.append(f)
        return cleaned_files


class ItemForm(forms.ModelForm):
    """Formulario para publicar o editar un objeto perdido o encontrado."""

    extra_photos = MultipleImageField(
        label="Fotografías adicionales (opcional)",
        required=False,
    )

    class Meta:
        model = Item
        fields = (
            "title",
            "publication_type",
            "category",
            "description",
            "photo",
            "location",
            "incident_date",
            "contact_info",
        )
        widgets = {
            "title": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Ej. Mochila azul Totto con laptop"}
            ),
            "publication_type": forms.Select(attrs={"class": "form-select"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Describe color, marca, detalles distintivos y cualquier dato útil...",
                }
            ),
            "photo": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/jpeg,image/png,image/webp"}
            ),
            "location": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ej. Biblioteca Central, Bloque B - Aula 204",
                }
            ),
            "incident_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"},
                format="%Y-%m-%d",
            ),
            "contact_info": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ej. 0991234567 o correo@institucion.edu.ec",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(is_active=True)

    def clean_incident_date(self):
        incident_date = self.cleaned_data["incident_date"]
        if incident_date > timezone.localdate():
            raise forms.ValidationError("La fecha del incidente no puede ser futura.")
        return incident_date


class AdminItemEditForm(ItemForm):
    """Permite al administrador editar también el estado de la publicación."""

    class Meta(ItemForm.Meta):
        fields = ItemForm.Meta.fields + ("status", "is_verified")
        widgets = {
            **ItemForm.Meta.widgets,
            "status": forms.Select(attrs={"class": "form-select"}),
            "is_verified": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "icon", "description", "is_active")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Nombre de categoría"}),
            "icon": forms.TextInput(attrs={"class": "form-control", "placeholder": "bi-tag"}),
            "description": forms.TextInput(attrs={"class": "form-control", "placeholder": "Descripción breve"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class FoundReportForm(forms.ModelForm):
    """Formulario para reportar que se encontró un objeto publicado como perdido."""

    class Meta:
        model = FoundReport
        fields = ("found_location", "found_date", "message", "contact_info", "photo")
        widgets = {
            "found_location": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Lugar exacto donde lo encontraste"}
            ),
            "found_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"},
                format="%Y-%m-%d",
            ),
            "message": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Describe el estado del objeto y dónde puede coordinarse la entrega...",
                }
            ),
            "contact_info": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Teléfono o correo de contacto"}
            ),
            "photo": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/jpeg,image/png,image/webp"}
            ),
        }

    def clean_found_date(self):
        d = self.cleaned_data["found_date"]
        if d > timezone.localdate():
            raise forms.ValidationError("La fecha del hallazgo no puede ser futura.")
        return d


class ItemFilterForm(forms.Form):
    """Formulario de búsqueda y filtros para publicaciones."""

    q = forms.CharField(
        required=False,
        label="Buscar",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Buscar por nombre, descripción o lugar..."}
        ),
    )
    publication_type = forms.ChoiceField(
        required=False,
        label="Tipo",
        choices=[("", "Todos los tipos")] + list(Item.PublicationType.choices),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    category = forms.ModelChoiceField(
        required=False,
        label="Categoría",
        queryset=Category.objects.filter(is_active=True),
        empty_label="Todas las categorías",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    status = forms.ChoiceField(
        required=False,
        label="Estado",
        choices=[("", "Todos los estados")] + list(Item.Status.choices),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    date_from = forms.DateField(
        required=False,
        label="Desde",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    date_to = forms.DateField(
        required=False,
        label="Hasta",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
