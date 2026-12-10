import hashlib
import hmac
import io
import time
from typing import Any, Dict

import qrcode

from app.config import settings


class QRService:
    """HMAC-SHA256 signed one-time handover token generator and QR code builder."""

    def create_token(self, match_id: str, expires_in_seconds: int = 172800) -> str:
        expires_at = int(time.time()) + expires_in_seconds
        payload = f"{match_id}:{expires_at}"
        signature = hmac.new(
            settings.effective_qr_secret.encode(),
            payload.encode(),
            hashlib.sha256,
        ).hexdigest()

        return f"{payload}:{signature}"

    def hash_token(self, token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def validate_token(self, token: str) -> Dict[str, Any]:
        parts = token.split(":")

        if len(parts) != 3:
            return {"valid": False, "reason": "Invalid token format"}

        match_id, expires_at_raw, signature = parts
        payload = f"{match_id}:{expires_at_raw}"

        expected = hmac.new(
            settings.effective_qr_secret.encode(),
            payload.encode(),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(signature, expected):
            return {"valid": False, "reason": "Invalid signature"}

        try:
            expires_at = int(expires_at_raw)
        except ValueError:
            return {"valid": False, "reason": "Invalid expiry timestamp"}

        if time.time() > expires_at:
            return {"valid": False, "reason": "Token expired"}

        return {
            "valid": True,
            "match_id": match_id,
            "expires_at": expires_at,
        }

    def generate_qr_png(self, payload: str) -> bytes:
        qr = qrcode.QRCode(version=1, box_size=8, border=2)
        qr.add_data(payload)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
