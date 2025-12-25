from typing import Optional
from datetime import datetime, UTC
from enum import Enum


class Permission(str, Enum):
    READ = "read"
    WRITE = "write"
    DELETE = "delete"


class Share:
    def __init__(
        self,
        id: str,
        file_id: str,
        shared_by_id: str,
        shared_by_email: str,
        shared_with_id: Optional[str] = None,
        shared_with_email: Optional[str] = None,
        permission: Permission = Permission.READ,
        share_token: Optional[str] = None,
        is_public: bool = False,
        expires_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None
    ):
        self.id = id
        self.file_id = file_id
        self.shared_by_id = shared_by_id
        self.shared_by_email = shared_by_email
        self.shared_with_id = shared_with_id
        self.shared_with_email = shared_with_email
        self.permission = permission
        self.share_token = share_token
        self.is_public = is_public
        self.expires_at = expires_at
        self.created_at = created_at or datetime.now(UTC)
    
    def is_expired(self) -> bool:
        if self.expires_at:
            return datetime.now(UTC) > self.expires_at
        return False
    
    def to_dict(self):
        return {
            "id": self.id,
            "file_id": self.file_id,
            "shared_by_id": self.shared_by_id,
            "shared_by_email": self.shared_by_email,
            "shared_with_id": self.shared_with_id,
            "shared_with_email": self.shared_with_email,
            "permission": self.permission.value,
            "share_token": self.share_token,
            "is_public": self.is_public,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat()
        }

