from django.contrib.auth import get_user_model
from django.db.models import Q

from .models import Notification

User = get_user_model()


def notify_user(recipient, notification_type: str, title: str, message: str, link: str = ""):
    """Crea una notificación interna para un usuario activo."""
    if not recipient or not getattr(recipient, "is_active", False):
        return None
    return Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        message=message,
        link=link,
    )


def notify_staff_and_admins(
    notification_type: str,
    title: str,
    message: str,
    link: str = "",
    exclude_user=None,
):
    """Notifica al personal institucional y administradores activos."""
    recipients = User.objects.filter(
        is_active=True,
    ).filter(
        Q(role__in=[User.Role.STAFF, User.Role.ADMIN]) | Q(is_superuser=True)
    )
    if exclude_user and exclude_user.pk:
        recipients = recipients.exclude(pk=exclude_user.pk)

    notifications = [
        Notification(
            recipient=user,
            notification_type=notification_type,
            title=title,
            message=message,
            link=link,
        )
        for user in recipients
    ]
    if notifications:
        Notification.objects.bulk_create(notifications)
