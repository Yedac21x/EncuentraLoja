from django.urls import path

from . import views

app_name = "items"

urlpatterns = [
    path("", views.item_list_view, name="list"),
    path("publicar/", views.item_create_view, name="create"),
    path("<int:pk>/", views.item_detail_view, name="detail"),
    path("<int:pk>/editar/", views.item_edit_view, name="edit"),
    path("<int:pk>/eliminar/", views.item_delete_view, name="delete"),
    path("fotos/<int:pk>/eliminar/", views.item_photo_delete_view, name="photo_delete"),
    path("<int:pk>/verificar/", views.item_verify_view, name="verify"),
    path("<int:pk>/estado/", views.item_change_status_view, name="change_status"),
    path("<int:pk>/reportar-hallazgo/", views.found_report_create_view, name="report_found"),
    # Gestión de categorías (solo Administrador)
    path("categorias/", views.category_list_view, name="category_list"),
    path("categorias/nueva/", views.category_create_view, name="category_create"),
    path("categorias/<int:pk>/editar/", views.category_edit_view, name="category_edit"),
    path("categorias/<int:pk>/eliminar/", views.category_delete_view, name="category_delete"),
]
