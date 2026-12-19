"""Tracked outbound redirect endpoints (/go/...) with strict URL validation."""

from django.contrib import messages
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect

from analytics.models import ClickEvent
from catalog.models import Product
from core.models import SiteSetting, SocialPost
from core.utils import build_whatsapp_url, is_safe_outbound_url


def _format_rupiah(value: int) -> str:
    return f"Rp{int(value):,}".replace(",", ".")


def _get_referer(request) -> str:
    return (request.META.get("HTTP_REFERER") or "")[:500]


def redirect_product(request, product_id: int, platform: str):
    """Track product-level outbound click and redirect to marketplace or WhatsApp."""
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    site = SiteSetting.load()

    allowed = {
        ClickEvent.Platform.SHOPEE,
        ClickEvent.Platform.TOKOPEDIA,
        ClickEvent.Platform.TIKTOK_SHOP,
        ClickEvent.Platform.WHATSAPP,
    }
    if platform not in allowed:
        raise Http404("Platform tidak dikenal.")

    target_url = ""
    if platform == ClickEvent.Platform.SHOPEE:
        target_url = product.shopee_url
    elif platform == ClickEvent.Platform.TOKOPEDIA:
        target_url = product.tokopedia_url
    elif platform == ClickEvent.Platform.TIKTOK_SHOP:
        target_url = product.tiktok_url
    elif platform == ClickEvent.Platform.WHATSAPP:
        inquiry_type = (request.GET.get("type") or "retail").strip().lower()
        product_abs_url = request.build_absolute_uri(product.get_absolute_url())
        if inquiry_type == "wholesale":
            message = (
                f"{site.wa_default_message_wholesale}\n\n"
                f"Produk yang diminati: {product.name}\n"
                f"Harga katalog: {_format_rupiah(product.price)}\n"
                f"Link produk: {product_abs_url}"
            )
        else:
            message = (
                f"Halo Admin {site.store_name}, saya ingin tanya / order grosir produk ini:\n"
                f"Produk: {product.name}\n"
                f"Harga: {_format_rupiah(product.price)}\n"
                f"Link: {product_abs_url}"
            )
        target_url = build_whatsapp_url(site.whatsapp_number, message)

    if not is_safe_outbound_url(target_url):
        messages.warning(request, "Maaf, tautan marketplace untuk produk ini belum tersedia.")
        return redirect(product.get_absolute_url())

    ClickEvent.objects.create(
        product=product,
        platform=platform,
        referer=_get_referer(request),
    )
    return HttpResponseRedirect(target_url)


def redirect_store(request, platform: str):
    """Track store-level outbound click (navbar/footer/grosir/social) and redirect safely."""
    site = SiteSetting.load()

    allowed = {
        ClickEvent.Platform.SHOPEE,
        ClickEvent.Platform.TOKOPEDIA,
        ClickEvent.Platform.TIKTOK_SHOP,
        ClickEvent.Platform.WHATSAPP,
        ClickEvent.Platform.INSTAGRAM,
        ClickEvent.Platform.TIKTOK_SOCIAL,
    }
    if platform not in allowed:
        raise Http404("Platform tidak dikenal.")

    target_url = ""
    if platform == ClickEvent.Platform.SHOPEE:
        target_url = site.shopee_store_url
    elif platform == ClickEvent.Platform.TOKOPEDIA:
        target_url = site.tokopedia_store_url
    elif platform == ClickEvent.Platform.TIKTOK_SHOP:
        target_url = site.tiktok_shop_url
    elif platform == ClickEvent.Platform.INSTAGRAM:
        target_url = site.instagram_url
    elif platform == ClickEvent.Platform.TIKTOK_SOCIAL:
        target_url = site.tiktok_social_url
    elif platform == ClickEvent.Platform.WHATSAPP:
        inquiry_type = (request.GET.get("type") or "retail").strip().lower()
        msg = (
            site.wa_default_message_wholesale
            if inquiry_type == "wholesale"
            else site.wa_default_message_retail
        )
        target_url = build_whatsapp_url(site.whatsapp_number, msg)

    if not is_safe_outbound_url(target_url):
        messages.warning(request, "Tautan tujuan belum diatur oleh admin.")
        return redirect("core:home")

    ClickEvent.objects.create(
        product=None,
        platform=platform,
        referer=_get_referer(request),
    )
    return HttpResponseRedirect(target_url)


def redirect_social_post(request, post_id: int):
    """Track click on a SocialPost card and redirect to the TikTok/Instagram post URL."""
    post = get_object_or_404(SocialPost, pk=post_id, is_active=True)
    if not is_safe_outbound_url(post.post_url):
        return redirect("core:home")

    platform = (
        ClickEvent.Platform.TIKTOK_SOCIAL
        if post.platform == SocialPost.Platform.TIKTOK
        else ClickEvent.Platform.INSTAGRAM
    )
    ClickEvent.objects.create(
        product=None,
        platform=platform,
        referer=_get_referer(request),
    )
    return HttpResponseRedirect(post.post_url)
