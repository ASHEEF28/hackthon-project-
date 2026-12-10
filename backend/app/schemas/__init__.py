"""Pydantic schemas for KhojAI API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class AuthUser(BaseModel):
    """Authenticated user principal extracted from JWT or Supabase Auth."""
    id: str
    email: str
    name: str
    role: str = "user"


class RegisterRequest(BaseModel):
    """Request model for user registration."""
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=3, max_length=200)
    password: str = Field(..., min_length=6, max_length=128)


class PasswordLoginRequest(BaseModel):
    """Request model for password-based login."""
    email: str = Field(..., min_length=3, max_length=200)
    password: str = Field(..., min_length=1, max_length=128)


class DemoLoginRequest(BaseModel):
    """Request model for demo login (non-production only)."""
    email: str = Field(..., min_length=3, max_length=200)
    name: Optional[str] = Field(default=None, max_length=120)


class LoginResponse(BaseModel):
    """Response model for login/registration."""
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    user: AuthUser


class ReportItem(BaseModel):
    """Core report item structure for lost/found items."""
    id: str
    category: str
    colour: str
    brand: str
    ocr_text: Optional[str] = None
    description: str
    distinctive_features: List[str] = Field(default_factory=list)
    image_url: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    event_time: Optional[datetime] = None
    zone: Optional[str] = None


class PickupDesk(BaseModel):
    """Pickup desk information."""
    name: str
    lat: float
    lng: float
    label: str
    zone: str


class MovementAnalysis(BaseModel):
    """Result of movement analysis between lost and found items."""
    lost_zone: str
    found_zone: str
    distance_m: float
    time_gap_minutes: int
    plausibility: str  # "Low" | "Moderate" | "High"
    pickup_desk: PickupDesk
    lost_point: Dict[str, Any]
    found_point: Dict[str, Any]


class VerificationQuestion(BaseModel):
    """Single verification question."""
    index: int
    question: str
    expected_answer: str


class VerificationQuiz(BaseModel):
    """Verification quiz with multiple questions."""
    questions: List[VerificationQuestion]


class PlausibilityCheck(BaseModel):
    """Plausibility check result for movement analysis."""
    plausibility: str
    distance_m: int
    time_gap_minutes: int


class HealthCheck(BaseModel):
    """Health check response."""
    status: str
    service: str
    supabase_configured: bool
    gemini_configured: bool
    maps_configured: bool


class AdminOverview(BaseModel):
    """Admin overview response."""
    matches: List[Dict[str, Any]]
    total: int
