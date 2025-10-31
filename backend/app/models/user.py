from typing import Optional
from datetime import datetime


class User:
    def __init__(
        self,
        id: str,
        email: str,
        hashed_password: str,
        is_admin: bool = False,
        created_at: Optional[datetime] = None
    ):
        self.id = id
        self.email = email
        self.hashed_password = hashed_password
        self.is_admin = is_admin
        self.created_at = created_at or datetime.utcnow()
    
    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "is_admin": self.is_admin,
            "created_at": self.created_at.isoformat()
        }
