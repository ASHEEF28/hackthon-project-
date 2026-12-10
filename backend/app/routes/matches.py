from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.agents.location_intelligence import LocationIntelligenceAgent
from app.agents.matchmaker_agent import MatchmakerAgent
from app.agents.notification_agent import NotificationAgent
from app.agents.recovery_coordinator import RecoveryCoordinatorAgent
from app.database import db
from app.schemas.matches import (
    LocationIntelligenceSummary,
    MatchDetailResponse,
    MatchSummary,
)
from app.schemas.reports import PublicReportResponse
from app.security import AuthUser, get_current_user, get_optional_user, sanitize_public_report
from app.services.gemini_service import GeminiService
from app.services.matching_service import label_for_score, score_match

router = APIRouter(prefix="/api/matches", tags=["matches"])


@router.get("", response_model=List[MatchSummary])
def list_matches(
    scope: str = Query(default="relevant", pattern="^(relevant|all)$"),
    user: Optional[AuthUser] = Depends(get_optional_user),
) -> List[MatchSummary]:
    """List candidate matches for the user or public demo showcase."""
    if user and user.role == "admin":
        raw_matches = db.list_matches()
    elif user and scope == "relevant":
        raw_matches = db.list_matches(user_id=user.id)
        if not raw_matches:
            raw_matches = db.list_matches()
    else:
        raw_matches = db.list_matches()

    return [
        MatchSummary(
            id=m["id"],
            lost_report_id=m["lost_report_id"],
            found_report_id=m["found_report_id"],
            score=float(m["score"]),
            label=label_for_score(float(m["score"])),
            breakdown=m["breakdown"],
            explanation=m.get("explanation"),
            status=m["status"],
            created_at=m.get("created_at"),
        )
        for m in raw_matches
    ]


@router.get("/{match_id}", response_model=MatchDetailResponse)
def get_match_detail(match_id: str) -> MatchDetailResponse:
    """Return full explainable match breakdown, Google Maps movement intelligence, and agent timeline."""
    match = db.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    lost = db.get_report(match["lost_report_id"])
    found = db.get_report(match["found_report_id"])
    if not lost or not found:
        raise HTTPException(status_code=404, detail="Associated lost or found report missing")

    loc_agent = LocationIntelligenceAgent()
    loc_summary = loc_agent.evaluate(lost, found)

    verification = db.get_verification_by_match(match_id)
    verification_passed = bool(verification and verification.get("passed")) or match["status"] in (
        "verified",
        "returned",
    )
    handover_completed = match["status"] == "returned"
    handover = db.get_handover_by_match(match_id)

    coordinator = RecoveryCoordinatorAgent()
    timeline = coordinator.build_timeline(
        has_match=True,
        verification_passed=verification_passed,
        handover_completed=handover_completed,
    )

    return MatchDetailResponse(
        id=match["id"],
        lost_report_id=match["lost_report_id"],
        found_report_id=match["found_report_id"],
        score=float(match["score"]),
        label=label_for_score(float(match["score"])),
        breakdown=match["breakdown"],
        explanation=match.get("explanation"),
        status=match["status"],
        created_at=match.get("created_at"),
        lost_report=PublicReportResponse(**sanitize_public_report(lost)),
        found_report=PublicReportResponse(**sanitize_public_report(found)),
        location_intelligence=LocationIntelligenceSummary(**loc_summary),
        agent_timeline=timeline,
        verification_passed=verification_passed,
        handover_token=handover.get("token") if handover else None,
    )


@router.post("/run/{report_id}", response_model=List[MatchSummary])
def run_matching_for_report(
    report_id: str,
    user: AuthUser = Depends(get_current_user),
) -> List[MatchSummary]:
    report = db.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if user.role != "admin" and report["user_id"] != user.id:
        raise HTTPException(status_code=403, detail="Not authorized to run matching for this report")

    matchmaker = MatchmakerAgent()
    notifier = NotificationAgent()
    matches = matchmaker.find_and_record_matches(report)
    for m in matches:
        lost = db.get_report(m["lost_report_id"])
        found = db.get_report(m["found_report_id"])
        if lost and found:
            notifier.notify_match_found(m, lost, found)

    return [
        MatchSummary(
            id=m["id"],
            lost_report_id=m["lost_report_id"],
            found_report_id=m["found_report_id"],
            score=float(m["score"]),
            label=label_for_score(float(m["score"])),
            breakdown=m["breakdown"],
            explanation=m.get("explanation"),
            status=m["status"],
            created_at=m.get("created_at"),
        )
        for m in matches
    ]


