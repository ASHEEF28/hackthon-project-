import os
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.config import settings
from app.database import db
from app.security import AuthUser, require_admin, sanitize_public_report
from app.services.gemini_service import GeminiService

router = APIRouter(prefix="/api/ai", tags=["ai"])


class GeminiConfigureRequest(BaseModel):
    api_key: str = Field(..., min_length=12, max_length=200)
    persist_to_env: bool = True


class DetectiveChatRequest(BaseModel):
    message: str = Field(..., min_length=2, max_length=1000)


class SuggestCluesRequest(BaseModel):
    category: str = Field(..., min_length=2, max_length=80)
    description: str = Field(default="", max_length=1000)


@router.get("/status")
def get_ai_status() -> Dict[str, Any]:
    """Return live Gemini configuration status without exposing any secret key."""
    return {
        "gemini_configured": settings.is_gemini_configured,
        "masked_key": settings.masked_gemini_key,
        "active_model": settings._active_gemini_model or settings.GEMINI_MODEL,
        "embedding_model": settings.GEMINI_EMBEDDING_MODEL,
        "can_configure_in_ui": settings.APP_ENV.lower() != "production",
        "capabilities": [
            "Multimodal Vision Detective",
            "Gemini Match Explanations",
            "Semantic Embeddings Search",
            "Semantic Ownership Verification",
            "KhojAI Detective Copilot",
        ],
    }


@router.post("/verify")
def verify_configured_gemini(admin: AuthUser = Depends(require_admin)) -> Dict[str, Any]:
    """Ping the live Google Gemini API using the currently configured server key."""
    service = GeminiService()
    result = service.verify_connection()
    return {
        **result,
        "masked_key": settings.masked_gemini_key,
        "verified_by": admin.email,
    }


@router.post("/configure")
def configure_gemini_key(
    payload: GeminiConfigureRequest,
    admin: AuthUser = Depends(require_admin),
) -> Dict[str, Any]:
    """Verify and activate a real GEMINI_API_KEY in development mode (admin only)."""
    if settings.APP_ENV.lower() == "production":
        raise HTTPException(
            status_code=403,
            detail="Runtime API key updates are disabled in production; configure GEMINI_API_KEY via environment.",
        )

    service = GeminiService()
    verification = service.verify_connection(api_key_override=payload.api_key.strip())
    if not verification.get("connected"):
        raise HTTPException(
            status_code=400,
            detail=f"Gemini API key verification failed: {verification.get('error')}",
        )

    settings.set_runtime_gemini_key(
        api_key=payload.api_key.strip(),
        active_model=str(verification.get("model") or settings.GEMINI_MODEL),
        persist_env=payload.persist_to_env,
    )

    return {
        "connected": True,
        "model": verification.get("model"),
        "latency_ms": verification.get("latency_ms"),
        "masked_key": settings.masked_gemini_key,
        "persisted_to_env": payload.persist_to_env and not bool(os.environ.get("VERCEL")),
        "configured_by": admin.email,
    }


@router.post("/chat")
def detective_chat(payload: DetectiveChatRequest) -> Dict[str, Any]:
    """Interactive KhojAI Detective Copilot grounded strictly in sanitized public data."""
    public_reports = [sanitize_public_report(r) for r in db.list_reports()]
    matches = db.list_matches()
    service = GeminiService()
    return service.detective_chat(
        message=payload.message.strip(),
        public_reports=public_reports,
        matches=matches,
    )


@router.get("/semantic-search")
def semantic_search(
    q: str = Query(..., min_length=1, max_length=200),
) -> List[Dict[str, Any]]:
    """Search public reports semantically using Gemini embeddings or keyword fallback."""
    public_reports = [sanitize_public_report(r) for r in db.list_reports()]
    service = GeminiService()
    return service.semantic_search_reports(q, public_reports)


@router.post("/suggest-clues")
def suggest_private_clues(payload: SuggestCluesRequest) -> Dict[str, Any]:
    """Generate smart private verification clue suggestions for a lost/found report."""
    service = GeminiService()
    return service.suggest_private_clues(
        category=payload.category,
        description=payload.description,
    )
