import hashlib
import hmac
import secrets
from typing import Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.database import db
from app.i18n import t
from app.security import AuthUser, create_access_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return f"{salt}:{digest}"


def _verify_password(password: str, stored_hash: str) -> bool:
    if ":" not in (stored_hash or ""):
        return False
    salt, expected = stored_hash.split(":", 1)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return hmac.compare_digest(actual, expected)


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=3, max_length=200)
    password: str = Field(..., min_length=6, max_length=128)


class PasswordLoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=200)
    password: str = Field(..., min_length=1, max_length=128)


class DemoLoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=200)
    name: Optional[str] = Field(default=None, max_length=120)


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    user: AuthUser


def _issue_login_response(profile: dict) -> LoginResponse:
    token = create_access_token(
        user_id=str(profile["id"]),
        email=str(profile["email"]),
        name=str(profile["name"]),
        role=str(profile.get("role", "user")),
    )
    return LoginResponse(
        access_token=token,
        user=AuthUser(
            id=str(profile["id"]),
            email=str(profile["email"]),
            name=str(profile["name"]),
            role=str(profile.get("role", "user")),
        ),
    )


@router.post("/register", response_model=LoginResponse, status_code=201)
def register_account(payload: RegisterRequest) -> LoginResponse:
    """Create a real user account with salted PBKDF2 password hashing."""
    email = payload.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=400, detail=t("auth.invalid_email"))

    existing = db.get_profile_by_email(email)
    if existing:
        raise HTTPException(status_code=409, detail=t("auth.email_taken"))

    profile = db.upsert_profile(
        {
            "id": str(uuid4()),
            "name": payload.name.strip(),
            "email": email,
            "role": "user",
            "password_hash": _hash_password(payload.password),
        }
    )
    return _issue_login_response(profile)


@router.post("/login", response_model=LoginResponse)
def login_with_password(payload: PasswordLoginRequest) -> LoginResponse:
    """Authenticate an existing account with email and password."""
    email = payload.email.strip().lower()
    profile = db.get_profile_by_email(email)
    if not profile or not profile.get("password_hash"):
        raise HTTPException(status_code=401, detail=t("auth.invalid_credentials"))

    if not _verify_password(payload.password, str(profile["password_hash"])):
        raise HTTPException(status_code=401, detail=t("auth.invalid_credentials"))

    return _issue_login_response(profile)


@router.post("/demo-login", response_model=LoginResponse)
def demo_login(payload: DemoLoginRequest) -> LoginResponse:
    """Authenticate a seeded demo persona in non-production environments."""
    if settings.APP_ENV.lower() == "production":
        raise HTTPException(
            status_code=403,
            detail=t("auth.demo_login_disabled"),
        )
    email = payload.email.strip().lower()
    profile = db.get_profile_by_email(email)

    if not profile:
        display_name = (payload.name or email.split("@")[0]).strip() or "KhojAI User"
        profile = db.upsert_profile(
            {
                "id": str(uuid4()),
                "name": display_name,
                "email": email,
                "role": "user",
            }
        )

    return _issue_login_response(profile)


@router.get("/me", response_model=AuthUser)
def get_me(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    if not user:
        raise HTTPException(status_code=401, detail=t("auth.not_authenticated"))
    return user
