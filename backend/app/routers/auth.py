from fastapi import APIRouter, HTTPException, status
from datetime import timedelta
from ..schemas.user import UserCreate, UserLogin, Token, UserResponse
from ..services.user_service import user_service
from ..core.security import create_access_token
from ..core.config import settings

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/signup", response_model=Token, status_code=status.HTTP_201_CREATED)
async def signup(user_data: UserCreate):
    try:
        user = user_service.create_user(
            email=user_data.email,
            password=user_data.password,
            is_admin=False
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    access_token = create_access_token(
        data={
            "sub": user.id,
            "email": user.email,
            "is_admin": user.is_admin
        },
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return Token(
        access_token=access_token,
        user=UserResponse(**user.to_dict())
    )


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin):
    user = user_service.authenticate(credentials.email, credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    access_token = create_access_token(
        data={
            "sub": user.id,
            "email": user.email,
            "is_admin": user.is_admin
        },
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return Token(
        access_token=access_token,
        user=UserResponse(**user.to_dict())
    )


@router.post("/logout")
async def logout():
    return {"message": "Logged out successfully"}
