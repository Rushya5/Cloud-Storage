from typing import Optional, List, Dict
import uuid
from datetime import datetime, UTC
from ..models.tag import Tag
from ..core.config import settings
from ..db.database import get_db
from ..db.repositories import TagRepository
from contextlib import contextmanager
try:
    from sqlalchemy.orm import Session
except Exception:
    Session = None


class TagService:
    def __init__(self):
        self.tags: Dict[str, Tag] = {}
        self.file_tags: Dict[str, List[str]] = {}  # file_id -> [tag_id, ...]
        self.repo = TagRepository()
    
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
    
    def create_tag(
        self,
        name: str,
        color: Optional[str] = None,
        owner_id: Optional[str] = None
    ) -> Tag:
        """Create a new tag"""
        # Normalize tag name (lowercase, trim)
        name = name.strip().lower()
        
        with self._maybe_db() as db:
            if db:
                # Check if tag already exists
                existing = self.repo.get_by_name(db, name, owner_id)
                if existing:
                    return Tag(
                        id=existing.id,
                        name=existing.name,
                        color=existing.color,
                        owner_id=existing.owner_id,
                        created_at=existing.created_at
                    )
                
                created = self.repo.create(db, name=name, color=color, owner_id=owner_id)
                return Tag(
                    id=created.id,
                    name=created.name,
                    color=created.color,
                    owner_id=created.owner_id,
                    created_at=created.created_at
                )
            else:
                # In-memory: check if exists
                for tag in self.tags.values():
                    if tag.name == name and tag.owner_id == owner_id:
                        return tag
                
                tag_id = str(uuid.uuid4())
                tag = Tag(
                    id=tag_id,
                    name=name,
                    color=color,
                    owner_id=owner_id
                )
                self.tags[tag_id] = tag
                return tag
    
    def get_tag(self, tag_id: str) -> Optional[Tag]:
        """Get tag by ID"""
        with self._maybe_db() as db:
            if db:
                row = self.repo.get_by_id(db, tag_id)
                if not row:
                    return None
                return Tag(
                    id=row.id,
                    name=row.name,
                    color=row.color,
                    owner_id=row.owner_id,
                    created_at=row.created_at
                )
            else:
                return self.tags.get(tag_id)
    
    def get_all_tags(self, owner_id: Optional[str] = None) -> List[Tag]:
        """Get all tags (global + user-specific)"""
        with self._maybe_db() as db:
            if db:
                rows = self.repo.list_all(db, owner_id)
                return [
                    Tag(
                        id=r.id,
                        name=r.name,
                        color=r.color,
                        owner_id=r.owner_id,
                        created_at=r.created_at
                    )
                    for r in rows
                ]
            else:
                if owner_id:
                    return [t for t in self.tags.values() if t.owner_id is None or t.owner_id == owner_id]
                return list(self.tags.values())
    
    def delete_tag(self, tag_id: str, owner_id: str) -> bool:
        """Delete a tag (only if user owns it)"""
        with self._maybe_db() as db:
            if db:
                tag = self.repo.get_by_id(db, tag_id)
                if not tag:
                    return False
                if tag.owner_id and tag.owner_id != owner_id:
                    return False
                
                # Remove tag from all files
                self.repo.remove_from_all_files(db, tag_id)
                self.repo.delete(db, tag_id)
                return True
            else:
                tag = self.tags.get(tag_id)
                if not tag:
                    return False
                if tag.owner_id and tag.owner_id != owner_id:
                    return False
                
                # Remove from all files
                for file_id in list(self.file_tags.keys()):
                    if tag_id in self.file_tags[file_id]:
                        self.file_tags[file_id].remove(tag_id)
                
                del self.tags[tag_id]
                return True
    
    def add_tag_to_file(self, file_id: str, tag_id: str) -> bool:
        """Add a tag to a file"""
        tag = self.get_tag(tag_id)
        if not tag:
            return False
        
        with self._maybe_db() as db:
            if db:
                return self.repo.add_to_file(db, file_id, tag_id)
            else:
                if file_id not in self.file_tags:
                    self.file_tags[file_id] = []
                if tag_id not in self.file_tags[file_id]:
                    self.file_tags[file_id].append(tag_id)
                return True
    
    def remove_tag_from_file(self, file_id: str, tag_id: str) -> bool:
        """Remove a tag from a file"""
        with self._maybe_db() as db:
            if db:
                return self.repo.remove_from_file(db, file_id, tag_id)
            else:
                if file_id in self.file_tags and tag_id in self.file_tags[file_id]:
                    self.file_tags[file_id].remove(tag_id)
                    return True
                return False
    
    def get_file_tags(self, file_id: str) -> List[Tag]:
        """Get all tags for a file"""
        with self._maybe_db() as db:
            if db:
                rows = self.repo.get_file_tags(db, file_id)
                return [
                    Tag(
                        id=r.id,
                        name=r.name,
                        color=r.color,
                        owner_id=r.owner_id,
                        created_at=r.created_at
                    )
                    for r in rows
                ]
            else:
                tag_ids = self.file_tags.get(file_id, [])
                return [self.tags[tid] for tid in tag_ids if tid in self.tags]
    
    def get_files_by_tag(self, tag_id: str, owner_id: Optional[str] = None) -> List[str]:
        """Get all file IDs that have a specific tag"""
        with self._maybe_db() as db:
            if db:
                return self.repo.get_files_by_tag(db, tag_id, owner_id)
            else:
                file_ids = []
                for fid, tag_ids in self.file_tags.items():
                    if tag_id in tag_ids:
                        file_ids.append(fid)
                return file_ids


tag_service = TagService()

