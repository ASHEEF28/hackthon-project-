import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.config import settings
from app.db.seed import get_initial_demo_data


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SQLiteStore:
    """Persistent SQLite repository seeded with demo data using parameterized static SQL."""

    def __init__(self, db_path: Optional[str | Path] = None) -> None:
        if db_path is not None:
            resolved = str(db_path)
        elif os.environ.get("PYTEST_CURRENT_TEST"):
            resolved = ":memory:"
        else:
            resolved = settings.SQLITE_DB_PATH

        self._lock = threading.RLock()
        self._conn = sqlite3.connect(resolved, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()
        if self._is_empty():
            self._seed_demo()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                create table if not exists profiles (
                  id text primary key,
                  name text not null,
                  email text unique not null,
                  role text not null default 'user',
                  password_hash text,
                  created_at text not null
                );

                create table if not exists reports (
                  id text primary key,
                  user_id text not null,
                  type text not null,
                  category text not null,
                  colour text,
                  brand text,
                  ocr_text text,
                  distinctive_features text not null default '[]',
                  description text,
                  image_url text,
                  zone text not null,
                  lat real,
                  lng real,
                  event_time text not null,
                  private_details text not null default '{}',
                  status text not null default 'open',
                  gemini_analysis text not null default '{}',
                  created_at text not null
                );

                create table if not exists matches (
                  id text primary key,
                  lost_report_id text not null,
                  found_report_id text not null,
                  score real not null,
                  breakdown text not null,
                  explanation text,
                  status text not null default 'pending',
                  created_at text not null
                );

                create table if not exists match_notes (
                  id text primary key,
                  match_id text not null,
                  author_id text not null,
                  author_role text not null,
                  message text not null,
                  created_at text not null
                );

                create table if not exists verifications (
                  id text primary key,
                  match_id text unique not null,
                  questions text not null,
                  answers text not null default '[]',
                  score integer not null default 0,
                  passed integer not null default 0,
                  attempts integer not null default 0,
                  created_at text not null
                );

                create table if not exists handovers (
                  id text primary key,
                  match_id text not null,
                  token_hash text not null,
                  token text,
                  desk text not null,
                  expires_at text not null,
                  scanned_at text,
                  scanned_by text,
                  created_at text not null
                );

                create table if not exists notifications (
                  id text primary key,
                  user_id text not null,
                  match_id text,
                  title text not null,
                  body text not null,
                  read integer not null default 0,
                  created_at text not null
                );

                create table if not exists vision_cache (
                  cache_key text primary key,
                  payload text not null,
                  created_at text not null
                );
                """
            )
            cols = [r["name"] for r in self._conn.execute("pragma table_info(profiles)").fetchall()]
            if "password_hash" not in cols:
                self._conn.execute("alter table profiles add column password_hash text")
            self._conn.commit()

    def _is_empty(self) -> bool:
        with self._lock:
            row = self._conn.execute("select count(*) as cnt from profiles").fetchone()
            return int(row["cnt"]) == 0

    def _seed_demo(self) -> None:
        seed = get_initial_demo_data()
        with self._lock:
            for p in seed["profiles"]:
                self.upsert_profile(p)
            for r in seed["reports"]:
                self.create_report(r)
            for m in seed["matches"]:
                self.create_match(m)
            for n in seed["notifications"]:
                self.create_notification(n)

    def reset(self) -> None:
        with self._lock:
            self._conn.execute("delete from match_notes")
            self._conn.execute("delete from notifications")
            self._conn.execute("delete from handovers")
            self._conn.execute("delete from verifications")
            self._conn.execute("delete from matches")
            self._conn.execute("delete from reports")
            self._conn.execute("delete from profiles")
            self._conn.execute("delete from vision_cache")
            self._conn.commit()
            self._seed_demo()

    def clear_all_reports(self) -> None:
        with self._lock:
            self._conn.execute("delete from match_notes")
            self._conn.execute("delete from notifications")
            self._conn.execute("delete from handovers")
            self._conn.execute("delete from verifications")
            self._conn.execute("delete from matches")
            self._conn.execute("delete from reports")
            self._conn.commit()

    def _row_to_report(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "user_id": row["user_id"],
            "type": row["type"],
            "category": row["category"],
            "colour": row["colour"],
            "brand": row["brand"],
            "ocr_text": row["ocr_text"],
            "distinctive_features": json.loads(row["distinctive_features"] or "[]"),
            "description": row["description"],
            "image_url": row["image_url"],
            "zone": row["zone"],
            "lat": row["lat"],
            "lng": row["lng"],
            "event_time": row["event_time"],
            "private_details": json.loads(row["private_details"] or "{}"),
            "status": row["status"],
            "gemini_analysis": json.loads(row["gemini_analysis"] or "{}"),
            "created_at": row["created_at"],
        }

    def _row_to_match(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "lost_report_id": row["lost_report_id"],
            "found_report_id": row["found_report_id"],
            "score": float(row["score"]),
            "breakdown": json.loads(row["breakdown"] or "{}"),
            "explanation": row["explanation"],
            "status": row["status"],
            "created_at": row["created_at"],
        }

    def get_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute("select * from profiles where id = ?", (user_id,)).fetchone()
            return dict(row) if row else None

    def get_profile_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "select * from profiles where lower(email) = lower(?)",
                (email.strip(),),
            ).fetchone()
            return dict(row) if row else None

    def upsert_profile(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        pid = str(profile.get("id") or uuid4())
        created = str(profile.get("created_at") or _now_iso())
        with self._lock:
            self._conn.execute(
                """
                insert into profiles (id, name, email, role, password_hash, created_at)
                values (?, ?, ?, ?, ?, ?)
                on conflict(id) do update set
                  name = excluded.name,
                  email = excluded.email,
                  role = excluded.role,
                  password_hash = coalesce(excluded.password_hash, profiles.password_hash)
                """,
                (
                    pid,
                    profile["name"],
                    profile["email"],
                    profile.get("role", "user"),
                    profile.get("password_hash"),
                    created,
                ),
            )
            self._conn.commit()
            return self.get_profile(pid) or {}

    def create_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        rid = str(data.get("id") or uuid4())
        created = str(data.get("created_at") or _now_iso())
        with self._lock:
            self._conn.execute(
                """
                insert into reports (
                  id, user_id, type, category, colour, brand, ocr_text,
                  distinctive_features, description, image_url, zone, lat, lng,
                  event_time, private_details, status, gemini_analysis, created_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rid,
                    data["user_id"],
                    data["type"],
                    data["category"],
                    data.get("colour"),
                    data.get("brand"),
                    data.get("ocr_text"),
                    json.dumps(data.get("distinctive_features") or []),
                    data.get("description"),
                    data.get("image_url"),
                    data["zone"],
                    data.get("lat"),
                    data.get("lng"),
                    str(data["event_time"]),
                    json.dumps(data.get("private_details") or {}),
                    data.get("status", "open"),
                    json.dumps(data.get("gemini_analysis") or {}),
                    created,
                ),
            )
            self._conn.commit()
            return self.get_report(rid) or {}

    def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute("select * from reports where id = ?", (report_id,)).fetchone()
            return self._row_to_report(row) if row else None

    def list_reports(
        self,
        report_type: Optional[str] = None,
        status: Optional[str] = None,
        user_id: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                select * from reports
                where (? is null or type = ?)
                  and (? is null or status = ?)
                  and (? is null or user_id = ?)
                  and (? is null or lower(category) = lower(?))
                order by created_at desc
                """,
                (
                    report_type,
                    report_type,
                    status,
                    status,
                    user_id,
                    user_id,
                    category,
                    category,
                ),
            ).fetchall()
            return [self._row_to_report(r) for r in rows]

    def find_similar_recent_report(
        self,
        user_id: str,
        report_type: str,
        category: str,
        zone: str,
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                """
                select * from reports
                where user_id = ? and type = ? and lower(category) = lower(?)
                  and lower(zone) = lower(?) and status in ('open', 'matched')
                order by created_at desc limit 1
                """,
                (user_id, report_type, category.strip(), zone.strip()),
            ).fetchone()
            return self._row_to_report(row) if row else None

    def update_report_status(self, report_id: str, status: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            self._conn.execute("update reports set status = ? where id = ?", (status, report_id))
            self._conn.commit()
            return self.get_report(report_id)

    def update_report_fields(self, report_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        existing = self.get_report(report_id)
        if not existing:
            return None
        merged = {**existing, **fields}
        with self._lock:
            self._conn.execute(
                """
                update reports set
                  category = ?, colour = ?, brand = ?, ocr_text = ?,
                  distinctive_features = ?, description = ?, zone = ?, lat = ?, lng = ?,
                  private_details = ?
                where id = ?
                """,
                (
                    merged["category"],
                    merged.get("colour"),
                    merged.get("brand"),
                    merged.get("ocr_text"),
                    json.dumps(merged.get("distinctive_features") or []),
                    merged.get("description"),
                    merged["zone"],
                    merged.get("lat"),
                    merged.get("lng"),
                    json.dumps(merged.get("private_details") or {}),
                    report_id,
                ),
            )
            self._conn.commit()
            return self.get_report(report_id)

    def delete_report(self, report_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute("delete from reports where id = ?", (report_id,))
            self._conn.execute(
                "delete from matches where lost_report_id = ? or found_report_id = ?",
                (report_id, report_id),
            )
            self._conn.commit()
            return cur.rowcount > 0

    def get_match_for_report(self, report_id: str) -> Optional[str]:
        with self._lock:
            row = self._conn.execute(
                """
                select id from matches
                where lost_report_id = ? or found_report_id = ?
                order by score desc limit 1
                """,
                (report_id, report_id),
            ).fetchone()
            return str(row["id"]) if row else None

    def create_match(self, data: Dict[str, Any]) -> Dict[str, Any]:
        mid = str(data.get("id") or uuid4())
        created = str(data.get("created_at") or _now_iso())
        with self._lock:
            self._conn.execute(
                """
                insert into matches (id, lost_report_id, found_report_id, score, breakdown, explanation, status, created_at)
                values (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mid,
                    data["lost_report_id"],
                    data["found_report_id"],
                    float(data["score"]),
                    json.dumps(data["breakdown"]),
                    data.get("explanation"),
                    data.get("status", "pending"),
                    created,
                ),
            )
            self._conn.commit()
            return self.get_match(mid) or {}

    def get_match(self, match_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute("select * from matches where id = ?", (match_id,)).fetchone()
            return self._row_to_match(row) if row else None

    def find_match_pair(self, lost_report_id: str, found_report_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "select * from matches where lost_report_id = ? and found_report_id = ? limit 1",
                (lost_report_id, found_report_id),
            ).fetchone()
            return self._row_to_match(row) if row else None

    def list_matches(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute("select * from matches order by score desc").fetchall()
            all_matches = [self._row_to_match(r) for r in rows]
            if not user_id:
                return all_matches
            user_report_ids = {r["id"] for r in self.list_reports(user_id=user_id)}
            return [
                m
                for m in all_matches
                if m["lost_report_id"] in user_report_ids or m["found_report_id"] in user_report_ids
            ]

    def update_match_status(self, match_id: str, status: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            self._conn.execute("update matches set status = ? where id = ?", (status, match_id))
            self._conn.commit()
            return self.get_match(match_id)

    def add_match_note(self, data: Dict[str, Any]) -> Dict[str, Any]:
        nid = str(data.get("id") or uuid4())
        created = str(data.get("created_at") or _now_iso())
        with self._lock:
            self._conn.execute(
                """
                insert into match_notes (id, match_id, author_id, author_role, message, created_at)
                values (?, ?, ?, ?, ?, ?)
                """,
                (nid, data["match_id"], data["author_id"], data["author_role"], data["message"], created),
            )
            self._conn.commit()
            row = self._conn.execute("select * from match_notes where id = ?", (nid,)).fetchone()
            return dict(row) if row else {}

    def list_match_notes(self, match_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "select id, match_id, author_role, message, created_at from match_notes where match_id = ? order by created_at asc",
                (match_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_verification_by_match(self, match_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "select * from verifications where match_id = ? limit 1",
                (match_id,),
            ).fetchone()
            if not row:
                return None
            return {
                "id": row["id"],
                "match_id": row["match_id"],
                "questions": json.loads(row["questions"] or "[]"),
                "answers": json.loads(row["answers"] or "[]"),
                "score": int(row["score"]),
                "passed": bool(row["passed"]),
                "attempts": int(row["attempts"]),
                "created_at": row["created_at"],
            }

    def upsert_verification(self, match_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        existing = self.get_verification_by_match(match_id)
        vid = existing["id"] if existing else str(uuid4())
        created = (existing or {}).get("created_at") or _now_iso()
        questions = data.get("questions", (existing or {}).get("questions", []))
        answers = data.get("answers", (existing or {}).get("answers", []))
        score = int(data.get("score", (existing or {}).get("score", 0)))
        passed = 1 if data.get("passed", (existing or {}).get("passed", False)) else 0
        attempts = int(data.get("attempts", (existing or {}).get("attempts", 0)))
        with self._lock:
            self._conn.execute(
                """
                insert into verifications (id, match_id, questions, answers, score, passed, attempts, created_at)
                values (?, ?, ?, ?, ?, ?, ?, ?)
                on conflict(match_id) do update set
                  questions = excluded.questions,
                  answers = excluded.answers,
                  score = excluded.score,
                  passed = excluded.passed,
                  attempts = excluded.attempts
                """,
                (vid, match_id, json.dumps(questions), json.dumps(answers), score, passed, attempts, created),
            )
            self._conn.commit()
            return self.get_verification_by_match(match_id) or {}

    def create_handover(self, data: Dict[str, Any]) -> Dict[str, Any]:
        hid = str(data.get("id") or uuid4())
        created = str(data.get("created_at") or _now_iso())
        with self._lock:
            self._conn.execute(
                """
                insert into handovers (id, match_id, token_hash, token, desk, expires_at, scanned_at, scanned_by, created_at)
                values (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hid,
                    data["match_id"],
                    data["token_hash"],
                    data.get("token"),
                    data["desk"],
                    str(data["expires_at"]),
                    data.get("scanned_at"),
                    data.get("scanned_by"),
                    created,
                ),
            )
            self._conn.commit()
            row = self._conn.execute("select * from handovers where id = ?", (hid,)).fetchone()
            return dict(row) if row else {}

    def get_handover_by_hash(self, token_hash: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "select * from handovers where token_hash = ? limit 1",
                (token_hash,),
            ).fetchone()
            return dict(row) if row else None

    def get_handover_by_match(self, match_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "select * from handovers where match_id = ? order by created_at desc limit 1",
                (match_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_handovers(self) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute("select * from handovers order by created_at desc").fetchall()
            return [dict(r) for r in rows]

    def mark_handover_scanned(self, handover_id: str, admin_id: str) -> Optional[Dict[str, Any]]:
        scanned_at = _now_iso()
        with self._lock:
            self._conn.execute(
                "update handovers set scanned_at = ?, scanned_by = ? where id = ?",
                (scanned_at, admin_id, handover_id),
            )
            self._conn.commit()
            row = self._conn.execute("select * from handovers where id = ?", (handover_id,)).fetchone()
            return dict(row) if row else None

    def create_notification(self, data: Dict[str, Any]) -> Dict[str, Any]:
        nid = str(data.get("id") or uuid4())
        created = str(data.get("created_at") or _now_iso())
        with self._lock:
            self._conn.execute(
                """
                insert into notifications (id, user_id, match_id, title, body, read, created_at)
                values (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    nid,
                    data["user_id"],
                    data.get("match_id"),
                    data["title"],
                    data["body"],
                    1 if data.get("read") else 0,
                    created,
                ),
            )
            self._conn.commit()
            row = self._conn.execute("select * from notifications where id = ?", (nid,)).fetchone()
            return self._row_to_notif(row) if row else {}

    def _row_to_notif(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "user_id": row["user_id"],
            "match_id": row["match_id"],
            "title": row["title"],
            "body": row["body"],
            "read": bool(row["read"]),
            "created_at": row["created_at"],
        }

    def list_notifications(self, user_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "select * from notifications where user_id = ? order by created_at desc",
                (user_id,),
            ).fetchall()
            return [self._row_to_notif(r) for r in rows]

    def mark_notification_read(self, notification_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            self._conn.execute(
                "update notifications set read = 1 where id = ? and user_id = ?",
                (notification_id, user_id),
            )
            self._conn.commit()
            row = self._conn.execute(
                "select * from notifications where id = ? and user_id = ?",
                (notification_id, user_id),
            ).fetchone()
            return self._row_to_notif(row) if row else None

    def get_cached_analysis(self, cache_key: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "select payload from vision_cache where cache_key = ?",
                (cache_key,),
            ).fetchone()
            return json.loads(row["payload"]) if row else None

    def save_cached_analysis(self, cache_key: str, analysis: Dict[str, Any]) -> None:
        with self._lock:
            self._conn.execute(
                """
                insert into vision_cache (cache_key, payload, created_at)
                values (?, ?, ?)
                on conflict(cache_key) do update set payload = excluded.payload
                """,
                (cache_key, json.dumps(analysis), _now_iso()),
            )
            self._conn.commit()
