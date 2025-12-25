from typing import List
import uuid
from datetime import datetime, UTC
from ..core.config import settings
from ..db.database import get_db
from contextlib import contextmanager
try:
    from sqlalchemy.orm import Session
except Exception:
    Session = None


class FavoriteService:
    def __init__(self):
        self.favorites: dict = {}  # user_id -> [file_id, ...]
    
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
    
    def add_favorite(self, user_id: str, file_id: str) -> bool:
        """Add file to favorites"""
        with self._maybe_db() as db:
            if db:
                from ..db.models import FavoriteDB
                # Check if already favorited
                existing = db.query(FavoriteDB).filter(
                    FavoriteDB.user_id == user_id,
                    FavoriteDB.file_id == file_id
                ).first()
                if existing:
                    return False
                
                favorite = FavoriteDB(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    file_id=file_id,
                    created_at=datetime.now(UTC)
                )
                db.add(favorite)
                db.commit()
                return True
            else:
                if user_id not in self.favorites:
                    self.favorites[user_id] = []
                if file_id not in self.favorites[user_id]:
                    self.favorites[user_id].append(file_id)
                    return True
                return False
    
    def remove_favorite(self, user_id: str, file_id: str) -> bool:
        """Remove file from favorites"""
        with self._maybe_db() as db:
            if db:
                from ..db.models import FavoriteDB
                favorite = db.query(FavoriteDB).filter(
                    FavoriteDB.user_id == user_id,
                    FavoriteDB.file_id == file_id
                ).first()
                if favorite:
                    db.delete(favorite)
                    db.commit()
                    return True
                return False
            else:
                if user_id in self.favorites and file_id in self.favorites[user_id]:
                    self.favorites[user_id].remove(file_id)
                    return True
                return False
    
    def get_favorites(self, user_id: str) -> List[str]:
        """Get all favorite file IDs for a user"""
        with self._maybe_db() as db:
            if db:
                from ..db.models import FavoriteDB
                favorites = db.query(FavoriteDB).filter(
                    FavoriteDB.user_id == user_id
                ).all()
                return [f.file_id for f in favorites]
            else:
                return self.favorites.get(user_id, [])
    
    def is_favorite(self, user_id: str, file_id: str) -> bool:
        """Check if file is favorited"""
        return file_id in self.get_favorites(user_id)


favorite_service = FavoriteService()

