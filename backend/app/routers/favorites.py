from fastapi import APIRouter, HTTPException, Depends
from typing import List
from ..services.favorite_service import favorite_service
from ..services.storage_service import storage_service
from ..core.security import get_current_user
from ..schemas.file import FileMetadataResponse

router = APIRouter(prefix="/favorites", tags=["favorites"])


@router.post("/files/{file_id}")
async def add_favorite(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Add file to favorites"""
    # Verify file exists
    file = storage_service.get_file(file_id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    success = favorite_service.add_favorite(current_user["sub"], file_id)
    if not success:
        raise HTTPException(status_code=400, detail="File already in favorites")
    
    return {"message": "File added to favorites"}


@router.delete("/files/{file_id}")
async def remove_favorite(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove file from favorites"""
    success = favorite_service.remove_favorite(current_user["sub"], file_id)
    if not success:
        raise HTTPException(status_code=404, detail="File not in favorites")
    
    return {"message": "File removed from favorites"}


@router.get("/", response_model=List[FileMetadataResponse])
async def get_favorites(current_user: dict = Depends(get_current_user)):
    """Get all favorite files"""
    favorite_ids = favorite_service.get_favorites(current_user["sub"])
    files = [storage_service.get_file(fid) for fid in favorite_ids]
    files = [f for f in files if f is not None]
    
    result = []
    for file in files:
        file_dict = file.to_dict()
        file_dict["lock_info"] = None
        file_dict["tags"] = []
        result.append(FileMetadataResponse(**file_dict))
    
    return result

