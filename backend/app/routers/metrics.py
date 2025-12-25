from fastapi import APIRouter, Depends, Query
from ..schemas.file import MetricsResponse
from ..services.cache_service import cache_service
from ..services.lock_service import lock_service
from ..services.storage_service import storage_service
from ..core.security import get_current_user

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/", response_model=MetricsResponse)
async def get_metrics(
    all_users: bool = False,
    current_user: dict = Depends(get_current_user)
):
    """
    Get performance metrics.
    - Regular users: See only their own metrics
    - Admins: Can see all metrics by setting all_users=true
    """
    user_id = str(current_user.get("sub"))  # Ensure user_id is a string
    is_admin = current_user.get("is_admin", False)
    
    # If admin wants to see all metrics, pass None (no filter)
    # Otherwise, filter by current user
    filter_user_id = None if (is_admin and all_users) else user_id
    
    # Debug logging
    print(f"[Metrics] User ID: {user_id}, Filter User ID: {filter_user_id}, Is Admin: {is_admin}, All Users: {all_users}")
    
    cache_stats = cache_service.get_stats()
    storage_stats = storage_service.get_storage_stats(user_id=filter_user_id)
    active_locks = lock_service.get_all_locks(user_id=filter_user_id)
    
    # Debug logging
    print(f"[Metrics] Total files found: {storage_stats['total_files']}, Storage bytes: {storage_stats['total_storage_bytes']}")
    
    return MetricsResponse(
        cache_hit_ratio=cache_stats["hit_ratio"],
        cache_hits=cache_stats["hits"],
        cache_misses=cache_stats["misses"],
        active_locks=len(active_locks),
        total_files=storage_stats["total_files"],
        total_storage_bytes=storage_stats["total_storage_bytes"],
        upload_throughput_mbps=storage_stats["upload_throughput_mbps"]
    )
