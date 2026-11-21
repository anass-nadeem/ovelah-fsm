"""Bounded, private branding images with immutable filenames for document snapshots."""
from io import BytesIO
from pathlib import Path
import re
import secrets

from fastapi import HTTPException
from PIL import Image

ROOT = Path(__file__).resolve().parents[3] / "storage" / "branding"


def path_for(company_id, key):
    if key and re.fullmatch(r"[a-f0-9]{48}\.png", key):
        path = ROOT / str(company_id) / key
        if path.is_file():
            return path
    return None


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

    directory = ROOT / str(company_id)
    directory.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(24) + ".png"
    path = directory / key
    try:
        with path.open("xb") as handle:
            handle.write(buffer.getvalue())
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return key, path
