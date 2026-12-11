import csv
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.models import User
from accounts.permissions import admin_required, role_required, staff_or_admin_required
from items.models import Category, FoundReport, Item
from recovery.models import DeliveryRecord, RecoveryRequest

from .models import ActivityLog


def home_view(request):
    """Página de inicio pública de EncuentraLoja con estadísticas reales y publicaciones recientes."""
    stats = {
        "lost_count": Item.objects.filter(publication_type=Item.PublicationType.LOST).count(),
        "found_count": Item.objects.filter(publication_type=Item.PublicationType.FOUND).count(),
        "recovered_count": Item.objects.filter(
            status__in=[Item.Status.RECOVERED, Item.Status.DELIVERED]
        ).count(),
        "total_items": Item.objects.count(),
    }
    recent_items = (
        Item.objects.select_related("category", "author")
        .order_by("-created_at")[:6]
    )
    categories = (
        Category.objects.filter(is_active=True)
        .annotate(item_count=Count("items"))
        .order_by("name")
    )
    return render(
        request,
        "dashboard/home.html",
        {
            "stats": stats,
            "recent_items": recent_items,
            "categories": categories,
        },
    )


@login_required
def role_redirect_view(request):
    """Redirige al usuario al panel correspondiente según su rol."""
    user = request.user
    if user.is_admin_role:
        return redirect("dashboard:admin_dashboard")
    if user.is_staff_role:
        return redirect("dashboard:staff_dashboard")
    return redirect("dashboard:student_dashboard")


@admin_required
def admin_dashboard_view(request):
    """Dashboard principal del Administrador con métricas, gráficos y supervisión."""
    total_users = User.objects.count()
    total_items = Item.objects.count()
    lost_items = Item.objects.filter(publication_type=Item.PublicationType.LOST).count()
    found_items = Item.objects.filter(publication_type=Item.PublicationType.FOUND).count()
    recovered_items = Item.objects.filter(
        status__in=[Item.Status.RECOVERED, Item.Status.DELIVERED]
    ).count()
    pending_requests_count = RecoveryRequest.objects.filter(
        status=RecoveryRequest.RequestStatus.PENDING
    ).count()
    pending_reports_count = FoundReport.objects.filter(
        status=FoundReport.ReportStatus.PENDING
    ).count()

    # Datos para gráficos
    category_stats = (
        Category.objects.annotate(total=Count("items"))
        .order_by("-total", "name")
    )
    category_chart_data = {
        "labels": [c.name for c in category_stats],
        "counts": [c.total for c in category_stats],
    }

    status_chart_data = {
        "labels": ["Perdidos", "Encontrados", "Recuperados / Entregados"],
        "counts": [lost_items, found_items, recovered_items],
    }

    six_months_ago = timezone.now() - timedelta(days=180)
    monthly_qs = (
        Item.objects.filter(created_at__gte=six_months_ago)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )
    monthly_chart_data = {
        "labels": [entry["month"].strftime("%b %Y") for entry in monthly_qs if entry["month"]],
        "counts": [entry["total"] for entry in monthly_qs if entry["month"]],
    }

    recent_items = Item.objects.select_related("category", "author").order_by("-created_at")[:6]
    recent_users = User.objects.order_by("-date_joined")[:6]
    pending_requests = (
        RecoveryRequest.objects.filter(status=RecoveryRequest.RequestStatus.PENDING)
        .select_related("item", "requester")
        .order_by("-created_at")[:6]
    )
    recent_activities = ActivityLog.objects.select_related("actor").order_by("-created_at")[:8]
    recent_deliveries = DeliveryRecord.objects.select_related("item", "delivered_by").order_by("-delivered_at")[:5]

    return render(
        request,
        "dashboard/admin_dashboard.html",
        {
            "stats": {
                "total_users": total_users,
                "total_items": total_items,
                "lost_items": lost_items,
                "found_items": found_items,
                "recovered_items": recovered_items,
                "pending_requests": pending_requests_count,
                "pending_reports": pending_reports_count,
            },
            "category_chart_data": category_chart_data,
            "status_chart_data": status_chart_data,
            "monthly_chart_data": monthly_chart_data,
            "recent_items": recent_items,
            "recent_users": recent_users,
            "pending_requests": pending_requests,
            "recent_activities": recent_activities,
            "recent_deliveries": recent_deliveries,
            "categories": category_stats,
        },
    )


