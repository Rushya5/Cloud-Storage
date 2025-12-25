from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from ..models.share import Permission


class ShareCreate(BaseModel):
    file_id: str
    shared_with_email: Optional[str] = None
    permission: Permission = Permission.READ
    is_public: bool = False
    expires_in_days: Optional[int] = None


class ShareResponse(BaseModel):
    id: str
    file_id: str
    shared_by_id: str
    shared_by_email: str
    shared_with_id: Optional[str]
    shared_with_email: Optional[str]
    permission: str
    share_token: Optional[str]
    is_public: bool
    expires_at: Optional[str]
    created_at: str

    class Config:
        from_attributes = True


class ShareByTokenResponse(BaseModel):
    share: ShareResponse
    file: dict  # File metadata

