import json
import os
import secrets
import tempfile
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_ANON_KEY: str = ""

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    GOOGLE_MAPS_API_KEY: str = ""
    MAPTILER_API_KEY: str = ""

    JWT_SECRET: str = ""
    QR_SECRET: str = ""
    FRONTEND_URL: str = "http://localhost:3000"
    APP_ENV: str = "development"
    STORAGE_DIR: str = "uploads"
    SQLITE_DB_PATH: str = "khojai_demo.db"

    _persisted_jwt_secret: str = ""
    _persisted_qr_secret: str = ""
    _active_gemini_model: str = ""

    def model_post_init(self, __context: object) -> None:
        """Use writable temp paths on Vercel serverless where the app directory is read-only."""
        if os.environ.get("VERCEL"):
            tmp_root = Path(tempfile.gettempdir())
            if self.STORAGE_DIR == "uploads":
                object.__setattr__(self, "STORAGE_DIR", str(tmp_root / "khojai_uploads"))
            if self.SQLITE_DB_PATH == "khojai_demo.db":
                object.__setattr__(self, "SQLITE_DB_PATH", str(tmp_root / "khojai_demo.db"))

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.SUPABASE_URL.strip() and self.SUPABASE_SERVICE_ROLE_KEY.strip())

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.GEMINI_API_KEY.strip())

    @property
    def masked_gemini_key(self) -> str:
        key = self.GEMINI_API_KEY.strip()
        if not key:
            return ""
        if len(key) <= 8:
            return "****"
        return f"{key[:4]}...{key[-4:]}"

    @property
    def is_maps_configured(self) -> bool:
        return bool(self.GOOGLE_MAPS_API_KEY.strip() or self.MAPTILER_API_KEY.strip())

    def _load_persisted_dev_secret(self, key: str) -> str:
        """Load persisted dev-only secrets across local server restarts (never used in pytest or prod)."""
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return secrets.token_hex(32)
        secrets_file = (
            Path(tempfile.gettempdir()) / ".dev_secrets.json"
            if os.environ.get("VERCEL")
            else Path(".dev_secrets.json")
        )
        data: dict = {}
        if secrets_file.exists():
            try:
                data = json.loads(secrets_file.read_text(encoding="utf-8"))
            except Exception:
                data = {}
        if data.get(key):
            return str(data[key])
        generated = secrets.token_hex(32)
        data[key] = generated
        try:
            secrets_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError:
            pass
        return generated

    @property
    def effective_jwt_secret(self) -> str:
        if self.JWT_SECRET.strip():
            return self.JWT_SECRET.strip()
        if self.APP_ENV.lower() == "production":
            raise RuntimeError("JWT_SECRET must be set in production")
        if not self._persisted_jwt_secret:
            object.__setattr__(
                self, "_persisted_jwt_secret", self._load_persisted_dev_secret("JWT_SECRET")
            )
        return self._persisted_jwt_secret

    @property
    def effective_qr_secret(self) -> str:
        if self.QR_SECRET.strip():
            return self.QR_SECRET.strip()
        if self.APP_ENV.lower() == "production":
            raise RuntimeError("QR_SECRET must be set in production")
        if not self._persisted_qr_secret:
            object.__setattr__(
                self, "_persisted_qr_secret", self._load_persisted_dev_secret("QR_SECRET")
            )
        return self._persisted_qr_secret

    def set_runtime_gemini_key(self, api_key: str, active_model: str = "", persist_env: bool = False) -> None:
        cleaned = api_key.strip()
        object.__setattr__(self, "GEMINI_API_KEY", cleaned)
        os.environ["GEMINI_API_KEY"] = cleaned
        if active_model:
            object.__setattr__(self, "_active_gemini_model", active_model)
        if persist_env and self.APP_ENV.lower() != "production":
            self._write_env_var("GEMINI_API_KEY", cleaned)

    def _write_env_var(self, key: str, value: str) -> None:
        if os.environ.get("VERCEL"):
            return
        env_path = Path(".env")
        lines: list[str] = []
        if env_path.exists():
            lines = env_path.read_text(encoding="utf-8").splitlines()
        updated = False
        new_lines: list[str] = []
        for line in lines:
            if line.strip().startswith(f"{key}="):
                new_lines.append(f"{key}={value}")
                updated = True
            else:
                new_lines.append(line)
        if not updated:
            new_lines.append(f"{key}={value}")
        try:
            env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        except OSError:
            pass


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
