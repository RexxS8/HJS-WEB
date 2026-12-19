"""Shared utilities for Heri Jaya Sun (HJS): image optimization, WhatsApp & URL validation."""

from __future__ import annotations

import os
import re
from io import BytesIO
from urllib.parse import quote, urlparse

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE_MB = 6


def validate_image_file(file_obj) -> None:
    """Validate uploaded image extension, file size, and Pillow readability."""
    if not file_obj:
        return

    size = getattr(file_obj, "size", 0)
    if size and size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
        raise ValidationError(f"Ukuran gambar maksimal {MAX_IMAGE_SIZE_MB}MB.")

    name = getattr(file_obj, "name", "")
    ext = os.path.splitext(name)[1].lower()
    if ext and ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError("Format gambar harus JPG, JPEG, PNG, atau WEBP.")

    try:
        file_obj.seek(0)
        with Image.open(file_obj) as img:
            img.verify()
        file_obj.seek(0)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValidationError("File yang diunggah bukan gambar yang valid.") from exc


def optimize_uploaded_image(file_field, max_dimension: int = 1400, quality: int = 85) -> None:
    """Auto-orient, resize, and compress newly uploaded images via Pillow."""
    if not file_field or getattr(file_field, "_committed", True):
        return

    try:
        file_field.seek(0)
        with Image.open(file_field) as img:
            img = ImageOps.exif_transpose(img)
            img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

            base_name = os.path.splitext(os.path.basename(file_field.name))[0]
            ext = os.path.splitext(file_field.name)[1].lower()

            buffer = BytesIO()
            if ext == ".png" and img.mode in ("RGBA", "LA", "P"):
                img.save(buffer, format="PNG", optimize=True)
                final_name = f"{base_name}.png"
            elif ext == ".webp":
                if img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGB")
                img.save(buffer, format="WEBP", quality=quality, method=6)
                final_name = f"{base_name}.webp"
            else:
                if img.mode in ("RGBA", "LA", "P"):
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    rgba = img.convert("RGBA")
                    background.paste(rgba, mask=rgba.split()[-1])
                    img = background
                elif img.mode != "RGB":
                    img = img.convert("RGB")
                img.save(buffer, format="JPEG", quality=quality, optimize=True, progressive=True)
                final_name = f"{base_name}.jpg"

            buffer.seek(0)
            file_field.save(final_name, ContentFile(buffer.read()), save=False)
    except (UnidentifiedImageError, OSError):
        # If Pillow cannot process for any reason, leave original file untouched.
        return


def normalize_whatsapp_number(raw_number: str) -> str:
    """Normalize Indonesian phone numbers into 628xxx format."""
    digits = re.sub(r"\D+", "", raw_number or "")
    if not digits:
        return "6281234567890"
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    elif digits.startswith("8"):
        digits = "62" + digits
    return digits


def build_whatsapp_url(phone_number: str, message: str = "") -> str:
    """Build a valid wa.me redirect URL with prefilled message."""
    clean_phone = normalize_whatsapp_number(phone_number)
    if message:
        return f"https://wa.me/{clean_phone}?text={quote(message.strip())}"
    return f"https://wa.me/{clean_phone}"


def is_safe_outbound_url(url: str) -> bool:
    """Ensure outbound redirect URLs strictly use http(s) with a valid netloc."""
    if not url:
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
