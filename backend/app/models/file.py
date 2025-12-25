from typing import Optional
from datetime import datetime, UTC


class FileMetadata:
    def __init__(
        self,
        id: str,
        filename: str,
        original_filename: str,
        size: int,
        content_type: str,
        owner_id: str,
        owner_email: str,
        version: int = 1,
        is_compressed: bool = False,
        checksum: Optional[str] = None,
        folder_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id
        self.filename = filename
        self.original_filename = original_filename
        self.size = size
        self.content_type = content_type
        self.owner_id = owner_id
        self.owner_email = owner_email
        self.version = version
        self.is_compressed = is_compressed
        self.checksum = checksum
        self.folder_id = folder_id
        self.created_at = created_at or datetime.now(UTC)
        self.updated_at = updated_at or datetime.now(UTC)
    
    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "original_filename": self.original_filename,
            "size": self.size,
            "content_type": self.content_type,
            "owner_id": self.owner_id,
            "owner_email": self.owner_email,
            "version": self.version,
            "is_compressed": self.is_compressed,
            "checksum": self.checksum,
            "folder_id": self.folder_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


class FileLock:
    def __init__(
        self,
        file_id: str,
        user_id: str,
        user_email: str,
        lock_password_hash: Optional[str] = None,
        acquired_at: Optional[datetime] = None,
        expires_at: Optional[datetime] = None
    ):
        self.file_id = file_id
        self.user_id = user_id
        self.user_email = user_email
        self.lock_password_hash = lock_password_hash
        self.acquired_at = acquired_at or datetime.now(UTC)
        self.expires_at = expires_at
    
    def to_dict(self):
        return {
            "file_id": self.file_id,
            "user_id": self.user_id,
            "user_email": self.user_email,
            "acquired_at": self.acquired_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None
        }


class FileVersion:
    def __init__(
        self,
        id: str,
        file_id: str,
        version_number: int,
        filename: str,
        size: int,
        created_at: Optional[datetime] = None,
        created_by: Optional[str] = None
    ):
        self.id = id
        self.file_id = file_id
        self.version_number = version_number
        self.filename = filename
        self.size = size
        self.created_at = created_at or datetime.now(UTC)
        self.created_by = created_by
    
    def to_dict(self):
        return {
            "id": self.id,
            "file_id": self.file_id,
            "version_number": self.version_number,
            "filename": self.filename,
            "size": self.size,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by
        }
