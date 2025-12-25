from fastapi import APIRouter, HTTPException, Depends, Query
from ..services.quota_service import quota_service
from ..core.security import get_current_user, get_current_admin
from pydantic import BaseModel

router = APIRouter(prefix="/quota", tags=["quota"])


class QuotaResponse(BaseModel):
    used_bytes: int
    quota_bytes: int
    available_bytes: int
    usage_percent: float


class QuotaSetRequest(BaseModel):
    quota_bytes: int


@router.get("/me", response_model=QuotaResponse)
async def get_my_quota(current_user: dict = Depends(get_current_user)):
    """Get current user's storage quota and usage"""
    usage = quota_service.get_user_usage(current_user["sub"])
    return QuotaResponse(**usage)


@router.get("/users/{user_id}", response_model=QuotaResponse)
async def get_user_quota(
    user_id: str,
    current_user: dict = Depends(get_current_admin)
):
    """Get quota for a specific user (admin only)"""
    usage = quota_service.get_user_usage(user_id)
    return QuotaResponse(**usage)


@router.post("/users/{user_id}")
async def set_user_quota(
    user_id: str,
    request: QuotaSetRequest,
    current_user: dict = Depends(get_current_admin)
):
    """Set quota for a user (admin only)"""
    success = quota_service.set_user_quota(user_id, request.quota_bytes)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "Quota updated successfully"}

