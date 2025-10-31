from fastapi import APIRouter, Depends, HTTPException
from typing import List
from ..schemas.file import FileLockRequest, FileLockResponse
from ..services.lock_service import lock_service
from ..services.storage_service import storage_service
from ..services.websocket_service import ws_manager
from ..core.security import get_current_user, get_current_admin

router = APIRouter(prefix="/locks", tags=["locks"])


@router.post("/acquire", response_model=FileLockResponse)
async def acquire_lock(
    request: FileLockRequest,
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(request.file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        lock = lock_service.acquire_lock(
            file_id=request.file_id,
            user_id=current_user["sub"],
            user_email=current_user["email"]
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
