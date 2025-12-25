from pydantic import BaseModel
from typing import Optional, List


class CommentCreate(BaseModel):
    content: str
    parent_id: Optional[str] = None


class CommentUpdate(BaseModel):
    content: str


class CommentResponse(BaseModel):
    id: str
    file_id: str
    user_id: str
    user_email: str
    content: str
    parent_id: Optional[str] = None
    mentions: List[str] = []
    created_at: str
    updated_at: str

