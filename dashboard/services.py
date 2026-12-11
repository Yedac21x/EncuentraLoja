from .models import ActivityLog


def log_activity(actor, action: str, detail: str = "", target_url: str = ""):
    """Registra un evento relevante en el historial de actividad del sistema."""
    return ActivityLog.objects.create(
        actor=actor if actor and getattr(actor, "is_authenticated", False) else None,
        action=action,
        detail=detail,
        target_url=target_url,
    )
