from fastapi import APIRouter, Depends, HTTPException
from typing import List
from ..schemas.file import FileLockRequest, FolderLockRequest, FileLockResponse
from ..services.lock_service import lock_service
from ..services.storage_service import storage_service
from ..services.folder_service import folder_service
from ..services.user_service import user_service
from ..services.websocket_service import ws_manager
from ..core.security import get_current_user, get_current_admin

router = APIRouter(prefix="/locks", tags=["locks"])


@router.post("/acquire", response_model=FileLockResponse)
async def acquire_lock(
    request: FileLockRequest,
    current_user: dict = Depends(get_current_user)
):
    # Password is required for locking (this will be the file-specific lock password)
    if not request.password:
        raise HTTPException(status_code=400, detail="Lock password is required for this file")
    
    metadata = storage_service.get_file(request.file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Validate duration_hours if provided (1 hour to 720 hours = 30 days)
    ttl_seconds = None
    if request.duration_hours is not None:
        if request.duration_hours < 1 or request.duration_hours > 720:
            raise HTTPException(status_code=400, detail="Duration must be between 1 and 720 hours (30 days)")
        ttl_seconds = request.duration_hours * 3600  # Convert hours to seconds
    
    # Allow any authenticated user to attempt acquiring the lock;
    # lock conflicts will be surfaced as 423 by the lock service
    # The password provided will be stored as the file-specific lock password
    
    try:
        lock = lock_service.acquire_lock(
            file_id=request.file_id,
            user_id=current_user["sub"],
            user_email=current_user["email"],
            lock_password=request.password,  # Store file-specific password
            ttl=ttl_seconds
        )
    except ValueError as e:
        raise HTTPException(status_code=423, detail=str(e))
    
    await ws_manager.notify_lock_acquired(
        file_id=request.file_id,
        user_id=current_user["sub"],
        user_email=current_user["email"]
    )
    
    return FileLockResponse(**lock.to_dict())


@router.post("/release")
async def release_lock(
    request: FileLockRequest,
    current_user: dict = Depends(get_current_user)
):
    # Verify file-specific lock password before unlocking
    if not request.password:
        raise HTTPException(status_code=400, detail="File lock password is required")
    
    # Verify the file-specific lock password
    if not lock_service.verify_lock_password(request.file_id, request.password):
        raise HTTPException(status_code=401, detail="Invalid file lock password")
    
    try:
        success = lock_service.release_lock(request.file_id, current_user["sub"])
        if not success:
            raise HTTPException(status_code=404, detail="Lock not found")
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))
    
    await ws_manager.notify_lock_released(
        file_id=request.file_id,
        user_id=current_user["sub"]
    )
    
    return {"message": "Lock released successfully"}


@router.post("/force-release")
async def force_release_lock(
    request: FileLockRequest,
    current_user: dict = Depends(get_current_admin)
):
    success = lock_service.force_release_lock(request.file_id)
    if not success:
        raise HTTPException(status_code=404, detail="Lock not found")
    
    await ws_manager.notify_lock_released(
        file_id=request.file_id,
        user_id="admin"
    )
    
    return {"message": "Lock force-released successfully"}


@router.get("/", response_model=List[FileLockResponse])
async def list_all_locks(current_user: dict = Depends(get_current_user)):
    locks = lock_service.get_all_locks()
    return [FileLockResponse(**lock.to_dict()) for lock in locks]


@router.get("/{file_id}", response_model=FileLockResponse)
async def get_lock_status(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    lock = lock_service.get_lock(file_id)
    if not lock:
        raise HTTPException(status_code=404, detail="No active lock for this file")
    
    return FileLockResponse(**lock.to_dict())


# Folder lock endpoints - available to all authenticated users
@router.post("/folders/acquire", response_model=FileLockResponse)
async def acquire_folder_lock(
    request: FolderLockRequest,
    current_user: dict = Depends(get_current_user)
):
    """Acquire a lock on a folder. All authenticated users can lock folders."""
    # Password is required for locking (this will be the folder-specific lock password)
    if not request.password:
        raise HTTPException(status_code=400, detail="Lock password is required for this folder")
    
    folder = folder_service.get_folder(request.folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    # Check access - user must own the folder or have admin access
    if folder.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied to this folder")
    
    # Validate duration_hours if provided (1 hour to 720 hours = 30 days)
    ttl_seconds = None
    if request.duration_hours is not None:
        if request.duration_hours < 1 or request.duration_hours > 720:
            raise HTTPException(status_code=400, detail="Duration must be between 1 and 720 hours (30 days)")
        ttl_seconds = request.duration_hours * 3600  # Convert hours to seconds
    
    try:
        lock = lock_service.acquire_folder_lock(
            folder_id=request.folder_id,
            user_id=current_user["sub"],
            user_email=current_user["email"],
            lock_password=request.password,  # Store folder-specific password
            ttl=ttl_seconds
        )
    except ValueError as e:
        raise HTTPException(status_code=423, detail=str(e))
    
    await ws_manager.notify_lock_acquired(
        file_id=request.folder_id,
        user_id=current_user["sub"],
        user_email=current_user["email"]
    )
    
    return FileLockResponse(**lock.to_dict())


@router.post("/folders/release")
async def release_folder_lock(
    request: FolderLockRequest,
    current_user: dict = Depends(get_current_user)
):
    """Release a folder lock. All authenticated users can release their own locks."""
    # Verify folder-specific lock password before unlocking
    if not request.password:
        raise HTTPException(status_code=400, detail="Folder lock password is required")
    
    # Verify the folder-specific lock password
    if not lock_service.verify_folder_lock_password(request.folder_id, request.password):
        raise HTTPException(status_code=401, detail="Invalid folder lock password")
    
    try:
        success = lock_service.release_folder_lock(request.folder_id, current_user["sub"])
        if not success:
            raise HTTPException(status_code=404, detail="Lock not found")
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))
    
    await ws_manager.notify_lock_released(
        file_id=request.folder_id,
        user_id=current_user["sub"]
    )
    
    return {"message": "Folder lock released successfully"}


@router.post("/folders/force-release")
async def force_release_folder_lock(
    request: FolderLockRequest,
    current_user: dict = Depends(get_current_admin)
):
    """Force release a folder lock. Admin only."""
    success = lock_service.force_release_folder_lock(request.folder_id)
    if not success:
        raise HTTPException(status_code=404, detail="Lock not found")
    
    await ws_manager.notify_lock_released(
        file_id=request.folder_id,
        user_id="admin"
    )
    
    return {"message": "Folder lock force-released successfully"}


@router.get("/folders/{folder_id}", response_model=FileLockResponse)
async def get_folder_lock_status(
    folder_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get lock status for a folder. All authenticated users can check lock status."""
    lock = lock_service.get_folder_lock(folder_id)
    if not lock:
        raise HTTPException(status_code=404, detail="No active lock for this folder")
    
    return FileLockResponse(**lock.to_dict())
