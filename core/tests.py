import tempfile

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from analytics.models import ClickEvent
from catalog.models import Category, Product
from core.models import SiteSetting

_TEMP_MEDIA = tempfile.TemporaryDirectory()


@override_settings(MEDIA_ROOT=_TEMP_MEDIA.name)
class HJSApplicationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hjs")

    def setUp(self):
        self.client = Client()
        self.admin_user = get_user_model().objects.get(username="admin")

    def test_seed_created_expected_data(self):
        site = SiteSetting.load()
        self.assertEqual(site.shopee_store_url, "https://shopee.co.id/herijayasun")
        self.assertEqual(Category.objects.count(), 6)
        self.assertEqual(Product.objects.count(), 6)
        self.assertGreater(ClickEvent.objects.count(), 50)

    def test_public_storefront_pages(self):
        self.assertEqual(self.client.get(reverse("core:home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("core:wholesale")).status_code, 200)
        self.assertEqual(self.client.get(reverse("catalog:product_list")).status_code, 200)

        # Filters & sorting
        for sort_key in ("newest", "price_asc", "discount_desc", "popular"):
            resp = self.client.get(reverse("catalog:product_list"), {"sort": sort_key, "q": "HP"})
            self.assertEqual(resp.status_code, 200)

        product = Product.objects.first()
        resp = self.client.get(product.get_absolute_url())
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, product.name)

    def test_tracked_redirect_records_click_event(self):
        product = Product.objects.first()
        before = ClickEvent.objects.count()

        resp = self.client.get(
            reverse("analytics_go:product", kwargs={"product_id": product.id, "platform": "shopee"})
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp["Location"], product.shopee_url)
        self.assertEqual(ClickEvent.objects.count(), before + 1)

        wa_resp = self.client.get(
            reverse("analytics_go:product", kwargs={"product_id": product.id, "platform": "whatsapp"})
        )
        self.assertEqual(wa_resp.status_code, 302)
        self.assertTrue(wa_resp["Location"].startswith("https://wa.me/"))
        self.assertEqual(ClickEvent.objects.count(), before + 2)

        store_resp = self.client.get(
            reverse("analytics_go:store", kwargs={"platform": "tiktok_shop"})
        )
        self.assertEqual(store_resp.status_code, 302)
        self.assertEqual(ClickEvent.objects.count(), before + 3)

    def test_dashboard_requires_staff_login_and_renders_all_sections(self):
        # Unauthenticated redirects to login
        resp = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/dashboard/login/", resp["Location"])

        # Authenticated staff sees all dashboard routes
        self.client.force_login(self.admin_user)
        for url_name in (
            "dashboard:overview",
            "dashboard:product_list",
            "dashboard:product_create",
            "dashboard:category_list",
            "dashboard:category_create",
            "dashboard:banner_list",
            "dashboard:banner_create",
            "dashboard:social_list",
            "dashboard:social_create",
            "dashboard:settings",
        ):
            r = self.client.get(reverse(url_name))
            self.assertEqual(r.status_code, 200, f"Failed on {url_name}")

        # Period filters on overview
        for period in ("7d", "30d", "all"):
            r = self.client.get(reverse("dashboard:overview"), {"period": period})
            self.assertEqual(r.status_code, 200)

        # Quick toggle active
        product = Product.objects.first()
        orig_active = product.is_active
        r = self.client.post(
            reverse("dashboard:product_toggle", kwargs={"pk": product.id, "field": "is_active"})
        )
        self.assertEqual(r.status_code, 302)
        product.refresh_from_db()
        self.assertEqual(product.is_active, not orig_active)
