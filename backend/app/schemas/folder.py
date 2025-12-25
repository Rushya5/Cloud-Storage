from pydantic import BaseModel
from typing import Optional


class FolderCreate(BaseModel):
    name: str
    parent_id: Optional[str] = None


class FolderUpdate(BaseModel):
    name: Optional[str] = None
    parent_id: Optional[str] = None


class FolderResponse(BaseModel):
    id: str
    name: str
    owner_id: str
    owner_email: str
    parent_id: Optional[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

