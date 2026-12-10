from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class HandoverIssueResponse(BaseModel):
    id: str
    match_id: str
    token: str
    desk: str
    expires_at: datetime
    expires_in_seconds: int
    qr_image_url: str


class HandoverStatusResponse(BaseModel):
    id: str
    match_id: str
    token: str
    desk: str
    expires_at: datetime
    expires_in_seconds: int
    valid: bool
    scanned_at: Optional[datetime] = None
    match_status: str
    item_summary: Optional[str] = None
    qr_image_url: str


class AdminScanRequest(BaseModel):
    token: str = Field(..., min_length=10, max_length=500)


class AdminScanResponse(BaseModel):
    success: bool
    message: str
    match_id: str
    status: str
    desk: str
    scanned_at: datetime
