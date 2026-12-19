"""Custom visual Admin Dashboard views for Heri Jaya Sun (HJS)."""

from __future__ import annotations

import json
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError, Q
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from analytics.forms import (
    CategoryForm,
    DashboardLoginForm,
    HeroBannerForm,
    ProductForm,
    SiteSettingForm,
    SocialPostForm,
)
from analytics.models import ClickEvent
from catalog.models import Category, Product, ProductImage
from core.models import HeroBanner, SiteSetting, SocialPost
from core.utils import validate_image_file


def staff_required(view_func):
    """Restrict dashboard views to authenticated active staff users."""

    @wraps(view_func)
    @login_required(login_url="/dashboard/login/")
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, "Akun Anda tidak memiliki akses ke Dashboard Admin.")
            return redirect("core:home")
        return view_func(request, *args, **kwargs)

    return _wrapped


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
def dashboard_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("dashboard:overview")

    if request.method == "POST":
        form = DashboardLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.is_staff:
                messages.error(request, "Hanya akun staff/admin yang dapat masuk ke dashboard.")
            else:
                login(request, user)
                next_url = request.POST.get("next") or request.GET.get("next") or "dashboard:overview"
                return redirect(next_url)
    else:
        form = DashboardLoginForm(request)

    return render(
        request,
        "dashboard/login.html",
        {"form": form, "next": request.GET.get("next", "")},
    )


@require_POST
def dashboard_logout(request):
    logout(request)
    messages.success(request, "Anda telah keluar dari Dashboard Admin.")
    return redirect("dashboard:login")


