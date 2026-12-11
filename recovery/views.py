from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import staff_or_admin_required
from dashboard.services import log_activity
from items.models import FoundReport, Item
from notifications.models import Notification
from notifications.services import notify_staff_and_admins, notify_user

from .forms import DeliveryRecordForm, RecoveryRequestForm, RecoveryReviewForm
from .models import DeliveryRecord, RecoveryRequest, RecoveryRequestHistory


@login_required
def recovery_request_create_view(request, item_pk):
    """Permite solicitar la recuperación de un objeto publicado."""
    item = get_object_or_404(Item, pk=item_pk)

    if item.author_id == request.user.id:
        messages.warning(request, "No puedes solicitar recuperación de tu propia publicación.")
        return redirect("items:detail", pk=item.pk)

    if item.is_closed:
        messages.error(request, "Este objeto ya fue recuperado o entregado.")
        return redirect("items:detail", pk=item.pk)

    active_existing = RecoveryRequest.objects.filter(
        item=item,
        requester=request.user,
        status__in=[RecoveryRequest.RequestStatus.PENDING, RecoveryRequest.RequestStatus.APPROVED],
    ).first()
    if active_existing:
        messages.info(request, "Ya tienes una solicitud activa para este objeto.")
        return redirect("recovery:detail", pk=active_existing.pk)

    initial = {"contact_phone": request.user.phone or request.user.email}
    form = RecoveryRequestForm(request.POST or None, request.FILES or None, initial=initial)

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            req = form.save(commit=False)
            req.item = item
            req.requester = request.user
            req.status = RecoveryRequest.RequestStatus.PENDING
            req.save()

            RecoveryRequestHistory.objects.create(
                recovery_request=req,
                previous_status="",
                new_status=RecoveryRequest.RequestStatus.PENDING,
                changed_by=request.user,
                comment="Solicitud de recuperación enviada por el solicitante.",
            )

            if item.status in {Item.Status.PUBLISHED, Item.Status.IN_REVIEW}:
                item.status = Item.Status.IN_RECOVERY
                item.save(update_fields=["status", "updated_at"])

        req_url = reverse("recovery:detail", kwargs={"pk": req.pk})
        notify_staff_and_admins(
            Notification.NotificationType.RECOVERY_NEW,
            f"Nueva solicitud de recuperación: {item.title}",
            f"{request.user.display_name} solicita recuperar '{item.title}'.",
            link=req_url,
            exclude_user=request.user,
        )
        if item.author_id != request.user.id and item.author.is_student_role:
            notify_user(
                item.author,
                Notification.NotificationType.RECOVERY_NEW,
                f"Solicitud sobre tu publicación: {item.title}",
                f"{request.user.display_name} envió una solicitud de recuperación que será revisada por el personal institucional.",
                link=item.get_absolute_url(),
            )

        log_activity(
            request.user,
            "Solicitud de recuperación",
            f"Solicitó recuperar '{item.title}'.",
            target_url=req_url,
        )
        messages.success(
            request,
            "Tu solicitud de recuperación fue enviada. El personal institucional la revisará pronto.",
        )
        return redirect("recovery:detail", pk=req.pk)

    return render(
        request,
        "recovery/request_form.html",
        {"form": form, "item": item},
    )


@login_required
def my_requests_view(request):
    """Lista las solicitudes de recuperación y reportes de hallazgo del usuario actual."""
    requests_qs = (
        RecoveryRequest.objects.filter(requester=request.user)
        .select_related("item", "item__category", "reviewed_by")
        .prefetch_related("history")
    )
    found_reports = (
        FoundReport.objects.filter(reporter=request.user)
        .select_related("item", "item__category")
    )
    return render(
        request,
        "recovery/my_requests.html",
        {
            "recovery_requests": requests_qs,
            "found_reports": found_reports,
        },
    )


@staff_or_admin_required
def staff_request_list_view(request):
    """Cola completa de solicitudes de recuperación para Personal Institucional y Administrador."""
    status_filter = request.GET.get("status", "").strip()
    query = request.GET.get("q", "").strip()

    requests_qs = RecoveryRequest.objects.select_related(
        "item", "item__category", "requester", "reviewed_by"
    ).all()

    if status_filter in dict(RecoveryRequest.RequestStatus.choices):
        requests_qs = requests_qs.filter(status=status_filter)
    if query:
        requests_qs = requests_qs.filter(
            Q(item__title__icontains=query)
            | Q(requester__username__icontains=query)
            | Q(requester__first_name__icontains=query)
            | Q(requester__last_name__icontains=query)
        )

    return render(
        request,
        "recovery/request_list.html",
        {
            "recovery_requests": requests_qs,
            "status_filter": status_filter,
            "query": query,
            "status_choices": RecoveryRequest.RequestStatus.choices,
        },
    )


