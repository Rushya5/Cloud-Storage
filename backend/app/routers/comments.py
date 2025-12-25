from fastapi import APIRouter, HTTPException, status, Depends
from typing import List
from ..schemas.comment import CommentCreate, CommentUpdate, CommentResponse
from ..services.comment_service import comment_service
from ..services.storage_service import storage_service
from ..services.websocket_service import ws_manager
from ..core.security import get_current_user

router = APIRouter(prefix="/comments", tags=["comments"])


@router.post("/files/{file_id}", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(
    file_id: str,
    comment_data: CommentCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a comment on a file"""
    # Verify file exists and user has access
    file = storage_service.get_file(file_id)
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Check if parent comment exists
    if comment_data.parent_id:
        parent = comment_service.get_comment(comment_data.parent_id)
        if not parent or parent.file_id != file_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid parent comment"
            )
    
    comment = comment_service.create_comment(
        file_id=file_id,
        user_id=current_user["sub"],
        user_email=current_user["email"],
        content=comment_data.content,
        parent_id=comment_data.parent_id
    )
    
    # Notify via WebSocket
    await ws_manager.broadcast({
        "type": "comment_created",
        "file_id": file_id,
        "comment": comment.to_dict(),
        "user_id": current_user["sub"],
        "user_email": current_user["email"]
    })
    
    # Notify mentioned users
    for mention in comment.mentions:
        await ws_manager.broadcast({
            "type": "mention",
            "file_id": file_id,
            "comment_id": comment.id,
            "mentioned": mention,
            "user_email": current_user["email"]
        })
    
    return CommentResponse(**comment.to_dict())


@router.get("/files/{file_id}", response_model=List[CommentResponse])
async def get_file_comments(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get all comments for a file"""
    # Verify file exists and user has access
    file = storage_service.get_file(file_id)
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    comments = comment_service.get_file_comments(file_id)
    return [CommentResponse(**comment.to_dict()) for comment in comments]


@router.put("/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: str,
    comment_data: CommentUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update a comment"""
    comment = comment_service.update_comment(
        comment_id=comment_id,
        content=comment_data.content,
        user_id=current_user["sub"]
    )
    
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found or access denied"
        )
    
    # Notify via WebSocket
    await ws_manager.broadcast({
        "type": "comment_updated",
        "file_id": comment.file_id,
        "comment": comment.to_dict()
    })
    
    return CommentResponse(**comment.to_dict())


@router.delete("/{comment_id}")
async def delete_comment(
    comment_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a comment"""
    comment = comment_service.get_comment(comment_id)
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found"
        )
    
    success = comment_service.delete_comment(
        comment_id=comment_id,
        user_id=current_user["sub"],
        is_admin=current_user.get("is_admin", False)
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Notify via WebSocket
    await ws_manager.broadcast({
        "type": "comment_deleted",
        "file_id": comment.file_id,
        "comment_id": comment_id
    })
    
    return {"message": "Comment deleted successfully"}

