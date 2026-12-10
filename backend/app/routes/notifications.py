from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException

from app.database import db
from app.security import AuthUser, get_current_user

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=List[Dict[str, Any]])
def list_notifications(user: AuthUser = Depends(get_current_user)) -> List[Dict[str, Any]]:
    return db.list_notifications(user.id)


@router.post("/{notification_id}/read", response_model=Dict[str, Any])
def mark_read(notification_id: str, user: AuthUser = Depends(get_current_user)) -> Dict[str, Any]:
    updated = db.mark_notification_read(notification_id, user.id)
    if not updated:
        raise HTTPException(status_code=404, detail="Notification not found")
    return updated