@login_required
def recovery_request_detail_view(request, pk):
    """Detalle e historial de una solicitud. Acceso restringido a involucrados, Personal o Admin."""
    req = get_object_or_404(
        RecoveryRequest.objects.select_related(
            "item", "item__category", "item__author", "requester", "reviewed_by"
        ).prefetch_related("history__changed_by"),
        pk=pk,
    )
    user = request.user
    is_staff_or_admin = user.is_staff_role or user.is_admin_role
    is_involved = req.requester_id == user.id or req.item.author_id == user.id

    if not (is_staff_or_admin or is_involved):
        raise PermissionDenied("No tienes permiso para ver esta solicitud.")

    review_form = RecoveryReviewForm() if is_staff_or_admin else None
    delivery_record = getattr(req, "delivery_record", None)

    return render(
        request,
        "recovery/request_detail.html",
        {
            "req": req,
            "is_staff_or_admin": is_staff_or_admin,
            "review_form": review_form,
            "delivery_record": delivery_record,
        },
    )


@staff_or_admin_required
@require_POST
def recovery_request_review_view(request, pk):
    """Aprobación o rechazo de solicitud por parte del Personal Institucional o Administrador."""
    req = get_object_or_404(RecoveryRequest.objects.select_related("item", "requester"), pk=pk)

    if req.status == RecoveryRequest.RequestStatus.COMPLETED:
        messages.warning(request, "Esta solicitud ya fue completada con una entrega.")
        return redirect("recovery:detail", pk=req.pk)

    form = RecoveryReviewForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Datos de revisión inválidos.")
        return redirect("recovery:detail", pk=req.pk)

    decision = form.cleaned_data["decision"]
    notes = form.cleaned_data["review_notes"].strip()
    previous_status = req.status

    with transaction.atomic():
        req.status = decision
        req.reviewed_by = request.user
        req.review_notes = notes
        req.reviewed_at = timezone.now()
        req.save(update_fields=["status", "reviewed_by", "review_notes", "reviewed_at", "updated_at"])

        RecoveryRequestHistory.objects.create(
            recovery_request=req,
            previous_status=previous_status,
            new_status=decision,
            changed_by=request.user,
            comment=notes or f"Solicitud marcada como {req.get_status_display()}.",
        )

        item = req.item
        if decision == RecoveryRequest.RequestStatus.APPROVED:
            if not item.is_closed:
                item.status = Item.Status.IN_RECOVERY
                item.save(update_fields=["status", "updated_at"])
        elif decision == RecoveryRequest.RequestStatus.REJECTED:
            other_active = item.recovery_requests.filter(
                status__in=[RecoveryRequest.RequestStatus.PENDING, RecoveryRequest.RequestStatus.APPROVED]
            ).exclude(pk=req.pk).exists()
            if not other_active and not item.is_closed:
                item.status = Item.Status.PUBLISHED
                item.save(update_fields=["status", "updated_at"])

    req_url = reverse("recovery:detail", kwargs={"pk": req.pk})
    if decision == RecoveryRequest.RequestStatus.APPROVED:
        notify_user(
            req.requester,
            Notification.NotificationType.RECOVERY_APPROVED,
            f"¡Solicitud aprobada!: {req.item.title}",
            notes or "Tu solicitud de recuperación fue aprobada. Acércate a retirar el objeto con tu documento.",
            link=req_url,
        )
        messages.success(request, "Solicitud aprobada correctamente. Ya puedes registrar la entrega.")
    else:
        notify_user(
            req.requester,
            Notification.NotificationType.RECOVERY_REJECTED,
            f"Solicitud rechazada: {req.item.title}",
            notes or "Tu solicitud de recuperación no pudo ser validada.",
            link=req_url,
        )
        messages.info(request, "Solicitud rechazada y solicitante notificado.")

    log_activity(
        request.user,
        f"Solicitud {req.get_status_display().lower()}",
        f"Solicitud #{req.pk} sobre '{req.item.title}' -> {req.get_status_display()}.",
        target_url=req_url,
    )
    return redirect("recovery:detail", pk=req.pk)


