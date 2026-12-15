from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views

app_name = "accounts"

urlpatterns = [
    path("iniciar-sesion/", views.login_view, name="login"),
    path("registro/", views.register_view, name="register"),
    path("cerrar-sesion/", views.logout_view, name="logout"),
    path("perfil/", views.profile_view, name="profile"),
    path("perfil/cambiar-contrasena/", views.password_change_view, name="password_change"),
    # Recuperación de contraseña
    path(
        "recuperar-contrasena/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset_form.html",
            email_template_name="accounts/password_reset_email.txt",
            subject_template_name="accounts/password_reset_subject.txt",
            success_url=reverse_lazy("accounts:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "recuperar-contrasena/enviado/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="accounts/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "recuperar-contrasena/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="accounts/password_reset_confirm.html",
            success_url=reverse_lazy("accounts:password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "recuperar-contrasena/completado/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="accounts/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),
    # Administración de usuarios (solo Administrador)
    path("admin/usuarios/", views.admin_user_list_view, name="admin_user_list"),
    path("admin/usuarios/nuevo/", views.admin_user_create_view, name="admin_user_create"),
    path("admin/usuarios/<int:pk>/editar/", views.admin_user_edit_view, name="admin_user_edit"),
    path(
        "admin/usuarios/<int:pk>/estado/",
        views.admin_user_toggle_active_view,
        name="admin_user_toggle_active",
    ),
    path(
        "admin/usuarios/<int:pk>/eliminar/",
        views.admin_user_delete_view,
        name="admin_user_delete",
    ),
]
