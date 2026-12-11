from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import admin_required, staff_or_admin_required
from dashboard.services import log_activity
from notifications.models import Notification
from notifications.services import notify_staff_and_admins, notify_user

from .forms import (
    AdminItemEditForm,
    CategoryForm,
    FoundReportForm,
    ItemFilterForm,
    ItemForm,
)
from .models import Category, FoundReport, Item, ItemPhoto


def _ensure_owner_or_admin(user, item):
    """Verifica en el backend que solo el autor o el administrador puedan modificar/eliminar."""
    if not (user.is_admin_role or item.author_id == user.id):
        raise PermissionDenied("Solo puedes modificar o eliminar tus propias publicaciones.")


def item_list_view(request):
    """Catálogo público con buscador y filtros avanzados."""
    form = ItemFilterForm(request.GET or None)
    items = Item.objects.select_related("category", "author").all()

    if form.is_valid():
        q = form.cleaned_data.get("q", "").strip()
        pub_type = form.cleaned_data.get("publication_type")
        category = form.cleaned_data.get("category")
        status = form.cleaned_data.get("status")
        date_from = form.cleaned_data.get("date_from")
        date_to = form.cleaned_data.get("date_to")

        if q:
            items = items.filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(location__icontains=q)
            )
        if pub_type:
            items = items.filter(publication_type=pub_type)
        if category:
            items = items.filter(category=category)
        if status:
            items = items.filter(status=status)
        if date_from:
            items = items.filter(incident_date__gte=date_from)
        if date_to:
            items = items.filter(incident_date__lte=date_to)

    paginator = Paginator(items, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "items/item_list.html",
        {
            "filter_form": form,
            "page_obj": page_obj,
            "total_results": items.count(),
            "categories": Category.objects.filter(is_active=True),
        },
    )


def item_detail_view(request, pk):
    """Detalle completo de un objeto, galería, estado y acciones según rol."""
    item = get_object_or_404(
        Item.objects.select_related("category", "author", "verified_by").prefetch_related("photos"),
        pk=pk,
    )
    can_edit = request.user.is_authenticated and (
        request.user.is_admin_role or item.author_id == request.user.id
    )
    can_manage_staff = request.user.is_authenticated and (
        request.user.is_staff_role or request.user.is_admin_role
    )
    can_request_recovery = (
        request.user.is_authenticated
        and not item.is_closed
        and item.author_id != request.user.id
        and item.publication_type == Item.PublicationType.FOUND
    )
    can_report_found = (
        request.user.is_authenticated
        and not item.is_closed
        and item.author_id != request.user.id
        and item.publication_type == Item.PublicationType.LOST
    )

    existing_request = None
    if request.user.is_authenticated:
        existing_request = item.recovery_requests.filter(requester=request.user).first()

    found_reports = []
    if can_edit or can_manage_staff:
        found_reports = item.found_reports.select_related("reporter").all()

    recovery_requests = []
    if can_manage_staff or can_edit:
        recovery_requests = item.recovery_requests.select_related("requester", "reviewed_by").all()

    return render(
        request,
        "items/item_detail.html",
        {
            "item": item,
            "can_edit": can_edit,
            "can_manage_staff": can_manage_staff,
            "can_request_recovery": can_request_recovery,
            "can_report_found": can_report_found,
            "existing_request": existing_request,
            "found_reports": found_reports,
            "recovery_requests": recovery_requests,
            "status_choices": Item.Status.choices,
        },
    )


