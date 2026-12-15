from django.urls import path
from apps.payments import views

app_name = "payments"

urlpatterns = [
    path("process/<str:order_number>/", views.payment_process_view, name="process"),
    path("webhook/<str:provider>/", views.payment_webhook_view, name="webhook"),
]
