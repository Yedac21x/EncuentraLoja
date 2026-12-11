from .models import Notification


def unread_notifications(request):
    """Inyecta el conteo y últimas notificaciones no leídas en todas las plantillas."""
    if request.user.is_authenticated:
        qs = Notification.objects.filter(recipient=request.user)
        return {
            "unread_notifications_count": qs.filter(is_read=False).count(),
            "recent_notifications": list(qs[:5]),
        }
    return {
        "unread_notifications_count": 0,
        "recent_notifications": [],
    }
