from django.contrib import admin
from apps.notifications.models import OrderEvent


@admin.register(OrderEvent)
class OrderEventAdmin(admin.ModelAdmin):
    list_display = ("order", "event_type", "dynamo_synced", "created_at")
    list_filter = ("event_type", "dynamo_synced")
