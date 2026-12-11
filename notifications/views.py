from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list_view(request):
    """Listado completo de notificaciones del usuario actual."""
    notifications = Notification.objects.filter(recipient=request.user)
    return render(
        request,
        "notifications/notification_list.html",
        {"notifications": notifications},
    )


@login_required
def notification_mark_read_view(request, pk):
    """Marca una notificación como leída y redirige a su enlace si existe."""
    notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not notif.is_read:
        notif.is_read = True
        notif.save(update_fields=["is_read"])

    if notif.link and url_has_allowed_host_and_scheme(notif.link, allowed_hosts={request.get_host()}):
        return redirect(notif.link)
    return redirect("notifications:list")


@login_required
@require_POST
def notification_mark_all_read_view(request):
    """Marca todas las notificaciones del usuario como leídas."""
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    messages.success(request, "Todas tus notificaciones fueron marcadas como leídas.")
    return redirect("notifications:list")
