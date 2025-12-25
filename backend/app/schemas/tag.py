from pydantic import BaseModel
from typing import Optional, List


class TagCreate(BaseModel):
    name: str
    color: Optional[str] = None


class TagResponse(BaseModel):
    id: str
    name: str
    color: Optional[str] = None
    owner_id: Optional[str] = None
    created_at: str


class TagFileRequest(BaseModel):
    tag_id: str


class TagFileResponse(BaseModel):
    message: str
    tags: List[TagResponse]


class FileTagsResponse(BaseModel):
    file_id: str
    tags: List[TagResponse]