@admin_required
def admin_reports_view(request):
    """Reportes generales, estadísticas detalladas y exportación CSV para el Administrador."""
    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="encuentraloja_reporte_objetos.csv"'
        response.write("\ufeff")  # BOM para correcta visualización de tildes en Excel
        writer = csv.writer(response)
        writer.writerow(
            [
                "ID",
                "Título",
                "Tipo",
                "Categoría",
                "Estado",
                "Lugar",
                "Fecha Incidente",
                "Verificado",
                "Autor",
                "Fecha Publicación",
            ]
        )
        for item in Item.objects.select_related("category", "author").all():
            writer.writerow(
                [
                    item.pk,
                    item.title,
                    item.get_publication_type_display(),
                    item.category.name,
                    item.get_status_display(),
                    item.location,
                    item.incident_date.isoformat(),
                    "Sí" if item.is_verified else "No",
                    item.author.display_name,
                    item.created_at.strftime("%Y-%m-%d %H:%M"),
                ]
            )
        return response

    found_reports = FoundReport.objects.select_related("item", "reporter").order_by("-created_at")
    recovered_items = Item.objects.filter(
        status__in=[Item.Status.RECOVERED, Item.Status.DELIVERED]
    ).select_related("category", "author")
    deliveries = DeliveryRecord.objects.select_related("item", "delivered_by").order_by("-delivered_at")

    return render(
        request,
        "dashboard/admin_reports.html",
        {
            "found_reports": found_reports,
            "recovered_items": recovered_items,
            "deliveries": deliveries,
        },
    )


@admin_required
def admin_activity_view(request):
    """Supervisión completa de actividad del sistema."""
    logs = ActivityLog.objects.select_related("actor").all()
    paginator = Paginator(logs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/admin_activity.html", {"page_obj": page_obj})


@role_required(User.Role.STUDENT)
def student_dashboard_view(request):
    """Dashboard personalizado del Estudiante."""
    user = request.user
    my_items_qs = Item.objects.filter(author=user).select_related("category")
    my_requests_qs = RecoveryRequest.objects.filter(requester=user).select_related("item")

    stats = {
        "my_total_items": my_items_qs.count(),
        "my_lost_items": my_items_qs.filter(publication_type=Item.PublicationType.LOST).count(),
        "my_found_items": my_items_qs.filter(publication_type=Item.PublicationType.FOUND).count(),
        "my_total_requests": my_requests_qs.count(),
        "my_pending_requests": my_requests_qs.filter(
            status=RecoveryRequest.RequestStatus.PENDING
        ).count(),
    }

    recent_publications = Item.objects.select_related("category", "author").order_by("-created_at")[:6]
    my_recent_items = my_items_qs.order_by("-created_at")[:5]
    my_recent_requests = my_requests_qs.order_by("-created_at")[:5]
    my_activities = ActivityLog.objects.filter(actor=user).order_by("-created_at")[:8]

    return render(
        request,
        "dashboard/student_dashboard.html",
        {
            "stats": stats,
            "recent_publications": recent_publications,
            "my_recent_items": my_recent_items,
            "my_recent_requests": my_recent_requests,
            "my_activities": my_activities,
        },
    )


@staff_or_admin_required
def staff_dashboard_view(request):
    """Dashboard operativo del Personal Institucional."""
    pending_review_items = (
        Item.objects.filter(
            Q(status=Item.Status.IN_REVIEW)
            | Q(publication_type=Item.PublicationType.FOUND, is_verified=False, status=Item.Status.PUBLISHED)
        )
        .select_related("category", "author")
        .order_by("-created_at")
    )

    recovery_requests = (
        RecoveryRequest.objects.filter(
            status__in=[RecoveryRequest.RequestStatus.PENDING, RecoveryRequest.RequestStatus.APPROVED]
        )
        .select_related("item", "requester")
        .order_by("-created_at")
    )

    found_items = (
        Item.objects.filter(publication_type=Item.PublicationType.FOUND)
        .exclude(status__in=[Item.Status.RECOVERED, Item.Status.DELIVERED])
        .select_related("category", "author")
        .order_by("-created_at")[:8]
    )

    found_reports = (
        FoundReport.objects.exclude(status=FoundReport.ReportStatus.RESOLVED)
        .select_related("item", "reporter")
        .order_by("-created_at")[:8]
    )

    deliveries = DeliveryRecord.objects.select_related("item", "delivered_by").order_by("-delivered_at")[:10]

    stats = {
        "pending_review": pending_review_items.count(),
        "pending_requests": RecoveryRequest.objects.filter(
            status=RecoveryRequest.RequestStatus.PENDING
        ).count(),
        "approved_waiting_delivery": RecoveryRequest.objects.filter(
            status=RecoveryRequest.RequestStatus.APPROVED
        ).count(),
        "found_active": Item.objects.filter(publication_type=Item.PublicationType.FOUND)
        .exclude(status__in=[Item.Status.RECOVERED, Item.Status.DELIVERED])
        .count(),
        "delivered_total": DeliveryRecord.objects.count(),
    }

    return render(
        request,
        "dashboard/staff_dashboard.html",
        {
            "stats": stats,
            "pending_review_items": pending_review_items[:10],
            "recovery_requests": recovery_requests[:12],
            "found_items": found_items,
            "found_reports": found_reports,
            "deliveries": deliveries,
        },
    )
