from typing import Optional
from datetime import datetime, UTC


class Folder:
    def __init__(
        self,
        id: str,
        name: str,
        owner_id: str,
        owner_email: str,
        parent_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id
        self.name = name
        self.owner_id = owner_id
        self.owner_email = owner_email
        self.parent_id = parent_id
        self.created_at = created_at or datetime.now(UTC)
        self.updated_at = updated_at or datetime.now(UTC)
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "owner_id": self.owner_id,
            "owner_email": self.owner_email,
            "parent_id": self.parent_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

