from django.urls import path
from apps.products import views

app_name = "products"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("products/", views.product_list_view, name="list"),
    path("products/<slug:slug>/", views.product_detail_view, name="detail"),
]
