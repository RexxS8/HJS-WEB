from pathlib import Path

from django.conf import settings
from django.db.utils import OperationalError, ProgrammingError

from catalog.models import Category
from core.models import SiteSetting


def site_context(request):
    """Provide global site settings, active categories, and CSS mode to all templates."""
    try:
        site_settings = SiteSetting.load()
        nav_categories = list(Category.objects.filter(is_active=True).order_by("order", "name")[:8])
    except (OperationalError, ProgrammingError):
        site_settings = None
        nav_categories = []

    compiled_css_path = Path(settings.BASE_DIR) / "static" / "css" / "output.css"
    has_compiled_css = compiled_css_path.exists() and compiled_css_path.stat().st_size > 200

    return {
        "site_settings": site_settings,
        "nav_categories": nav_categories,
        "has_compiled_css": has_compiled_css,
    }