@staff_or_admin_required
def delivery_create_view(request, item_pk=None, request_pk=None):
    """Registra la entrega física de un objeto y actualiza su estado a Entregado o Recuperado."""
    linked_request = None
    if request_pk:
        linked_request = get_object_or_404(
            RecoveryRequest.objects.select_related("item", "requester"),
            pk=request_pk,
        )
        item = linked_request.item
        if hasattr(linked_request, "delivery_record"):
            messages.info(request, "Esta solicitud ya tiene una entrega registrada.")
            return redirect("recovery:detail", pk=linked_request.pk)
    else:
        item = get_object_or_404(Item, pk=item_pk)

    if item.is_closed:
        messages.warning(request, f"El objeto '{item.title}' ya figura como {item.get_status_display()}.")
        return redirect("items:detail", pk=item.pk)

    initial = {}
    if linked_request:
        initial["recipient_name"] = linked_request.requester.display_name
        initial["recipient_document"] = linked_request.requester.institutional_id
        initial["final_status"] = (
            DeliveryRecord.FinalStatus.RECOVERED
            if item.publication_type == Item.PublicationType.LOST
            else DeliveryRecord.FinalStatus.DELIVERED
        )
    else:
        initial["final_status"] = DeliveryRecord.FinalStatus.DELIVERED

    form = DeliveryRecordForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            delivery = form.save(commit=False)
            delivery.item = item
            delivery.delivered_by = request.user
            if linked_request:
                delivery.recovery_request = linked_request
                delivery.recipient_user = linked_request.requester
            delivery.save()

            item.status = delivery.final_status
            item.save(update_fields=["status", "updated_at"])

            if linked_request:
                prev_status = linked_request.status
                linked_request.status = RecoveryRequest.RequestStatus.COMPLETED
                if not linked_request.reviewed_by:
                    linked_request.reviewed_by = request.user
                    linked_request.reviewed_at = timezone.now()
                linked_request.save(
                    update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"]
                )
                RecoveryRequestHistory.objects.create(
                    recovery_request=linked_request,
                    previous_status=prev_status,
                    new_status=RecoveryRequest.RequestStatus.COMPLETED,
                    changed_by=request.user,
                    comment=f"Objeto entregado a {delivery.recipient_name} (Doc: {delivery.recipient_document}).",
                )

            # Cerrar también reportes de hallazgo abiertos para este objeto
            item.found_reports.exclude(status=FoundReport.ReportStatus.RESOLVED).update(
                status=FoundReport.ReportStatus.RESOLVED
            )

        item_url = item.get_absolute_url()
        notify_user(
            item.author,
            Notification.NotificationType.ITEM_DELIVERED,
            f"Objeto {item.get_status_display().lower()}: {item.title}",
            f"Se registró la entrega oficial de '{item.title}' a {delivery.recipient_name}.",
            link=item_url,
        )
        if linked_request and linked_request.requester_id != item.author_id:
            notify_user(
                linked_request.requester,
                Notification.NotificationType.ITEM_DELIVERED,
                f"Entrega completada: {item.title}",
                f"Se registró tu retiro de '{item.title}' ({item.get_status_display()}).",
                link=reverse("recovery:detail", kwargs={"pk": linked_request.pk}),
            )

        log_activity(
            request.user,
            "Entrega registrada",
            f"Entregó '{item.title}' a {delivery.recipient_name} ({item.get_status_display()}).",
            target_url=item_url,
        )
        messages.success(
            request,
            f"Entrega registrada correctamente. El objeto '{item.title}' ahora figura como {item.get_status_display()}.",
        )
        if linked_request:
            return redirect("recovery:detail", pk=linked_request.pk)
        return redirect("recovery:delivery_history")

    return render(
        request,
        "recovery/delivery_form.html",
        {
            "form": form,
            "item": item,
            "linked_request": linked_request,
        },
    )


@staff_or_admin_required
def delivery_history_view(request):
    """Historial de todas las entregas y recuperaciones registradas."""
    query = request.GET.get("q", "").strip()
    deliveries = DeliveryRecord.objects.select_related(
        "item", "item__category", "delivered_by", "recipient_user", "recovery_request"
    ).all()

    if query:
        deliveries = deliveries.filter(
            Q(item__title__icontains=query)
            | Q(recipient_name__icontains=query)
            | Q(recipient_document__icontains=query)
        )

    return render(
        request,
        "recovery/delivery_history.html",
        {"deliveries": deliveries, "query": query},
    )
