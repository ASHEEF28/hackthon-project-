from typing import Any

from app.config import settings
from app.db.sqlite_store import SQLiteStore
from app.db.supabase_store import SupabaseStore


def _build_store() -> Any:
    if settings.is_supabase_configured:
        return SupabaseStore()
    return SQLiteStore()


db = _build_store()

__all__ = ["SQLiteStore", "SupabaseStore", "db"]
