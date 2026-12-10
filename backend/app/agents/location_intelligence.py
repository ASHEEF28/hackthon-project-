from typing import Any, Dict

from app.services.maps_service import MapsService


class LocationIntelligenceAgent:
    """Computes spatial distance, time plausibility, and recommends the nearest secure pickup desk."""

    def __init__(self, maps_service: MapsService | None = None) -> None:
        self.maps_service = maps_service or MapsService()

    def evaluate(self, lost: Dict[str, Any], found: Dict[str, Any]) -> Dict[str, Any]:
        return self.maps_service.analyze_movement(lost, found)