@login_required
def item_create_view(request):
    """Publicar un nuevo objeto perdido o encontrado."""
    initial = {}
    if request.user.email or request.user.phone:
        initial["contact_info"] = request.user.phone or request.user.email

    form = ItemForm(request.POST or None, request.FILES or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.author = request.user
        item.status = Item.Status.PUBLISHED
        item.save()

        for extra_file in form.cleaned_data.get("extra_photos", []):
            ItemPhoto.objects.create(item=item, image=extra_file)

        log_activity(
            request.user,
            "Nueva publicación",
            f"{item.get_publication_type_display()}: {item.title}",
            target_url=item.get_absolute_url(),
        )
        messages.success(request, "Publicación creada exitosamente.")
        return redirect("items:detail", pk=item.pk)

    return render(request, "items/item_form.html", {"form": form, "is_edit": False})


@login_required
def item_edit_view(request, pk):
    """Edición de publicación restringida a su autor o al Administrador."""
    item = get_object_or_404(Item, pk=pk)
    _ensure_owner_or_admin(request.user, item)

    form_class = AdminItemEditForm if request.user.is_admin_role else ItemForm
    form = form_class(request.POST or None, request.FILES or None, instance=item)

    if request.method == "POST" and form.is_valid():
        old_status = item.status
        updated = form.save()
        for extra_file in form.cleaned_data.get("extra_photos", []):
            ItemPhoto.objects.create(item=updated, image=extra_file)

        if old_status != updated.status:
            notify_user(
                updated.author,
                Notification.NotificationType.STATUS_CHANGED,
                f"Estado actualizado: {updated.title}",
                f"Tu publicación cambió de estado a {updated.get_status_display()}.",
                link=updated.get_absolute_url(),
            )

        log_activity(
            request.user,
            "Publicación editada",
            f"Se actualizó '{updated.title}'.",
            target_url=updated.get_absolute_url(),
        )
        messages.success(request, "Publicación actualizada correctamente.")
        return redirect("items:detail", pk=updated.pk)

    return render(
        request,
        "items/item_form.html",
        {"form": form, "item": item, "is_edit": True},
    )


@login_required
def item_delete_view(request, pk):
    """Eliminación de publicación restringida a su autor o al Administrador."""
    item = get_object_or_404(Item, pk=pk)
    _ensure_owner_or_admin(request.user, item)

    if request.method == "POST":
        title = item.title
        item.delete()
        log_activity(request.user, "Publicación eliminada", f"Se eliminó '{title}'.")
        messages.success(request, f"La publicación '{title}' fue eliminada.")
        if request.user.is_admin_role:
            return redirect("items:list")
        return redirect("dashboard:role_redirect")

    return render(request, "items/item_confirm_delete.html", {"item": item})


@login_required
@require_POST
def item_photo_delete_view(request, pk):
    """Elimina una fotografía adicional de la galería si el usuario es autor o Admin."""
    photo = get_object_or_404(ItemPhoto, pk=pk)
    _ensure_owner_or_admin(request.user, photo.item)
    item_pk = photo.item_id
    photo.delete()
    messages.success(request, "Fotografía adicional eliminada.")
    return redirect("items:edit", pk=item_pk)


@staff_or_admin_required
@require_POST
def item_verify_view(request, pk):
    """Permite al Personal Institucional o Administrador verificar un objeto encontrado."""
    item = get_object_or_404(Item, pk=pk)
    item.is_verified = True
    item.verified_by = request.user
    item.verified_at = timezone.now()
    if item.status == Item.Status.IN_REVIEW:
        item.status = Item.Status.PUBLISHED
    item.save(update_fields=["is_verified", "verified_by", "verified_at", "status"])

    notify_user(
        item.author,
        Notification.NotificationType.STATUS_CHANGED,
        f"Objeto verificado: {item.title}",
        "El personal institucional ha verificado tu publicación.",
        link=item.get_absolute_url(),
    )
    log_activity(
        request.user,
        "Objeto verificado",
        f"Verificó la publicación '{item.title}'.",
        target_url=item.get_absolute_url(),
    )
    messages.success(request, f"'{item.title}' fue marcado como verificado por la institución.")
    return redirect("items:detail", pk=item.pk)


@staff_or_admin_required
@require_POST
def item_change_status_view(request, pk):
    """Permite al Personal Institucional o Administrador actualizar el estado de una publicación."""
    item = get_object_or_404(Item, pk=pk)
    new_status = request.POST.get("status")
    valid_statuses = {choice[0] for choice in Item.Status.choices}

    if new_status not in valid_statuses:
        messages.error(request, "Estado inválido.")
        return redirect("items:detail", pk=item.pk)

    if item.status != new_status:
        item.status = new_status
        item.save(update_fields=["status", "updated_at"])
        notify_user(
            item.author,
            Notification.NotificationType.STATUS_CHANGED,
            f"Cambio de estado: {item.title}",
            f"El estado de tu publicación ahora es: {item.get_status_display()}.",
            link=item.get_absolute_url(),
        )
        log_activity(
            request.user,
            "Cambio de estado",
            f"'{item.title}' pasó a {item.get_status_display()}.",
            target_url=item.get_absolute_url(),
        )
        messages.success(request, f"Estado actualizado a {item.get_status_display()}.")

    return redirect("items:detail", pk=item.pk)


@login_required
def found_report_create_view(request, pk):
    """Permite a un estudiante/usuario reportar que encontró un objeto perdido publicado por otra persona."""
    item = get_object_or_404(Item, pk=pk)
    if item.author_id == request.user.id:
        messages.warning(request, "No puedes reportar un hallazgo sobre tu propia publicación; edítala si ya lo encontraste.")
        return redirect("items:detail", pk=item.pk)
    if item.publication_type != Item.PublicationType.LOST or item.is_closed:
        messages.error(request, "Solo se pueden reportar hallazgos sobre objetos perdidos activos.")
        return redirect("items:detail", pk=item.pk)

    initial = {"contact_info": request.user.phone or request.user.email}
    form = FoundReportForm(request.POST or None, request.FILES or None, initial=initial)

    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.item = item
        report.reporter = request.user
        report.save()

        if item.status == Item.Status.PUBLISHED:
            item.status = Item.Status.IN_REVIEW
            item.save(update_fields=["status", "updated_at"])

        notify_user(
            item.author,
            Notification.NotificationType.FOUND_REPORT,
            f"¡Posible hallazgo de '{item.title}'!",
            f"{request.user.display_name} reportó haber encontrado tu objeto en {report.found_location}.",
            link=item.get_absolute_url(),
        )
        notify_staff_and_admins(
            Notification.NotificationType.FOUND_REPORT,
            f"Reporte de hallazgo: {item.title}",
            f"{request.user.display_name} reportó el hallazgo de un objeto perdido.",
            link=item.get_absolute_url(),
            exclude_user=request.user,
        )
        log_activity(
            request.user,
            "Reporte de hallazgo",
            f"Reportó haber encontrado '{item.title}' en {report.found_location}.",
            target_url=item.get_absolute_url(),
        )
        messages.success(
            request,
            "¡Gracias por tu honestidad! Se notificó al propietario y al personal institucional.",
        )
        return redirect("items:detail", pk=item.pk)

    return render(
        request,
        "items/found_report_form.html",
        {"form": form, "item": item},
    )


# --- Gestión de categorías (solo Administrador) ---

@admin_required
def category_list_view(request):
    categories = Category.objects.all().order_by("name")
    return render(request, "items/category_list.html", {"categories": categories})


@admin_required
def category_create_view(request):
    form = CategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cat = form.save()
        log_activity(request.user, "Categoría creada", f"Nueva categoría: {cat.name}")
        messages.success(request, f"Categoría '{cat.name}' creada correctamente.")
        return redirect("items:category_list")
    return render(request, "items/category_form.html", {"form": form, "is_edit": False})


@admin_required
def category_edit_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == "POST" and form.is_valid():
        cat = form.save()
        log_activity(request.user, "Categoría editada", f"Categoría actualizada: {cat.name}")
        messages.success(request, f"Categoría '{cat.name}' actualizada.")
        return redirect("items:category_list")
    return render(
        request,
        "items/category_form.html",
        {"form": form, "category": category, "is_edit": True},
    )


@admin_required
@require_POST
def category_delete_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if category.items.exists():
        category.is_active = False
        category.save(update_fields=["is_active"])
        messages.warning(
            request,
            f"La categoría '{category.name}' tiene publicaciones asociadas, por lo que fue desactivada en lugar de eliminarse.",
        )
    else:
        name = category.name
        category.delete()
        log_activity(request.user, "Categoría eliminada", f"Se eliminó la categoría {name}.")
        messages.success(request, f"Categoría '{name}' eliminada.")
    return redirect("items:category_list")
