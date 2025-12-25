from typing import Optional, Dict, List
from datetime import datetime, UTC
import uuid
from ..models.folder import Folder


class FolderService:
    def __init__(self):
        self.folders: Dict[str, Folder] = {}
    
    def create_folder(
        self,
        name: str,
        owner_id: str,
        owner_email: str,
        parent_id: Optional[str] = None
    ) -> Folder:
        # Check if parent exists and user has access
        if parent_id:
            parent = self.folders.get(parent_id)
            if not parent:
                raise ValueError("Parent folder not found")
            if parent.owner_id != owner_id:
                raise ValueError("Access denied to parent folder")
        
        folder_id = str(uuid.uuid4())
        folder = Folder(
            id=folder_id,
            name=name,
            owner_id=owner_id,
            owner_email=owner_email,
            parent_id=parent_id
        )
        self.folders[folder_id] = folder
        return folder
    
    def get_folder(self, folder_id: str) -> Optional[Folder]:
        return self.folders.get(folder_id)
    
    def get_folders_by_parent(
        self,
        parent_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> List[Folder]:
        folders = [
            f for f in self.folders.values()
            if f.parent_id == parent_id
        ]
        if user_id:
            folders = [f for f in folders if f.owner_id == user_id]
        return folders
    
    def get_folder_path(self, folder_id: str) -> List[Folder]:
        """Get full path from root to folder"""
        path = []
        current_id = folder_id
        while current_id:
            folder = self.folders.get(current_id)
            if not folder:
                break
            path.insert(0, folder)
            current_id = folder.parent_id
        return path
    
    def delete_folder(self, folder_id: str, user_id: str) -> bool:
        folder = self.folders.get(folder_id)
        if not folder:
            return False
        if folder.owner_id != user_id:
            raise ValueError("Access denied")
        
        # Check for subfolders
        subfolders = self.get_folders_by_parent(parent_id=folder_id)
        if subfolders:
            raise ValueError("Cannot delete folder with subfolders")
        
        del self.folders[folder_id]
        return True
    
    def update_folder(
        self,
        folder_id: str,
        name: Optional[str] = None,
        parent_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Optional[Folder]:
        folder = self.folders.get(folder_id)
        if not folder:
            return None
        
        if user_id and folder.owner_id != user_id:
            raise ValueError("Access denied")
        
        if name is not None:
            folder.name = name
        
        if parent_id is not None:
            # Prevent circular references
            if parent_id == folder_id:
                raise ValueError("Cannot move folder into itself")
            if parent_id:
                parent = self.folders.get(parent_id)
                if not parent:
                    raise ValueError("Parent folder not found")
            folder.parent_id = parent_id
        
        folder.updated_at = datetime.now(UTC)
        return folder
    
    def get_all_folders(self, user_id: Optional[str] = None) -> List[Folder]:
        folders = list(self.folders.values())
        if user_id:
            folders = [f for f in folders if f.owner_id == user_id]
        return folders


folder_service = FolderService()

