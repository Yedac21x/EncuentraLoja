from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("panel/", views.role_redirect_view, name="role_redirect"),
    path("panel/admin/", views.admin_dashboard_view, name="admin_dashboard"),
    path("panel/admin/reportes/", views.admin_reports_view, name="admin_reports"),
    path("panel/admin/actividad/", views.admin_activity_view, name="admin_activity"),
    path("panel/estudiante/", views.student_dashboard_view, name="student_dashboard"),
    path("panel/personal/", views.staff_dashboard_view, name="staff_dashboard"),
]
