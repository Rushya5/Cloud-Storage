from typing import Optional
from datetime import datetime, UTC


class User:
    def __init__(
        self,
        id: str,
        email: str,
        hashed_password: str,
        is_admin: bool = False,
        email_verified: bool = False,
        two_factor_enabled: bool = False,
        two_factor_secret: Optional[str] = None,
        write_passkey: Optional[str] = None,
        lock_password: Optional[str] = None,
        created_at: Optional[datetime] = None
    ):
        self.id = id
        self.email = email
        self.hashed_password = hashed_password
        self.is_admin = is_admin
        self.email_verified = email_verified
        self.two_factor_enabled = two_factor_enabled
        self.two_factor_secret = two_factor_secret
        self.write_passkey = write_passkey
        self.lock_password = lock_password
        self.created_at = created_at or datetime.now(UTC)
    
    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "is_admin": self.is_admin,
            "email_verified": self.email_verified,
            "two_factor_enabled": self.two_factor_enabled,
            "write_passkey": self.write_passkey,  # Include passkey in response (admin only)
            "created_at": self.created_at.isoformat()
        }
