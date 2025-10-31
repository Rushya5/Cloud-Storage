from typing import Optional, Dict, List, BinaryIO
import os
import uuid
import hashlib
import gzip
import shutil
from datetime import datetime
from pathlib import Path
from ..models.file import FileMetadata, FileVersion
from ..core.config import settings
from .cache_service import cache_service


class StorageService:
    def __init__(self):
        self.files: Dict[str, FileMetadata] = {}
        self.versions: Dict[str, List[FileVersion]] = {}
        self.upload_stats = {"total_bytes": 0, "start_time": datetime.utcnow()}
        
        os.makedirs(settings.STORAGE_PATH, exist_ok=True)
        os.makedirs(settings.VERSIONS_PATH, exist_ok=True)
    
    def _compute_checksum(self, file_path: str) -> str:
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    async def save_file(
        self,
        file_content: BinaryIO,
        filename: str,
        content_type: str,
        owner_id: str,
        owner_email: str,
        compress: bool = False
    ) -> FileMetadata:
        file_id = str(uuid.uuid4())
        file_extension = Path(filename).suffix
        stored_filename = f"{file_id}{file_extension}"
        file_path = os.path.join(settings.STORAGE_PATH, stored_filename)
        
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file_content, f)
        
        file_size = os.path.getsize(file_path)
        
        if file_size > settings.max_file_size_bytes:
            os.remove(file_path)
            raise ValueError(f"File too large: {file_size} bytes exceeds maximum of {settings.max_file_size_bytes} bytes")
        
        if compress and settings.ENABLE_COMPRESSION:
            compressed_path = f"{file_path}.gz"
            with open(file_path, "rb") as f_in:
                with gzip.open(compressed_path, "wb") as f_out:
                    shutil.copyfileobj(f_in, f_out)
            os.remove(file_path)
            stored_filename = f"{stored_filename}.gz"
            file_size = os.path.getsize(compressed_path)
        
        checksum = self._compute_checksum(
            os.path.join(settings.STORAGE_PATH, stored_filename)
        )
        
        metadata = FileMetadata(
            id=file_id,
            filename=stored_filename,
            original_filename=filename,
            size=file_size,
            content_type=content_type,
            owner_id=owner_id,
            owner_email=owner_email,
            version=1,
            is_compressed=compress,
            checksum=checksum
        )
        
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
        if file_id not in self.files:
            raise ValueError("File not found")
        
        metadata = self.files[file_id]
        new_version = metadata.version + 1
        
        version_id = str(uuid.uuid4())
        file_extension = Path(filename).suffix
        version_filename = f"{file_id}_v{new_version}_{version_id}{file_extension}"
        version_path = os.path.join(settings.VERSIONS_PATH, version_filename)
        
        with open(version_path, "wb") as f:
            shutil.copyfileobj(file_content, f)
        
        file_size = os.path.getsize(version_path)
        
        if file_size > settings.max_file_size_bytes:
            os.remove(version_path)
            raise ValueError(f"File too large: {file_size} bytes exceeds maximum of {settings.max_file_size_bytes} bytes")
        
        version = FileVersion(
            id=version_id,
            file_id=file_id,
            version_number=new_version,
            filename=version_filename,
            size=file_size,
            created_by=user_id
        )
        
        if file_id not in self.versions:
            self.versions[file_id] = []
        self.versions[file_id].append(version)
        
        old_file_path = os.path.join(settings.STORAGE_PATH, metadata.filename)
        old_version_filename = f"{file_id}_v{metadata.version}_{uuid.uuid4()}{file_extension}"
        old_version_path = os.path.join(settings.VERSIONS_PATH, old_version_filename)
        if os.path.exists(old_file_path):
            shutil.copy(old_file_path, old_version_path)
            os.remove(old_file_path)
        
        new_stored_filename = f"{file_id}{file_extension}"
        new_file_path = os.path.join(settings.STORAGE_PATH, new_stored_filename)
        shutil.copy(version_path, new_file_path)
        
        metadata.version = new_version
        metadata.filename = new_stored_filename
        metadata.size = file_size
        metadata.updated_at = datetime.utcnow()
        
        cache_service.delete(f"file_meta:{file_id}")
        cache_service.invalidate_pattern(f"versions:{file_id}")
        
        return version
    
    def get_file(self, file_id: str) -> Optional[FileMetadata]:
        cached = cache_service.get(f"file_meta:{file_id}")
        if cached:
            return cached
        
        metadata = self.files.get(file_id)
        if metadata:
            cache_service.set(f"file_meta:{file_id}", metadata)
        return metadata
    
    def get_file_path(self, file_id: str) -> Optional[str]:
        metadata = self.get_file(file_id)
        if not metadata:
            return None
        return os.path.join(settings.STORAGE_PATH, metadata.filename)
    
    def get_all_files(self, user_id: Optional[str] = None) -> List[FileMetadata]:
        if user_id:
            return [f for f in self.files.values() if f.owner_id == user_id]
        return list(self.files.values())
    
    def delete_file(self, file_id: str) -> bool:
        metadata = self.files.get(file_id)
        if not metadata:
            return False
        
        file_path = os.path.join(settings.STORAGE_PATH, metadata.filename)
        if os.path.exists(file_path):
            os.remove(file_path)
        
        if file_id in self.versions:
            for version in self.versions[file_id]:
                version_path = os.path.join(settings.VERSIONS_PATH, version.filename)
                if os.path.exists(version_path):
                    os.remove(version_path)
            del self.versions[file_id]
        
        del self.files[file_id]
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
        metadata.updated_at = datetime.utcnow()
        
        cache_service.delete(f"file_meta:{file_id}")
        
        return True
    
    def get_storage_stats(self) -> Dict:
        total_files = len(self.files)
        total_bytes = sum(f.size for f in self.files.values())
        
        elapsed_seconds = (datetime.utcnow() - self.upload_stats["start_time"]).total_seconds()
        throughput_mbps = 0.0
        if elapsed_seconds > 0:
            throughput_mbps = (self.upload_stats["total_bytes"] / elapsed_seconds) / (1024 * 1024)
        
        return {
            "total_files": total_files,
            "total_storage_bytes": total_bytes,
            "upload_throughput_mbps": throughput_mbps
        }


storage_service = StorageService()
