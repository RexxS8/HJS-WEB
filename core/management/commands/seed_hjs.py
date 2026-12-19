"""Seed initial Heri Jaya Sun (HJS) settings, categories, banners, products, social posts, and analytics clicks."""

from __future__ import annotations

import os
import random
import textwrap
from datetime import timedelta
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from analytics.models import ClickEvent
from catalog.models import Category, Product, ProductImage
from core.models import HeroBanner, SiteSetting, SocialPost


def _load_font(size: int, bold: bool = False):
    candidates = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for font_path in candidates:
        if os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _create_styled_image(
    width: int,
    height: int,
    bg_top: tuple[int, int, int],
    bg_bottom: tuple[int, int, int],
    accent: tuple[int, int, int],
    tag: str,
    title: str,
    subtitle: str = "",
) -> bytes:
    """Generate a clean, branded placeholder JPEG using Pillow."""
    img = Image.new("RGB", (width, height), bg_top)
    draw = ImageDraw.Draw(img)

    # Smooth vertical gradient
    for y in range(height):
        ratio = y / max(1, height - 1)
        r = int(bg_top[0] * (1 - ratio) + bg_bottom[0] * ratio)
        g = int(bg_top[1] * (1 - ratio) + bg_bottom[1] * ratio)
        b = int(bg_top[2] * (1 - ratio) + bg_bottom[2] * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Decorative geometric sun-inspired rings
    circle_r = int(min(width, height) * 0.42)
    cx, cy = int(width * 0.82), int(height * 0.22)
    draw.ellipse(
        [cx - circle_r, cy - circle_r, cx + circle_r, cy + circle_r],
        outline=accent,
        width=max(4, width // 140),
    )
    inner_r = int(circle_r * 0.65)
    draw.ellipse(
        [cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r],
        fill=accent,
    )

    # Soft bottom accent bar
    draw.rectangle([0, height - max(12, height // 40), width, height], fill=(224, 99, 25))

    pad_x = int(width * 0.08)
    tag_font = _load_font(max(18, width // 34), bold=True)
    title_font = _load_font(max(28, width // 17), bold=True)
    sub_font = _load_font(max(18, width // 32), bold=False)

    # Brand pill
    pill_y = int(height * 0.14)
    pill_text = tag.upper()
    bbox = draw.textbbox((0, 0), pill_text, font=tag_font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.rounded_rectangle(
        [pad_x, pill_y, pad_x + tw + 34, pill_y + th + 20],
        radius=18,
        fill=(242, 183, 5),
    )
    draw.text((pad_x + 17, pill_y + 9), pill_text, fill=(31, 41, 55), font=tag_font)

    # Wrapped title
    wrap_chars = 18 if width < height else 28
    wrapped_title = textwrap.wrap(title, width=wrap_chars)[:3]
    text_y = int(height * 0.36)
    for line in wrapped_title:
        draw.text((pad_x, text_y), line, fill=(255, 255, 255), font=title_font)
        text_y += int(max(36, width // 14))

    if subtitle:
        sub_y = min(height - 95, text_y + 18)
        for line in textwrap.wrap(subtitle, width=wrap_chars + 12)[:2]:
            draw.text((pad_x, sub_y), line, fill=(254, 243, 199), font=sub_font)
            sub_y += int(max(24, width // 26))

    # Watermark footer
    draw.text(
        (pad_x, height - max(52, height // 12)),
        "HERI JAYA SUN (HJS) • OFFICIAL CATALOG",
        fill=(255, 251, 245),
        font=_load_font(max(15, width // 42), bold=True),
    )

    buffer = BytesIO()
    img.save(buffer, format="JPEG", quality=88, optimize=True)
    return buffer.getvalue()


class Command(BaseCommand):
    help = "Seed data awal Heri Jaya Sun (HJS): SiteSetting, Kategori, Banner, Produk, Medsos, ClickEvent, & Superuser."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-clicks",
            action="store_true",
            help="Hapus data ClickEvent lama lalu buat ulang dummy analitik.",
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING("=== Seeding Heri Jaya Sun (HJS) ==="))

        self._seed_superuser()
        self._seed_site_settings()
        categories = self._seed_categories()
        self._seed_hero_banners()
        products = self._seed_products(categories)
        self._seed_social_posts()
        self._seed_click_events(products, reset=options["reset_clicks"])

        self.stdout.write(self.style.SUCCESS("Seeding HJS selesai tanpa error!"))

    def _seed_superuser(self):
        User = get_user_model()
        username = os.getenv("HJS_ADMIN_USERNAME", "admin")
        email = os.getenv("HJS_ADMIN_EMAIL", "admin@herijayasun.com")
        password = os.getenv("HJS_ADMIN_PASSWORD", "hjsadmin123")

        if not User.objects.filter(username=username).exists():
            User.objects.create_superuser(username=username, email=email, password=password)
            self.stdout.write(
                self.style.SUCCESS(f"  [OK] Superuser dibuat -> username: '{username}' | password: '{password}'")
            )
        else:
            self.stdout.write(f"  [SKIP] Superuser '{username}' sudah ada.")

    def _seed_site_settings(self):
        site = SiteSetting.load()
        site.store_name = "Heri Jaya Sun (HJS)"
        site.tagline = "Pusat Grosir & Eceran Fashion Wanita & Baju Tidur Termurah"
        site.about_text = (
            "Heri Jaya Sun (Herijayasun Official Shop) adalah pusat grosir & eceran fashion wanita "
            "dan baju tidur (sleepwear) termurah. Tersedia Piyama, Daster, Setelan Wanita, Kimono, "
            "Set Baju Hamil, hingga pakaian wanita lainnya dengan pilihan ukuran All Size hingga Jumbo "
            "(max BB 75kg). Melayani pembelian eceran, paket grosir, dan open reseller!"
        )
        if not site.whatsapp_number:
            site.whatsapp_number = "6281234567890"
        site.operational_hours_weekday = (
            "Senin - Sabtu: Pesanan sebelum jam 15.00 WIB dikirim di hari yang sama."
        )
        site.operational_hours_holiday = (
            "Minggu & Tanggal Merah: Toko libur (tidak ada pengiriman, pesanan tetap diterima "
            "dan diproses pada hari kerja berikutnya)."
        )
        site.shopee_store_url = "https://shopee.co.id/herijayasun"
        site.tokopedia_store_url = "https://tk.tokopedia.com/ZSG4EYpbo/"
        site.tiktok_shop_url = "https://vt.tiktok.com/ZSG4EWqDN/?page=Mall"
        site.instagram_url = "https://www.instagram.com/herijayasun/"
        site.tiktok_social_url = "https://www.tiktok.com/@herijayasun"

        # Copy HJS logo from static/img/hjs-logo.jpeg into media if not set yet
        static_logo = Path(settings.BASE_DIR) / "static" / "img" / "hjs-logo.jpeg"
        if not site.logo and static_logo.exists():
            site.logo.save("hjs-logo.jpeg", ContentFile(static_logo.read_bytes()), save=False)

        site.save()
        self.stdout.write(self.style.SUCCESS("  [OK] SiteSetting Heri Jaya Sun diperbarui."))

    def _seed_categories(self) -> dict[str, Category]:
        items = [
            ("Piyama", "piyama", 1, (224, 99, 25), (171, 67, 13), (242, 183, 5)),
            ("Daster", "daster", 2, (217, 119, 6), (146, 64, 14), (253, 224, 71)),
            ("Set Wanita", "set-wanita", 3, (194, 81, 16), (124, 45, 18), (251, 191, 36)),
            ("Kimono", "kimono", 4, (180, 83, 9), (120, 53, 15), (245, 158, 11)),
            ("Set Baju Hamil", "set-baju-hamil", 5, (234, 88, 12), (154, 52, 18), (254, 215, 170)),
            ("Pakaian Wanita Lainnya", "pakaian-wanita-lainnya", 6, (55, 65, 81), (31, 41, 55), (224, 99, 25)),
        ]
        result: dict[str, Category] = {}
        for name, slug, order, top, bottom, accent in items:
            cat, created = Category.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "order": order, "is_active": True},
            )
            if not cat.thumbnail:
                img_bytes = _create_styled_image(
                    640, 640, top, bottom, accent, "KATEGORI HJS", name, "All Size - Jumbo 75kg"
                )
                cat.thumbnail.save(f"cat-{slug}.jpg", ContentFile(img_bytes), save=True)
            result[slug] = cat
            status_str = "dibuat" if created else "sudah ada"
            self.stdout.write(f"  [OK] Kategori '{name}' ({status_str}).")
        return result

    def _seed_hero_banners(self):
        banners_data = [
            {
                "title": "Koleksi Baju Tidur Terbaru Diskon hingga 70%",
                "subtitle": (
                    "Piyama embos, satin velvet, daster adem, dan setelan wanita kekinian. "
                    "Tersedia ukuran All Size hingga Jumbo (max BB 75kg) — bisa COD di marketplace resmi!"
                ),
                "badge_text": "KOLEKSI TERBARU",
                "cta_text": "Belanja Katalog Sekarang",
                "cta_url": "/produk/",
                "order": 1,
                "colors": ((224, 99, 25), (124, 45, 18), (242, 183, 5)),
                "filename": "banner-koleksi-diskon.jpg",
            },
            {
                "title": "Khusus Paket Grosir & Open Reseller Termurah",
                "subtitle": (
                    "Ambil harga tangan pertama langsung dari Heri Jaya Sun! "
                    "Cocok untuk reseller, live seller TikTok/Shopee, dan toko fashion. Kirim hari sama sebelum jam 15.00 WIB."
                ),
                "badge_text": "KHUSUS PAKET GROSIR",
                "cta_text": "Lihat Paket Grosir",
                "cta_url": "/grosir/",
                "order": 2,
                "colors": ((31, 41, 55), (146, 64, 14), (224, 99, 25)),
                "filename": "banner-paket-grosir.jpg",
            },
        ]

        for item in banners_data:
            banner, created = HeroBanner.objects.get_or_create(
                title=item["title"],
                defaults={
                    "subtitle": item["subtitle"],
                    "badge_text": item["badge_text"],
                    "cta_text": item["cta_text"],
                    "cta_url": item["cta_url"],
                    "order": item["order"],
                    "is_active": True,
                },
            )
            if not banner.image:
                top, bottom, accent = item["colors"]
                img_bytes = _create_styled_image(
                    1500, 680, top, bottom, accent, item["badge_text"], item["title"], "Heri Jaya Sun Official Shop"
                )
                banner.image.save(item["filename"], ContentFile(img_bytes), save=True)
            self.stdout.write(f"  [OK] HeroBanner '{banner.title}' ({'dibuat' if created else 'sudah ada'}).")

    def _seed_products(self, categories: dict[str, Category]) -> list[Product]:
        products_spec = [
            {
                "name": "HP Setelan Jumbo Embos Max BB 75kg",
                "slug": "hp-setelan-jumbo-embos-max-bb-75kg",
                "category": categories["set-wanita"],
                "price": 42999,
                "original_price": 115000,
                "promo_badge": Product.PromoBadge.JUMBO_READY,
                "is_featured": True,
                "shopee_url": "https://shopee.co.id/herijayasun",
                "tokopedia_url": "https://tk.tokopedia.com/ZSG4EYpbo/",
                "tiktok_url": "https://vt.tiktok.com/ZSG4EWqDN/?page=Mall",
                "colors": ((224, 99, 25), (154, 52, 18), (242, 183, 5)),
                "description": (
                    "Setelan baju tidur wanita HP (Hotpants / Lengan Pendek + Celana Pendek) bahan Katun Mikro Embos premium "
                    "yang adem, lembut, tidak menerawang, dan nyaman dipakai harian maupun tidur.\n\n"
                    "Detail Ukuran (Jumbo Fit to XL/XXL):\n"
                    "• Lingkar Dada (LD): 116 cm\n"
                    "• Panjang Baju (PB): 68 cm\n"
                    "• Panjang Celana (PC): 45 cm (pinggang full karet elastis)\n"
                    "• Rekomendasi Berat Badan (BB): 55 kg – Max 75 kg\n\n"
                    "Keunggulan:\n"
                    "• Motif embos timbul elegan & jahitan rapi\n"
                    "• Ready eceran, grosir serian warna, dan open reseller!"
                ),
            },
            {
                "name": "CP Baju Setelan Karakter",
                "slug": "cp-baju-setelan-karakter",
                "category": categories["piyama"],
                "price": 38500,
                "original_price": 79000,
                "promo_badge": Product.PromoBadge.BEST_SELLER,
                "is_featured": True,
                "shopee_url": "https://shopee.co.id/herijayasun",
                "tokopedia_url": "https://tk.tokopedia.com/ZSG4EYpbo/",
                "tiktok_url": "https://vt.tiktok.com/ZSG4EWqDN/?page=Mall",
                "colors": ((217, 119, 6), (180, 83, 9), (254, 243, 199)),
                "description": (
                    "Piyama CP (Lengan Pendek + Celana Panjang) motif karakter lucu favorit pelanggan Heri Jaya Sun! "
                    "Menggunakan bahan katun halus yang menyerap keringat dengan baik.\n\n"
                    "Detail Ukuran (All Size Fit to L):\n"
                    "• Lingkar Dada (LD): 104 cm\n"
                    "• Panjang Baju (PB): 64 cm\n"
                    "• Panjang Celana (PC): 92 cm\n"
                    "• Rekomendasi Berat Badan (BB): 42 kg – 60 kg\n\n"
                    "Catatan: Kancing depan aktif (ramah busui), tersedia banyak varian karakter terbaru setiap minggu."
                ),
            },
            {
                "name": "Daster Satin Velvet Polos",
                "slug": "daster-satin-velvet-polos",
                "category": categories["daster"],
                "price": 45000,
                "original_price": 95000,
                "promo_badge": Product.PromoBadge.NEW_ARRIVAL,
                "is_featured": True,
                "shopee_url": "https://shopee.co.id/herijayasun",
                "tokopedia_url": "https://tk.tokopedia.com/ZSG4EYpbo/",
                "tiktok_url": "https://vt.tiktok.com/ZSG4EWqDN/?page=Mall",
                "colors": ((180, 83, 9), (120, 53, 15), (251, 191, 36)),
                "description": (
                    "Daster tidur wanita mewah bahan Satin Velvet Polos dengan kilau lembut, jatuh di badan, dan terasa sejuk di kulit.\n\n"
                    "Detail Ukuran (All Size – Jumbo Nyaman):\n"
                    "• Lingkar Dada (LD): 110 cm\n"
                    "• Panjang Baju (PB): 102 cm\n"
                    "• Rekomendasi Berat Badan (BB): 45 kg – 70 kg\n\n"
                    "Cocok untuk dipakai santai di rumah maupun hadiah seserahan. Ready harga grosir khusus reseller!"
                ),
            },
            {
                "name": "HP Embos Piyama Adem Kekinian",
                "slug": "hp-embos-piyama-adem-kekinian",
                "category": categories["piyama"],
                "price": 34999,
                "original_price": 85000,
                "promo_badge": Product.PromoBadge.PROMO_KILAT,
                "is_featured": True,
                "shopee_url": "https://shopee.co.id/herijayasun",
                "tokopedia_url": "https://tk.tokopedia.com/ZSG4EYpbo/",
                "tiktok_url": "https://vt.tiktok.com/ZSG4EWqDN/?page=Mall",
                "colors": ((234, 88, 12), (194, 65, 12), (253, 224, 71)),
                "description": (
                    "Piyama HP Embos adem kekinian dengan pilihan warna pastel dan bold terlaris. "
                    "Anti gerah, ringan, dan tidak mudah kusut setelah dicuci.\n\n"
                    "Detail Ukuran (All Size):\n"
                    "• Lingkar Dada (LD): 106 cm\n"
                    "• Panjang Baju (PB): 65 cm\n"
                    "• Panjang Celana (PC): 42 cm\n"
                    "• Rekomendasi Berat Badan (BB): 45 kg – 65 kg\n\n"
                    "Promo kilat stok terbatas! Pesan sebelum jam 15.00 WIB (Senin–Sabtu) dikirim di hari yang sama."
                ),
            },
            {
                "name": "HP Pakaian Tidur Piyama Satin Velvet",
                "slug": "hp-pakaian-tidur-piyama-satin-velvet",
                "category": categories["kimono"],
                "price": 54999,
                "original_price": 129000,
                "promo_badge": Product.PromoBadge.PAKET_GROSIR,
                "is_featured": True,
                "shopee_url": "https://shopee.co.id/herijayasun",
                "tokopedia_url": "https://tk.tokopedia.com/ZSG4EYpbo/",
                "tiktok_url": "https://vt.tiktok.com/ZSG4EWqDN/?page=Mall",
                "colors": ((154, 52, 18), (67, 20, 7), (242, 183, 5)),
                "description": (
                    "Set pakaian tidur Piyama Satin Velvet HP dengan cutting elegan dan list piping kontras. "
                    "Sangat laris untuk dijual kembali oleh reseller dan live seller!\n\n"
                    "Detail Ukuran (All Size Fit to XL):\n"
                    "• Lingkar Dada (LD): 108 cm\n"
                    "• Panjang Baju (PB): 66 cm\n"
                    "• Panjang Celana (PC): 43 cm\n"
                    "• Rekomendasi Berat Badan (BB): 45 kg – 68 kg\n\n"
                    "Tersedia Paket Grosir isi 6 pcs / 12 pcs campur warna terlaris. Klik WhatsApp untuk daftar harga grosir."
                ),
            },
            {
                "name": "HP Tanktop Spandek Tali",
                "slug": "hp-tanktop-spandek-tali",
                "category": categories["pakaian-wanita-lainnya"],
                "price": 19999,
                "original_price": 45000,
                "promo_badge": Product.PromoBadge.PAKET_GROSIR,
                "is_featured": True,
                "shopee_url": "https://shopee.co.id/herijayasun",
                "tokopedia_url": "https://tk.tokopedia.com/ZSG4EYpbo/",
                "tiktok_url": "https://vt.tiktok.com/ZSG4EWqDN/?page=Mall",
                "colors": ((55, 65, 81), (31, 41, 55), (224, 99, 25)),
                "description": (
                    "Setelan HP Tanktop Spandek Tali super melar, halus, dan adem maksimal untuk cuaca tropis.\n\n"
                    "Detail Ukuran (All Size Stretch):\n"
                    "• Lingkar Dada (LD): 88 cm – melar hingga 108 cm\n"
                    "• Panjang Atasan (PB): 55 cm\n"
                    "• Panjang Celana (PC): 36 cm\n"
                    "• Rekomendasi Berat Badan (BB): 40 kg – 65 kg\n\n"
                    "Harga super ekonomis! Sangat cocok untuk order grosir lusinan atau pelengkap etalase reseller."
                ),
            },
        ]

        created_products: list[Product] = []
        for idx, spec in enumerate(products_spec, start=1):
            product, created = Product.objects.get_or_create(
                slug=spec["slug"],
                defaults={
                    "name": spec["name"],
                    "category": spec["category"],
                    "description": spec["description"],
                    "price": spec["price"],
                    "original_price": spec["original_price"],
                    "promo_badge": spec["promo_badge"],
                    "shopee_url": spec["shopee_url"],
                    "tokopedia_url": spec["tokopedia_url"],
                    "tiktok_url": spec["tiktok_url"],
                    "is_featured": spec["is_featured"],
                    "is_active": True,
                },
            )
            top, bottom, accent = spec["colors"]
            if not product.main_image:
                img_bytes = _create_styled_image(
                    800,
                    1000,
                    top,
                    bottom,
                    accent,
                    product.get_promo_badge_display() if product.has_promo_badge else "HJS SLEEPWEAR",
                    product.name,
                    f"Rp{product.price:,}".replace(",", ".") + " • Grosir & Eceran",
                )
                product.main_image.save(f"prod-{idx}-{product.slug[:28]}.jpg", ContentFile(img_bytes), save=True)

            # Add 1-2 gallery photos for richer product detail slider
            if product.gallery_images.count() == 0:
                gallery_variants = [
                    ("DETAIL BAHAN", "Bahan Adem & Jahitan Rapi", (31, 41, 55), top, accent),
                    ("SIZE CHART HJS", "All Size hingga Jumbo 75kg", bottom, (31, 41, 55), (242, 183, 5)),
                ]
                for g_idx, (g_tag, g_sub, g_top, g_bot, g_acc) in enumerate(gallery_variants):
                    g_bytes = _create_styled_image(
                        800, 1000, g_top, g_bot, g_acc, g_tag, product.name, g_sub
                    )
                    pi = ProductImage(product=product, order=g_idx)
                    pi.image.save(f"gal-{idx}-{g_idx}.jpg", ContentFile(g_bytes), save=True)

            created_products.append(product)
            self.stdout.write(f"  [OK] Produk '{product.name}' ({'dibuat' if created else 'sudah ada'}).")
        return created_products

    def _seed_social_posts(self):
        posts_data = [
            (SocialPost.Platform.TIKTOK, "Spill Piyama Jumbo Embos Muat BB 75kg!", "https://www.tiktok.com/@herijayasun", 1),
            (SocialPost.Platform.INSTAGRAM, "Restock Daster Satin Velvet Polos Warna Baru", "https://www.instagram.com/herijayasun/", 2),
            (SocialPost.Platform.TIKTOK, "Bongkar Paket Grosir Reseller Kirim Luar Kota", "https://www.tiktok.com/@herijayasun", 3),
            (SocialPost.Platform.INSTAGRAM, "Rekomendasi Setelan Karakter Adem Mulai 30rb-an", "https://www.instagram.com/herijayasun/", 4),
            (SocialPost.Platform.TIKTOK, "Live Flash Sale HJS Setiap Hari — Bisa COD!", "https://www.tiktok.com/@herijayasun", 5),
            (SocialPost.Platform.INSTAGRAM, "Tips Pilih Ukuran Baju Tidur Nyaman All Size vs Jumbo", "https://www.instagram.com/herijayasun/", 6),
        ]
        for platform, title, url, order in posts_data:
            post, created = SocialPost.objects.get_or_create(
                title=title,
                defaults={
                    "platform": platform,
                    "post_url": url,
                    "order": order,
                    "is_active": True,
                },
            )
            if not post.thumbnail:
                colors = (
                    ((17, 24, 39), (124, 45, 18), (254, 44, 85))
                    if platform == SocialPost.Platform.TIKTOK
                    else ((224, 99, 25), (190, 24, 93), (242, 183, 5))
                )
                img_bytes = _create_styled_image(
                    600, 800, colors[0], colors[1], colors[2], "@HERIJAYASUN", title, post.get_platform_display()
                )
                post.thumbnail.save(f"social-{order}.jpg", ContentFile(img_bytes), save=True)
            self.stdout.write(f"  [OK] SocialPost '{title}' ({'dibuat' if created else 'sudah ada'}).")

    def _seed_click_events(self, products: list[Product], reset: bool = False):
        if reset:
            ClickEvent.objects.all().delete()

        if ClickEvent.objects.exists():
            self.stdout.write("  [SKIP] Data ClickEvent sudah ada (gunakan --reset-clicks untuk regenerate).")
            return

        rng = random.Random(42)
        now = timezone.now()
        events_to_create: list[ClickEvent] = []

        # Realistic weights: Shopee highest, followed by TikTok Shop, WhatsApp, Tokopedia
        product_platforms = [
            ClickEvent.Platform.SHOPEE,
            ClickEvent.Platform.SHOPEE,
            ClickEvent.Platform.SHOPEE,
            ClickEvent.Platform.SHOPEE,
            ClickEvent.Platform.TIKTOK_SHOP,
            ClickEvent.Platform.TIKTOK_SHOP,
            ClickEvent.Platform.TIKTOK_SHOP,
            ClickEvent.Platform.WHATSAPP,
            ClickEvent.Platform.WHATSAPP,
            ClickEvent.Platform.TOKOPEDIA,
            ClickEvent.Platform.TOKOPEDIA,
        ]
        product_weights = [30, 24, 20, 18, 16, 12][: len(products)]

        # Spread 185 clicks across the last 28 days, including today
        for days_ago in range(28, -1, -1):
            base_day = now - timedelta(days=days_ago)
            daily_count = rng.randint(5, 12) if days_ago > 0 else rng.randint(8, 14)

            for _ in range(daily_count):
                click_time = base_day - timedelta(
                    hours=rng.randint(0, 6),
                    minutes=rng.randint(0, 59),
                )
                if click_time > now:
                    click_time = now - timedelta(minutes=rng.randint(1, 30))

                # 80% product clicks, 20% global store/social clicks
                if products and rng.random() < 0.80:
                    chosen_product = rng.choices(products, weights=product_weights, k=1)[0]
                    platform = rng.choice(product_platforms)
                    referer = f"https://herijayasun.com/produk/{chosen_product.slug}/"
                else:
                    chosen_product = None
                    platform = rng.choice(
                        [
                            ClickEvent.Platform.WHATSAPP,
                            ClickEvent.Platform.SHOPEE,
                            ClickEvent.Platform.TIKTOK_SHOP,
                            ClickEvent.Platform.TOKOPEDIA,
                            ClickEvent.Platform.INSTAGRAM,
                            ClickEvent.Platform.TIKTOK_SOCIAL,
                        ]
                    )
                    referer = "https://herijayasun.com/"

                events_to_create.append(
                    ClickEvent(
                        product=chosen_product,
                        platform=platform,
                        referer=referer,
                        created_at=click_time,
                    )
                )

        ClickEvent.objects.bulk_create(events_to_create)
        self.stdout.write(
            self.style.SUCCESS(f"  [OK] {len(events_to_create)} dummy ClickEvent analitik dibuat (29 hari terakhir).")
        )
