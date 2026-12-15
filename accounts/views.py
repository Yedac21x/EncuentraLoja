
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from dashboard.services import log_activity
from items.models import Item
from recovery.models import RecoveryRequest

from .forms import (
    AdminUserCreateForm,
    AdminUserEditForm,
    CustomPasswordChangeForm,
    LoginForm,
    ProfileUpdateForm,
    StudentRegisterForm,
)
from .models import User
from .permissions import admin_required

def _get_dashboard_url_for_user(user) -> str:
    if user.is_admin_role:
        return "dashboard:admin_dashboard"
    if user.is_staff_role:
        return "dashboard:staff_dashboard"
    return "dashboard:student_dashboard"

def login_view(request):
    """Inicio de sesión por usuario o correo electrónico."""
    if request.user.is_authenticated:
        return redirect(_get_dashboard_url_for_user(request.user))

    form = LoginForm(request=request, data=request.POST or None)
    next_url = request.POST.get("next") or request.GET.get("next", "")

    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)

        if form.cleaned_data.get("remember_me"):
            request.session.set_expiry(1209600)
        else:
            request.session.set_expiry(0)

        log_activity(
            user,
            "Inicio de sesión",
            f"Ingreso al sistema ({user.get_role_display()})."
        )

        messages.success(
            request,
            f"¡Bienvenido de nuevo, {user.display_name}!"
        )

        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()}
        ):
            return redirect(next_url)

        return redirect(_get_dashboard_url_for_user(user))

    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": next_url},
    )

def register_view(request):
    """Registro público de estudiantes."""
    if request.user.is_authenticated:
        return redirect(_get_dashboard_url_for_user(request.user))

    form = StudentRegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save()

        login(
            request,
            user,
            backend="accounts.backends.EmailOrUsernameBackend"
        )

        log_activity(
            user,
            "Registro de estudiante",
            f"Nueva cuenta estudiantil: {user.username}"
        )

        messages.success(
            request,
            "¡Cuenta creada con éxito! Bienvenido a EncuentraLoja.",
        )

        return redirect("dashboard:student_dashboard")

    return render(request, "accounts/register.html", {"form": form})

@require_POST
def logout_view(request):
    """Cierra la sesión actual."""
    if request.user.is_authenticated:
        log_activity(
            request.user,
            "Cierre de sesión",
            f"Usuario {request.user.username} cerró sesión."
        )
        logout(request)
        messages.info(request, "Has cerrado sesión correctamente.")

    return redirect("dashboard:home")

@login_required
def profile_view(request):
    """Actualización del perfil y consulta de publicaciones."""
    form = ProfileUpdateForm(
        request.POST or None,
        instance=request.user
    )

    if request.method == "POST" and form.is_valid():
        form.save()

        log_activity(
            request.user,
            "Actualización de perfil",
            "El usuario actualizó su información personal."
        )

        messages.success(
            request,
            "Tu perfil ha sido actualizado correctamente."
        )

        return redirect("accounts:profile")

    my_items = (
        Item.objects.filter(author=request.user)
        .select_related("category")[:10]
    )

    my_requests = (
        RecoveryRequest.objects.filter(requester=request.user)
        .select_related("item", "item__category")[:10]
    )

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "my_items": my_items,
            "my_requests": my_requests,
        },
    )

@login_required
def password_change_view(request):
    """Cambio de contraseña."""
    form = CustomPasswordChangeForm(
        user=request.user,
        data=request.POST or None
    )

    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)

        log_activity(
            user,
            "Cambio de contraseña",
            "El usuario cambió su contraseña de acceso."
        )

        messages.success(
            request,
            "Tu contraseña ha sido actualizada correctamente."
        )

        return redirect("accounts:profile")

    return render(
        request,
        "accounts/password_change.html",
        {"form": form},
    )

@admin_required
def admin_user_list_view(request):
    """Listado y gestión de usuarios."""
    query = request.GET.get("q", "").strip()
    role_filter = request.GET.get("role", "").strip()
    active_filter = request.GET.get("active", "").strip()

    users = User.objects.all().order_by("-date_joined")

    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(institutional_id__icontains=query)
        )

    if role_filter in {
        User.Role.ADMIN,
        User.Role.STUDENT,
        User.Role.STAFF
    }:
        users = users.filter(role=role_filter)

    if active_filter == "1":
        users = users.filter(is_active=True)
    elif active_filter == "0":
        users = users.filter(is_active=False)

    return render(
        request,
        "accounts/admin_user_list.html",
        {
            "users_list": users,
            "query": query,
            "role_filter": role_filter,
            "active_filter": active_filter,
            "roles": User.Role.choices,
        },
    )

@admin_required
def admin_user_create_view(request):
    """Creación de usuarios por el administrador."""
    form = AdminUserCreateForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        new_user = form.save()

        log_activity(
            request.user,
            "Usuario creado",
            f"Se creó el usuario {new_user.username} con rol {new_user.get_role_display()}.",
        )

        messages.success(
            request,
            f"Usuario {new_user.username} creado correctamente."
        )

        return redirect("accounts:admin_user_list")

    return render(
        request,
        "accounts/admin_user_form.html",
        {"form": form, "is_edit": False},
    )

@admin_required
def admin_user_edit_view(request, pk):
    """Edición de usuarios."""
    target_user = get_object_or_404(User, pk=pk)

    form = AdminUserEditForm(
        request.POST or None,
        instance=target_user
    )

    if request.method == "POST" and form.is_valid():
        edited_user = form.save()

        if target_user == request.user and not edited_user.is_active:
            edited_user.is_active = True
            edited_user.save(update_fields=["is_active"])

            messages.warning(
                request,
                "No puedes desactivar tu propia cuenta administrativa."
            )

        log_activity(
            request.user,
            "Usuario editado",
            f"Actualizó a {edited_user.username} (Rol: {edited_user.get_role_display()}).",
        )

        messages.success(
            request,
            f"Usuario {edited_user.username} actualizado."
        )

        return redirect("accounts:admin_user_list")

    return render(
        request,
        "accounts/admin_user_form.html",
        {
            "form": form,
            "target_user": target_user,
            "is_edit": True,
        },
    )

@admin_required
@require_POST
def admin_user_toggle_active_view(request, pk):
    """Activa o desactiva una cuenta."""
    target_user = get_object_or_404(User, pk=pk)

    if target_user == request.user:
        messages.error(
            request,
            "No puedes desactivar tu propia cuenta mientras estás en sesión."
        )
        return redirect("accounts:admin_user_list")

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=["is_active"])

    estado = "activada" if target_user.is_active else "desactivada"

    log_activity(
        request.user,
        "Estado de usuario modificado",
        f"Cuenta {target_user.username} {estado}.",
    )

    messages.success(
        request,
        f"La cuenta de {target_user.username} fue {estado}."
    )

    return redirect("accounts:admin_user_list")
@admin_required
@require_POST
def admin_user_delete_view(request, pk):
    """Elimina una cuenta de usuario."""
    target_user = get_object_or_404(User, pk=pk)

    if target_user == request.user:
        messages.error(
            request,
            "No puedes eliminar tu propia cuenta mientras estás en sesión."
        )
        return redirect("accounts:admin_user_list")

    username = target_user.username
    target_user.delete()

    log_activity(
        request.user,
        "Usuario eliminado",
        f"Cuenta {username} eliminada permanentemente.",
    )

    messages.success(
        request,
        f"La cuenta de {username} fue eliminada correctamente."
    )

    return redirect("accounts:admin_user_list")

