from typing import Optional
from datetime import datetime, UTC


class Tag:
    def __init__(
        self,
        id: str,
        name: str,
        color: Optional[str] = None,
        owner_id: Optional[str] = None,
        created_at: Optional[datetime] = None
    ):
        self.id = id
        self.name = name
        self.color = color
        self.owner_id = owner_id  # None for global tags
        self.created_at = created_at or datetime.now(UTC)
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "color": self.color,
            "owner_id": self.owner_id,
            "created_at": self.created_at.isoformat()
        }

