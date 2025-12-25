from typing import Optional, Dict, List, BinaryIO
import os
import uuid
import hashlib
import gzip
import shutil
import io
from datetime import datetime, UTC
from pathlib import Path
from ..models.file import FileMetadata, FileVersion
from ..core.config import settings
from ..db.database import get_db
from ..db.repositories import FileRepository
from contextlib import contextmanager
try:
    from sqlalchemy.orm import Session
except Exception:
    Session = None
from .cache_service import cache_service
from .s3_storage import s3_storage


class StorageService:
    def __init__(self):
        self.files: Dict[str, FileMetadata] = {}
        self.versions: Dict[str, List[FileVersion]] = {}
        self.upload_stats = {"total_bytes": 0, "start_time": datetime.now(UTC)}
        self.repo = FileRepository()
        
        # Create directories only for filesystem backend
        if settings.STORAGE_BACKEND == "filesystem":
            os.makedirs(settings.STORAGE_PATH, exist_ok=True)
            os.makedirs(settings.VERSIONS_PATH, exist_ok=True)
    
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
    
    def _compute_checksum(self, file_content: bytes) -> str:
        """Compute MD5 checksum of file content"""
        hash_md5 = hashlib.md5()
        hash_md5.update(file_content)
        return hash_md5.hexdigest()
    
    def _get_storage_key(self, file_id: str, filename: str, is_version: bool = False) -> str:
        """Get S3 object key or filesystem path"""
        if settings.STORAGE_BACKEND in ["s3", "minio"]:
            prefix = "versions/" if is_version else "files/"
            return f"{prefix}{filename}"
        else:
            if is_version:
                return os.path.join(settings.VERSIONS_PATH, filename)
            return os.path.join(settings.STORAGE_PATH, filename)
    
    async def save_file(
        self,
        file_content: BinaryIO,
        filename: str,
        content_type: str,
        owner_id: str,
        owner_email: str,
        compress: bool = False,
        folder_id: Optional[str] = None
    ) -> FileMetadata:
        file_id = str(uuid.uuid4())
        file_extension = Path(filename).suffix
        stored_filename = f"{file_id}{file_extension}"
        
        # Read file content into memory
        file_data = file_content.read()
        file_size = len(file_data)
        
        if file_size > settings.max_file_size_bytes:
            raise ValueError(f"File too large: {file_size} bytes exceeds maximum of {settings.max_file_size_bytes} bytes")
        
        # Handle compression
        if compress and settings.ENABLE_COMPRESSION:
            compressed_data = io.BytesIO()
            with gzip.open(compressed_data, "wb") as f_out:
                f_out.write(file_data)
            file_data = compressed_data.getvalue()
            stored_filename = f"{stored_filename}.gz"
            file_size = len(file_data)
        
        # Store file based on backend
        if settings.STORAGE_BACKEND in ["s3", "minio"]:
            object_key = self._get_storage_key(file_id, stored_filename, is_version=False)
            file_io = io.BytesIO(file_data)
            success = s3_storage.upload_file(file_io, object_key, content_type)
            if not success:
                raise ValueError("Failed to upload file to S3")
        else:
            file_path = os.path.join(settings.STORAGE_PATH, stored_filename)
            with open(file_path, "wb") as f:
                f.write(file_data)
        
        checksum = self._compute_checksum(file_data)
        # Ensure owner_id is a string for consistent storage and retrieval
        owner_id_str = str(owner_id)
        metadata = FileMetadata(
            id=file_id,
            filename=stored_filename,
            original_filename=filename,
            size=file_size,
            content_type=content_type,
            owner_id=owner_id_str,
            owner_email=owner_email,
            version=1,
            is_compressed=compress,
            checksum=checksum,
            folder_id=folder_id
        )
        with self._maybe_db() as db:
            if db:
                self.repo.create(
                    db,
                    id=metadata.id,
                    filename=metadata.filename,
                    original_filename=metadata.original_filename,
                    size=metadata.size,
                    content_type=metadata.content_type,
                    owner_id=owner_id_str,  # Use string version
                    owner_email=metadata.owner_email,
                    version=metadata.version,
                    is_compressed=metadata.is_compressed,
                    checksum=metadata.checksum,
                    folder_id=metadata.folder_id,
                )
                print(f"[StorageService] Saved file {file_id} with owner_id: {owner_id_str}")
            else:
                self.files[file_id] = metadata
                self.versions[file_id] = []
        
        self.upload_stats["total_bytes"] += file_size
        
        cache_service.delete(f"file_meta:{file_id}")
        cache_service.invalidate_pattern("files_list")
        
        return metadata
    
    async def save_file_version(
        self,
        file_id: str,
        file_content: BinaryIO,
        filename: str,
        user_id: str
    ) -> FileVersion:
        metadata = None
        with self._maybe_db() as db:
            if db:
                metadata = self.repo.get_by_id(db, file_id)
            else:
                metadata = self.files.get(file_id)
        
        if not metadata:
            raise ValueError("File not found")
        
        new_version = metadata.version + 1
        
        version_id = str(uuid.uuid4())
        file_extension = Path(filename).suffix
        version_filename = f"{file_id}_v{new_version}_{version_id}{file_extension}"
        
        # Read file content
        file_data = file_content.read()
        file_size = len(file_data)
        
        if file_size > settings.max_file_size_bytes:
            raise ValueError(f"File too large: {file_size} bytes exceeds maximum of {settings.max_file_size_bytes} bytes")
        
        # Save version
        if settings.STORAGE_BACKEND in ["s3", "minio"]:
            version_key = self._get_storage_key(file_id, version_filename, is_version=True)
            file_io = io.BytesIO(file_data)
            success = s3_storage.upload_file(file_io, version_key)
            if not success:
                raise ValueError("Failed to upload version to S3")
        else:
            version_path = os.path.join(settings.VERSIONS_PATH, version_filename)
            with open(version_path, "wb") as f:
                f.write(file_data)
        
        version = FileVersion(
            id=version_id,
            file_id=file_id,
            version_number=new_version,
            filename=version_filename,
            size=file_size,
            created_by=user_id
        )
        
        # Save old version
        old_version_filename = f"{file_id}_v{metadata.version}_{uuid.uuid4()}{file_extension}"
        if settings.STORAGE_BACKEND in ["s3", "minio"]:
            old_key = self._get_storage_key(file_id, metadata.filename, is_version=False)
            old_version_key = self._get_storage_key(file_id, old_version_filename, is_version=True)
            s3_storage.copy_file(old_key, old_version_key)
            # Update current file
            new_stored_filename = f"{file_id}{file_extension}"
            new_key = self._get_storage_key(file_id, new_stored_filename, is_version=False)
            file_io = io.BytesIO(file_data)
            s3_storage.upload_file(file_io, new_key)
        else:
            old_file_path = os.path.join(settings.STORAGE_PATH, metadata.filename)
            old_version_path = os.path.join(settings.VERSIONS_PATH, old_version_filename)
            if os.path.exists(old_file_path):
                shutil.copy(old_file_path, old_version_path)
                os.remove(old_file_path)
            
            new_stored_filename = f"{file_id}{file_extension}"
            new_file_path = os.path.join(settings.STORAGE_PATH, new_stored_filename)
            with open(new_file_path, "wb") as f:
                f.write(file_data)
        
        # Update metadata
        metadata.version = new_version
        if settings.STORAGE_BACKEND not in ["s3", "minio"]:
            metadata.filename = new_stored_filename
        metadata.size = file_size
        metadata.updated_at = datetime.now(UTC)
        
        # Save version to database or memory
        with self._maybe_db() as db:
            if db:
                # Update file metadata
                self.repo.update(db, file_id, version=new_version, size=file_size, updated_at=metadata.updated_at)
                # TODO: Save version to DB
            else:
                if file_id not in self.versions:
                    self.versions[file_id] = []
                self.versions[file_id].append(version)
        
        cache_service.delete(f"file_meta:{file_id}")
        cache_service.invalidate_pattern(f"versions:{file_id}")
        
        return version
    
    def get_file(self, file_id: str) -> Optional[FileMetadata]:
        cached = cache_service.get(f"file_meta:{file_id}")
        if cached:
            return cached
        with self._maybe_db() as db:
            if db:
                row = self.repo.get_by_id(db, file_id)
                if not row:
                    return None
                meta = FileMetadata(
                    id=row.id,
                    filename=row.filename,
                    original_filename=row.original_filename,
                    size=row.size,
                    content_type=row.content_type,
                    owner_id=row.owner_id,
                    owner_email=row.owner_email,
                    version=row.version,
                    is_compressed=row.is_compressed,
                    checksum=row.checksum,
                    folder_id=row.folder_id,
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                )
                cache_service.set(f"file_meta:{file_id}", meta)
                return meta
            else:
                metadata = self.files.get(file_id)
                if metadata:
                    cache_service.set(f"file_meta:{file_id}", metadata)
                return metadata
    
    def get_file_path(self, file_id: str) -> Optional[str]:
        """Get file path or S3 object key"""
        metadata = self.get_file(file_id)
        if not metadata:
            return None
        
        if settings.STORAGE_BACKEND in ["s3", "minio"]:
            return self._get_storage_key(file_id, metadata.filename, is_version=False)
        return os.path.join(settings.STORAGE_PATH, metadata.filename)
    
    def get_presigned_download_url(self, file_id: str, expiration: int = 3600) -> Optional[str]:
        """Get presigned URL for direct download from S3"""
        if settings.STORAGE_BACKEND not in ["s3", "minio"]:
            return None
        
        metadata = self.get_file(file_id)
        if not metadata:
            return None
        
        object_key = self._get_storage_key(file_id, metadata.filename, is_version=False)
        return s3_storage.get_presigned_url(object_key, expiration=expiration)
    
    def get_all_files(self, user_id: Optional[str] = None) -> List[FileMetadata]:
        # Ensure user_id is a string for consistent comparison
        if user_id is not None:
            user_id = str(user_id)
        
        with self._maybe_db() as db:
            if db:
                if user_id:
                    rows = self.repo.list_by_owner(db, user_id)
                    print(f"[StorageService] Querying files for user_id: {user_id}, Found {len(rows)} files")
                    # Debug: Print first few owner_ids to check
                    if rows:
                        print(f"[StorageService] Sample owner_ids: {[r.owner_id for r in rows[:3]]}")
                else:
                    rows = self.repo.list_all(db)
                result: List[FileMetadata] = []
                for r in rows:
                    result.append(FileMetadata(
                        id=r.id,
                        filename=r.filename,
                        original_filename=r.original_filename,
                        size=r.size,
                        content_type=r.content_type,
                        owner_id=r.owner_id,
                        owner_email=r.owner_email,
                        version=r.version,
                        is_compressed=r.is_compressed,
                        checksum=r.checksum,
                        folder_id=r.folder_id,
                        created_at=r.created_at,
                        updated_at=r.updated_at,
                    ))
                return result
            else:
                if user_id:
                    matching_files = [f for f in self.files.values() if str(f.owner_id) == user_id]
                    print(f"[StorageService] In-memory: Querying files for user_id: {user_id}, Found {len(matching_files)} files")
                    return matching_files
                return list(self.files.values())
    
    def delete_file(self, file_id: str) -> bool:
        """Delete a file from storage and metadata"""
        metadata = self.get_file(file_id)
        if not metadata:
            return False
        
        # Delete physical file
        if settings.STORAGE_BACKEND in ["s3", "minio"]:
            # Delete from S3/MinIO
            object_key = self._get_storage_key(file_id, metadata.filename, is_version=False)
            try:
                s3_storage.delete_file(object_key)
            except Exception as e:
                print(f"Error deleting file from S3: {e}")
                # Continue with metadata deletion even if S3 delete fails
        else:
            # Delete from filesystem
            file_path = os.path.join(settings.STORAGE_PATH, metadata.filename)
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    print(f"Error deleting file from filesystem: {e}")
        
        # Delete versions
        versions = self.get_file_versions(file_id)
        for version in versions:
            if settings.STORAGE_BACKEND in ["s3", "minio"]:
                version_key = self._get_storage_key(file_id, version.filename, is_version=True)
                try:
                    s3_storage.delete_file(version_key)
                except Exception as e:
                    print(f"Error deleting version from S3: {e}")
            else:
                version_path = os.path.join(settings.VERSIONS_PATH, version.filename)
                if os.path.exists(version_path):
                    try:
                        os.remove(version_path)
                    except Exception as e:
                        print(f"Error deleting version from filesystem: {e}")
        
        # Delete from database or in-memory
        with self._maybe_db() as db:
            if db:
                file_row = self.repo.get_by_id(db, file_id)
                if file_row:
                    self.repo.delete(db, file_row)
            else:
                # In-memory deletion
                if file_id in self.versions:
                    del self.versions[file_id]
                if file_id in self.files:
                    del self.files[file_id]
        
        # Clear cache
        cache_service.delete(f"file_meta:{file_id}")
        cache_service.invalidate_pattern("files_list")
        
        return True
    
    def get_file_versions(self, file_id: str) -> List[FileVersion]:
        cached = cache_service.get(f"versions:{file_id}")
        if cached:
            return cached
        
        versions = self.versions.get(file_id, [])
        if versions:
            cache_service.set(f"versions:{file_id}", versions)
        return versions
    
    def restore_version(self, file_id: str, version_number: int) -> bool:
        if file_id not in self.files or file_id not in self.versions:
            return False
        
        target_version = None
        for version in self.versions[file_id]:
            if version.version_number == version_number:
                target_version = version
                break
        
        if not target_version:
            return False
        
        metadata = self.files[file_id]
        current_file_path = os.path.join(settings.STORAGE_PATH, metadata.filename)
        version_path = os.path.join(settings.VERSIONS_PATH, target_version.filename)
        
        if not os.path.exists(version_path):
            return False
        
        if os.path.exists(current_file_path):
            os.remove(current_file_path)
        
        shutil.copy(version_path, current_file_path)
        
        metadata.version = version_number
        metadata.size = target_version.size
        metadata.updated_at = datetime.now(UTC)
        
        cache_service.delete(f"file_meta:{file_id}")
        
        return True
    
    def get_storage_stats(self, user_id: Optional[str] = None) -> Dict:
        """Get storage statistics, optionally filtered by user_id"""
        # Get files filtered by user if specified
        files = self.get_all_files(user_id=user_id)
        total_files = len(files)
        total_bytes = sum(f.size for f in files)
        
        # For throughput, we'll use a simple calculation based on user's files
        # In a real system, you might track per-user upload stats
        elapsed_seconds = (datetime.now(UTC) - self.upload_stats["start_time"]).total_seconds()
        throughput_mbps = 0.0
        if elapsed_seconds > 0:
            # Calculate throughput based on user's files if user_id is provided
            if user_id:
                # Estimate: sum of user's file sizes / time since first upload
                if files:
                    oldest_file = min(files, key=lambda f: f.created_at)
                    user_elapsed = (datetime.now(UTC) - oldest_file.created_at).total_seconds()
                    if user_elapsed > 0:
                        throughput_mbps = (total_bytes / user_elapsed) / (1024 * 1024)
            else:
                # System-wide throughput
                throughput_mbps = (self.upload_stats["total_bytes"] / elapsed_seconds) / (1024 * 1024)
        
        return {
            "total_files": total_files,
            "total_storage_bytes": total_bytes,
            "upload_throughput_mbps": throughput_mbps
        }


storage_service = StorageService()
