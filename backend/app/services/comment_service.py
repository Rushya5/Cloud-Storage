from typing import Optional, List, Dict
import uuid
import re
from datetime import datetime, UTC
from ..models.comment import Comment
from ..core.config import settings
from ..db.database import get_db
from ..db.repositories import CommentRepository
from contextlib import contextmanager
try:
    from sqlalchemy.orm import Session
except Exception:
    Session = None


class CommentService:
    def __init__(self):
        self.comments: Dict[str, Comment] = {}
        self.file_comments: Dict[str, List[str]] = {}  # file_id -> [comment_id, ...]
        self.repo = CommentRepository()
    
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
    
    def _extract_mentions(self, content: str) -> List[str]:
        """Extract @mentions from comment content"""
        # Match @username or @email patterns
        pattern = r'@([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}|[a-zA-Z0-9_]+)'
        matches = re.findall(pattern, content)
        return list(set(matches))  # Remove duplicates
    
    def create_comment(
        self,
        file_id: str,
        user_id: str,
        user_email: str,
        content: str,
        parent_id: Optional[str] = None
    ) -> Comment:
        """Create a new comment"""
        mentions = self._extract_mentions(content)
        comment_id = str(uuid.uuid4())
        
        comment = Comment(
            id=comment_id,
            file_id=file_id,
            user_id=user_id,
            user_email=user_email,
            content=content,
            parent_id=parent_id,
            mentions=mentions
        )
        
        with self._maybe_db() as db:
            if db:
                created = self.repo.create(
                    db,
                    id=comment_id,
                    file_id=file_id,
                    user_id=user_id,
                    user_email=user_email,
                    content=content,
                    parent_id=parent_id,
                    mentions=mentions
                )
                return Comment(
                    id=created.id,
                    file_id=created.file_id,
                    user_id=created.user_id,
                    user_email=created.user_email,
                    content=created.content,
                    parent_id=created.parent_id,
                    mentions=created.mentions if hasattr(created, 'mentions') else [],
                    created_at=created.created_at,
                    updated_at=created.updated_at
                )
            else:
                if file_id not in self.file_comments:
                    self.file_comments[file_id] = []
                self.file_comments[file_id].append(comment_id)
                self.comments[comment_id] = comment
                return comment
    
    def get_comment(self, comment_id: str) -> Optional[Comment]:
        """Get comment by ID"""
        with self._maybe_db() as db:
            if db:
                row = self.repo.get_by_id(db, comment_id)
                if not row:
                    return None
                return Comment(
                    id=row.id,
                    file_id=row.file_id,
                    user_id=row.user_id,
                    user_email=row.user_email,
                    content=row.content,
                    parent_id=row.parent_id,
                    mentions=getattr(row, 'mentions', []),
                    created_at=row.created_at,
                    updated_at=row.updated_at
                )
            else:
                return self.comments.get(comment_id)
    
    def get_file_comments(self, file_id: str) -> List[Comment]:
        """Get all comments for a file"""
        with self._maybe_db() as db:
            if db:
                rows = self.repo.get_by_file(db, file_id)
                return [
                    Comment(
                        id=r.id,
                        file_id=r.file_id,
                        user_id=r.user_id,
                        user_email=r.user_email,
                        content=r.content,
                        parent_id=r.parent_id,
                        mentions=getattr(r, 'mentions', []),
                        created_at=r.created_at,
                        updated_at=r.updated_at
                    )
                    for r in rows
                ]
            else:
                comment_ids = self.file_comments.get(file_id, [])
                return [self.comments[cid] for cid in comment_ids if cid in self.comments]
    
    def update_comment(self, comment_id: str, content: str, user_id: str) -> Optional[Comment]:
        """Update a comment"""
        comment = self.get_comment(comment_id)
        if not comment or comment.user_id != user_id:
            return None
        
        mentions = self._extract_mentions(content)
        
        with self._maybe_db() as db:
            if db:
                updated = self.repo.update(db, comment_id, content=content, mentions=mentions)
                if not updated:
                    return None
                return Comment(
                    id=updated.id,
                    file_id=updated.file_id,
                    user_id=updated.user_id,
                    user_email=updated.user_email,
                    content=updated.content,
                    parent_id=updated.parent_id,
                    mentions=getattr(updated, 'mentions', []),
                    created_at=updated.created_at,
                    updated_at=updated.updated_at
                )
            else:
                comment.content = content
                comment.mentions = mentions
                comment.updated_at = datetime.now(UTC)
                return comment
    
    def delete_comment(self, comment_id: str, user_id: str, is_admin: bool = False) -> bool:
        """Delete a comment"""
        comment = self.get_comment(comment_id)
        if not comment:
            return False
        
        if comment.user_id != user_id and not is_admin:
            return False
        
        with self._maybe_db() as db:
            if db:
                return self.repo.delete(db, comment_id)
            else:
                if comment.file_id in self.file_comments:
                    if comment_id in self.file_comments[comment.file_id]:
                        self.file_comments[comment.file_id].remove(comment_id)
                if comment_id in self.comments:
                    del self.comments[comment_id]
                return True


comment_service = CommentService()

