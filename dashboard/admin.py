from django.contrib import admin

from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("action", "actor", "created_at")
    list_filter = ("created_at",)
    search_fields = ("action", "detail", "actor__username")
