from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from core.utils import optimize_uploaded_image, validate_image_file


class Category(models.Model):
    """Product category (Piyama, Daster, Set Wanita, Kimono, Set Baju Hamil, dll)."""

    name = models.CharField("Nama Kategori", max_length=100)
    slug = models.SlugField("Slug URL", max_length=120, unique=True, blank=True)
    thumbnail = models.ImageField(
        "Thumbnail Kategori",
        upload_to="categories/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    order = models.PositiveIntegerField("Urutan", default=0)
    is_active = models.BooleanField("Aktif", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Kategori"
        verbose_name_plural = "Kategori"

    def __str__(self) -> str:
        return self.name

    def _generate_unique_slug(self) -> str:
        base_slug = slugify(self.name) or "kategori"
        candidate = base_slug
        counter = 2
        while Category.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
            candidate = f"{base_slug}-{counter}"
            counter += 1
        return candidate

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._generate_unique_slug()
        if self.thumbnail:
            optimize_uploaded_image(self.thumbnail, max_dimension=800, quality=85)
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        return f"{reverse('catalog:product_list')}?category={self.slug}"


class Product(models.Model):
    """Main catalog item with marketplace redirect URLs and discount metadata."""

    class PromoBadge(models.TextChoices):
        NONE = "none", "Tanpa Badge"
        BEST_SELLER = "best_seller", "Best Seller"
        NEW_ARRIVAL = "new_arrival", "New Arrival"
        PROMO_KILAT = "promo_kilat", "Promo Kilat"
        PAKET_GROSIR = "paket_grosir", "Paket Grosir"
        JUMBO_READY = "jumbo_ready", "Jumbo Ready"

    name = models.CharField("Nama Produk", max_length=180)
    slug = models.SlugField("Slug URL", max_length=200, unique=True, blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="Kategori",
    )
    main_image = models.ImageField(
        "Foto Utama",
        upload_to="products/",
        validators=[validate_image_file],
    )
    description = models.TextField(
        "Deskripsi Produk (Bahan & Size Chart LD/PB/PC/BB)",
        help_text="Sertakan detail bahan, ukuran (LD/PB/PC), rekomendasi BB, serta catatan grosir.",
    )
    price = models.PositiveIntegerField("Harga Jual (Rp)")
    original_price = models.PositiveIntegerField(
        "Harga Coret (Rp)",
        blank=True,
        null=True,
        help_text="Opsional. Isi lebih tinggi dari harga jual untuk menampilkan diskon otomatis.",
    )
    promo_badge = models.CharField(
        "Badge Promo",
        max_length=25,
        choices=PromoBadge.choices,
        default=PromoBadge.NONE,
        db_index=True,
    )

    # Marketplace URLs
    shopee_url = models.URLField("Link Shopee Produk", max_length=400, blank=True)
    tokopedia_url = models.URLField("Link Tokopedia Produk", max_length=400, blank=True)
    tiktok_url = models.URLField("Link TikTok Shop Produk", max_length=400, blank=True)

    is_featured = models.BooleanField("Produk Unggulan", default=False, db_index=True)
    is_active = models.BooleanField("Aktif Tampil", default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "-created_at"]
        verbose_name = "Produk"
        verbose_name_plural = "Produk"

    def __str__(self) -> str:
        return self.name

    def _generate_unique_slug(self) -> str:
        base_slug = slugify(self.name) or "produk"
        candidate = base_slug
        counter = 2
        while Product.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
            candidate = f"{base_slug}-{counter}"
            counter += 1
        return candidate

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._generate_unique_slug()
        if self.original_price is not None and self.original_price <= self.price:
            self.original_price = None
        if self.main_image:
            optimize_uploaded_image(self.main_image, max_dimension=1400, quality=85)
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        return reverse("catalog:product_detail", kwargs={"slug": self.slug})

    @property
    def discount_percentage(self) -> int:
        if self.original_price and self.original_price > self.price:
            return round(((self.original_price - self.price) / self.original_price) * 100)
        return 0

    @property
    def savings_amount(self) -> int:
        if self.original_price and self.original_price > self.price:
            return self.original_price - self.price
        return 0

    @property
    def has_promo_badge(self) -> bool:
        return bool(self.promo_badge and self.promo_badge != self.PromoBadge.NONE)

    @property
    def available_marketplaces(self) -> list[str]:
        platforms = []
        if self.shopee_url:
            platforms.append("shopee")
        if self.tokopedia_url:
            platforms.append("tokopedia")
        if self.tiktok_url:
            platforms.append("tiktok_shop")
        return platforms


class ProductImage(models.Model):
    """Additional gallery photos for a product."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="gallery_images",
        verbose_name="Produk",
    )
    image = models.ImageField(
        "Foto Galeri",
        upload_to="products/gallery/",
        validators=[validate_image_file],
    )
    order = models.PositiveIntegerField("Urutan", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Foto Galeri Produk"
        verbose_name_plural = "Foto Galeri Produk"

    def __str__(self) -> str:
        return f"Galeri #{self.order} - {self.product.name}"

    def save(self, *args, **kwargs):
        if self.image:
            optimize_uploaded_image(self.image, max_dimension=1400, quality=85)
        super().save(*args, **kwargs)