# ---------------------------------------------------------------------------
# Overview & Analytics
# ---------------------------------------------------------------------------
@staff_required
def overview(request):
    period = (request.GET.get("period") or "30d").strip()
    now = timezone.localtime(timezone.now())
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    if period == "7d":
        days_back = 7
        period_label = "7 Hari Terakhir"
        start_dt = today_start - timedelta(days=days_back - 1)
    elif period == "all":
        days_back = None
        period_label = "Semua Waktu"
        start_dt = None
    else:
        period = "30d"
        days_back = 30
        period_label = "30 Hari Terakhir"
        start_dt = today_start - timedelta(days=days_back - 1)

    events_qs = ClickEvent.objects.all()
    if start_dt is not None:
        events_qs = events_qs.filter(created_at__gte=start_dt)

    # KPI 1..4
    total_active_products = Product.objects.filter(is_active=True).count()
    total_all_products = Product.objects.count()
    clicks_today = ClickEvent.objects.filter(created_at__gte=today_start).count()
    clicks_period = events_qs.count()

    # Platform distribution (for KPI 4 + Doughnut Chart)
    platform_counts_raw = (
        events_qs.values("platform").annotate(total=Count("id")).order_by("-total")
    )
    platform_map = {row["platform"]: row["total"] for row in platform_counts_raw}

    marketplace_keys = [
        ClickEvent.Platform.SHOPEE,
        ClickEvent.Platform.TOKOPEDIA,
        ClickEvent.Platform.TIKTOK_SHOP,
        ClickEvent.Platform.WHATSAPP,
    ]
    top_platform_name = "Belum ada data"
    top_platform_clicks = 0
    best_mp = max(marketplace_keys, key=lambda key: platform_map.get(key, 0))
    if platform_map.get(best_mp, 0) > 0:
        top_platform_name = ClickEvent.Platform(best_mp).label
        top_platform_clicks = platform_map[best_mp]

    # Daily trend data for Line/Bar chart (Shopee, Tokopedia, TikTok Shop, WhatsApp)
    if start_dt is not None:
        chart_start_date = start_dt.date()
    else:
        earliest = events_qs.order_by("created_at").values_list("created_at", flat=True).first()
        if earliest:
            chart_start_date = max(
                timezone.localtime(earliest).date(),
                (today_start - timedelta(days=59)).date(),
            )
        else:
            chart_start_date = (today_start - timedelta(days=13)).date()

    end_date = today_start.date()
    date_list = []
    cursor = chart_start_date
    while cursor <= end_date:
        date_list.append(cursor)
        cursor += timedelta(days=1)

    daily_rows = (
        events_qs.filter(platform__in=marketplace_keys, created_at__date__gte=chart_start_date)
        .annotate(day=TruncDate("created_at"))
        .values("day", "platform")
        .annotate(total=Count("id"))
    )
    daily_lookup = {(row["day"], row["platform"]): row["total"] for row in daily_rows}

    trend_labels = [d.strftime("%d %b") for d in date_list]
    trend_series = {
        "shopee": [daily_lookup.get((d, ClickEvent.Platform.SHOPEE), 0) for d in date_list],
        "tokopedia": [daily_lookup.get((d, ClickEvent.Platform.TOKOPEDIA), 0) for d in date_list],
        "tiktok_shop": [daily_lookup.get((d, ClickEvent.Platform.TIKTOK_SHOP), 0) for d in date_list],
        "whatsapp": [daily_lookup.get((d, ClickEvent.Platform.WHATSAPP), 0) for d in date_list],
    }

    # Doughnut chart data (all 6 platforms)
    doughnut_platforms = [
        ("Shopee", ClickEvent.Platform.SHOPEE, "#EE4D2D"),
        ("Tokopedia", ClickEvent.Platform.TOKOPEDIA, "#03AC0E"),
        ("TikTok Shop", ClickEvent.Platform.TIKTOK_SHOP, "#111827"),
        ("WhatsApp", ClickEvent.Platform.WHATSAPP, "#25D366"),
        ("Instagram", ClickEvent.Platform.INSTAGRAM, "#E1306C"),
        ("TikTok Medsos", ClickEvent.Platform.TIKTOK_SOCIAL, "#FE2C55"),
    ]
    doughnut_labels = [label for label, _, _ in doughnut_platforms]
    doughnut_values = [platform_map.get(code, 0) for _, code, _ in doughnut_platforms]
    doughnut_colors = [color for _, _, color in doughnut_platforms]

    # Top 10 most clicked products with per-platform breakdown
    click_filter = Q()
    if start_dt is not None:
        click_filter = Q(click_events__created_at__gte=start_dt)

    top_products = (
        Product.objects.select_related("category")
        .annotate(
            total_clicks=Count("click_events", filter=click_filter),
            shopee_clicks=Count(
                "click_events",
                filter=click_filter & Q(click_events__platform=ClickEvent.Platform.SHOPEE),
            ),
            tokopedia_clicks=Count(
                "click_events",
                filter=click_filter & Q(click_events__platform=ClickEvent.Platform.TOKOPEDIA),
            ),
            tiktok_clicks=Count(
                "click_events",
                filter=click_filter & Q(click_events__platform=ClickEvent.Platform.TIKTOK_SHOP),
            ),
            wa_clicks=Count(
                "click_events",
                filter=click_filter & Q(click_events__platform=ClickEvent.Platform.WHATSAPP),
            ),
        )
        .filter(total_clicks__gt=0)
        .order_by("-total_clicks", "-created_at")[:10]
    )

    context = {
        "active_nav": "overview",
        "period": period,
        "period_label": period_label,
        "total_active_products": total_active_products,
        "total_all_products": total_all_products,
        "clicks_today": clicks_today,
        "clicks_period": clicks_period,
        "top_platform_name": top_platform_name,
        "top_platform_clicks": top_platform_clicks,
        "top_products": top_products,
        "trend_labels_json": json.dumps(trend_labels),
        "trend_series_json": json.dumps(trend_series),
        "doughnut_labels_json": json.dumps(doughnut_labels),
        "doughnut_values_json": json.dumps(doughnut_values),
        "doughnut_colors_json": json.dumps(doughnut_colors),
    }
    return render(request, "dashboard/overview.html", context)


# ---------------------------------------------------------------------------
# Product Management CRUD
# ---------------------------------------------------------------------------
@staff_required
def product_list(request):
    q = (request.GET.get("q") or "").strip()
    cat_id = (request.GET.get("category") or "").strip()
    status = (request.GET.get("status") or "").strip()

    qs = (
        Product.objects.select_related("category")
        .annotate(total_clicks=Count("click_events"))
        .order_by("-created_at")
    )

    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if cat_id.isdigit():
        qs = qs.filter(category_id=int(cat_id))
    if status == "active":
        qs = qs.filter(is_active=True)
    elif status == "inactive":
        qs = qs.filter(is_active=False)
    elif status == "featured":
        qs = qs.filter(is_featured=True)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "active_nav": "products",
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "categories": Category.objects.order_by("order", "name"),
        "q": q,
        "selected_category": cat_id,
        "selected_status": status,
    }
    return render(request, "dashboard/products/list.html", context)


