from typing import Optional
from redis import Redis
from ..core.config import settings

_client: Optional[Redis] = None


def get_redis() -> Optional[Redis]:
    global _client
    if not settings.USE_REDIS or not settings.REDIS_URL:
        return None
    if _client is None:
        _client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _client


