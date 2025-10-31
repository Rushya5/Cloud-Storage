from pydantic import BaseModel
from typing import Optional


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
    created_at: str
    updated_at: str
    lock_info: Optional[dict] = None


class FileLockRequest(BaseModel):
    file_id: str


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
