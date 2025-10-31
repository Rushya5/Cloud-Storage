from typing import Optional, Dict
import uuid
from ..models.user import User
from ..core.security import get_password_hash, verify_password


class UserService:
    def __init__(self):
        self.users: Dict[str, User] = {}
        self.email_index: Dict[str, str] = {}
    
    def create_user(self, email: str, password: str, is_admin: bool = False) -> User:
        if email in self.email_index:
            raise ValueError("User with this email already exists")
        
        user_id = str(uuid.uuid4())
        hashed_password = get_password_hash(password)
        user = User(
            id=user_id,
            email=email,
            hashed_password=hashed_password,
            is_admin=is_admin
        )
        self.users[user_id] = user
        self.email_index[email] = user_id
        return user
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        user_id = self.email_index.get(email)
        if user_id:
            return self.users.get(user_id)
        return None
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)
    
    def authenticate(self, email: str, password: str) -> Optional[User]:
        user = self.get_user_by_email(email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user
    
    def get_all_users(self):
        return list(self.users.values())


user_service = UserService()
