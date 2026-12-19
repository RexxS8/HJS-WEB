from django.db import models

from .utils import normalize_whatsapp_number, optimize_uploaded_image, validate_image_file


class SiteSetting(models.Model):
    """Singleton configuration model for Heri Jaya Sun (HJS)."""

    store_name = models.CharField("Nama Toko", max_length=120, default="Heri Jaya Sun (HJS)")
    tagline = models.CharField(
        "Tagline Toko",
        max_length=200,
        default="Pusat Grosir & Eceran Fashion Wanita & Baju Tidur Termurah",
    )
    logo = models.ImageField(
        "Logo Toko",
        upload_to="branding/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    about_text = models.TextField(
        "Tentang Toko",
        default=(
            "Heri Jaya Sun (Herijayasun Official Shop) adalah pusat grosir dan eceran "
            "fashion wanita serta baju tidur (sleepwear) termurah dan terpercaya. "
            "Tersedia pilihan lengkap Piyama, Daster, Setelan Wanita, Kimono, hingga Set Baju Hamil "
            "dari ukuran All Size sampai Jumbo (max BB 75kg). Melayani eceran, paket grosir, dan open reseller!"
        ),
    )

    # WhatsApp & Templates
    whatsapp_number = models.CharField(
        "Nomor WhatsApp (Format 628xxx)",
        max_length=25,
        default="6281234567890",
        help_text="Gunakan format internasional tanpa tanda +, contoh: 6281234567890",
    )
    wa_default_message_retail = models.TextField(
        "Template Pesan WA Eceran / Tanya Produk",
        default="Halo Admin Heri Jaya Sun (HJS), saya tertarik untuk order / tanya produk dari website HJS.",
    )
    wa_default_message_wholesale = models.TextField(
        "Template Pesan WA Grosir / Reseller",
        default=(
            "Halo Admin Heri Jaya Sun (HJS), saya tertarik dengan Paket Grosir / daftar jadi Reseller HJS. "
            "Boleh minta info katalog & daftar harga grosirnya?"
        ),
    )

    # Jam Operasional
    operational_hours_weekday = models.CharField(
        "Jam Operasional Hari Kerja",
        max_length=255,
        default="Senin - Sabtu: Pesanan sebelum jam 15.00 WIB dikirim di hari yang sama.",
    )
    operational_hours_holiday = models.CharField(
        "Jam Operasional Hari Libur",
        max_length=255,
        default="Minggu & Tanggal Merah: Toko libur (tidak ada pengiriman, pesanan tetap diterima dan diproses pada hari kerja berikutnya).",
    )

    # Official Marketplace & Social Links
    shopee_store_url = models.URLField(
        "Link Toko Shopee",
        max_length=300,
        blank=True,
        default="https://shopee.co.id/herijayasun",
    )
    tokopedia_store_url = models.URLField(
        "Link Toko Tokopedia",
        max_length=300,
        blank=True,
        default="https://tk.tokopedia.com/ZSG4EYpbo/",
    )
    tiktok_shop_url = models.URLField(
        "Link TikTok Shop",
        max_length=300,
        blank=True,
        default="https://vt.tiktok.com/ZSG4EWqDN/?page=Mall",
    )
    instagram_url = models.URLField(
        "Link Instagram",
        max_length=300,
        blank=True,
        default="https://www.instagram.com/herijayasun/",
    )
    tiktok_social_url = models.URLField(
        "Link Akun TikTok",
        max_length=300,
        blank=True,
        default="https://www.tiktok.com/@herijayasun",
    )

    # Optional Marketing Pixels
    ga4_measurement_id = models.CharField(
        "Google Analytics 4 (GA4) Measurement ID",
        max_length=40,
        blank=True,
        help_text="Contoh: G-XXXXXXXXXX (kosongkan jika belum digunakan)",
    )
    meta_pixel_id = models.CharField(
        "Meta Pixel ID",
        max_length=40,
        blank=True,
        help_text="Contoh: 123456789012345 (kosongkan jika belum digunakan)",
    )
    tiktok_pixel_id = models.CharField(
        "TikTok Pixel ID",
        max_length=50,
        blank=True,
        help_text="Contoh: CXXXXXXXXXXXXXXXXXXX (kosongkan jika belum digunakan)",
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Pengaturan Toko"
        verbose_name_plural = "Pengaturan Toko"

    def __str__(self) -> str:
        return self.store_name

    def save(self, *args, **kwargs):
        self.pk = 1
        self.whatsapp_number = normalize_whatsapp_number(self.whatsapp_number)
        if self.logo:
            optimize_uploaded_image(self.logo, max_dimension=800, quality=90)
        super().save(*args, **kwargs)

    @classmethod
    def load(cls) -> "SiteSetting":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class HeroBanner(models.Model):
    """Homepage promo hero slider/banner."""

    title = models.CharField("Judul Utama", max_length=160)
    subtitle = models.TextField("Subjudul / Deskripsi Singkat", blank=True)
    badge_text = models.CharField("Teks Badge", max_length=60, blank=True, default="PROMO HJS")
    image = models.ImageField(
        "Gambar Banner",
        upload_to="banners/",
        validators=[validate_image_file],
    )
    cta_text = models.CharField("Teks Tombol CTA", max_length=60, default="Lihat Katalog")
    cta_url = models.CharField("Link Tujuan CTA", max_length=300, default="/produk/")
    order = models.PositiveIntegerField("Urutan", default=0)
    is_active = models.BooleanField("Aktif", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Hero Banner"
        verbose_name_plural = "Hero Banner"

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        if self.image:
            optimize_uploaded_image(self.image, max_dimension=1600, quality=86)
        super().save(*args, **kwargs)


class SocialPost(models.Model):
    """Curated TikTok & Instagram showcase items displayed on storefront."""

    class Platform(models.TextChoices):
        TIKTOK = "tiktok", "TikTok"
        INSTAGRAM = "instagram", "Instagram"

    platform = models.CharField(
        "Platform",
        max_length=20,
        choices=Platform.choices,
        default=Platform.TIKTOK,
    )
    title = models.CharField("Judul / Caption Singkat", max_length=140)
    thumbnail = models.ImageField(
        "Thumbnail Konten",
        upload_to="social/",
        validators=[validate_image_file],
    )
    post_url = models.URLField("Link Postingan", max_length=350)
    order = models.PositiveIntegerField("Urutan", default=0)
    is_active = models.BooleanField("Aktif", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Showcase Medsos"
        verbose_name_plural = "Showcase Medsos"

    def __str__(self) -> str:
        return f"[{self.get_platform_display()}] {self.title}"

    def save(self, *args, **kwargs):
        if self.thumbnail:
            optimize_uploaded_image(self.thumbnail, max_dimension=900, quality=85)
        super().save(*args, **kwargs)
