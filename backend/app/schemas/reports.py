from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class VisionAnalysisResult(BaseModel):
    category: str
    colour: Optional[str] = None
    brand: Optional[str] = None
    ocr_text: Optional[str] = None
    distinctive_features: List[str] = Field(default_factory=list)
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    cached: bool = False
    source: str = "gemini-1.5-flash"


class ReportCreate(BaseModel):
    type: Literal["lost", "found"]
    category: str = Field(..., min_length=2, max_length=80)
    colour: Optional[str] = Field(default=None, max_length=60)
    brand: Optional[str] = Field(default=None, max_length=80)
    ocr_text: Optional[str] = Field(default=None, max_length=200)
    distinctive_features: List[str] = Field(default_factory=list, max_length=20)
    description: Optional[str] = Field(default=None, max_length=2000)
    image_url: Optional[str] = Field(default=None, max_length=1000)
    zone: str = Field(..., min_length=2, max_length=120)
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    event_time: datetime
    private_details: Dict[str, Any] = Field(default_factory=dict)
    gemini_analysis: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("category", "zone")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned

    @field_validator("distinctive_features")
    @classmethod
    def clean_features(cls, features: List[str]) -> List[str]:
        return [f.strip() for f in features if f and f.strip()]


class PublicReportResponse(BaseModel):
    id: str
    user_id: str
    type: Literal["lost", "found"]
    category: str
    colour: Optional[str] = None
    brand: Optional[str] = None
    ocr_text: Optional[str] = None
    distinctive_features: List[str] = Field(default_factory=list)
    description: Optional[str] = None
    image_url: Optional[str] = None
    zone: str
    lat: Optional[float] = None
    lng: Optional[float] = None
    event_time: datetime
    status: str
    gemini_analysis: Dict[str, Any] = Field(default_factory=dict)
    has_private_clues: bool = False
    matched_match_id: Optional[str] = None
    created_at: Optional[datetime] = None


class ReportResponse(PublicReportResponse):
    private_details: Dict[str, Any] = Field(default_factory=dict)


class ReportUpdate(BaseModel):
    category: Optional[str] = Field(default=None, min_length=2, max_length=80)
    colour: Optional[str] = Field(default=None, max_length=60)
    brand: Optional[str] = Field(default=None, max_length=80)
    ocr_text: Optional[str] = Field(default=None, max_length=200)
    distinctive_features: Optional[List[str]] = Field(default=None, max_length=20)
    description: Optional[str] = Field(default=None, max_length=2000)
    zone: Optional[str] = Field(default=None, min_length=2, max_length=120)
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    private_details: Optional[Dict[str, Any]] = None


class AgentStep(BaseModel):
    name: str
    description: str
    status: Literal["completed", "running", "waiting", "locked"]


class ReportSubmissionResponse(BaseModel):
    report: ReportResponse
    matches: List[Dict[str, Any]] = Field(default_factory=list)
    agent_timeline: List[AgentStep] = Field(default_factory=list)
    duplicate_warning: Optional[str] = None
