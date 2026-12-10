"""Type stubs for KhojAI services package."""

from __future__ import annotations

from app.services.maps_service import MapsService, PickupDesk, ZoneCoords
from app.services.matching_service import (
    ReportItem,
    ScoreMatchResult,
    LabelForScore,
    FeatureOverlapResult,
    CategoryBrandMatchResult,
    VisualAttributeSimilarityResult,
    BuildTextResult,
    LocationScoreResult,
    TimeScoreResult,
    TextSimilarityResult,
    HaversineDistanceResult,
    TimeScoreInput,
    ReportDict,
)
from app.security import AuthUser, create_access_token, decode_access_token, get_current_user, require_admin, sanitize_public_report
from app.i18n import t, set_language, get_language, ACCESSIBILITY_KEYS