@router.post("/claim/{found_report_id}", response_model=MatchSummary)
def initiate_claim_for_found_item(
    found_report_id: str,
    user: AuthUser = Depends(get_current_user),
) -> MatchSummary:
    """Create or retrieve a claim match so a user can verify ownership of any found item on the board."""
    found = db.get_report(found_report_id)
    if not found or found.get("type") != "found":
        raise HTTPException(status_code=404, detail="Found report not found")

    # Check if user already has a matching lost report paired with this found item
    user_lost_reports = db.list_reports(report_type="lost", user_id=user.id)
    for lost_rep in user_lost_reports:
        existing_pair = db.find_match_pair(lost_rep["id"], found_report_id)
        if existing_pair:
            return MatchSummary(
                id=existing_pair["id"],
                lost_report_id=existing_pair["lost_report_id"],
                found_report_id=existing_pair["found_report_id"],
                score=float(existing_pair["score"]),
                label=label_for_score(float(existing_pair["score"])),
                breakdown=existing_pair["breakdown"],
                explanation=existing_pair.get("explanation"),
                status=existing_pair["status"],
                created_at=existing_pair.get("created_at"),
            )

    # Create a claimant lost-item record linked to this user so Ownership Guardian can verify them
    lost_stub = db.create_report(
        {
            "user_id": user.id,
            "type": "lost",
            "category": found["category"],
            "colour": found.get("colour"),
            "brand": found.get("brand"),
            "ocr_text": found.get("ocr_text"),
            "distinctive_features": found.get("distinctive_features") or [],
            "description": f"Claim submitted by {user.name} for {found.get('category')} found near {found.get('zone')}.",
            "image_url": None,
            "zone": found["zone"],
            "lat": found.get("lat"),
            "lng": found.get("lng"),
            "event_time": found["event_time"],
            "private_details": {},
            "status": "matched",
            "gemini_analysis": {},
        }
    )

    scored = score_match(lost_stub, found)
    explanation = GeminiService().explain_match(lost_stub, found, scored["breakdown"])
    match_record = db.create_match(
        {
            "lost_report_id": lost_stub["id"],
            "found_report_id": found["id"],
            "score": scored["score"],
            "breakdown": scored["breakdown"],
            "explanation": explanation,
            "status": "pending",
        }
    )
    db.update_report_status(found["id"], "matched")

    return MatchSummary(
        id=match_record["id"],
        lost_report_id=match_record["lost_report_id"],
        found_report_id=match_record["found_report_id"],
        score=float(match_record["score"]),
        label=label_for_score(float(match_record["score"])),
        breakdown=match_record["breakdown"],
        explanation=match_record.get("explanation"),
        status=match_record["status"],
        created_at=match_record.get("created_at"),
    )


class MatchNoteCreate(BaseModel):
    message: str = Field(..., min_length=2, max_length=500)


def _authorize_match_participant(match_id: str, user: AuthUser):
    match = db.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    lost = db.get_report(match["lost_report_id"])
    found = db.get_report(match["found_report_id"])
    is_owner = lost and lost["user_id"] == user.id
    is_finder = found and found["user_id"] == user.id
    if user.role != "admin" and not is_owner and not is_finder:
        raise HTTPException(status_code=403, detail="Only match participants or admin can view pickup notes")
    role_label = "Security Admin" if user.role == "admin" else ("Owner" if is_owner else "Finder")
    return match, role_label


@router.get("/{match_id}/notes", response_model=List[Dict[str, Any]])
def list_pickup_notes(
    match_id: str,
    user: AuthUser = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """Anonymous pickup coordination messages between verified owner, finder, and security admin."""
    _authorize_match_participant(match_id, user)
    return db.list_match_notes(match_id)


@router.post("/{match_id}/notes", response_model=Dict[str, Any], status_code=201)
def add_pickup_note(
    match_id: str,
    payload: MatchNoteCreate,
    user: AuthUser = Depends(get_current_user),
) -> Dict[str, Any]:
    """Post an anonymous pickup coordination note without revealing personal contact details."""
    _, role_label = _authorize_match_participant(match_id, user)
    note = db.add_match_note(
        {
            "match_id": match_id,
            "author_id": user.id,
            "author_role": role_label,
            "message": payload.message.strip(),
        }
    )
    return {k: v for k, v in note.items() if k != "author_id"}
