from django.contrib import admin

from .models import ItemActivity, PantryItem


@admin.register(PantryItem)
class PantryItemAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "owner",
        "category",
        "quantity",
        "unit",
        "expiry_date",
        "status",
    )
    list_filter = ("status", "category", "expiry_date")
    search_fields = ("name", "owner__username", "location")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ItemActivity)
class ItemActivityAdmin(admin.ModelAdmin):
    list_display = ("item", "owner", "action", "quantity", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("item__name", "owner__username")
    readonly_fields = ("owner", "item", "action", "quantity", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
