from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional
from ..schemas.folder import FolderCreate, FolderUpdate, FolderResponse
from ..services.folder_service import folder_service
from ..services.lock_service import lock_service
from ..core.security import get_current_user

router = APIRouter(prefix="/folders", tags=["folders"])


@router.post("/", response_model=FolderResponse, status_code=201)
async def create_folder(
    folder_data: FolderCreate,
    current_user: dict = Depends(get_current_user)
):
    # Check if parent folder is locked
    if folder_data.parent_id:
        parent_lock = lock_service.get_folder_lock(folder_data.parent_id)
        if parent_lock and parent_lock.user_id != current_user["sub"]:
            raise HTTPException(
                status_code=423,
                detail=f"Parent folder is locked by {parent_lock.user_email}"
            )
    
    try:
        folder = folder_service.create_folder(
            name=folder_data.name,
            owner_id=current_user["sub"],
            owner_email=current_user["email"],
            parent_id=folder_data.parent_id
        )
        return FolderResponse(**folder.to_dict())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[FolderResponse])
async def list_folders(
    parent_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    folders = folder_service.get_folders_by_parent(
        parent_id=parent_id,
        user_id=current_user["sub"]
    )
    return [FolderResponse(**f.to_dict()) for f in folders]


@router.get("/{folder_id}", response_model=FolderResponse)
async def get_folder(
    folder_id: str,
    current_user: dict = Depends(get_current_user)
):
    folder = folder_service.get_folder(folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    # Check access
    if folder.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    return FolderResponse(**folder.to_dict())


@router.put("/{folder_id}", response_model=FolderResponse)
async def update_folder(
    folder_id: str,
    folder_data: FolderUpdate,
    current_user: dict = Depends(get_current_user)
):
    # Check if folder is locked
    folder_lock = lock_service.get_folder_lock(folder_id)
    if folder_lock and folder_lock.user_id != current_user["sub"]:
        raise HTTPException(
            status_code=423,
            detail=f"Folder is locked by {folder_lock.user_email}"
        )
    
    # Check if new parent folder is locked (if moving folder)
    if folder_data.parent_id and folder_data.parent_id != folder_id:
        parent_lock = lock_service.get_folder_lock(folder_data.parent_id)
        if parent_lock and parent_lock.user_id != current_user["sub"]:
            raise HTTPException(
                status_code=423,
                detail=f"Target parent folder is locked by {parent_lock.user_email}"
            )
    
    try:
        folder = folder_service.update_folder(
            folder_id=folder_id,
            name=folder_data.name,
            parent_id=folder_data.parent_id,
            user_id=current_user["sub"]
        )
        if not folder:
            raise HTTPException(status_code=404, detail="Folder not found")
        return FolderResponse(**folder.to_dict())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{folder_id}")
async def delete_folder(
    folder_id: str,
    current_user: dict = Depends(get_current_user)
):
    # Check if folder is locked
    folder_lock = lock_service.get_folder_lock(folder_id)
    if folder_lock and folder_lock.user_id != current_user["sub"]:
        raise HTTPException(
            status_code=423,
            detail=f"Folder is locked by {folder_lock.user_email}"
        )
    
    try:
        success = folder_service.delete_folder(folder_id, current_user["sub"])
        if not success:
            raise HTTPException(status_code=404, detail="Folder not found")
        
        # Release the lock if it exists (user owns it, so safe to release)
        lock_service.release_folder_lock(folder_id, current_user["sub"])
        
        return {"message": "Folder deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{folder_id}/path", response_model=List[FolderResponse])
async def get_folder_path(
    folder_id: str,
    current_user: dict = Depends(get_current_user)
):
    folder = folder_service.get_folder(folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    if folder.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    path = folder_service.get_folder_path(folder_id)
    return [FolderResponse(**f.to_dict()) for f in path]

