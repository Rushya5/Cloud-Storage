from typing import Optional, List, Dict
import uuid
from datetime import datetime, UTC
from ..core.config import settings
from ..db.database import get_db
from ..db.repositories import ActivityRepository
from contextlib import contextmanager
try:
    from sqlalchemy.orm import Session
except Exception:
    Session = None


class ActivityService:
    def __init__(self):
        self.activities: List[Dict] = []
        self.repo = ActivityRepository()
    
    @contextmanager
    def _maybe_db(self):
        if settings.USE_DATABASE and Session is not None:
            gen = get_db()
            db: Session = next(gen)
            try:
                yield db
            finally:
                try:
                    next(gen)
                except StopIteration:
                    pass
        else:
            yield None
    
    def log_activity(
        self,
        user_id: Optional[str],
        user_email: Optional[str],
        action: str,
        resource_type: str,
        resource_id: str,
        details: Optional[str] = None,
        ip_address: Optional[str] = None
    ):
        """Log an activity"""
        activity_id = str(uuid.uuid4())
        activity = {
            "id": activity_id,
            "user_id": user_id,
            "user_email": user_email,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": details,
            "ip_address": ip_address,
            "created_at": datetime.now(UTC)
        }
        
        with self._maybe_db() as db:
            if db:
                self.repo.create(
                    db,
                    id=activity_id,
                    user_id=user_id,
                    user_email=user_email,
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    details=details,
                    ip_address=ip_address
                )
            else:
                self.activities.insert(0, activity)
                # Keep only last 1000 activities in memory
                if len(self.activities) > 1000:
                    self.activities = self.activities[:1000]
    
    def get_user_activities(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Get activities for a user"""
        with self._maybe_db() as db:
            if db:
                rows = self.repo.get_by_user(db, user_id, limit)
                return [
                    {
                        "id": r.id,
                        "user_id": r.user_id,
                        "user_email": r.user_email,
                        "action": r.action,
                        "resource_type": r.resource_type,
                        "resource_id": r.resource_id,
                        "details": r.details,
                        "ip_address": r.ip_address,
                        "created_at": r.created_at.isoformat()
                    }
                    for r in rows
                ]
            else:
                user_activities = [
                    {
                        "id": a.get("id"),
                        "user_id": a.get("user_id"),
                        "user_email": a.get("user_email"),
                        "action": a.get("action"),
                        "resource_type": a.get("resource_type"),
                        "resource_id": a.get("resource_id"),
                        "details": a.get("details"),
                        "ip_address": a.get("ip_address"),
                        "created_at": a.get("created_at").isoformat() if isinstance(a.get("created_at"), datetime) else a.get("created_at")
                    }
                    for a in self.activities
                    if a.get("user_id") == user_id
                ]
                # Sort by created_at descending (newest first)
                user_activities.sort(key=lambda x: x.get("created_at", ""), reverse=True)
                return user_activities[:limit]
    
    def get_recent_activities(self, limit: int = 100) -> List[Dict]:
        """Get recent activities"""
        with self._maybe_db() as db:
            if db:
                rows = self.repo.get_recent(db, limit)
                return [
                    {
                        "id": r.id,
                        "user_id": r.user_id,
                        "user_email": r.user_email,
                        "action": r.action,
                        "resource_type": r.resource_type,
                        "resource_id": r.resource_id,
                        "details": r.details,
                        "ip_address": r.ip_address,
                        "created_at": r.created_at.isoformat()
                    }
                    for r in rows
                ]
            else:
                # Sort by created_at descending (newest first) and format
                sorted_activities = sorted(
                    self.activities,
                    key=lambda x: x.get("created_at", datetime.min.replace(tzinfo=UTC)),
                    reverse=True
                )
                return [
                    {
                        "id": a.get("id"),
                        "user_id": a.get("user_id"),
                        "user_email": a.get("user_email"),
                        "action": a.get("action"),
                        "resource_type": a.get("resource_type"),
                        "resource_id": a.get("resource_id"),
                        "details": a.get("details"),
                        "ip_address": a.get("ip_address"),
                        "created_at": a.get("created_at").isoformat() if isinstance(a.get("created_at"), datetime) else a.get("created_at")
                    }
                    for a in sorted_activities[:limit]
                ]
    
    def get_resource_activities(self, resource_type: str, resource_id: str) -> List[Dict]:
        """Get activities for a specific resource"""
        with self._maybe_db() as db:
            if db:
                rows = self.repo.get_by_resource(db, resource_type, resource_id)
                return [
                    {
                        "id": r.id,
                        "user_id": r.user_id,
                        "user_email": r.user_email,
                        "action": r.action,
                        "resource_type": r.resource_type,
                        "resource_id": r.resource_id,
                        "details": r.details,
                        "ip_address": r.ip_address,
                        "created_at": r.created_at.isoformat()
                    }
                    for r in rows
                ]
            else:
                resource_activities = [
                    {
                        "id": a.get("id"),
                        "user_id": a.get("user_id"),
                        "user_email": a.get("user_email"),
                        "action": a.get("action"),
                        "resource_type": a.get("resource_type"),
                        "resource_id": a.get("resource_id"),
                        "details": a.get("details"),
                        "ip_address": a.get("ip_address"),
                        "created_at": a.get("created_at").isoformat() if isinstance(a.get("created_at"), datetime) else a.get("created_at")
                    }
                    for a in self.activities
                    if a.get("resource_type") == resource_type and a.get("resource_id") == resource_id
                ]
                # Sort by created_at descending (newest first)
                resource_activities.sort(key=lambda x: x.get("created_at", ""), reverse=True)
                return resource_activities


activity_service = ActivityService()

