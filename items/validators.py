from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_image_file(uploaded_file):
    """Valida extensión, tamaño máximo (5 MB) e integridad real de imagen mediante Pillow."""
    if not uploaded_file:
        return

    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            "Formato de imagen no permitido. Usa archivos JPG, JPEG, PNG o WEBP."
        )

    if uploaded_file.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError("La imagen supera el tamaño máximo permitido de 5 MB.")

    pos = uploaded_file.tell() if hasattr(uploaded_file, "tell") else 0
    try:
        img = Image.open(uploaded_file)
        img.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError("El archivo subido no es una imagen válida o está dañado.") from exc
    finally:
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(pos)
