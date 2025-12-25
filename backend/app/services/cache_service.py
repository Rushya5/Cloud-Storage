from typing import Optional, Any, Dict
from datetime import datetime, timedelta, UTC
from collections import OrderedDict
from ..core.config import settings
from ..utils.redis_client import get_redis


class CacheEntry:
    def __init__(self, value: Any, expires_at: datetime):
        self.value = value
        self.expires_at = expires_at
    
    def is_expired(self) -> bool:
        return datetime.now(UTC) > self.expires_at


class CacheService:
    def __init__(self):
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.max_size = settings.CACHE_MAX_SIZE
        self.ttl_seconds = settings.CACHE_TTL_SECONDS
        self.hits = 0
        self.misses = 0
        self.redis = get_redis()
    
    def get(self, key: str) -> Optional[Any]:
        if not settings.CACHE_ENABLED:
            return None
        if self.redis:
            value = self.redis.get(key)
            if value is None:
                self.misses += 1
                return None
            self.hits += 1
            return value  # Note: for complex types, consider serialization (JSON)
        entry = self.cache.get(key)
        if entry is None:
            self.misses += 1
            return None
        
        if entry.is_expired():
            del self.cache[key]
            self.misses += 1
            return None
        
        self.cache.move_to_end(key)
        self.hits += 1
        return entry.value
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        if not settings.CACHE_ENABLED:
            return
        if self.redis:
            self.redis.set(key, value, ex=ttl or self.ttl_seconds)
            return
        expires_at = datetime.now(UTC) + timedelta(seconds=ttl or self.ttl_seconds)
        self.cache[key] = CacheEntry(value, expires_at)
        self.cache.move_to_end(key)
        
        if len(self.cache) > self.max_size:
            self.cache.popitem(last=False)
    
    def delete(self, key: str):
        if key in self.cache:
            del self.cache[key]
    
    def invalidate_pattern(self, pattern: str):
        if self.redis:
            for key in self.redis.scan_iter(f"*{pattern}*"):
                self.redis.delete(key)
            return
        keys_to_delete = [k for k in self.cache.keys() if pattern in k]
        for key in keys_to_delete:
            del self.cache[key]
    
    def clear(self):
        self.cache.clear()
        self.hits = 0
        self.misses = 0
    
    def get_stats(self) -> Dict:
        total_requests = self.hits + self.misses
        hit_ratio = self.hits / total_requests if total_requests > 0 else 0.0
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_ratio": hit_ratio,
            "size": len(self.cache)
        }


cache_service = CacheService()
