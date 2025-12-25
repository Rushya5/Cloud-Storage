from sqlalchemy.orm import Session
from typing import Optional, List
from .models import UserDB, FileDB, TagDB, CommentDB, ActivityDB
from datetime import datetime, UTC
import uuid


class UserRepository:
    def get_by_email(self, db: Session, email: str) -> Optional[UserDB]:
        return db.query(UserDB).filter(UserDB.email == email).first()

    def get_by_id(self, db: Session, user_id: str) -> Optional[UserDB]:
        return db.query(UserDB).filter(UserDB.id == user_id).first()

    def create(self, db: Session, email: str, hashed_password: str, is_admin: bool, email_verified: bool = False) -> UserDB:
        user = UserDB(id=str(uuid.uuid4()), email=email, hashed_password=hashed_password, is_admin=is_admin, email_verified=email_verified)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    
    def update(self, db: Session, user_id: str, **kwargs) -> Optional[UserDB]:
        """Update user fields"""
        user = self.get_by_id(db, user_id)
        if not user:
            return None
        
        for key, value in kwargs.items():
            if hasattr(user, key):
                setattr(user, key, value)
        
        db.commit()
        db.refresh(user)
        return user
    
    def list_all(self, db: Session) -> List[UserDB]:
        """Get all users"""
        return db.query(UserDB).all()


