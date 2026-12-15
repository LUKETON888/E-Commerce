from django.urls import path
from apps.dashboard import views

app_name = "dashboard"

urlpatterns = [
    path("", views.overview_view, name="overview"),
    path("products/", views.product_list_view, name="products"),
    path("products/add/", views.product_create_view, name="product_add"),
    path("products/<int:pk>/edit/", views.product_edit_view, name="product_edit"),
    path("products/<int:pk>/delete/", views.product_delete_view, name="product_delete"),
    path("products/<int:pk>/inventory/", views.product_inventory_update_view, name="product_inventory"),
    path("categories/", views.category_list_view, name="categories"),
    path("categories/<int:pk>/edit/", views.category_edit_view, name="category_edit"),
    path("categories/<int:pk>/delete/", views.category_delete_view, name="category_delete"),
    path("customers/", views.customer_list_view, name="customers"),
    path("orders/", views.order_list_view, name="orders"),
    path("orders/<str:order_number>/", views.order_detail_view, name="order_detail"),
]
