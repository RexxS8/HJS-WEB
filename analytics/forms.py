from django import forms
from django.contrib.auth.forms import AuthenticationForm

from catalog.models import Category, Product
from core.models import HeroBanner, SiteSetting, SocialPost

INPUT_CLASS = "hjs-input"
TEXTAREA_CLASS = "hjs-input min-h-[110px]"
SELECT_CLASS = "hjs-input bg-white"
FILE_CLASS = (
    "block w-full text-sm text-gray-600 file:mr-4 file:rounded-xl file:border-0 "
    "file:bg-orange-50 file:px-4 file:py-2 file:text-sm file:font-semibold "
    "file:text-hjs-orange hover:file:bg-orange-100 cursor-pointer"
)
CHECKBOX_CLASS = "h-4 w-4 rounded border-gray-300 text-hjs-orange focus:ring-hjs-orange"


class DashboardLoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Username",
        widget=forms.TextInput(
            attrs={"class": INPUT_CLASS, "placeholder": "Masukkan username admin", "autofocus": True}
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={"class": INPUT_CLASS, "placeholder": "Masukkan password"}
        ),
    )


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "name",
            "category",
            "main_image",
            "description",
            "price",
            "original_price",
            "promo_badge",
            "shopee_url",
            "tokopedia_url",
            "tiktok_url",
            "is_featured",
            "is_active",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "Contoh: HP Setelan Jumbo Embos Max BB 75kg"}
            ),
            "category": forms.Select(attrs={"class": SELECT_CLASS}),
            "main_image": forms.ClearableFileInput(attrs={"class": FILE_CLASS, "accept": "image/*"}),
            "description": forms.Textarea(
                attrs={
                    "class": "hjs-input min-h-[160px]",
                    "placeholder": "Tulis detail bahan, size chart (LD/PB/PC), rekomendasi BB, dan info grosir...",
                }
            ),
            "price": forms.NumberInput(
                attrs={"class": INPUT_CLASS, "min": 0, "step": 100, "placeholder": "42999"}
            ),
            "original_price": forms.NumberInput(
                attrs={"class": INPUT_CLASS, "min": 0, "step": 100, "placeholder": "Opsional, misal 115000"}
            ),
            "promo_badge": forms.Select(attrs={"class": SELECT_CLASS}),
            "shopee_url": forms.URLInput(
                attrs={"class": INPUT_CLASS, "placeholder": "https://shopee.co.id/..."}
            ),
            "tokopedia_url": forms.URLInput(
                attrs={"class": INPUT_CLASS, "placeholder": "https://tokopedia.com/..."}
            ),
            "tiktok_url": forms.URLInput(
                attrs={"class": INPUT_CLASS, "placeholder": "https://vt.tiktok.com/..."}
            ),
            "is_featured": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASS}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASS}),
        }

    def clean(self):
        cleaned = super().clean()
        price = cleaned.get("price")
        original_price = cleaned.get("original_price")
        if price is not None and original_price is not None and original_price <= price:
            self.add_error(
                "original_price",
                "Harga coret harus lebih besar dari harga jual (atau kosongkan jika tidak diskon).",
            )
        return cleaned


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "slug", "thumbnail", "order", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "Contoh: Piyama"}),
            "slug": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "Kosongkan untuk otomatis dari nama"}
            ),
            "thumbnail": forms.ClearableFileInput(attrs={"class": FILE_CLASS, "accept": "image/*"}),
            "order": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASS}),
        }


class HeroBannerForm(forms.ModelForm):
    class Meta:
        model = HeroBanner
        fields = ["title", "subtitle", "badge_text", "image", "cta_text", "cta_url", "order", "is_active"]
        widgets = {
            "title": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "Koleksi Baju Tidur Terbaru Diskon s/d 70%"}
            ),
            "subtitle": forms.Textarea(
                attrs={"class": TEXTAREA_CLASS, "rows": 3, "placeholder": "Deskripsi singkat promo..."}
            ),
            "badge_text": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "KHUSUS PAKET GROSIR"}
            ),
            "image": forms.ClearableFileInput(attrs={"class": FILE_CLASS, "accept": "image/*"}),
            "cta_text": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "Belanja Sekarang"}),
            "cta_url": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "/produk/ atau /grosir/"}
            ),
            "order": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASS}),
        }


class SocialPostForm(forms.ModelForm):
    class Meta:
        model = SocialPost
        fields = ["platform", "title", "thumbnail", "post_url", "order", "is_active"]
        widgets = {
            "platform": forms.Select(attrs={"class": SELECT_CLASS}),
            "title": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "Spill Piyama Jumbo Embos Muat BB 75kg!"}
            ),
            "thumbnail": forms.ClearableFileInput(attrs={"class": FILE_CLASS, "accept": "image/*"}),
            "post_url": forms.URLInput(
                attrs={"class": INPUT_CLASS, "placeholder": "https://www.tiktok.com/@herijayasun/..."}
            ),
            "order": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": 0}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASS}),
        }


class SiteSettingForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        fields = [
            "store_name",
            "tagline",
            "logo",
            "about_text",
            "whatsapp_number",
            "wa_default_message_retail",
            "wa_default_message_wholesale",
            "operational_hours_weekday",
            "operational_hours_holiday",
            "shopee_store_url",
            "tokopedia_store_url",
            "tiktok_shop_url",
            "instagram_url",
            "tiktok_social_url",
            "ga4_measurement_id",
            "meta_pixel_id",
            "tiktok_pixel_id",
        ]
        widgets = {
            "store_name": forms.TextInput(attrs={"class": INPUT_CLASS}),
            "tagline": forms.TextInput(attrs={"class": INPUT_CLASS}),
            "logo": forms.ClearableFileInput(attrs={"class": FILE_CLASS, "accept": "image/*"}),
            "about_text": forms.Textarea(attrs={"class": TEXTAREA_CLASS, "rows": 4}),
            "whatsapp_number": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "6281234567890"}
            ),
            "wa_default_message_retail": forms.Textarea(attrs={"class": TEXTAREA_CLASS, "rows": 3}),
            "wa_default_message_wholesale": forms.Textarea(attrs={"class": TEXTAREA_CLASS, "rows": 3}),
            "operational_hours_weekday": forms.TextInput(attrs={"class": INPUT_CLASS}),
            "operational_hours_holiday": forms.TextInput(attrs={"class": INPUT_CLASS}),
            "shopee_store_url": forms.URLInput(attrs={"class": INPUT_CLASS}),
            "tokopedia_store_url": forms.URLInput(attrs={"class": INPUT_CLASS}),
            "tiktok_shop_url": forms.URLInput(attrs={"class": INPUT_CLASS}),
            "instagram_url": forms.URLInput(attrs={"class": INPUT_CLASS}),
            "tiktok_social_url": forms.URLInput(attrs={"class": INPUT_CLASS}),
            "ga4_measurement_id": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "G-XXXXXXXXXX"}
            ),
            "meta_pixel_id": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "123456789012345"}
            ),
            "tiktok_pixel_id": forms.TextInput(
                attrs={"class": INPUT_CLASS, "placeholder": "CXXXXXXXXXXXXXXXXXXX"}
            ),
        }
