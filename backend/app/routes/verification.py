from fastapi import APIRouter, Depends, HTTPException

from app.agents.notification_agent import NotificationAgent
from app.agents.ownership_guardian import OwnershipGuardianAgent
from app.agents.recovery_coordinator import RecoveryCoordinatorAgent
from app.database import db
from app.schemas.verification import (
    VerificationQuestionPublic,
    VerificationResultResponse,
    VerificationStartResponse,
    VerificationSubmitRequest,
)
from app.security import AuthUser, get_current_user

router = APIRouter(prefix="/api/verification", tags=["verification"])


def _ensure_questions(match_id: str):
    match = db.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    existing = db.get_verification_by_match(match_id)
    if existing and existing.get("questions"):
        return match, existing

    lost = db.get_report(match["lost_report_id"])
    found = db.get_report(match["found_report_id"])
    if not lost or not found:
        raise HTTPException(status_code=404, detail="Associated reports not found")

    guardian = OwnershipGuardianAgent()
    questions = guardian.generate_questions(found_report=found, lost_report=lost)
    record = db.upsert_verification(
        match_id,
        {
            "questions": questions,
            "answers": [],
            "score": 0,
            "passed": False,
            "attempts": 0,
        },
    )
    return match, record


@router.get("/{match_id}", response_model=VerificationStartResponse)
def get_verification_quiz(
    match_id: str,
    user: AuthUser = Depends(get_current_user),
) -> VerificationStartResponse:
    """Return 3 Ownership Guardian questions without exposing expected answers."""
    match, verification = _ensure_questions(match_id)
    lost = db.get_report(match["lost_report_id"])
    if user.role != "admin" and lost and lost["user_id"] != user.id:
        raise HTTPException(status_code=403, detail="Only the item claimant or admin can access verification")

    public_questions = [
        VerificationQuestionPublic(
            index=idx,
            question=q["question"],
            hint="Answer based on private details not visible on the public board.",
        )
        for idx, q in enumerate(verification["questions"])
    ]
    handover = db.get_handover_by_match(match_id)
    return VerificationStartResponse(
        match_id=match_id,
        questions=public_questions,
        attempts=int(verification.get("attempts", 0)),
        passed=bool(verification.get("passed", False)),
        score=int(verification.get("score", 0)),
        required_score=min(OwnershipGuardianAgent.REQUIRED_CORRECT, len(public_questions)),
        handover_token=handover.get("token") if handover else None,
    )


@router.post("/{match_id}/submit", response_model=VerificationResultResponse)
def submit_verification_answers(
    match_id: str,
    payload: VerificationSubmitRequest,
    user: AuthUser = Depends(get_current_user),
) -> VerificationResultResponse:
    """Evaluate ownership answers (pass if >= 2/3) and unlock signed QR handover."""
    match, verification = _ensure_questions(match_id)
    lost = db.get_report(match["lost_report_id"])
    found = db.get_report(match["found_report_id"])
    if not lost or not found:
        raise HTTPException(status_code=404, detail="Associated reports not found")
    if user.role != "admin" and lost["user_id"] != user.id:
        raise HTTPException(status_code=403, detail="Only the item claimant or admin can submit verification")

    attempts = int(verification.get("attempts", 0))
    if attempts >= 5 and not verification.get("passed"):
        raise HTTPException(
            status_code=429, detail="Maximum verification attempts reached; contact Security Admin"
        )

    guardian = OwnershipGuardianAgent()
    answers_list = [{"index": a.index, "answer": a.answer} for a in payload.answers]
    eval_result = guardian.evaluate_answers(verification["questions"], answers_list)

    new_attempts = attempts + 1
    db.upsert_verification(
        match_id,
        {
            "questions": verification["questions"],
            "answers": answers_list,
            "score": eval_result["score"],
            "passed": eval_result["passed"],
            "attempts": new_attempts,
        },
    )

    handover_token = None
    pickup_desk = None

    if eval_result["passed"]:
        db.update_match_status(match_id, "verified")
        db.update_report_status(lost["id"], "verified")
        db.update_report_status(found["id"], "verified")

        existing_handover = db.get_handover_by_match(match_id)
        if existing_handover and existing_handover.get("token"):
            handover_token = existing_handover["token"]
            pickup_desk = existing_handover["desk"]
        else:
            coordinator = RecoveryCoordinatorAgent()
            issued = coordinator.issue_handover(match, found)
            handover_token = issued["token"]
            pickup_desk = issued["desk"]

        notifier = NotificationAgent()
        notifier.notify_verified(match, lost, pickup_desk or "Library Security Desk")

    return VerificationResultResponse(
        match_id=match_id,
        score=eval_result["score"],
        total=eval_result["total"],
        passed=eval_result["passed"],
        attempts=new_attempts,
        feedback=eval_result["feedback"],
        handover_token=handover_token,
        pickup_desk=pickup_desk,
    )
