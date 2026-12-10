from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from app.database import db
from app.services.maps_service import MapsService
from app.services.qr_service import QRService


class RecoveryCoordinatorAgent:
    """Issues signed one-time QR handover passes, builds agent workflow timeline, and closes returned cases."""

    def __init__(
        self,
        qr_service: QRService | None = None,
        maps_service: MapsService | None = None,
    ) -> None:
        self.qr_service = qr_service or QRService()
        self.maps_service = maps_service or MapsService()

    def issue_handover(
        self, match: Dict[str, Any], found_report: Dict[str, Any], expires_in_seconds: int = 172800
    ) -> Dict[str, Any]:
        found_lat, found_lng = self.maps_service.resolve_zone_coordinates(
            found_report.get("zone", "Library 2F"),
            found_report.get("lat"),
            found_report.get("lng"),
        )
        desk_info = self.maps_service.choose_pickup_desk(found_lat, found_lng)
        desk_name = desk_info["name"]

        token = self.qr_service.create_token(match["id"], expires_in_seconds=expires_in_seconds)
        token_hash = self.qr_service.hash_token(token)
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in_seconds)

        handover = db.create_handover(
            {
                "match_id": match["id"],
                "token_hash": token_hash,
                "desk": desk_name,
                "expires_at": expires_at.isoformat(),
            }
        )
        return {
            **handover,
            "token": token,
            "expires_in_seconds": expires_in_seconds,
        }

    def complete_handover(self, token: str, admin_id: str) -> Dict[str, Any]:
        validation = self.qr_service.validate_token(token)
        if not validation.get("valid"):
            raise ValueError(validation.get("reason", "Invalid QR token"))

        token_hash = self.qr_service.hash_token(token)
        handover = db.get_handover_by_hash(token_hash)
        if not handover:
            raise ValueError("Handover token not found in records")
        if handover.get("scanned_at"):
            raise ValueError("One-time handover token has already been redeemed")

        updated_handover = db.mark_handover_scanned(handover["id"], admin_id)
        match_id = validation["match_id"]
        match = db.update_match_status(match_id, "returned")
        if match:
            db.update_report_status(match["lost_report_id"], "returned")
            db.update_report_status(match["found_report_id"], "returned")

        return {
            "handover": updated_handover,
            "match_id": match_id,
            "status": "returned",
        }

    def build_timeline(
        self,
        has_match: bool = True,
        verification_passed: bool = False,
        handover_completed: bool = False,
    ) -> List[Dict[str, str]]:
        return [
            {
                "name": "Intake Agent",
                "description": "Structured lost/found report, hidden clues, and campus zone coordinates.",
                "status": "completed",
            },
            {
                "name": "Gemini Vision Detective",
                "description": "Extracted category, colour, brand, OCR text, and Item DNA via Gemini 1.5 Flash.",
                "status": "completed",
            },
            {
                "name": "Matchmaker Agent",
                "description": "Pre-filtered candidate reports and scored weighted multi-modal alignment.",
                "status": "completed" if has_match else "waiting",
            },
            {
                "name": "Location Intelligence",
                "description": "Evaluated spatial distance, time plausibility, and nearest security desk.",
                "status": "completed" if has_match else "locked",
            },
            {
                "name": "Ownership Guardian",
                "description": "Generated 3 private-clue verification questions (2/3 required to pass).",
                "status": "completed" if verification_passed else ("waiting" if has_match else "locked"),
            },
            {
                "name": "Recovery Coordinator",
                "description": "Issued one-time HMAC-signed QR handover pass for security desk pickup.",
                "status": (
                    "completed" if handover_completed else ("running" if verification_passed else "locked")
                ),
            },
        ]
