from typing import Any, Dict, Optional, Tuple

import httpx

from app.config import settings
from app.services.matching_service import haversine_distance_m, parse_event_time

CAMPUS_ZONES: Dict[str, Tuple[float, float]] = {
    "Cafeteria": (17.4400, 78.3500),
    "Library 2F": (17.4420, 78.3520),
    "Auditorium Gate B": (17.4412, 78.3488),
    "Innovation Lab": (17.4392, 78.3514),
    "Student Center": (17.4406, 78.3506),
    "Main Gate": (17.4385, 78.3490),
    "Sports Complex": (17.4430, 78.3495),
}

PICKUP_DESKS: Dict[str, Dict[str, Any]] = {
    "Library Security Desk": {
        "lat": 17.4417,
        "lng": 78.3516,
        "label": "Library Security Desk (Pickup Point)",
        "zone": "Library Ground Floor",
    },
    "Main Gate Security Desk": {
        "lat": 17.4388,
        "lng": 78.3493,
        "label": "Main Gate Security Desk (Pickup Point)",
        "zone": "Main Gate",
    },
}


class MapsService:
    """Geospatial reasoning, pickup desk routing, and Google Maps integration."""

    def resolve_zone_coordinates(
        self, zone: str, lat: Optional[float], lng: Optional[float]
    ) -> Tuple[float, float]:
        if lat is not None and lng is not None:
            return float(lat), float(lng)
        for known_zone, coords in CAMPUS_ZONES.items():
            if known_zone.lower() in zone.lower() or zone.lower() in known_zone.lower():
                return coords
        return (17.4408, 78.3505)

    def choose_pickup_desk(self, found_lat: float, found_lng: float) -> Dict[str, Any]:
        best_desk_name = "Library Security Desk"
        best_dist = float("inf")
        for desk_name, desk_info in PICKUP_DESKS.items():
            dist = haversine_distance_m(found_lat, found_lng, desk_info["lat"], desk_info["lng"])
            if dist < best_dist:
                best_dist = dist
                best_desk_name = desk_name
        desk = PICKUP_DESKS[best_desk_name]
        return {
            "name": best_desk_name,
            "lat": desk["lat"],
            "lng": desk["lng"],
            "label": desk["label"],
            "zone": desk["zone"],
        }

    @staticmethod
    def _distance_matrix_request(
        origin_lat: float,
        origin_lng: float,
        dest_lat: float,
        dest_lng: float,
    ) -> Optional[Tuple[str, Dict[str, str]]]:
        api_key = settings.GOOGLE_MAPS_API_KEY.strip()
        if not api_key:
            return None
        url = "https://maps.googleapis.com/maps/api/distancematrix/json"
        params = {
            "origins": f"{origin_lat},{origin_lng}",
            "destinations": f"{dest_lat},{dest_lng}",
            "mode": "walking",
            "key": api_key,
        }
        return url, params

    @staticmethod
    def _extract_distance_meters(data: Dict[str, Any]) -> Optional[int]:
        element = data["rows"][0]["elements"][0]
        if element.get("status") == "OK":
            return int(element["distance"]["value"])
        return None

    async def google_distance_meters_async(
        self,
        origin_lat: float,
        origin_lng: float,
        dest_lat: float,
        dest_lng: float,
    ) -> Optional[int]:
        """Use Google Maps Distance Matrix API asynchronously when key is configured, otherwise None."""
        request_info = self._distance_matrix_request(origin_lat, origin_lng, dest_lat, dest_lng)
        if request_info is None:
            return None
        url, params = request_info
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                resp = await client.get(url, params=params)
                return self._extract_distance_meters(resp.json())
        except Exception:
            return None

    def google_distance_meters(
        self,
        origin_lat: float,
        origin_lng: float,
        dest_lat: float,
        dest_lng: float,
    ) -> Optional[int]:
        """Synchronous wrapper for Google Maps Distance Matrix."""
        request_info = self._distance_matrix_request(origin_lat, origin_lng, dest_lat, dest_lng)
        if request_info is None:
            return None
        url, params = request_info
        try:
            with httpx.Client(timeout=httpx.Timeout(5.0)) as client:
                resp = client.get(url, params=params)
                return self._extract_distance_meters(resp.json())
        except Exception:
            return None

    def analyze_movement(self, lost: Dict[str, Any], found: Dict[str, Any]) -> Dict[str, Any]:
        lost_lat, lost_lng = self.resolve_zone_coordinates(
            lost.get("zone", "Cafeteria"),
            lost.get("lat"),
            lost.get("lng"),
        )
        found_lat, found_lng = self.resolve_zone_coordinates(
            found.get("zone", "Library 2F"),
            found.get("lat"),
            found.get("lng"),
        )

        distance_m = self.google_distance_meters(lost_lat, lost_lng, found_lat, found_lng)
        if distance_m is None:
            distance_m = int(round(haversine_distance_m(lost_lat, lost_lng, found_lat, found_lng)))

        lost_dt = parse_event_time(lost["event_time"])
        found_dt = parse_event_time(found["event_time"])
        time_gap_minutes = int(round((found_dt - lost_dt).total_seconds() / 60))

        if time_gap_minutes < -120 or distance_m > 3000:
            plausibility = "Low"
        elif 0 <= time_gap_minutes <= 240 and distance_m <= 1000:
            plausibility = "High"
        else:
            plausibility = "Moderate"

        desk = self.choose_pickup_desk(found_lat, found_lng)

        return {
            "lost_zone": lost.get("zone", "Unknown"),
            "found_zone": found.get("zone", "Unknown"),
            "distance_m": distance_m,
            "time_gap_minutes": time_gap_minutes,
            "plausibility": plausibility,
            "pickup_desk": {
                "lat": desk["lat"],
                "lng": desk["lng"],
                "label": desk["label"],
                "zone": desk["zone"],
            },
            "lost_point": {
                "lat": lost_lat,
                "lng": lost_lng,
                "label": f"Lost near {lost.get('zone', 'Origin')}",
                "zone": lost.get("zone"),
            },
            "found_point": {
                "lat": found_lat,
                "lng": found_lng,
                "label": f"Found near {found.get('zone', 'Destination')}",
                "zone": found.get("zone"),
            },
        }
