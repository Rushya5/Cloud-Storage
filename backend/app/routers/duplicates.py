from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List, Dict
from ..core.security import get_current_user
from ..services.duplicate_service import duplicate_service
from ..services.activity_service import activity_service
from ..schemas.file import FileMetadataResponse

router = APIRouter(prefix="/duplicates", tags=["duplicates"])


@router.get("/", response_model=Dict[str, List[FileMetadataResponse]])
async def find_duplicates(
    current_user: dict = Depends(get_current_user),
    user_only: bool = Query(True, description="Only find duplicates for current user's files")
):
    """
    Find duplicate files by checksum.
    Returns a dictionary mapping checksum to list of duplicate files.
    """
    user_id = current_user["sub"] if user_only else None
    duplicates = duplicate_service.find_duplicates(user_id)
    
    # Convert to response format
    result = {}
    for checksum, files_list in duplicates.items():
        result[checksum] = [FileMetadataResponse(**f.to_dict()) for f in files_list]
    
    return result


@router.get("/stats")
async def get_duplicate_stats(
    current_user: dict = Depends(get_current_user),
    user_only: bool = Query(True, description="Only get stats for current user's files")
):
    """
    Get statistics about duplicate files.
    """
    user_id = current_user["sub"] if user_only else None
    stats = duplicate_service.get_duplicate_stats(user_id)
    return stats


@router.post("/deduplicate")
async def deduplicate_files(
    checksum: str = Query(..., description="Checksum of the duplicate group"),
    keep_file_id: str = Query(..., description="File ID to keep (others will be deleted)"),
    current_user: dict = Depends(get_current_user)
):
    """
    Delete duplicate files, keeping only the specified file.
    Only files owned by the current user can be deduplicated.
    """
    try:
        result = duplicate_service.deduplicate(
            checksum=checksum,
            keep_file_id=keep_file_id,
            user_id=current_user["sub"]
        )
        
        # Log activity
        activity_service.log_activity(
            user_id=current_user["sub"],
            user_email=current_user["email"],
            action="deduplicate",
            resource_type="file",
            resource_id=keep_file_id,
            details=f"Deduplicated {result['deleted_count']} duplicate files, freed {result['freed_space_mb']} MB"
        )
        
        return {
            "message": f"Successfully deduplicated {result['deleted_count']} files",
            **result
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during deduplication: {str(e)}")

