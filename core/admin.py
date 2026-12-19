from django.contrib import admin

from .models import HeroBanner, SiteSetting, SocialPost


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ("store_name", "whatsapp_number", "updated_at")

    def has_add_permission(self, request):
        return not SiteSetting.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HeroBanner)
class HeroBannerAdmin(admin.ModelAdmin):
    list_display = ("title", "badge_text", "order", "is_active")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "subtitle", "badge_text")


@admin.register(SocialPost)
class SocialPostAdmin(admin.ModelAdmin):
    list_display = ("title", "platform", "order", "is_active")
    list_editable = ("order", "is_active")
    list_filter = ("platform", "is_active")
    search_fields = ("title",)
