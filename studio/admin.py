
from django.contrib import admin
from .models import CraftOrder, MaterialCost, StudioProfile


class MaterialCostInline(admin.TabularInline):
    model = MaterialCost
    extra = 1


@admin.register(CraftOrder)
class CraftOrderAdmin(admin.ModelAdmin):
    list_display = (
        "item_title",
        "client_name",
        "status",
        "due_date",
        "quoted_price",
        "deposit_paid",
        "owner",
    )
    list_filter = ("status", "due_date")
    search_fields = ("item_title", "client_name", "custom_specs")
    inlines = [MaterialCostInline]


@admin.register(StudioProfile)
class StudioProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role")
    list_filter = ("role",)