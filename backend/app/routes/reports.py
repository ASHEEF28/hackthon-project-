from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.agents.intake_agent import IntakeAgent
from app.agents.matchmaker_agent import MatchmakerAgent
from app.agents.notification_agent import NotificationAgent
from app.agents.recovery_coordinator import RecoveryCoordinatorAgent
from app.agents.vision_detective import VisionDetectiveAgent
from app.database import db
from app.schemas.reports import (
    PublicReportResponse,
    ReportCreate,
    ReportResponse,
    ReportSubmissionResponse,
    ReportUpdate,
)
from app.security import AuthUser, get_current_user, get_optional_user, sanitize_public_report

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/public", response_model=List[PublicReportResponse])
def list_public_reports(
    report_type: Optional[str] = Query(default=None, pattern="^(lost|found)$"),
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
) -> List[PublicReportResponse]:
    """Return public lost/found board items with private_details strictly stripped."""
    items = db.list_reports(report_type=report_type, category=category)
    results: List[PublicReportResponse] = []
    search = (q or "").strip().lower()

    for item in items:
        if search:
            haystack = " ".join(
                [
                    str(item.get("category") or ""),
                    str(item.get("colour") or ""),
                    str(item.get("brand") or ""),
                    str(item.get("ocr_text") or ""),
                    str(item.get("description") or ""),
                    str(item.get("zone") or ""),
                    " ".join(item.get("distinctive_features") or []),
                ]
            ).lower()
            if search not in haystack:
                continue
        safe = sanitize_public_report(item)
        safe["matched_match_id"] = db.get_match_for_report(item["id"])
        results.append(PublicReportResponse(**safe))

    return results


@router.get("/mine", response_model=List[ReportResponse])
def list_my_reports(user: AuthUser = Depends(get_current_user)) -> List[ReportResponse]:
    """Return all reports submitted by the authenticated user."""
    items = db.list_reports(user_id=user.id)
    out: List[ReportResponse] = []
    for item in items:
        item["matched_match_id"] = db.get_match_for_report(item["id"])
        out.append(ReportResponse(**item))
    return out


@router.get("/{report_id}", response_model=Dict[str, Any])
def get_report_detail(
    report_id: str,
    user: Optional[AuthUser] = Depends(get_optional_user),
) -> Dict[str, Any]:
    report = db.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    match_id = db.get_match_for_report(report_id)
    if user and (user.role == "admin" or user.id == report["user_id"]):
        report["matched_match_id"] = match_id
        return ReportResponse(**report).model_dump()
    safe = sanitize_public_report(report)
    safe["matched_match_id"] = match_id
    return PublicReportResponse(**safe).model_dump()


@router.patch("/{report_id}", response_model=ReportResponse)
def update_my_report(
    report_id: str,
    payload: ReportUpdate,
    user: AuthUser = Depends(get_current_user),
) -> ReportResponse:
    """Allow report owner or admin to edit report metadata and re-run matching."""
    report = db.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if user.role != "admin" and report["user_id"] != user.id:
        raise HTTPException(status_code=403, detail="Not authorized to edit this report")

    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    if "category" in updates:
        updates["category"] = updates["category"].strip().lower()
    if "zone" in updates:
        updates["zone"] = updates["zone"].strip()

    updated = db.update_report_fields(report_id, updates) or report
    if updated.get("status") in ("open", "matched"):
        MatchmakerAgent().find_and_record_matches(updated)
    updated["matched_match_id"] = db.get_match_for_report(report_id)
    return ReportResponse(**updated)


@router.delete("/{report_id}")
def delete_my_report(
    report_id: str,
    user: AuthUser = Depends(get_current_user),
) -> Dict[str, Any]:
    """Allow report owner or admin to delete/withdraw a report."""
    report = db.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if user.role != "admin" and report["user_id"] != user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this report")
    db.delete_report(report_id)
    return {"deleted": True, "id": report_id}


@router.post("", response_model=ReportSubmissionResponse, status_code=201)
def create_report(
    payload: ReportCreate,
    user: AuthUser = Depends(get_current_user),
) -> ReportSubmissionResponse:
    """Create a lost or found report and run the KhojAI multi-agent matching pipeline."""
    intake = IntakeAgent()
    vision = VisionDetectiveAgent()
    matchmaker = MatchmakerAgent()
    notifier = NotificationAgent()
    coordinator = RecoveryCoordinatorAgent()

    structured = intake.process(payload, user_id=user.id)
    enriched = vision.enrich_report(structured)
    similar = db.find_similar_recent_report(
        user_id=user.id,
        report_type=enriched["type"],
        category=enriched["category"],
        zone=enriched["zone"],
    )
    duplicate_warning = (
        f"Note: You already have an active {similar['type']} {similar['category']} report near {similar['zone']}."
        if similar
        else None
    )
    created_report = db.create_report(enriched)

    matches = matchmaker.find_and_record_matches(created_report)
    for match in matches:
        lost = db.get_report(match["lost_report_id"])
        found = db.get_report(match["found_report_id"])
        if lost and found:
            notifier.notify_match_found(match, lost, found)

    timeline = coordinator.build_timeline(
        has_match=len(matches) > 0,
        verification_passed=False,
        handover_completed=False,
    )

    created_dict = dict(created_report)
    created_dict["matched_match_id"] = matches[0]["id"] if matches else None

    return ReportSubmissionResponse(
        report=ReportResponse(**created_dict),
        matches=matches,
        agent_timeline=timeline,
        duplicate_warning=duplicate_warning,
    )
