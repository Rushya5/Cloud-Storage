from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from .core.config import settings
from .routers import auth, files, locks, metrics, websocket
from .services.user_service import user_service
from .services.lock_service import lock_service
import os


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting Enhanced Cloud Storage application...")
    
    os.makedirs(settings.STORAGE_PATH, exist_ok=True)
    os.makedirs(settings.VERSIONS_PATH, exist_ok=True)
    
    try:
        admin_user = user_service.create_user(
            email=settings.ADMIN_EMAIL,
            password=settings.ADMIN_PASSWORD,
            is_admin=True
        )
        print(f"Admin user created: {admin_user.email}")
    except ValueError:
        print("Admin user already exists")
    
    lock_service.start_cleanup_task()
    print("Lock cleanup task started")
    
    yield
    
    print("Shutting down...")
    lock_service.stop_cleanup_task()


app = FastAPI(
    title="Enhanced Cloud Storage API",
    description="Production-ready file storage with locking and performance optimization",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(files.router)
app.include_router(locks.router)
app.include_router(metrics.router)
app.include_router(websocket.router)


@app.get("/")
async def root():
    return {
        "message": "Enhanced Cloud Storage API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "storage_backend": settings.STORAGE_BACKEND,
        "cache_enabled": settings.CACHE_ENABLED
    }