def _save_gallery_uploads(request, product: Product) -> list[str]:
    errors = []
    uploaded_files = request.FILES.getlist("gallery_images")
    if not uploaded_files:
        return errors

    start_order = product.gallery_images.count()
    for idx, file_obj in enumerate(uploaded_files):
        try:
            validate_image_file(file_obj)
            ProductImage.objects.create(product=product, image=file_obj, order=start_order + idx)
        except ValidationError as exc:
            errors.append(f"{file_obj.name}: {'; '.join(exc.messages)}")
    return errors


@staff_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            gallery_errors = _save_gallery_uploads(request, product)
            if gallery_errors:
                messages.warning(
                    request,
                    f"Produk disimpan, namun sebagian foto galeri gagal: {' | '.join(gallery_errors)}",
                )
            else:
                messages.success(request, f"Produk '{product.name}' berhasil ditambahkan!")
            return redirect("dashboard:product_list")
    else:
        form = ProductForm(initial={"is_active": True})

    return render(
        request,
        "dashboard/products/form.html",
        {"active_nav": "products", "form": form, "is_edit": False},
    )


@staff_required
def product_edit(request, pk: int):
    product = get_object_or_404(Product.objects.prefetch_related("gallery_images"), pk=pk)

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()

            # Remove selected existing gallery images
            delete_ids = request.POST.getlist("delete_gallery_ids")
            if delete_ids:
                ProductImage.objects.filter(product=product, pk__in=delete_ids).delete()

            gallery_errors = _save_gallery_uploads(request, product)
            if gallery_errors:
                messages.warning(
                    request,
                    f"Perubahan disimpan, namun sebagian foto galeri gagal: {' | '.join(gallery_errors)}",
                )
            else:
                messages.success(request, f"Produk '{product.name}' berhasil diperbarui.")
            return redirect("dashboard:product_list")
    else:
        form = ProductForm(instance=product)

    return render(
        request,
        "dashboard/products/form.html",
        {
            "active_nav": "products",
            "form": form,
            "product": product,
            "gallery_images": product.gallery_images.all(),
            "is_edit": True,
        },
    )


@staff_required
@require_POST
def product_toggle(request, pk: int, field: str):
    product = get_object_or_404(Product, pk=pk)
    if field == "is_active":
        product.is_active = not product.is_active
        product.save(update_fields=["is_active", "updated_at"])
        state = "diaktifkan" if product.is_active else "dinonaktifkan"
        messages.success(request, f"Status produk '{product.name}' berhasil {state}.")
    elif field == "is_featured":
        product.is_featured = not product.is_featured
        product.save(update_fields=["is_featured", "updated_at"])
        state = "ditandai sebagai Unggulan" if product.is_featured else "dihapus dari Unggulan"
        messages.success(request, f"Produk '{product.name}' {state}.")
    return redirect(request.META.get("HTTP_REFERER") or "dashboard:product_list")


@staff_required
@require_POST
def product_delete(request, pk: int):
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    product.delete()
    messages.success(request, f"Produk '{name}' berhasil dihapus.")
    return redirect("dashboard:product_list")


# ---------------------------------------------------------------------------
# Categories CRUD
# ---------------------------------------------------------------------------
@staff_required
def category_list(request):
    categories = Category.objects.annotate(product_count=Count("products")).order_by("order", "name")
    return render(
        request,
        "dashboard/categories/list.html",
        {"active_nav": "categories", "categories": categories},
    )


@staff_required
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f"Kategori '{cat.name}' berhasil ditambahkan.")
            return redirect("dashboard:category_list")
    else:
        form = CategoryForm(initial={"order": Category.objects.count() + 1, "is_active": True})
    return render(
        request,
        "dashboard/categories/form.html",
        {"active_nav": "categories", "form": form, "is_edit": False},
    )


@staff_required
def category_edit(request, pk: int):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f"Kategori '{category.name}' berhasil diperbarui.")
            return redirect("dashboard:category_list")
    else:
        form = CategoryForm(instance=category)
    return render(
        request,
        "dashboard/categories/form.html",
        {"active_nav": "categories", "form": form, "category": category, "is_edit": True},
    )


