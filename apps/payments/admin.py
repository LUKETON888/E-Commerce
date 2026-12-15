from django.contrib import admin
from apps.payments.models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "provider", "amount", "status", "signature_verified", "created_at")
    list_filter = ("provider", "status", "signature_verified")
