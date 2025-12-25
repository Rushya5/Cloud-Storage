from typing import Optional
from ..services.storage_service import storage_service
from ..services.user_service import user_service
from ..core.config import settings
from ..db.database import get_db
from ..db.repositories import UserRepository
from contextlib import contextmanager
try:
    from sqlalchemy.orm import Session
except Exception:
    Session = None


class QuotaService:
    def __init__(self):
        self.repo = UserRepository()
        self.default_quota_bytes = 5 * 1024 * 1024 * 1024  # 5GB default
    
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
    
    def get_user_usage(self, user_id: str) -> dict:
        """Get storage usage for a user"""
        files = storage_service.get_all_files(user_id=user_id)
        total_size = sum(f.size for f in files)
        
        user = user_service.get_user_by_id(user_id)
        quota = None
        if user:
            with self._maybe_db() as db:
                if db:
                    db_user = self.repo.get_by_id(db, user_id)
                    if db_user:
                        quota = db_user.quota_bytes
                        # Update used_bytes
                        self.repo.update(db, user_id, used_bytes=total_size)
                else:
                    quota = getattr(user, 'quota_bytes', None)
        
        if quota is None:
            quota = self.default_quota_bytes
        
        return {
            "used_bytes": total_size,
            "quota_bytes": quota,
            "available_bytes": max(0, quota - total_size),
            "usage_percent": (total_size / quota * 100) if quota > 0 else 0
        }
    
    def check_quota(self, user_id: str, additional_bytes: int) -> tuple[bool, Optional[str]]:
        """Check if user has enough quota for additional bytes"""
        usage = self.get_user_usage(user_id)
        
        if usage["available_bytes"] < additional_bytes:
            return False, f"Insufficient storage quota. Available: {usage['available_bytes']} bytes, Required: {additional_bytes} bytes"
        
        return True, None
    
    def set_user_quota(self, user_id: str, quota_bytes: int) -> bool:
        """Set quota for a user (admin only)"""
        with self._maybe_db() as db:
            if db:
                return self.repo.update(db, user_id, quota_bytes=quota_bytes) is not None
            else:
                user = user_service.get_user_by_id(user_id)
                if user:
                    user.quota_bytes = quota_bytes
                    return True
                return False


quota_service = QuotaService()

