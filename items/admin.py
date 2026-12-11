from django.contrib import admin

from .models import Category, FoundReport, Item, ItemPhoto


class ItemPhotoInline(admin.TabularInline):
    model = ItemPhoto
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("title", "publication_type", "category", "status", "author", "is_verified", "incident_date", "created_at")
    list_filter = ("publication_type", "status", "category", "is_verified")
    search_fields = ("title", "description", "location", "author__username")
    inlines = [ItemPhotoInline]


@admin.register(FoundReport)
class FoundReportAdmin(admin.ModelAdmin):
    list_display = ("item", "reporter", "found_location", "found_date", "status", "created_at")
    list_filter = ("status", "found_date")
    search_fields = ("item__title", "reporter__username", "found_location")
