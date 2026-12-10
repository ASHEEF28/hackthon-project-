from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.config import settings


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SupabaseStore:
    """Production repository backed by Supabase Postgres."""

    def __init__(self) -> None:
        from supabase import create_client

        self.client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
        self._vision_cache: Dict[str, Dict[str, Any]] = {}
        self._match_notes: Dict[str, List[Dict[str, Any]]] = {}

    def reset(self) -> None:
        self._vision_cache.clear()
        self._match_notes.clear()

    def get_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        resp = self.client.table("profiles").select("*").eq("id", user_id).limit(1).execute()
        return resp.data[0] if resp.data else None

    def get_profile_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        resp = self.client.table("profiles").select("*").eq("email", email).limit(1).execute()
        return resp.data[0] if resp.data else None

    def upsert_profile(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        safe_profile = {k: v for k, v in profile.items() if k != "password_hash"}
        resp = self.client.table("profiles").upsert(safe_profile).execute()
        return resp.data[0]

    def create_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        resp = self.client.table("reports").insert(data).execute()
        return resp.data[0]

    def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        resp = self.client.table("reports").select("*").eq("id", report_id).limit(1).execute()
        return resp.data[0] if resp.data else None

    def list_reports(
        self,
        report_type: Optional[str] = None,
        status: Optional[str] = None,
        user_id: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = self.client.table("reports").select("*")
        if report_type:
            query = query.eq("type", report_type)
        if status:
            query = query.eq("status", status)
        if user_id:
            query = query.eq("user_id", user_id)
        if category:
            query = query.ilike("category", category)
        resp = query.order("created_at", desc=True).execute()
        return resp.data or []

    def find_similar_recent_report(
        self,
        user_id: str,
        report_type: str,
        category: str,
        zone: str,
    ) -> Optional[Dict[str, Any]]:
        reps = self.list_reports(report_type=report_type, user_id=user_id, category=category)
        for r in reps:
            if (r.get("zone") or "").lower() == zone.strip().lower() and r.get("status") in (
                "open",
                "matched",
            ):
                return r
        return None

    def update_report_status(self, report_id: str, status: str) -> Optional[Dict[str, Any]]:
        resp = self.client.table("reports").update({"status": status}).eq("id", report_id).execute()
        return resp.data[0] if resp.data else None

    def update_report_fields(self, report_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        resp = self.client.table("reports").update(fields).eq("id", report_id).execute()
        return resp.data[0] if resp.data else None

    def delete_report(self, report_id: str) -> bool:
        self.client.table("reports").delete().eq("id", report_id).execute()
        return True

    def clear_all_reports(self) -> None:
        self.client.table("reports").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()

    def get_match_for_report(self, report_id: str) -> Optional[str]:
        resp = (
            self.client.table("matches")
            .select("id")
            .or_(f"lost_report_id.eq.{report_id},found_report_id.eq.{report_id}")
            .order("score", desc=True)
            .limit(1)
            .execute()
        )
        return str(resp.data[0]["id"]) if resp.data else None

    def create_match(self, data: Dict[str, Any]) -> Dict[str, Any]:
        resp = self.client.table("matches").insert(data).execute()
        return resp.data[0]

    def get_match(self, match_id: str) -> Optional[Dict[str, Any]]:
        resp = self.client.table("matches").select("*").eq("id", match_id).limit(1).execute()
        return resp.data[0] if resp.data else None

    def find_match_pair(self, lost_report_id: str, found_report_id: str) -> Optional[Dict[str, Any]]:
        resp = (
            self.client.table("matches")
            .select("*")
            .eq("lost_report_id", lost_report_id)
            .eq("found_report_id", found_report_id)
            .limit(1)
            .execute()
        )
        return resp.data[0] if resp.data else None

    def list_matches(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        resp = self.client.table("matches").select("*").order("score", desc=True).execute()
        matches = resp.data or []
        if not user_id:
            return matches
        user_reports = {r["id"] for r in self.list_reports(user_id=user_id)}
        return [
            m for m in matches if m["lost_report_id"] in user_reports or m["found_report_id"] in user_reports
        ]

    def update_match_status(self, match_id: str, status: str) -> Optional[Dict[str, Any]]:
        resp = self.client.table("matches").update({"status": status}).eq("id", match_id).execute()
        return resp.data[0] if resp.data else None

    def add_match_note(self, data: Dict[str, Any]) -> Dict[str, Any]:
        note = {
            "id": str(uuid4()),
            "match_id": data["match_id"],
            "author_role": data["author_role"],
            "message": data["message"],
            "created_at": _now_iso(),
        }
        self._match_notes.setdefault(data["match_id"], []).append(note)
        return deepcopy(note)

    def list_match_notes(self, match_id: str) -> List[Dict[str, Any]]:
        return deepcopy(self._match_notes.get(match_id, []))

    def get_verification_by_match(self, match_id: str) -> Optional[Dict[str, Any]]:
        resp = self.client.table("verifications").select("*").eq("match_id", match_id).limit(1).execute()
        return resp.data[0] if resp.data else None

    def upsert_verification(self, match_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        existing = self.get_verification_by_match(match_id)
        if existing:
            resp = self.client.table("verifications").update(data).eq("id", existing["id"]).execute()
            return resp.data[0]
        payload = {**data, "match_id": match_id}
        resp = self.client.table("verifications").insert(payload).execute()
        return resp.data[0]

    def create_handover(self, data: Dict[str, Any]) -> Dict[str, Any]:
        safe_data = {k: v for k, v in data.items() if k != "token"}
        resp = self.client.table("handovers").insert(safe_data).execute()
        return {**resp.data[0], "token": data.get("token")}

    def get_handover_by_hash(self, token_hash: str) -> Optional[Dict[str, Any]]:
        resp = self.client.table("handovers").select("*").eq("token_hash", token_hash).limit(1).execute()
        return resp.data[0] if resp.data else None

    def get_handover_by_match(self, match_id: str) -> Optional[Dict[str, Any]]:
        resp = (
            self.client.table("handovers")
            .select("*")
            .eq("match_id", match_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        return resp.data[0] if resp.data else None

    def list_handovers(self) -> List[Dict[str, Any]]:
        resp = self.client.table("handovers").select("*").order("created_at", desc=True).execute()
        return resp.data or []

    def mark_handover_scanned(self, handover_id: str, admin_id: str) -> Optional[Dict[str, Any]]:
        resp = (
            self.client.table("handovers")
            .update({"scanned_at": _now_iso(), "scanned_by": admin_id})
            .eq("id", handover_id)
            .execute()
        )
        return resp.data[0] if resp.data else None

    def create_notification(self, data: Dict[str, Any]) -> Dict[str, Any]:
        resp = self.client.table("notifications").insert(data).execute()
        return resp.data[0]

    def list_notifications(self, user_id: str) -> List[Dict[str, Any]]:
        resp = (
            self.client.table("notifications")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return resp.data or []

    def mark_notification_read(self, notification_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        resp = (
            self.client.table("notifications")
            .update({"read": True})
            .eq("id", notification_id)
            .eq("user_id", user_id)
            .execute()
        )
        return resp.data[0] if resp.data else None

    def get_cached_analysis(self, cache_key: str) -> Optional[Dict[str, Any]]:
        val = self._vision_cache.get(cache_key)
        return deepcopy(val) if val else None

    def save_cached_analysis(self, cache_key: str, analysis: Dict[str, Any]) -> None:
        self._vision_cache[cache_key] = deepcopy(analysis)
