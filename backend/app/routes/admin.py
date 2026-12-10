from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException

from app.agents.recovery_coordinator import RecoveryCoordinatorAgent
from app.config import settings
from app.database import db
from app.schemas.handover import AdminScanRequest, AdminScanResponse
from app.security import AuthUser, require_admin, sanitize_public_report

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/overview")
def get_admin_overview(admin: AuthUser = Depends(require_admin)) -> Dict[str, Any]:
    """Return campus-wide recovery telemetry, sanitized reports, enriched matches, and handovers for admins."""
    raw_reports = db.list_reports()
    report_by_id = {r["id"]: r for r in raw_reports}
    reports = [sanitize_public_report(r) for r in raw_reports]
    raw_matches = db.list_matches()
    handovers = db.list_handovers()

    enriched_matches = []
    for m in raw_matches:
        lost = report_by_id.get(m["lost_report_id"], {})
        found = report_by_id.get(m["found_report_id"], {})
        title_parts = [
            found.get("colour") or lost.get("colour"),
            found.get("brand") or lost.get("brand"),
            found.get("category") or lost.get("category"),
        ]
        item_title = " ".join(p for p in title_parts if p).strip().title() or "Matched Item"
        enriched_matches.append(
            {
                **m,
                "item_title": item_title,
                "lost_zone": lost.get("zone", "Unknown"),
                "found_zone": found.get("zone", "Unknown"),
            }
        )

    avg_score = (
        round(sum(float(m.get("score", 0)) for m in raw_matches) / len(raw_matches), 1)
        if raw_matches
        else 0.0
    )
    stats = {
        "total_reports": len(reports),
        "open_reports": sum(1 for r in reports if r.get("status") == "open"),
        "matched_count": sum(1 for m in raw_matches if m.get("status") == "pending"),
        "verified_count": sum(1 for m in raw_matches if m.get("status") == "verified"),
        "returned_count": sum(1 for m in raw_matches if m.get("status") == "returned"),
        "avg_match_score": avg_score,
        "admin_name": admin.name,
    }

    return {
        "stats": stats,
        "reports": reports,
        "matches": enriched_matches,
        "handovers": handovers,
    }


@router.post("/scan", response_model=AdminScanResponse)
def scan_handover_qr(
    payload: AdminScanRequest,
    admin: AuthUser = Depends(require_admin),
) -> AdminScanResponse:
    """Verify one-time signed QR token at pickup desk and mark item Returned."""
    coordinator = RecoveryCoordinatorAgent()
    try:
        result = coordinator.complete_handover(payload.token.strip(), admin_id=admin.id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    handover = result["handover"]
    return AdminScanResponse(
        success=True,
        message="Handover verified. Match and reports marked as Returned.",
        match_id=result["match_id"],
        status=result["status"],
        desk=handover["desk"],
        scanned_at=handover["scanned_at"],
    )


@router.post("/reset-demo")
def reset_demo_state(admin: AuthUser = Depends(require_admin)) -> Dict[str, Any]:
    """Reset local demo SQLite state back to clean seeded records (admin dev helper)."""
    if settings.APP_ENV.lower() == "production":
        raise HTTPException(status_code=403, detail="Demo reset disabled in production")
    db.reset()
    return {
        "reset": True,
        "message": "Demo database restored to initial seed state.",
        "reset_by": admin.email,
    }


@router.post("/clear-demo")
def clear_demo_items(admin: AuthUser = Depends(require_admin)) -> Dict[str, Any]:
    """Clear all reports/matches so only fresh user-submitted items remain."""
    if settings.APP_ENV.lower() == "production":
        raise HTTPException(status_code=403, detail="Clear demo disabled in production")
    db.clear_all_reports()
    return {
        "cleared": True,
        "message": "All reports and matches cleared. Workspace is ready for fresh live submissions.",
        "cleared_by": admin.email,
    }
