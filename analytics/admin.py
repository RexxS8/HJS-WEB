from django.contrib import admin

from .models import ClickEvent


@admin.register(ClickEvent)
class ClickEventAdmin(admin.ModelAdmin):
    list_display = ("platform", "product", "referer", "created_at")
    list_filter = ("platform", "created_at")
    search_fields = ("product__name", "referer")
    readonly_fields = ("product", "platform", "referer", "created_at")
