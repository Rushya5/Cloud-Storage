from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List
from ..schemas.share import ShareCreate, ShareResponse, ShareByTokenResponse
from ..services.sharing_service import sharing_service
from ..services.storage_service import storage_service
from ..services.user_service import user_service
from ..core.security import get_current_user
from ..models.share import Permission

router = APIRouter(prefix="/shares", tags=["sharing"])


@router.post("/", response_model=ShareResponse, status_code=201)
async def create_share(
    share_data: ShareCreate,
    current_user: dict = Depends(get_current_user)
):
    # Verify file exists and user owns it
    file = storage_service.get_file(share_data.file_id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    if file.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    # If sharing with specific user, verify they exist
    shared_with_id = None
    if share_data.shared_with_email and not share_data.is_public:
        shared_user = user_service.get_user_by_email(share_data.shared_with_email)
        if not shared_user:
            raise HTTPException(status_code=404, detail="User not found")
        shared_with_id = shared_user.id
    
    try:
        share = sharing_service.create_share(
            file_id=share_data.file_id,
            shared_by_id=current_user["sub"],
            shared_by_email=current_user["email"],
            shared_with_id=shared_with_id,
            shared_with_email=share_data.shared_with_email,
            permission=share_data.permission,
            is_public=share_data.is_public,
            expires_in_days=share_data.expires_in_days
        )
        return ShareResponse(**share.to_dict())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/file/{file_id}", response_model=List[ShareResponse])
async def get_file_shares(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    file = storage_service.get_file(file_id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    if file.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    shares = sharing_service.get_file_shares(file_id)
    return [ShareResponse(**s.to_dict()) for s in shares]


@router.get("/shared-with-me", response_model=List[dict])
async def get_shared_files(current_user: dict = Depends(get_current_user)):
    """Get files shared with current user with full metadata and permission info"""
    file_ids = sharing_service.get_shared_files(current_user["sub"])
    files = []
    for file_id in file_ids:
        file = storage_service.get_file(file_id)
        if file:
            file_dict = file.to_dict()
            # Add share permission info
            permission = sharing_service.get_user_share_permission(file_id, current_user["sub"])
            if permission:
                file_dict["share_permission"] = permission.value
            files.append(file_dict)
    return files


@router.get("/token/{token}", response_model=ShareByTokenResponse)
async def get_share_by_token(token: str):
    share = sharing_service.get_share_by_token(token)
    if not share:
        raise HTTPException(status_code=404, detail="Share not found or expired")
    
    file = storage_service.get_file(share.file_id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    return ShareByTokenResponse(
        share=ShareResponse(**share.to_dict()),
        file=file.to_dict()
    )


@router.delete("/{share_id}")
async def delete_share(
    share_id: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        success = sharing_service.delete_share(share_id, current_user["sub"])
        if not success:
            raise HTTPException(status_code=404, detail="Share not found")
        return {"message": "Share deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))

