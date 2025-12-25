from fastapi import APIRouter, Depends, Query, HTTPException
from typing import List, Optional
from ..schemas.activity import ActivityResponse
from ..services.activity_service import activity_service
from ..core.security import get_current_user, get_current_admin

router = APIRouter(prefix="/activity", tags=["activity"])


@router.get("/me", response_model=List[ActivityResponse])
async def get_my_activities(
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(get_current_user)
):
    """Get current user's activity feed"""
    activities = activity_service.get_user_activities(current_user["sub"], limit)
    return [ActivityResponse(**activity) for activity in activities]


@router.get("/recent", response_model=List[ActivityResponse])
async def get_recent_activities(
    limit: int = Query(100, ge=1, le=500),
    current_user: dict = Depends(get_current_admin)
):
    """Get recent activities (admin only)"""
    activities = activity_service.get_recent_activities(limit)
    return [ActivityResponse(**activity) for activity in activities]


@router.get("/resource/{resource_type}/{resource_id}", response_model=List[ActivityResponse])
async def get_resource_activities(
    resource_type: str,
    resource_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get activities for a specific resource"""
    activities = activity_service.get_resource_activities(resource_type, resource_id)
    return [ActivityResponse(**activity) for activity in activities]

