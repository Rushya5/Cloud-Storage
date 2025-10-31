from fastapi import APIRouter, Depends
from ..schemas.file import MetricsResponse
from ..services.cache_service import cache_service
from ..services.lock_service import lock_service
from ..services.storage_service import storage_service
from ..core.security import get_current_user

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/", response_model=MetricsResponse)
async def get_metrics(current_user: dict = Depends(get_current_user)):
    cache_stats = cache_service.get_stats()
    storage_stats = storage_service.get_storage_stats()
    active_locks = len(lock_service.get_all_locks())
    
    return MetricsResponse(
        cache_hit_ratio=cache_stats["hit_ratio"],
        cache_hits=cache_stats["hits"],
        cache_misses=cache_stats["misses"],
        active_locks=active_locks,
        total_files=storage_stats["total_files"],
        total_storage_bytes=storage_stats["total_storage_bytes"],
        upload_throughput_mbps=storage_stats["upload_throughput_mbps"]
    )
