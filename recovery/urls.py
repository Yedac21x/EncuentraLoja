from django.urls import path

from . import views

app_name = "recovery"

urlpatterns = [
    path("solicitar/<int:item_pk>/", views.recovery_request_create_view, name="create"),
    path("mis-solicitudes/", views.my_requests_view, name="my_requests"),
    path("solicitudes/", views.staff_request_list_view, name="staff_list"),
    path("solicitudes/<int:pk>/", views.recovery_request_detail_view, name="detail"),
    path("solicitudes/<int:pk>/revisar/", views.recovery_request_review_view, name="review"),
    path("entregar/objeto/<int:item_pk>/", views.delivery_create_view, name="deliver_item"),
    path("entregar/solicitud/<int:request_pk>/", views.delivery_create_view, name="deliver_request"),
    path("historial-entregas/", views.delivery_history_view, name="delivery_history"),
]
