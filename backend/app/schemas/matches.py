from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.reports import AgentStep, PublicReportResponse


class ScoreBreakdown(BaseModel):
    image: float
    text: float
    location: float
    time: float
    features: float
    category_brand: float


class MapLocationPoint(BaseModel):
    lat: float
    lng: float
    label: str
    zone: Optional[str] = None


class LocationIntelligenceSummary(BaseModel):
    lost_zone: str
    found_zone: str
    distance_m: int
    time_gap_minutes: int
    plausibility: str
    pickup_desk: MapLocationPoint
    lost_point: MapLocationPoint
    found_point: MapLocationPoint


class MatchSummary(BaseModel):
    id: str
    lost_report_id: str
    found_report_id: str
    score: float
    label: str
    breakdown: ScoreBreakdown
    explanation: Optional[str] = None
    status: str
    created_at: Optional[datetime] = None


class MatchDetailResponse(MatchSummary):
    lost_report: PublicReportResponse
    found_report: PublicReportResponse
    location_intelligence: LocationIntelligenceSummary
    agent_timeline: List[AgentStep] = Field(default_factory=list)
    verification_passed: bool = False
    handover_token: Optional[str] = None
