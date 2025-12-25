from fastapi import APIRouter, HTTPException, status, Depends, Query
from typing import List, Optional
from ..schemas.tag import TagCreate, TagResponse, TagFileRequest, TagFileResponse, FileTagsResponse
from ..services.tag_service import tag_service
from ..services.storage_service import storage_service
from ..core.security import get_current_user

router = APIRouter(prefix="/tags", tags=["tags"])


@router.post("", response_model=TagResponse, status_code=status.HTTP_201_CREATED)
async def create_tag(
    tag_data: TagCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new tag"""
    tag = tag_service.create_tag(
        name=tag_data.name,
        color=tag_data.color,
        owner_id=current_user["sub"]
    )
    return TagResponse(**tag.to_dict())


@router.get("", response_model=List[TagResponse])
async def list_tags(
    current_user: dict = Depends(get_current_user)
):
    """Get all available tags (global + user's tags)"""
    tags = tag_service.get_all_tags(owner_id=current_user["sub"])
    return [TagResponse(**tag.to_dict()) for tag in tags]


@router.get("/{tag_id}", response_model=TagResponse)
async def get_tag(
    tag_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific tag"""
    tag = tag_service.get_tag(tag_id)
    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found"
        )
    return TagResponse(**tag.to_dict())


@router.delete("/{tag_id}")
async def delete_tag(
    tag_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a tag (only if user owns it)"""
    success = tag_service.delete_tag(tag_id, current_user["sub"])
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found or access denied"
        )
    return {"message": "Tag deleted successfully"}


@router.post("/files/{file_id}", response_model=TagFileResponse)
async def add_tag_to_file(
    file_id: str,
    request: TagFileRequest,
    current_user: dict = Depends(get_current_user)
):
    """Add a tag to a file"""
    # Verify file exists and user has access
    file = storage_service.get_file(file_id)
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    if file.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Verify tag exists
    tag = tag_service.get_tag(request.tag_id)
    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found"
        )
    
    # Check if tag is accessible (global or user's tag)
    if tag.owner_id and tag.owner_id != current_user["sub"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this tag"
        )
    
    success = tag_service.add_tag_to_file(file_id, request.tag_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to add tag to file"
        )
    
    tags = tag_service.get_file_tags(file_id)
    return TagFileResponse(
        message="Tag added successfully",
        tags=[TagResponse(**tag.to_dict()) for tag in tags]
    )


@router.delete("/files/{file_id}/{tag_id}")
async def remove_tag_from_file(
    file_id: str,
    tag_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a tag from a file"""
    # Verify file exists and user has access
    file = storage_service.get_file(file_id)
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    if file.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    success = tag_service.remove_tag_from_file(file_id, tag_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to remove tag from file"
        )
    
    return {"message": "Tag removed successfully"}


@router.get("/files/{file_id}", response_model=FileTagsResponse)
async def get_file_tags(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get all tags for a file"""
    # Verify file exists and user has access
    file = storage_service.get_file(file_id)
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    if file.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    tags = tag_service.get_file_tags(file_id)
    return FileTagsResponse(
        file_id=file_id,
        tags=[TagResponse(**tag.to_dict()) for tag in tags]
    )

