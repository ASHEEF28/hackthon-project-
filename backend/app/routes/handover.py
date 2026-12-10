from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.agents.recovery_coordinator import RecoveryCoordinatorAgent
from app.database import db
from app.schemas.handover import HandoverIssueResponse, HandoverStatusResponse
from app.security import AuthUser, get_current_user
from app.services.qr_service import QRService

router = APIRouter(prefix="/api/handover", tags=["handover"])


def _seconds_remaining(expires_at_str: str) -> int:
    raw = expires_at_str.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    expires_dt = datetime.fromisoformat(raw)
    if expires_dt.tzinfo is None:
        expires_dt = expires_dt.replace(tzinfo=timezone.utc)
    return max(0, int((expires_dt - datetime.now(timezone.utc)).total_seconds()))


@router.post("/{match_id}/issue", response_model=HandoverIssueResponse)
def issue_handover_qr(
    match_id: str,
    user: AuthUser = Depends(get_current_user),
) -> HandoverIssueResponse:
    """Issue or return a signed one-time QR handover pass after ownership verification."""
    match = db.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    lost = db.get_report(match["lost_report_id"])
    found = db.get_report(match["found_report_id"])
    if not lost or not found:
        raise HTTPException(status_code=404, detail="Associated reports not found")

    if user.role != "admin" and lost["user_id"] != user.id:
        raise HTTPException(status_code=403, detail="Not authorized to issue handover QR")

    verification = db.get_verification_by_match(match_id)
    is_verified = (verification and verification.get("passed")) or match["status"] in ("verified", "returned")
    if not is_verified:
        raise HTTPException(
            status_code=400, detail="Ownership verification must pass before issuing QR handover"
        )

    existing = db.get_handover_by_match(match_id)
    if existing and existing.get("token"):
        token = existing["token"]
        return HandoverIssueResponse(
            id=existing["id"],
            match_id=match_id,
            token=token,
            desk=existing["desk"],
            expires_at=existing["expires_at"],
            expires_in_seconds=_seconds_remaining(str(existing["expires_at"])),
            qr_image_url=f"/api/handover/{token}/qr.png",
        )

    coordinator = RecoveryCoordinatorAgent()
    issued = coordinator.issue_handover(match, found)
    token = issued["token"]
    return HandoverIssueResponse(
        id=issued["id"],
        match_id=match_id,
        token=token,
        desk=issued["desk"],
        expires_at=issued["expires_at"],
        expires_in_seconds=issued["expires_in_seconds"],
        qr_image_url=f"/api/handover/{token}/qr.png",
    )


@router.get("/{token}/qr.png")
def get_handover_qr_image(token: str) -> Response:
    """Generate and stream the PNG QR image encoding the signed handover token."""
    qr_service = QRService()
    validation = qr_service.validate_token(token)
    if not validation.get("valid"):
        raise HTTPException(status_code=400, detail=validation.get("reason", "Invalid token"))

    png_bytes = qr_service.generate_qr_png(token)
    return Response(content=png_bytes, media_type="image/png")


@router.get("/{token}", response_model=HandoverStatusResponse)
def get_handover_status(token: str) -> HandoverStatusResponse:
    """Validate and display live handover pass metadata for owner pickup or admin preview."""
    qr_service = QRService()
    validation = qr_service.validate_token(token)
    token_hash = qr_service.hash_token(token)
    handover = db.get_handover_by_hash(token_hash)

    if not handover:
        raise HTTPException(status_code=404, detail="Handover token not found")

    match = db.get_match(handover["match_id"])
    if not match:
        raise HTTPException(status_code=404, detail="Associated match not found")

    found = db.get_report(match["found_report_id"])
    item_summary = None
    if found:
        parts = [found.get("colour"), found.get("brand"), found.get("category")]
        item_summary = " ".join(p for p in parts if p).strip().title()

    return HandoverStatusResponse(
        id=handover["id"],
        match_id=handover["match_id"],
        token=token,
        desk=handover["desk"],
        expires_at=handover["expires_at"],
        expires_in_seconds=_seconds_remaining(str(handover["expires_at"])),
        valid=bool(validation.get("valid")) and handover.get("scanned_at") is None,
        scanned_at=handover.get("scanned_at"),
        match_status=match["status"],
        item_summary=item_summary,
        qr_image_url=f"/api/handover/{token}/qr.png",
    )
