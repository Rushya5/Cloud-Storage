from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from .core.config import settings
from .routers import auth, files, locks, metrics, websocket, folders, sharing, tags, comments, activity, quota, favorites, users, duplicates
from fastapi_limiter import FastAPILimiter
from app.utils.redis_client import get_redis
from .services.user_service import user_service
from .services.lock_service import lock_service
import os


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting Enhanced Cloud Storage application...")
    
    os.makedirs(settings.STORAGE_PATH, exist_ok=True)
    os.makedirs(settings.VERSIONS_PATH, exist_ok=True)
    
    # Ensure admin user exists and can authenticate
    admin_user = user_service.get_user_by_email(settings.ADMIN_EMAIL)
    if not admin_user:
        # Create admin user if it doesn't exist
        admin_user = user_service.create_user(
            email=settings.ADMIN_EMAIL,
            password=settings.ADMIN_PASSWORD,
            is_admin=True
        )
        print(f"Admin user created: {admin_user.email}")
    else:
        # Verify admin user can authenticate (in case password changed)
        from ..core.security import verify_password
        if not verify_password(settings.ADMIN_PASSWORD, admin_user.hashed_password):
            # Password doesn't match, update password
            from ..db.database import get_db
            from ..core.config import settings as app_settings
            if app_settings.USE_DATABASE:
                # Update password in database
                db = next(get_db())
                try:
                    from ..db.repositories import UserRepository
                    from ..core.security import get_password_hash
                    repo = UserRepository()
                    repo.update(db, admin_user.id, hashed_password=get_password_hash(settings.ADMIN_PASSWORD))
                    print(f"Admin user password updated in database: {admin_user.email}")
                finally:
                    try:
                        next(get_db())
                    except StopIteration:
                        pass
            else:
                # Update password in memory
                user_id = admin_user.id
                if user_id in user_service.users:
                    del user_service.users[user_id]
                if settings.ADMIN_EMAIL in user_service.email_index:
                    del user_service.email_index[settings.ADMIN_EMAIL]
                admin_user = user_service.create_user(
                    email=settings.ADMIN_EMAIL,
                    password=settings.ADMIN_PASSWORD,
                    is_admin=True
                )
                print(f"Admin user password updated: {admin_user.email}")
        else:
            print(f"Admin user exists: {admin_user.email}")
    
    lock_service.start_cleanup_task()
    print("Lock cleanup task started")
    # Initialize rate limiter if Redis enabled
    redis = get_redis()
    if redis:
        await FastAPILimiter.init(redis)
    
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
app.include_router(folders.router)
app.include_router(sharing.router)
app.include_router(tags.router)
app.include_router(comments.router)
app.include_router(activity.router)
app.include_router(quota.router)
app.include_router(favorites.router)
app.include_router(users.router)
app.include_router(duplicates.router)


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
