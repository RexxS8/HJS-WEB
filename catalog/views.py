from django.core.paginator import Paginator
from django.db.models import Case, Count, ExpressionWrapper, F, FloatField, Q, Value, When
from django.shortcuts import get_object_or_404, render

from .models import Category, Product


def product_list(request):
    """Full catalog page with search, category filter, promo badge filter, and sorting."""
    queryset = Product.objects.filter(is_active=True).select_related("category")

    q = (request.GET.get("q") or "").strip()
    category_slug = (request.GET.get("category") or "").strip()
    badge = (request.GET.get("badge") or "").strip()
    sort = (request.GET.get("sort") or "newest").strip()

    active_category = None
    if q:
        queryset = queryset.filter(
            Q(name__icontains=q)
            | Q(description__icontains=q)
            | Q(category__name__icontains=q)
        )

    if category_slug:
        active_category = Category.objects.filter(slug=category_slug, is_active=True).first()
        if active_category:
            queryset = queryset.filter(category=active_category)

    valid_badges = {choice[0] for choice in Product.PromoBadge.choices if choice[0] != Product.PromoBadge.NONE}
    if badge in valid_badges:
        queryset = queryset.filter(promo_badge=badge)
    else:
        badge = ""

    # Annotate computed discount and click count for sorting
    queryset = queryset.annotate(
        click_count=Count("click_events"),
        calc_discount=Case(
            When(
                original_price__gt=F("price"),
                then=ExpressionWrapper(
                    (F("original_price") - F("price")) * 100.0 / F("original_price"),
                    output_field=FloatField(),
                ),
            ),
            default=Value(0.0),
            output_field=FloatField(),
        ),
    )

    if sort == "price_asc":
        queryset = queryset.order_by("price", "-created_at")
    elif sort == "discount_desc":
        queryset = queryset.order_by("-calc_discount", "-created_at")
    elif sort == "popular":
        queryset = queryset.order_by("-click_count", "-is_featured", "-created_at")
    else:
        sort = "newest"
        queryset = queryset.order_by("-is_featured", "-created_at")

    paginator = Paginator(queryset, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    categories = (
        Category.objects.filter(is_active=True)
        .annotate(active_product_count=Count("products", filter=Q(products__is_active=True)))
        .order_by("order", "name")
    )
    badge_choices = [
        (code, label)
        for code, label in Product.PromoBadge.choices
        if code != Product.PromoBadge.NONE
    ]

    context = {
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "total_results": paginator.count,
        "categories": categories,
        "badge_choices": badge_choices,
        "q": q,
        "active_category": active_category,
        "selected_category": category_slug,
        "selected_badge": badge,
        "selected_sort": sort,
    }
    return render(request, "catalog/product_list.html", context)


def product_detail(request, slug: str):
    """Product detail page with interactive gallery, marketplace buy CTAs, and related products."""
    qs = Product.objects.select_related("category").prefetch_related("gallery_images")
    if not (request.user.is_authenticated and request.user.is_staff):
        qs = qs.filter(is_active=True)

    product = get_object_or_404(qs, slug=slug)

    gallery_urls = []
    if product.main_image:
        gallery_urls.append({"url": product.main_image.url, "alt": product.name})
    for img in product.gallery_images.all():
        if img.image:
            gallery_urls.append({"url": img.image.url, "alt": f"{product.name} - Foto {img.order + 1}"})

    related_products = list(
        Product.objects.filter(is_active=True, category=product.category)
        .exclude(pk=product.pk)
        .select_related("category")
        .order_by("-is_featured", "-created_at")[:4]
    )
    if len(related_products) < 4:
        exclude_ids = [product.pk] + [p.pk for p in related_products]
        filler = list(
            Product.objects.filter(is_active=True)
            .exclude(pk__in=exclude_ids)
            .select_related("category")
            .order_by("-is_featured", "-created_at")[: 4 - len(related_products)]
        )
        related_products.extend(filler)

    context = {
        "product": product,
        "gallery_urls": gallery_urls,
        "related_products": related_products,
    }
    return render(request, "catalog/product_detail.html", context)
