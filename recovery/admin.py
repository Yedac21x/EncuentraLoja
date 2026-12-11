from django.contrib import admin

from .models import DeliveryRecord, RecoveryRequest, RecoveryRequestHistory


class RecoveryRequestHistoryInline(admin.TabularInline):
    model = RecoveryRequestHistory
    extra = 0
    readonly_fields = ("previous_status", "new_status", "changed_by", "comment", "created_at")


@admin.register(RecoveryRequest)
class RecoveryRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "item", "requester", "status", "reviewed_by", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("item__title", "requester__username", "ownership_reason")
    inlines = [RecoveryRequestHistoryInline]


@admin.register(DeliveryRecord)
class DeliveryRecordAdmin(admin.ModelAdmin):
    list_display = ("item", "recipient_name", "recipient_document", "final_status", "delivered_by", "delivered_at")
    list_filter = ("final_status", "delivered_at")
    search_fields = ("item__title", "recipient_name", "recipient_document")
