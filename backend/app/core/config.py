from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    JWT_SECRET: str = "your-super-secret-jwt-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173,http://localhost:5000"
    
    STORAGE_BACKEND: str = "filesystem"
    STORAGE_PATH: str = "./storage/files"
    VERSIONS_PATH: str = "./storage/versions"
    
    LOCK_TTL_SECONDS: int = 300
    LOCK_CLEANUP_INTERVAL_SECONDS: int = 60
    
    CACHE_ENABLED: bool = True
    CACHE_TTL_SECONDS: int = 60
    CACHE_MAX_SIZE: int = 1000
    
    MAX_FILE_SIZE_MB: int = 100
    CHUNK_SIZE_BYTES: int = 1048576
    ENABLE_COMPRESSION: bool = True
    
    ADMIN_EMAIL: str = "admin@example.com"
    ADMIN_PASSWORD: str = "admin123"
    
    DATABASE_URL: Optional[str] = None
    REDIS_URL: Optional[str] = None
    
    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",")]
    
    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
