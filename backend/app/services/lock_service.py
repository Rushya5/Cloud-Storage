from typing import Optional, Dict
from datetime import datetime, timedelta, UTC
from ..models.file import FileLock
from ..core.config import settings
from ..core.security import get_password_hash, verify_password
import asyncio
from ..utils.redis_client import get_redis


class LockService:
    def __init__(self):
        self.locks: Dict[str, FileLock] = {}
        self.cleanup_task = None
        self.redis = get_redis()
    
    def acquire_lock(self, file_id: str, user_id: str, user_email: str, lock_password: Optional[str] = None, ttl: Optional[int] = None) -> FileLock:
        # Hash the password if provided
        lock_password_hash = get_password_hash(lock_password) if lock_password else None
        
        if self.redis:
            ttl_seconds = ttl or settings.LOCK_TTL_SECONDS
            # Use SETNX for lock acquisition
            lock_key = f"lock:{file_id}"
            # Store user info and password hash: "user_id:user_email:password_hash"
            lock_value = f"{user_id}:{user_email}:{lock_password_hash or ''}"
            acquired = self.redis.set(lock_key, lock_value, nx=True, ex=ttl_seconds)
            if not acquired:
                holder = self.redis.get(lock_key) or ""
                parts = holder.split(":", 2)
                holder_email = parts[1] if len(parts) > 1 else "another user"
                raise ValueError(f"File is locked by {holder_email}")
            expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
            return FileLock(file_id=file_id, user_id=user_id, user_email=user_email, lock_password_hash=lock_password_hash, expires_at=expires_at)
        existing_lock = self.locks.get(file_id)
        if existing_lock:
            if existing_lock.expires_at and datetime.now(UTC) > existing_lock.expires_at:
                del self.locks[file_id]
            elif existing_lock.user_id != user_id:
                raise ValueError(f"File is locked by {existing_lock.user_email}")
            else:
                return existing_lock
        
        ttl_seconds = ttl or settings.LOCK_TTL_SECONDS
        expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
        
        lock = FileLock(
            file_id=file_id,
            user_id=user_id,
            user_email=user_email,
            lock_password_hash=lock_password_hash,
            expires_at=expires_at
        )
        self.locks[file_id] = lock
        return lock
    
    def release_lock(self, file_id: str, user_id: str) -> bool:
        if self.redis:
            lock_key = f"lock:{file_id}"
            holder = self.redis.get(lock_key)
            if not holder:
                return False
            holder_id = holder.split(":", 1)[0]
            if holder_id != user_id:
                raise ValueError("You don't own this lock")
            self.redis.delete(lock_key)
            return True
        lock = self.locks.get(file_id)
        if not lock:
            return False
        
        if lock.user_id != user_id:
            raise ValueError("You don't own this lock")
        
        del self.locks[file_id]
        return True
    
    def force_release_lock(self, file_id: str) -> bool:
        if self.redis:
            lock_key = f"lock:{file_id}"
            if self.redis.delete(lock_key):
                return True
            return False
        if file_id in self.locks:
            del self.locks[file_id]
            return True
        return False
    
    def get_lock(self, file_id: str) -> Optional[FileLock]:
        if self.redis:
            lock_key = f"lock:{file_id}"
            holder = self.redis.get(lock_key)
            if not holder:
                return None
            # TTL
            ttl = self.redis.ttl(lock_key)
            expires_at = datetime.now(UTC) + timedelta(seconds=ttl) if ttl and ttl > 0 else None
            # Parse: "user_id:user_email:password_hash"
            parts = holder.decode('utf-8') if isinstance(holder, bytes) else holder
            parts = parts.split(":", 2)
            holder_id = parts[0]
            holder_email = parts[1] if len(parts) > 1 else ""
            password_hash = parts[2] if len(parts) > 2 else None
            return FileLock(file_id=file_id, user_id=holder_id, user_email=holder_email, lock_password_hash=password_hash, expires_at=expires_at)
        lock = self.locks.get(file_id)
        if lock and lock.expires_at and datetime.now(UTC) > lock.expires_at:
            del self.locks[file_id]
            return None
        return lock
    
    def verify_lock_password(self, file_id: str, password: str) -> bool:
        """Verify the password for a file lock"""
        lock = self.get_lock(file_id)
        if not lock or not lock.lock_password_hash:
            return False
        return verify_password(password, lock.lock_password_hash)
    
    def is_locked(self, file_id: str) -> bool:
        return self.get_lock(file_id) is not None
    
    def is_locked_by_user(self, file_id: str, user_id: str) -> bool:
        lock = self.get_lock(file_id)
        return lock is not None and lock.user_id == user_id
    
    # Folder locking methods
    def acquire_folder_lock(self, folder_id: str, user_id: str, user_email: str, lock_password: Optional[str] = None, ttl: Optional[int] = None) -> FileLock:
        """Acquire a lock on a folder. All authenticated users can lock folders."""
        # Hash the password if provided
        lock_password_hash = get_password_hash(lock_password) if lock_password else None
        
        if self.redis:
            ttl_seconds = ttl or settings.LOCK_TTL_SECONDS
            lock_key = f"lock:folder:{folder_id}"
            # Store user info and password hash: "user_id:user_email:password_hash"
            lock_value = f"{user_id}:{user_email}:{lock_password_hash or ''}"
            acquired = self.redis.set(lock_key, lock_value, nx=True, ex=ttl_seconds)
            if not acquired:
                holder = self.redis.get(lock_key) or ""
                parts = holder.decode('utf-8') if isinstance(holder, bytes) else holder
                parts = parts.split(":", 2)
                holder_email = parts[1] if len(parts) > 1 else "another user"
                raise ValueError(f"Folder is locked by {holder_email}")
            expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
            return FileLock(file_id=folder_id, user_id=user_id, user_email=user_email, lock_password_hash=lock_password_hash, expires_at=expires_at)
        
        existing_lock = self.locks.get(f"folder:{folder_id}")
        if existing_lock:
            if existing_lock.expires_at and datetime.now(UTC) > existing_lock.expires_at:
                del self.locks[f"folder:{folder_id}"]
            elif existing_lock.user_id != user_id:
                raise ValueError(f"Folder is locked by {existing_lock.user_email}")
            else:
                return existing_lock
        
        ttl_seconds = ttl or settings.LOCK_TTL_SECONDS
        expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
        
        lock = FileLock(
            file_id=folder_id,
            user_id=user_id,
            user_email=user_email,
            lock_password_hash=lock_password_hash,
            expires_at=expires_at
        )
        self.locks[f"folder:{folder_id}"] = lock
        return lock
    
    def release_folder_lock(self, folder_id: str, user_id: str) -> bool:
        """Release a folder lock. Only the lock owner can release it."""
        if self.redis:
            lock_key = f"lock:folder:{folder_id}"
            holder = self.redis.get(lock_key)
            if not holder:
                return False
            # Parse: "user_id:user_email:password_hash"
            parts = holder.decode('utf-8') if isinstance(holder, bytes) else holder
            parts = parts.split(":", 2)
            holder_id = parts[0]
            if holder_id != user_id:
                raise ValueError("You don't own this lock")
            self.redis.delete(lock_key)
            return True
        
        lock = self.locks.get(f"folder:{folder_id}")
        if not lock:
            return False
        
        if lock.user_id != user_id:
            raise ValueError("You don't own this lock")
        
        del self.locks[f"folder:{folder_id}"]
        return True
    
    def force_release_folder_lock(self, folder_id: str) -> bool:
        """Force release a folder lock. Admin only."""
        if self.redis:
            lock_key = f"lock:folder:{folder_id}"
            if self.redis.delete(lock_key):
                return True
            return False
        if f"folder:{folder_id}" in self.locks:
            del self.locks[f"folder:{folder_id}"]
            return True
        return False
    
    def get_folder_lock(self, folder_id: str) -> Optional[FileLock]:
        """Get the lock status for a folder."""
        if self.redis:
            lock_key = f"lock:folder:{folder_id}"
            holder = self.redis.get(lock_key)
            if not holder:
                return None
            ttl = self.redis.ttl(lock_key)
            expires_at = datetime.now(UTC) + timedelta(seconds=ttl) if ttl and ttl > 0 else None
            # Parse: "user_id:user_email:password_hash"
            parts = holder.decode('utf-8') if isinstance(holder, bytes) else holder
            parts = parts.split(":", 2)
            holder_id = parts[0]
            holder_email = parts[1] if len(parts) > 1 else ""
            password_hash = parts[2] if len(parts) > 2 else None
            return FileLock(file_id=folder_id, user_id=holder_id, user_email=holder_email, lock_password_hash=password_hash, expires_at=expires_at)
        
        lock = self.locks.get(f"folder:{folder_id}")
        if lock and lock.expires_at and datetime.now(UTC) > lock.expires_at:
            del self.locks[f"folder:{folder_id}"]
            return None
        return lock
    
    def verify_folder_lock_password(self, folder_id: str, password: str) -> bool:
        """Verify the password for a folder lock"""
        lock = self.get_folder_lock(folder_id)
        if not lock or not lock.lock_password_hash:
            return False
        return verify_password(password, lock.lock_password_hash)
    
    def is_folder_locked(self, folder_id: str) -> bool:
        """Check if a folder is locked."""
        return self.get_folder_lock(folder_id) is not None
    
    def is_folder_locked_by_user(self, folder_id: str, user_id: str) -> bool:
        """Check if a folder is locked by a specific user."""
        lock = self.get_folder_lock(folder_id)
        return lock is not None and lock.user_id == user_id
    
    def get_all_locks(self, user_id: Optional[str] = None):
        """Get all locks, optionally filtered by user_id"""
        current_time = datetime.now(UTC)
        valid_locks = {}
        
        if self.redis:
            # Get all lock keys from Redis
            lock_keys = self.redis.keys("lock:*")
            for lock_key in lock_keys:
                lock_value = self.redis.get(lock_key)
                if lock_value:
                    parts = lock_value.decode('utf-8').split(":", 2)
                    lock_user_id = parts[0] if len(parts) > 0 else None
                    lock_user_email = parts[1] if len(parts) > 1 else "unknown"
                    
                    # Filter by user_id if specified
                    if user_id and lock_user_id != user_id:
                        continue
                    
                    # Get TTL to calculate expires_at
                    ttl = self.redis.ttl(lock_key)
                    if ttl > 0:
                        expires_at = datetime.now(UTC) + timedelta(seconds=ttl)
                        file_id = lock_key.decode('utf-8').replace("lock:", "")
                        lock = FileLock(
                            file_id=file_id,
                            user_id=lock_user_id or "unknown",
                            user_email=lock_user_email,
                            lock_password_hash=parts[2] if len(parts) > 2 else None,
                            expires_at=expires_at
                        )
                        valid_locks[file_id] = lock
        else:
            # In-memory locks
            for file_id, lock in list(self.locks.items()):
                if lock.expires_at and current_time > lock.expires_at:
                    del self.locks[file_id]
                else:
                    # Filter by user_id if specified
                    if user_id and lock.user_id != user_id:
                        continue
                    valid_locks[file_id] = lock
        
        return list(valid_locks.values())
    
    async def cleanup_expired_locks(self):
        while True:
            try:
                await asyncio.sleep(settings.LOCK_CLEANUP_INTERVAL_SECONDS)
                current_time = datetime.now(UTC)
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
