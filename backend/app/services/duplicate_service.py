from typing import Dict, List, Optional
from collections import defaultdict
from ..models.file import FileMetadata
from ..services.storage_service import storage_service
from ..services.sharing_service import sharing_service
from ..services.lock_service import lock_service
from ..db.database import get_db
from ..db.repositories import FileRepository
from contextlib import contextmanager
try:
    from sqlalchemy.orm import Session
except Exception:
    Session = None
from ..core.config import settings


class DuplicateService:
    def __init__(self):
        self.repo = FileRepository()
    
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
    
    def find_duplicates(self, user_id: Optional[str] = None) -> Dict[str, List[FileMetadata]]:
        """
        Find duplicate files by checksum.
        Returns a dictionary mapping checksum to list of files with that checksum.
        Only includes checksums with 2+ files (actual duplicates).
        
        Args:
            user_id: If provided, only find duplicates for this user's files
        
        Returns:
            Dict[str, List[FileMetadata]]: checksum -> list of duplicate files
        """
        duplicates: Dict[str, List[FileMetadata]] = defaultdict(list)
        
        with self._maybe_db() as db:
            if db:
                # Use database
                if user_id:
                    files = self.repo.list_by_owner(db, user_id)
                else:
                    files = self.repo.list_all(db)
                
                # Group by checksum
                checksum_groups: Dict[str, List] = defaultdict(list)
                for file_row in files:
                    if file_row.checksum:  # Only consider files with checksum
                        checksum_groups[file_row.checksum].append(file_row)
                
                # Convert to FileMetadata and filter duplicates (2+ files)
                for checksum, file_rows in checksum_groups.items():
                    if len(file_rows) > 1:  # Only duplicates
                        for file_row in file_rows:
                            metadata = FileMetadata(
                                id=file_row.id,
                                filename=file_row.filename,
                                original_filename=file_row.original_filename,
                                size=file_row.size,
                                content_type=file_row.content_type,
                                owner_id=file_row.owner_id,
                                owner_email=file_row.owner_email,
                                version=file_row.version,
                                is_compressed=file_row.is_compressed,
                                checksum=file_row.checksum,
                                folder_id=file_row.folder_id,
                                created_at=file_row.created_at,
                                updated_at=file_row.updated_at
                            )
                            duplicates[checksum].append(metadata)
            else:
                # Use in-memory storage
                all_files = list(storage_service.files.values())
                
                # Filter by user if specified
                if user_id:
                    all_files = [f for f in all_files if f.owner_id == user_id]
                
                # Group by checksum
                checksum_groups: Dict[str, List[FileMetadata]] = defaultdict(list)
                for file_metadata in all_files:
                    if file_metadata.checksum:  # Only consider files with checksum
                        checksum_groups[file_metadata.checksum].append(file_metadata)
                
                # Filter duplicates (2+ files)
                for checksum, files_list in checksum_groups.items():
                    if len(files_list) > 1:  # Only duplicates
                        duplicates[checksum] = files_list
        
        return dict(duplicates)
    
    def get_duplicate_stats(self, user_id: Optional[str] = None) -> Dict:
        """
        Get statistics about duplicate files.
        
        Returns:
            Dict with stats about duplicates
        """
        duplicates = self.find_duplicates(user_id)
        
        total_duplicate_groups = len(duplicates)
        total_duplicate_files = sum(len(files) for files in duplicates.values())
        total_wasted_space = 0
        
        # Calculate wasted space (size of duplicates - size of originals)
        for checksum, files_list in duplicates.items():
            if files_list:
                file_size = files_list[0].size  # All duplicates have same size
                # Wasted space = (number of duplicates - 1) * file_size
                wasted_space = (len(files_list) - 1) * file_size
                total_wasted_space += wasted_space
        
        return {
            "total_duplicate_groups": total_duplicate_groups,
            "total_duplicate_files": total_duplicate_files,
            "total_wasted_space_bytes": total_wasted_space,
            "total_wasted_space_mb": round(total_wasted_space / (1024 * 1024), 2),
            "total_wasted_space_gb": round(total_wasted_space / (1024 * 1024 * 1024), 2)
        }
    
    def deduplicate(self, checksum: str, keep_file_id: str, user_id: str) -> Dict:
        """
        Delete duplicate files, keeping only the specified file.
        
        Args:
            checksum: The checksum of the duplicate group
            keep_file_id: The file ID to keep (all others will be deleted)
            user_id: The user performing the deduplication (must own the files)
        
        Returns:
            Dict with deduplication results
        """
        duplicates = self.find_duplicates(user_id)
        
        if checksum not in duplicates:
            raise ValueError(f"No duplicates found for checksum: {checksum}")
        
        duplicate_files = duplicates[checksum]
        
        # Verify user owns all files
        for file_meta in duplicate_files:
            if file_meta.owner_id != user_id:
                raise ValueError("User does not own all duplicate files")
        
        # Find the file to keep
        keep_file = None
        files_to_delete = []
        
        for file_meta in duplicate_files:
            if file_meta.id == keep_file_id:
                keep_file = file_meta
            else:
                files_to_delete.append(file_meta)
        
        if not keep_file:
            raise ValueError(f"File {keep_file_id} not found in duplicate group")
        
        # Delete duplicate files
        deleted_count = 0
        deleted_size = 0
        deleted_file_ids = []
        
        for file_meta in files_to_delete:
            try:
                # Release any locks on the file
                lock_service.force_release_lock(file_meta.id)
                
                # Delete file shares
                sharing_service.delete_file_shares(file_meta.id)
                
                # Delete file using storage service
                storage_service.delete_file(file_meta.id)
                deleted_count += 1
                deleted_size += file_meta.size
                deleted_file_ids.append(file_meta.id)
            except Exception as e:
                print(f"Error deleting file {file_meta.id}: {e}")
        
        return {
            "kept_file_id": keep_file_id,
            "kept_file_name": keep_file.original_filename,
            "deleted_count": deleted_count,
            "deleted_file_ids": deleted_file_ids,
            "freed_space_bytes": deleted_size,
            "freed_space_mb": round(deleted_size / (1024 * 1024), 2)
        }


duplicate_service = DuplicateService()

