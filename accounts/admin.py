from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "is_active", "date_joined")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name", "institutional_id")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Información Institucional", {"fields": ("role", "phone", "institutional_id", "department")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Información Institucional", {"fields": ("email", "first_name", "last_name", "role", "phone", "institutional_id", "department")}),
    )
