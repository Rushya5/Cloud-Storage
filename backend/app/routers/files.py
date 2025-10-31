from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from typing import List, Optional
from ..schemas.file import FileUploadResponse, FileMetadataResponse, FileVersionResponse
from ..services.storage_service import storage_service
from ..services.lock_service import lock_service
from ..core.security import get_current_user
from ..core.config import settings
import os

router = APIRouter(prefix="/files", tags=["files"])


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    compress: bool = Query(False),
    current_user: dict = Depends(get_current_user)
):
    try:
        metadata = await storage_service.save_file(
            file_content=file.file,
            filename=file.filename,
            content_type=file.content_type,
            owner_id=current_user["sub"],
            owner_email=current_user["email"],
            compress=compress
        )
    except ValueError as e:
        if "too large" in str(e).lower():
            raise HTTPException(status_code=413, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    
    return FileUploadResponse(**metadata.to_dict())


@router.get("/", response_model=List[FileMetadataResponse])
async def list_files(
    current_user: dict = Depends(get_current_user),
    all_files: bool = Query(False)
):
    if all_files and current_user.get("is_admin"):
        files = storage_service.get_all_files()
    else:
        files = storage_service.get_all_files(user_id=current_user["sub"])
    
    result = []
    for file in files:
        lock_info = None
        lock = lock_service.get_lock(file.id)
        if lock:
            lock_info = lock.to_dict()
        
        file_dict = file.to_dict()
        file_dict["lock_info"] = lock_info
        result.append(FileMetadataResponse(**file_dict))
    
    return result


@router.get("/{file_id}", response_model=FileMetadataResponse)
async def get_file_metadata(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    lock_info = None
    lock = lock_service.get_lock(file_id)
    if lock:
        lock_info = lock.to_dict()
    
    file_dict = metadata.to_dict()
    file_dict["lock_info"] = lock_info
    return FileMetadataResponse(**file_dict)


@router.get("/{file_id}/download")
async def download_file(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    file_path = storage_service.get_file_path(file_id)
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    
    return FileResponse(
        path=file_path,
        filename=metadata.original_filename,
        media_type=metadata.content_type
    )


@router.delete("/{file_id}")
async def delete_file(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    if lock_service.is_locked(file_id) and not lock_service.is_locked_by_user(file_id, current_user["sub"]):
        raise HTTPException(status_code=423, detail="File is locked by another user")
    
    success = storage_service.delete_file(file_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete file")
    
    lock_service.force_release_lock(file_id)
    
    return {"message": "File deleted successfully"}


@router.get("/{file_id}/versions", response_model=List[FileVersionResponse])
async def list_file_versions(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    versions = storage_service.get_file_versions(file_id)
    return [FileVersionResponse(**v.to_dict()) for v in versions]


@router.post("/{file_id}/versions", response_model=FileVersionResponse)
async def create_new_version(
    file_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    if not lock_service.is_locked_by_user(file_id, current_user["sub"]):
        raise HTTPException(status_code=423, detail="File must be locked before creating a new version")
    
    try:
        version = await storage_service.save_file_version(
            file_id=file_id,
            file_content=file.file,
            filename=file.filename,
            user_id=current_user["sub"]
        )
    except ValueError as e:
        if "too large" in str(e).lower():
            raise HTTPException(status_code=413, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    
    return FileVersionResponse(**version.to_dict())


@router.post("/{file_id}/versions/{version_number}/restore")
async def restore_file_version(
    file_id: str,
    version_number: int,
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    if not lock_service.is_locked_by_user(file_id, current_user["sub"]):
        raise HTTPException(status_code=423, detail="File must be locked before restoring a version")
    
    success = storage_service.restore_version(file_id, version_number)
    if not success:
        raise HTTPException(status_code=404, detail="Version not found")
    
    return {"message": f"Restored to version {version_number}"}