@staff_required
@require_POST
def category_delete(request, pk: int):
    category = get_object_or_404(Category, pk=pk)
    name = category.name
    try:
        category.delete()
        messages.success(request, f"Kategori '{name}' berhasil dihapus.")
    except ProtectedError:
        messages.error(
            request,
            f"Kategori '{name}' tidak bisa dihapus karena masih digunakan oleh produk. Pindahkan produknya dulu.",
        )
    return redirect("dashboard:category_list")


# ---------------------------------------------------------------------------
# Hero Banners CRUD
# ---------------------------------------------------------------------------
@staff_required
def banner_list(request):
    banners = HeroBanner.objects.order_by("order", "id")
    return render(
        request,
        "dashboard/banners/list.html",
        {"active_nav": "banners", "banners": banners},
    )


@staff_required
def banner_create(request):
    if request.method == "POST":
        form = HeroBannerForm(request.POST, request.FILES)
        if form.is_valid():
            banner = form.save()
            messages.success(request, f"Banner '{banner.title}' berhasil ditambahkan.")
            return redirect("dashboard:banner_list")
    else:
        form = HeroBannerForm(initial={"order": HeroBanner.objects.count() + 1, "is_active": True})
    return render(
        request,
        "dashboard/banners/form.html",
        {"active_nav": "banners", "form": form, "is_edit": False},
    )


@staff_required
def banner_edit(request, pk: int):
    banner = get_object_or_404(HeroBanner, pk=pk)
    if request.method == "POST":
        form = HeroBannerForm(request.POST, request.FILES, instance=banner)
        if form.is_valid():
            form.save()
            messages.success(request, f"Banner '{banner.title}' berhasil diperbarui.")
            return redirect("dashboard:banner_list")
    else:
        form = HeroBannerForm(instance=banner)
    return render(
        request,
        "dashboard/banners/form.html",
        {"active_nav": "banners", "form": form, "banner": banner, "is_edit": True},
    )


@staff_required
@require_POST
def banner_delete(request, pk: int):
    banner = get_object_or_404(HeroBanner, pk=pk)
    title = banner.title
    banner.delete()
    messages.success(request, f"Banner '{title}' berhasil dihapus.")
    return redirect("dashboard:banner_list")


# ---------------------------------------------------------------------------
# Social Showcase CRUD
# ---------------------------------------------------------------------------
@staff_required
def social_list(request):
    posts = SocialPost.objects.order_by("order", "id")
    return render(
        request,
        "dashboard/social/list.html",
        {"active_nav": "social", "posts": posts},
    )


@staff_required
def social_create(request):
    if request.method == "POST":
        form = SocialPostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save()
            messages.success(request, f"Konten '{post.title}' berhasil ditambahkan.")
            return redirect("dashboard:social_list")
    else:
        form = SocialPostForm(initial={"order": SocialPost.objects.count() + 1, "is_active": True})
    return render(
        request,
        "dashboard/social/form.html",
        {"active_nav": "social", "form": form, "is_edit": False},
    )


@staff_required
def social_edit(request, pk: int):
    post = get_object_or_404(SocialPost, pk=pk)
    if request.method == "POST":
        form = SocialPostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, f"Konten '{post.title}' berhasil diperbarui.")
            return redirect("dashboard:social_list")
    else:
        form = SocialPostForm(instance=post)
    return render(
        request,
        "dashboard/social/form.html",
        {"active_nav": "social", "form": form, "post": post, "is_edit": True},
    )


@staff_required
@require_POST
def social_delete(request, pk: int):
    post = get_object_or_404(SocialPost, pk=pk)
    title = post.title
    post.delete()
    messages.success(request, f"Konten '{title}' berhasil dihapus.")
    return redirect("dashboard:social_list")


# ---------------------------------------------------------------------------
# Site Settings & Tracking Pixels
# ---------------------------------------------------------------------------
@staff_required
def settings_view(request):
    site = SiteSetting.load()
    if request.method == "POST":
        form = SiteSettingForm(request.POST, request.FILES, instance=site)
        if form.is_valid():
            form.save()
            messages.success(request, "Pengaturan toko & pixel tracking berhasil disimpan!")
            return redirect("dashboard:settings")
    else:
        form = SiteSettingForm(instance=site)

    return render(
        request,
        "dashboard/settings.html",
        {"active_nav": "settings", "form": form, "site": site},
    )
