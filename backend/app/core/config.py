from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import List, Optional
import os


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", case_sensitive=True)
    
    JWT_SECRET: str = "your-super-secret-jwt-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Allow localhost and local network access
    # Your Mac's IP: 172.29.5.222
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173,http://localhost:5000,http://172.29.5.222:5000"
    
    STORAGE_BACKEND: str = "filesystem"  # filesystem, s3, minio
    STORAGE_PATH: str = "./storage/files"
    VERSIONS_PATH: str = "./storage/versions"
    USE_DATABASE: bool = False
    USE_REDIS: bool = False
    
    # S3/MinIO Configuration
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"
    AWS_S3_BUCKET: Optional[str] = None
    AWS_S3_ENDPOINT_URL: Optional[str] = None  # For MinIO: http://localhost:9000
    AWS_S3_USE_SSL: bool = True
    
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
    
    # Email Configuration
    MAIL_ENABLED: bool = False
    MAIL_USERNAME: Optional[str] = None
    MAIL_PASSWORD: Optional[str] = None
    MAIL_FROM: Optional[str] = None
    MAIL_PORT: int = 587
    MAIL_SERVER: Optional[str] = None
    MAIL_FROM_NAME: str = "Cloud Storage"
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    MAIL_USE_CREDENTIALS: bool = True
    MAIL_VALIDATE_CERTS: bool = True
    
    # Frontend URL for email links
    FRONTEND_URL: str = "http://localhost:5173"
    # API Base URL (for generating public preview URLs)
    API_BASE_URL: str = "http://localhost:8000"
    
    # Token expiration times
    EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS: int = 24
    PASSWORD_RESET_TOKEN_EXPIRE_HOURS: int = 1
    
    # Antivirus Configuration
    ANTIVIRUS_ENABLED: bool = False
    CLAMD_SOCKET: str = "/var/run/clamav/clamd.ctl"
    QUARANTINE_PATH: str = "./storage/quarantine"
    
    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",")]
    
    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024


settings = Settings()
