"""Bounded, private branding images with immutable filenames for document snapshots."""
from io import BytesIO
import secrets

from fastapi import HTTPException
from PIL import Image
from app.config import settings
from app.services import private_storage

ROOT = settings.storage_dir / "branding"


def read(company_id, key):
    return private_storage.read(ROOT, "branding", company_id, key)


def save(company_id, payload):
    try:
        with Image.open(BytesIO(payload), formats=["PNG", "JPEG"]) as image:
            if image.width * image.height > 8_000_000:
                raise ValueError("Too many pixels")
            clean = image.convert("RGBA")
            clean.thumbnail((2400, 2400))
            clean.info.clear()
            buffer = BytesIO()
            clean.save(buffer, format="PNG", optimize=True)
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "Use a valid PNG or JPEG up to 8 megapixels.") from exc

    key = secrets.token_hex(24) + ".png"
    private_storage.write(ROOT, "branding", company_id, key, buffer.getvalue())
    return key
