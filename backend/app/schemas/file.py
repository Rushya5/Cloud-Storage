from pydantic import BaseModel
from typing import Optional, List


class FileWriteRequest(BaseModel):
    passkey: Optional[str] = None  # Required passkey for write operations


class FileUploadResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    size: int
    content_type: str
    version: int
    is_compressed: bool
    created_at: str


class FileMetadataResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    size: int
    content_type: str
    owner_id: str
    owner_email: str
    version: int
    is_compressed: bool
    checksum: Optional[str]
    folder_id: Optional[str] = None
    created_at: str
    updated_at: str
    lock_info: Optional[dict] = None
    tags: Optional[List[dict]] = []


class FileLockRequest(BaseModel):
    file_id: str
    password: Optional[str] = None  # Required for regular lock/unlock, optional for force-release
    duration_hours: Optional[int] = None  # Custom lock duration in hours (defaults to LOCK_TTL_SECONDS)


class FolderLockRequest(BaseModel):
    folder_id: str
    password: Optional[str] = None  # Required for regular lock/unlock, optional for force-release
    duration_hours: Optional[int] = None  # Custom lock duration in hours (defaults to LOCK_TTL_SECONDS)


class FileLockResponse(BaseModel):
    file_id: str
    user_id: str
    user_email: str
    acquired_at: str
    expires_at: Optional[str]


class FileVersionResponse(BaseModel):
    id: str
    file_id: str
    version_number: int
    filename: str
    size: int
    created_at: str
    created_by: Optional[str]


class MetricsResponse(BaseModel):
    cache_hit_ratio: float
    cache_hits: int
    cache_misses: int
    active_locks: int
    total_files: int
    total_storage_bytes: int
    upload_throughput_mbps: float


class BulkDeleteRequest(BaseModel):
    file_ids: list[str]


class BulkMoveRequest(BaseModel):
    file_ids: list[str]
    folder_id: Optional[str] = None


class BulkOperationResponse(BaseModel):
    success: bool
    message: str
    affected_count: int


class SearchRequest(BaseModel):
    q: Optional[str] = None
    file_type: Optional[str] = None
    folder_id: Optional[str] = None
    owner_id: Optional[str] = None
    sort_by: Optional[str] = "name"  # name, date, size
    sort_order: Optional[str] = "asc"  # asc, desc


class FileAccessRequest(BaseModel):
    password: str
