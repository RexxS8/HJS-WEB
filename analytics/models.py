from django.db import models
from django.utils import timezone


class ClickEvent(models.Model):
    """Tracks every outbound click to marketplaces, WhatsApp, and social channels."""

    class Platform(models.TextChoices):
        SHOPEE = "shopee", "Shopee"
        TOKOPEDIA = "tokopedia", "Tokopedia"
        TIKTOK_SHOP = "tiktok_shop", "TikTok Shop"
        WHATSAPP = "whatsapp", "WhatsApp"
        INSTAGRAM = "instagram", "Instagram"
        TIKTOK_SOCIAL = "tiktok_social", "TikTok"

    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="click_events",
        verbose_name="Produk",
    )
    platform = models.CharField(
        "Platform Tujuan",
        max_length=20,
        choices=Platform.choices,
        db_index=True,
    )
    referer = models.CharField("Halaman Asal (Referer)", max_length=500, blank=True)
    created_at = models.DateTimeField("Waktu Klik", default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Klik Keluar"
        verbose_name_plural = "Riwayat Klik Keluar"
        indexes = [
            models.Index(fields=["platform", "created_at"]),
            models.Index(fields=["product", "created_at"]),
        ]

    def __str__(self) -> str:
        target = self.product.name if self.product else "Global / Toko"
        return f"{self.get_platform_display()} - {target} ({self.created_at:%Y-%m-%d %H:%M})"
