from typing import Optional, Dict
from datetime import datetime, timedelta
from ..models.file import FileLock
from ..core.config import settings
import asyncio


class LockService:
    def __init__(self):
        self.locks: Dict[str, FileLock] = {}
        self.cleanup_task = None
    
    def acquire_lock(self, file_id: str, user_id: str, user_email: str, ttl: Optional[int] = None) -> FileLock:
        existing_lock = self.locks.get(file_id)
        if existing_lock:
            if existing_lock.expires_at and datetime.utcnow() > existing_lock.expires_at:
                del self.locks[file_id]
            elif existing_lock.user_id != user_id:
                raise ValueError(f"File is locked by {existing_lock.user_email}")
            else:
                return existing_lock
        
        ttl_seconds = ttl or settings.LOCK_TTL_SECONDS
        expires_at = datetime.utcnow() + timedelta(seconds=ttl_seconds)
        
        lock = FileLock(
            file_id=file_id,
            user_id=user_id,
            user_email=user_email,
            expires_at=expires_at
        )
        self.locks[file_id] = lock
        return lock
    
    def release_lock(self, file_id: str, user_id: str) -> bool:
        lock = self.locks.get(file_id)
        if not lock:
            return False
        
        if lock.user_id != user_id:
            raise ValueError("You don't own this lock")
        
        del self.locks[file_id]
        return True
    
    def force_release_lock(self, file_id: str) -> bool:
        if file_id in self.locks:
            del self.locks[file_id]
            return True
        return False
    
    def get_lock(self, file_id: str) -> Optional[FileLock]:
        lock = self.locks.get(file_id)
        if lock and lock.expires_at and datetime.utcnow() > lock.expires_at:
            del self.locks[file_id]
            return None
        return lock
    
    def is_locked(self, file_id: str) -> bool:
        return self.get_lock(file_id) is not None
    
    def is_locked_by_user(self, file_id: str, user_id: str) -> bool:
        lock = self.get_lock(file_id)
        return lock is not None and lock.user_id == user_id
    
    def get_all_locks(self):
        current_time = datetime.utcnow()
        valid_locks = {}
        for file_id, lock in list(self.locks.items()):
            if lock.expires_at and current_time > lock.expires_at:
                del self.locks[file_id]
            else:
                valid_locks[file_id] = lock
        return list(valid_locks.values())
    
    async def cleanup_expired_locks(self):
        while True:
            try:
                await asyncio.sleep(settings.LOCK_CLEANUP_INTERVAL_SECONDS)
                current_time = datetime.utcnow()
                expired_files = []
                
                for file_id, lock in list(self.locks.items()):
                    if lock.expires_at and current_time > lock.expires_at:
                        expired_files.append(file_id)
                        del self.locks[file_id]
                
                if expired_files:
                    print(f"Cleaned up {len(expired_files)} expired locks")
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in lock cleanup: {e}")
    
    def start_cleanup_task(self):
        if self.cleanup_task is None or self.cleanup_task.done():
            self.cleanup_task = asyncio.create_task(self.cleanup_expired_locks())
    
    def stop_cleanup_task(self):
        if self.cleanup_task and not self.cleanup_task.done():
            self.cleanup_task.cancel()


lock_service = LockService()
