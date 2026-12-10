from typing import Any, Dict

from app.database import db


class NotificationAgent:
    """Sends actionable match, verification, and handover alerts to owners and finders."""

    def notify_match_found(
        self, match: Dict[str, Any], lost_report: Dict[str, Any], found_report: Dict[str, Any]
    ) -> None:
        score = round(float(match.get("score", 0)), 1)
        title = f"{score}% Match Found for {lost_report.get('category', 'Item').title()}"
        body = (
            f"Matchmaker Agent linked your {lost_report.get('zone', '')} report "
            f"with a found item near {found_report.get('zone', '')}."
        )
        db.create_notification(
            {
                "user_id": lost_report["user_id"],
                "match_id": match["id"],
                "title": title,
                "body": body,
            }
        )

    def notify_verified(self, match: Dict[str, Any], lost_report: Dict[str, Any], desk: str) -> None:
        db.create_notification(
            {
                "user_id": lost_report["user_id"],
                "match_id": match["id"],
                "title": "Ownership Verified — QR Handover Ready",
                "body": f"Your one-time pickup QR pass is ready for {desk}.",
            }
        )
