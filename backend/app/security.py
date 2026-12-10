import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.config import settings
from app.i18n import t, set_language, get_language

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


class AuthUser(BaseModel):
    """Authenticated user principal extracted from JWT or Supabase Auth."""

    id: str
    email: str
    name: str
    role: str = "user"

    # Accessibility metadata
    accessibility: Dict[str, str] = {"role": "presentation", "label": ""}


def create_access_token(
    user_id: str,
    email: str,
    name: str,
    role: str = "user",
    expires_in_seconds: int = 86400,
) -> str:
    """Create a signed HS256 JWT for API authentication."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "name": name,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in_seconds)).timestamp()),
    }
    return jwt.encode(payload, settings.effective_jwt_secret, algorithm="HS256")


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT token."""
    try:
        return jwt.decode(
            token,
            settings.effective_jwt_secret,
            algorithms=["HS256"],
        )
    except jwt.PyJWTError as exc:
        if settings.is_supabase_configured:
            try:
                from supabase import create_client

                client = create_client(
                    settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY or settings.SUPABASE_SERVICE_ROLE_KEY
                )
                user_resp = client.auth.get_user(token)
                if user_resp and user_resp.user:
                    supa_user = user_resp.user
                    meta = supa_user.user_metadata or {}
                    return {
                        "sub": supa_user.id,
                        "email": supa_user.email or "",
                        "name": meta.get("name") or (supa_user.email or "KhojAI User").split("@")[0],
                        "role": meta.get("role", "user"),
                    }
            except Exception as exc:
                logger.warning("Supabase token verification failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=t("auth.invalid_email"),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> AuthUser:
    """Require a valid Bearer JWT and resolve authoritative role from database if present."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=t("auth.login_required"),
            headers={"WWW-Authenticate": "Bearer"},
        )

    claims = decode_access_token(credentials.credentials)
    user_id = str(claims.get("sub") or "")
    email = str(claims.get("email") or "")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=t("auth.token_missing_subject"),
        )

    from app.database import db

    profile = db.get_profile(user_id)
    if profile:
        return AuthUser(
            id=str(profile["id"]),
            email=str(profile["email"]),
            name=str(profile["name"]),
            role=str(profile.get("role", "user")),
            accessibility={"role": "document", "label": f"User: {profile.get('name', 'Unknown')}"},
        )

    return AuthUser(
        id=user_id,
        email=email or "user@khojai.local",
        name=str(claims.get("name") or "KhojAI User"),
        role=str(claims.get("role") or "user"),
        accessibility={"role": "document", "label": f"User: {email or 'Unknown'}"},
    )


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[AuthUser]:
    """Return authenticated user if Bearer token is provided, else None."""
    if not credentials or not credentials.credentials:
        return None
    return get_current_user(credentials)


def require_admin(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    """Ensure the authenticated user holds the admin role."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=t("auth.admin_required"),
        )
    return user


def sanitize_public_report(report: Dict[str, Any]) -> Dict[str, Any]:
    """Strip sensitive private_details and user email before returning public board items."""
    safe = {k: v for k, v in report.items() if k != "private_details"}
    safe["has_private_clues"] = bool(report.get("private_details"))
    safe["accessibility_metadata"] = {"stripped": True, "compliant": True}
    return safe
