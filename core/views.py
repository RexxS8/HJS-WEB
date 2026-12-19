from django.db.models import Count, Q
from django.shortcuts import render

from catalog.models import Category, Product
from core.models import HeroBanner, SocialPost


def home(request):
    """Heri Jaya Sun (HJS) public storefront homepage."""
    banners = HeroBanner.objects.filter(is_active=True).order_by("order", "id")
    categories = (
        Category.objects.filter(is_active=True)
        .annotate(active_product_count=Count("products", filter=Q(products__is_active=True)))
        .order_by("order", "name")[:6]
    )

    featured_products = list(
        Product.objects.filter(is_active=True, is_featured=True)
        .select_related("category")
        .order_by("-created_at")[:8]
    )
    if len(featured_products) < 8:
        existing_ids = [p.id for p in featured_products]
        extra = list(
            Product.objects.filter(is_active=True)
            .exclude(id__in=existing_ids)
            .select_related("category")
            .order_by("-created_at")[: 8 - len(featured_products)]
        )
        featured_products.extend(extra)

    social_posts = SocialPost.objects.filter(is_active=True).order_by("order", "id")[:6]

    context = {
        "banners": banners,
        "categories": categories,
        "featured_products": featured_products,
        "social_posts": social_posts,
    }
    return render(request, "core/home.html", context)


def wholesale_info(request):
    """Dedicated wholesale (Paket Grosir), open reseller & store operational info page."""
    wholesale_products = (
        Product.objects.filter(is_active=True, promo_badge=Product.PromoBadge.PAKET_GROSIR)
        .select_related("category")
        .order_by("-is_featured", "-created_at")[:8]
    )
    if not wholesale_products.exists():
        wholesale_products = (
            Product.objects.filter(is_active=True)
            .select_related("category")
            .order_by("-is_featured", "-created_at")[:4]
        )

    faqs = [
        {
            "q": "Bagaimana cara order Paket Grosir atau daftar jadi Reseller HJS?",
            "a": (
                "Cukup klik tombol WhatsApp Grosir di halaman ini. Tim admin Heri Jaya Sun akan "
                "mengirimkan katalog terbaru, daftar harga grosir, serta pilihan seri warna/ukuran."
            ),
        },
        {
            "q": "Apakah tersedia ukuran Jumbo untuk baju tidur dan setelan?",
            "a": (
                "Ya! Kami menyediakan ukuran lengkap mulai dari All Size standar hingga Jumbo "
                "(rekomendasi maksimal berat badan hingga 75kg). Detail ukuran LD/PB/PC tersedia di setiap halaman produk."
            ),
        },
        {
            "q": "Kapan pesanan saya dikirim dan apakah bisa COD?",
            "a": (
                "Untuk hari Senin - Sabtu, pesanan yang masuk sebelum pukul 15.00 WIB akan dikirim di hari yang sama. "
                "Pembelian dengan metode COD (Bayar di Tempat) tersedia melalui toko resmi kami di Shopee, Tokopedia, dan TikTok Shop."
            ),
        },
        {
            "q": "Bagaimana jika saya memesan pada hari Minggu atau tanggal merah?",
            "a": (
                "Pada hari Minggu dan tanggal merah toko libur pengiriman, namun pesanan Anda tetap diterima "
                "dan akan langsung diproses pada hari kerja berikutnya."
            ),
        },
    ]

    return render(
        request,
        "core/wholesale.html",
        {
            "wholesale_products": wholesale_products,
            "faqs": faqs,
        },
    )
