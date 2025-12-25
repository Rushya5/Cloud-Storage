from typing import Optional, List
from datetime import datetime, UTC


class Comment:
    def __init__(
        self,
        id: str,
        file_id: str,
        user_id: str,
        user_email: str,
        content: str,
        parent_id: Optional[str] = None,
        mentions: Optional[List[str]] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id
        self.file_id = file_id
        self.user_id = user_id
        self.user_email = user_email
        self.content = content
        self.parent_id = parent_id
        self.mentions = mentions or []
        self.created_at = created_at or datetime.now(UTC)
        self.updated_at = updated_at or datetime.now(UTC)
    
    def to_dict(self):
        return {
            "id": self.id,
            "file_id": self.file_id,
            "user_id": self.user_id,
            "user_email": self.user_email,
            "content": self.content,
            "parent_id": self.parent_id,
            "mentions": self.mentions,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

