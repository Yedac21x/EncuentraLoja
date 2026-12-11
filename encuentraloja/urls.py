from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("dashboard.urls")),
    path("cuentas/", include("accounts.urls")),
    path("objetos/", include("items.urls")),
    path("recuperacion/", include("recovery.urls")),
    path("notificaciones/", include("notifications.urls")),
]

# Servir archivos multimedia subidos en desarrollo (y si no se usa almacenamiento externo)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
