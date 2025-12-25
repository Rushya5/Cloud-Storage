from typing import Optional, Dict
import uuid
from ..models.user import User
from ..core.security import get_password_hash, verify_password
from ..core.config import settings
from ..db.database import get_db
from ..db.repositories import UserRepository
from contextlib import contextmanager
try:
    from sqlalchemy.orm import Session
except Exception:
    Session = None


class UserService:
    def __init__(self):
        self.users: Dict[str, User] = {}
        self.email_index: Dict[str, str] = {}
        self.repo = UserRepository()
    
    @contextmanager
    def _maybe_db(self):
        if settings.USE_DATABASE and Session is not None:
            gen = get_db()
            db: Session = next(gen)
            try:
                yield db
            finally:
                try:
                    next(gen)
                except StopIteration:
                    pass
        else:
            yield None
    
    def create_user(self, email: str, password: str, is_admin: bool = False) -> User:
        with self._maybe_db() as db:
            if db:
                existing = self.repo.get_by_email(db, email)
                if existing:
                    raise ValueError("User with this email already exists")
                created = self.repo.create(db, email=email, hashed_password=get_password_hash(password), is_admin=is_admin)
                return User(
                    id=created.id,
                    email=created.email,
                    hashed_password=created.hashed_password,
                    is_admin=created.is_admin,
                    email_verified=getattr(created, 'email_verified', False),
                    two_factor_enabled=getattr(created, 'two_factor_enabled', False),
                    two_factor_secret=getattr(created, 'two_factor_secret', None),
                    write_passkey=getattr(created, 'write_passkey', None),
                    lock_password=getattr(created, 'lock_password', None)
                )
            else:
                if email in self.email_index:
                    raise ValueError("User with this email already exists")
                user_id = str(uuid.uuid4())
                hashed_password = get_password_hash(password)
                user = User(
                    id=user_id,
                    email=email,
                    hashed_password=hashed_password,
                    is_admin=is_admin,
                    lock_password=None  # Initialize lock_password to None
                )
                self.users[user_id] = user
                self.email_index[email] = user_id
                return user
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        with self._maybe_db() as db:
            if db:
                row = self.repo.get_by_email(db, email)
                if not row:
                    return None
                return User(
                    id=row.id,
                    email=row.email,
                    hashed_password=row.hashed_password,
                    is_admin=row.is_admin,
                    email_verified=getattr(row, 'email_verified', False),
                    two_factor_enabled=getattr(row, 'two_factor_enabled', False),
                    two_factor_secret=getattr(row, 'two_factor_secret', None),
                    write_passkey=getattr(row, 'write_passkey', None),
                    lock_password=getattr(row, 'lock_password', None)
                )
            else:
                user_id = self.email_index.get(email)
                if user_id:
                    return self.users.get(user_id)
                return None
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        with self._maybe_db() as db:
            if db:
                row = self.repo.get_by_id(db, user_id)
                if not row:
                    return None
                return User(
                    id=row.id,
                    email=row.email,
                    hashed_password=row.hashed_password,
                    is_admin=row.is_admin,
                    email_verified=getattr(row, 'email_verified', False),
                    two_factor_enabled=getattr(row, 'two_factor_enabled', False),
                    two_factor_secret=getattr(row, 'two_factor_secret', None),
                    write_passkey=getattr(row, 'write_passkey', None),
                    lock_password=getattr(row, 'lock_password', None)
                )
            else:
                return self.users.get(user_id)
    
    def authenticate(self, email: str, password: str) -> Optional[User]:
        user = self.get_user_by_email(email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user
    
    def get_all_users(self):
        """Get all users from database or in-memory store"""
        with self._maybe_db() as db:
            if db:
                rows = self.repo.list_all(db)
                result = []
                for row in rows:
                    result.append(User(
                        id=row.id,
                        email=row.email,
                        hashed_password=row.hashed_password,
                        is_admin=row.is_admin,
                        email_verified=getattr(row, 'email_verified', False),
                        two_factor_enabled=getattr(row, 'two_factor_enabled', False),
                        two_factor_secret=getattr(row, 'two_factor_secret', None),
                        write_passkey=getattr(row, 'write_passkey', None),
                        lock_password=getattr(row, 'lock_password', None)
                    ))
                return result
            else:
                return list(self.users.values())
    
    def set_user_passkey(self, user_id: str, passkey: Optional[str]) -> bool:
        """Set or clear write passkey for a user (admin only)"""
        with self._maybe_db() as db:
            if db:
                user = self.repo.update(db, user_id, write_passkey=passkey)
                return user is not None
            else:
                user = self.users.get(user_id)
                if user:
                    user.write_passkey = passkey
                    return True
                return False
    
    def verify_passkey(self, user_id: str, passkey: str) -> bool:
        """Verify if the provided passkey matches the user's write passkey"""
        user = self.get_user_by_id(user_id)
        if not user or not user.write_passkey:
            return False
        return user.write_passkey == passkey
    
    def set_lock_password(self, user_id: str, lock_password: str) -> bool:
        """Set or update lock password for a user"""
        with self._maybe_db() as db:
            if db:
                hashed_lock_password = get_password_hash(lock_password)
                user = self.repo.update(db, user_id, lock_password=hashed_lock_password)
                return user is not None
            else:
                user = self.users.get(user_id)
                if user:
                    user.lock_password = get_password_hash(lock_password)
                    return True
                return False
    
    def verify_lock_password(self, user_id: str, lock_password: str) -> bool:
        """Verify if the provided password matches the user's lock password"""
        user = self.get_user_by_id(user_id)
        if not user:
            return False
        # Use getattr to safely check for lock_password attribute (for backward compatibility)
        user_lock_password = getattr(user, 'lock_password', None)
        if not user_lock_password:
            return False
        return verify_password(lock_password, user_lock_password)
    
    def update_password(self, user_id: str, new_password: str) -> bool:
        """Update user password"""
        with self._maybe_db() as db:
            if db:
                user = self.repo.get_by_id(db, user_id)
                if not user:
                    return False
                self.repo.update(db, user_id, hashed_password=get_password_hash(new_password))
                return True
            else:
                user = self.users.get(user_id)
                if not user:
                    return False
                user.hashed_password = get_password_hash(new_password)
                return True
    
    def verify_email(self, user_id: str) -> bool:
        """Mark user email as verified"""
        with self._maybe_db() as db:
            if db:
                user = self.repo.get_by_id(db, user_id)
                if not user:
                    return False
                self.repo.update(db, user_id, email_verified=True)
                return True
            else:
                user = self.users.get(user_id)
                if not user:
                    return False
                user.email_verified = True
                return True
    
    def enable_two_factor(self, user_id: str, secret: str) -> bool:
        """Enable 2FA for user"""
        with self._maybe_db() as db:
            if db:
                user = self.repo.get_by_id(db, user_id)
                if not user:
                    return False
                self.repo.update(db, user_id, two_factor_enabled=True, two_factor_secret=secret)
                return True
            else:
                user = self.users.get(user_id)
                if not user:
                    return False
                user.two_factor_enabled = True
                user.two_factor_secret = secret
                return True
    
    def disable_two_factor(self, user_id: str) -> bool:
        """Disable 2FA for user"""
        with self._maybe_db() as db:
            if db:
                user = self.repo.get_by_id(db, user_id)
                if not user:
                    return False
                self.repo.update(db, user_id, two_factor_enabled=False, two_factor_secret=None)
                return True
            else:
                user = self.users.get(user_id)
                if not user:
                    return False
                user.two_factor_enabled = False
                user.two_factor_secret = None
                return True


user_service = UserService()
