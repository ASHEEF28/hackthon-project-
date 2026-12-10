import logging
from pathlib import Path
from typing import Optional
from uuid import uuid4

from app.config import settings

logger = logging.getLogger(__name__)
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


class StorageService:
    """Handles item photo uploads to Supabase Storage or local uploads directory."""

    def __init__(self) -> None:
        self.upload_dir = Path(settings.STORAGE_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def save_image(self, data: bytes, filename: str, content_type: Optional[str] = None) -> str:
        ext = Path(filename or "item.jpg").suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            ext = ".jpg"

        safe_name = f"{uuid4().hex}{ext}"

        if settings.is_supabase_configured:
            try:
                from supabase import create_client

                client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
                bucket = "item-images"
                client.storage.from_(bucket).upload(
                    safe_name,
                    data,
                    {"content-type": content_type or "image/jpeg"},
                )
                return client.storage.from_(bucket).get_public_url(safe_name)
            except Exception as exc:
                logger.warning("Supabase storage upload failed, storing locally: %s", exc)

        dest = self.upload_dir / safe_name
        dest.write_bytes(data)
        return f"/uploads/{safe_name}"