class FileRepository:
    def create(
        self,
        db: Session,
        *,
        id: str,
        filename: str,
        original_filename: str,
        size: int,
        content_type: str,
        owner_id: str,
        owner_email: str,
        version: int,
        is_compressed: bool,
        checksum: Optional[str],
        folder_id: Optional[str],
    ) -> FileDB:
        file = FileDB(
            id=id,
            filename=filename,
            original_filename=original_filename,
            size=size,
            content_type=content_type,
            owner_id=owner_id,
            owner_email=owner_email,
            version=version,
            is_compressed=is_compressed,
            checksum=checksum,
            folder_id=folder_id,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db.add(file)
        db.commit()
        db.refresh(file)
        return file

    def get_by_id(self, db: Session, file_id: str) -> Optional[FileDB]:
        return db.query(FileDB).filter(FileDB.id == file_id).first()

    def list_by_owner(self, db: Session, owner_id: str) -> List[FileDB]:
        # Ensure owner_id is a string for consistent comparison
        owner_id_str = str(owner_id)
        result = db.query(FileDB).filter(FileDB.owner_id == owner_id_str).all()
        print(f"[FileRepository] Querying files with owner_id: {owner_id_str}, Found {len(result)} files")
        return result

    def list_all(self, db: Session) -> List[FileDB]:
        return db.query(FileDB).all()

    def delete(self, db: Session, file: FileDB) -> None:
        db.delete(file)
        db.commit()


class TagRepository:
    def create(self, db: Session, name: str, color: Optional[str] = None, owner_id: Optional[str] = None) -> TagDB:
        tag = TagDB(id=str(uuid.uuid4()), name=name, color=color, owner_id=owner_id)
        db.add(tag)
        db.commit()
        db.refresh(tag)
        return tag
    
    def get_by_id(self, db: Session, tag_id: str) -> Optional[TagDB]:
        return db.query(TagDB).filter(TagDB.id == tag_id).first()
    
    def get_by_name(self, db: Session, name: str, owner_id: Optional[str] = None) -> Optional[TagDB]:
        query = db.query(TagDB).filter(TagDB.name == name)
        if owner_id:
            query = query.filter((TagDB.owner_id == owner_id) | (TagDB.owner_id.is_(None)))
        else:
            query = query.filter(TagDB.owner_id.is_(None))
        return query.first()
    
    def list_all(self, db: Session, owner_id: Optional[str] = None) -> List[TagDB]:
        query = db.query(TagDB)
        if owner_id:
            # Get global tags (owner_id is None) + user's tags
            query = query.filter((TagDB.owner_id == owner_id) | (TagDB.owner_id.is_(None)))
        else:
            # Get only global tags
            query = query.filter(TagDB.owner_id.is_(None))
        return query.all()
    
    def delete(self, db: Session, tag_id: str) -> None:
        tag = self.get_by_id(db, tag_id)
        if tag:
            db.delete(tag)
            db.commit()
    
    def add_to_file(self, db: Session, file_id: str, tag_id: str) -> bool:
        """Add tag to file (many-to-many)"""
        try:
            file = db.query(FileDB).filter(FileDB.id == file_id).first()
            tag = self.get_by_id(db, tag_id)
            if file and tag and tag not in file.tags:
                file.tags.append(tag)
                db.commit()
                return True
            return False
        except Exception:
            db.rollback()
            return False
    
    def remove_from_file(self, db: Session, file_id: str, tag_id: str) -> bool:
        """Remove tag from file"""
        try:
            file = db.query(FileDB).filter(FileDB.id == file_id).first()
            tag = self.get_by_id(db, tag_id)
            if file and tag and tag in file.tags:
                file.tags.remove(tag)
                db.commit()
                return True
            return False
        except Exception:
            db.rollback()
            return False
    
    def get_file_tags(self, db: Session, file_id: str) -> List[TagDB]:
        """Get all tags for a file"""
        file = db.query(FileDB).filter(FileDB.id == file_id).first()
        if file:
            return file.tags
        return []
    
    def get_files_by_tag(self, db: Session, tag_id: str, owner_id: Optional[str] = None) -> List[str]:
        """Get all file IDs that have a specific tag"""
        tag = self.get_by_id(db, tag_id)
        if not tag:
            return []
        
        files = tag.files
        if owner_id:
            files = [f for f in files if f.owner_id == owner_id]
        return [f.id for f in files]
    
    def remove_from_all_files(self, db: Session, tag_id: str) -> None:
        """Remove tag from all files before deleting tag"""
        tag = self.get_by_id(db, tag_id)
        if tag:
            tag.files.clear()
            db.commit()


class CommentRepository:
    def create(
        self,
        db: Session,
        *,
        id: str,
        file_id: str,
        user_id: str,
        user_email: str,
        content: str,
        parent_id: Optional[str] = None,
        mentions: List[str] = None
    ) -> CommentDB:
        comment = CommentDB(
            id=id,
            file_id=file_id,
            user_id=user_id,
            user_email=user_email,
            content=content,
            parent_id=parent_id,
            mentions=mentions or [],
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC)
        )
        db.add(comment)
        db.commit()
        db.refresh(comment)
        return comment
    
    def get_by_id(self, db: Session, comment_id: str) -> Optional[CommentDB]:
        return db.query(CommentDB).filter(CommentDB.id == comment_id).first()
    
    def get_by_file(self, db: Session, file_id: str) -> List[CommentDB]:
        return db.query(CommentDB).filter(CommentDB.file_id == file_id).order_by(CommentDB.created_at).all()
    
    def update(self, db: Session, comment_id: str, **kwargs) -> Optional[CommentDB]:
        comment = self.get_by_id(db, comment_id)
        if not comment:
            return None
        
        for key, value in kwargs.items():
            if hasattr(comment, key):
                setattr(comment, key, value)
        
        comment.updated_at = datetime.now(UTC)
        db.commit()
        db.refresh(comment)
        return comment
    
    def delete(self, db: Session, comment_id: str) -> bool:
        comment = self.get_by_id(db, comment_id)
        if comment:
            db.delete(comment)
            db.commit()
            return True
        return False


class ActivityRepository:
    def create(
        self,
        db: Session,
        *,
        id: str,
        user_id: Optional[str],
        user_email: Optional[str],
        action: str,
        resource_type: str,
        resource_id: str,
        details: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> ActivityDB:
        activity = ActivityDB(
            id=id,
            user_id=user_id,
            user_email=user_email,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            ip_address=ip_address,
            created_at=datetime.now(UTC)
        )
        db.add(activity)
        db.commit()
        db.refresh(activity)
        return activity
    
    def get_by_user(self, db: Session, user_id: str, limit: int = 50) -> List[ActivityDB]:
        return db.query(ActivityDB).filter(ActivityDB.user_id == user_id).order_by(ActivityDB.created_at.desc()).limit(limit).all()
    
    def get_recent(self, db: Session, limit: int = 100) -> List[ActivityDB]:
        return db.query(ActivityDB).order_by(ActivityDB.created_at.desc()).limit(limit).all()
    
    def get_by_resource(self, db: Session, resource_type: str, resource_id: str) -> List[ActivityDB]:
        return db.query(ActivityDB).filter(
            ActivityDB.resource_type == resource_type,
            ActivityDB.resource_id == resource_id
        ).order_by(ActivityDB.created_at.desc()).all()


