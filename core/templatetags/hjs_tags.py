from django import template

register = template.Library()


@register.filter(name="rupiah")
def rupiah(value) -> str:
    """Format an integer/number into Indonesian Rupiah like Rp42.999."""
    if value is None or value == "":
        return "Rp0"
    try:
        amount = int(round(float(value)))
    except (TypeError, ValueError):
        return f"Rp{value}"
    formatted = f"{amount:,}".replace(",", ".")
    return f"Rp{formatted}"


@register.filter(name="badge_style")
def badge_style(badge_code: str) -> str:
    """Return Tailwind classes for each promo badge."""
    styles = {
        "best_seller": "bg-hjs-orange text-white",
        "new_arrival": "bg-emerald-600 text-white",
        "promo_kilat": "bg-rose-600 text-white",
        "paket_grosir": "bg-hjs-gold text-hjs-slate",
        "jumbo_ready": "bg-indigo-600 text-white",
    }
    return styles.get(badge_code, "bg-gray-800 text-white")


@register.simple_tag(takes_context=True)
def query_transform(context, **kwargs) -> str:
    """Preserve current GET query params while updating specified keys."""
    request = context.get("request")
    if not request:
        return ""
    params = request.GET.copy()
    for key, value in kwargs.items():
        if value is None or value == "":
            params.pop(key, None)
        else:
            params[key] = str(value)
    return params.urlencode()
