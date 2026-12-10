from typing import Any, Dict

from app.schemas.reports import ReportCreate
from app.services.maps_service import MapsService


class IntakeAgent:
    """Validates incoming lost/found report metadata and resolves campus zone coordinates."""

    def __init__(self, maps_service: MapsService | None = None) -> None:
        self.maps_service = maps_service or MapsService()

    def process(self, payload: ReportCreate, user_id: str) -> Dict[str, Any]:
        lat, lng = self.maps_service.resolve_zone_coordinates(
            payload.zone,
            payload.lat,
            payload.lng,
        )
        return {
            "user_id": user_id,
            "type": payload.type,
            "category": payload.category.strip().lower(),
            "colour": payload.colour.strip().lower() if payload.colour else None,
            "brand": payload.brand.strip() if payload.brand else None,
            "ocr_text": payload.ocr_text.strip() if payload.ocr_text else None,
            "distinctive_features": payload.distinctive_features,
            "description": payload.description,
            "image_url": payload.image_url,
            "zone": payload.zone.strip(),
            "lat": lat,
            "lng": lng,
            "event_time": payload.event_time.isoformat(),
            "private_details": payload.private_details,
            "status": "open",
            "gemini_analysis": payload.gemini_analysis,
        }
