from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse
from datetime import timedelta
from ..schemas.user import (
    UserCreate, UserLogin, Token, UserResponse,
    PasswordResetRequest, PasswordReset, EmailVerification,
    TwoFactorSetup, TwoFactorVerify, TwoFactorEnable, Login2FA,
    LockPasswordSet
)
from ..services.user_service import user_service
from ..services.email_service import email_service
from ..services.token_service import token_service
from ..services.two_factor_service import two_factor_service
from ..core.security import create_access_token, get_current_user, get_current_admin
from ..core.config import settings
from fastapi import Depends, Query
from ..utils.redis_client import get_redis
import json

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/signup", response_model=Token, status_code=status.HTTP_201_CREATED)
async def signup(user_data: UserCreate):
    try:
        user = user_service.create_user(
            email=user_data.email,
            password=user_data.password,
            is_admin=False
        )
        
        # Send verification email
        if email_service.enabled:
            verification_token = token_service.create_verification_token(user.id, user.email)
            await email_service.send_verification_email(user.email, verification_token)
    except ValueError as e:
        # If user already exists, try authenticating and return a token in the error response
        existing_user = user_service.get_user_by_email(user_data.email)
        if existing_user and user_service.authenticate(user_data.email, user_data.password):
            access_token = create_access_token(
                data={
                    "sub": existing_user.id,
                    "email": existing_user.email,
                    "is_admin": existing_user.is_admin
                },
                expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
            )
            return JSONResponse(
                status_code=400,
                content=Token(
                    access_token=access_token,
                    user=UserResponse(**existing_user.to_dict())
                ).model_dump()
            )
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


@router.post("/login")
async def login(credentials: UserLogin):
    user = user_service.authenticate(credentials.email, credentials.password)
    if not user:
        # Check if user exists but password is wrong, or user doesn't exist
        existing_user = user_service.get_user_by_email(credentials.email)
        if existing_user:
            detail = "Incorrect password"
        else:
            detail = "User not found. Please sign up first."
        # Log failed login attempt (without sensitive info)
        print(f"Failed login attempt for email: {credentials.email}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail
        )
    
    # Check if 2FA is enabled
    if user.two_factor_enabled:
        return {
            "requires_2fa": True,
            "message": "Two-factor authentication required"
        }
    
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


@router.post("/login/2fa", response_model=Token)
async def login_with_2fa(credentials: Login2FA):
    """Login with 2FA code"""
    user = user_service.authenticate(credentials.email, credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    if not user.two_factor_enabled or not user.two_factor_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Two-factor authentication is not enabled for this account"
        )
    
    # Verify 2FA code
    if not two_factor_service.verify_code(user.two_factor_secret, credentials.code):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid 2FA code"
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


@router.post("/verify-email")
async def verify_email(data: EmailVerification):
    """Verify user email with token"""
    token_data = token_service.verify_token(data.token, "email_verification")
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token"
        )
    
    user_id = token_data["user_id"]
    success = user_service.verify_email(user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Delete token after use
    token_service.delete_token(data.token, "email_verification")
    
    # Send welcome email
    user = user_service.get_user_by_id(user_id)
    if user and email_service.enabled:
        await email_service.send_welcome_email(user.email)
    
    return {"message": "Email verified successfully"}


@router.post("/resend-verification")
async def resend_verification(request: PasswordResetRequest):
    """Resend verification email"""
    user = user_service.get_user_by_email(request.email)
    if not user:
        # Don't reveal if user exists
        return {"message": "If the email exists, a verification link has been sent"}
    
    if user.email_verified:
        return {"message": "Email is already verified"}
    
    if email_service.enabled:
        verification_token = token_service.create_verification_token(user.id, user.email)
        await email_service.send_verification_email(user.email, verification_token)
    
    return {"message": "If the email exists, a verification link has been sent"}


@router.post("/forgot-password")
async def forgot_password(request: PasswordResetRequest):
    """Request password reset"""
    user = user_service.get_user_by_email(request.email)
    if not user:
        # Don't reveal if user exists for security
        return {"message": "If the email exists, a password reset link has been sent"}
    
    if email_service.enabled:
        reset_token = token_service.create_password_reset_token(user.id, user.email)
        await email_service.send_password_reset_email(user.email, reset_token)
    
    return {"message": "If the email exists, a password reset link has been sent"}


@router.post("/reset-password")
async def reset_password(data: PasswordReset):
    """Reset password with token"""
    token_data = token_service.verify_token(data.token, "password_reset")
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    user_id = token_data["user_id"]
    success = user_service.update_password(user_id, data.new_password)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Delete token after use
    token_service.delete_token(data.token, "password_reset")
    
    return {"message": "Password reset successfully"}


@router.post("/2fa/setup", response_model=TwoFactorSetup)
async def setup_2fa(current_user: dict = Depends(get_current_admin)):
    """Generate 2FA secret and QR code (Admin only)"""
    user = user_service.get_user_by_id(current_user["sub"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.two_factor_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Two-factor authentication is already enabled"
        )
    
    # Generate new secret
    secret = two_factor_service.generate_secret()
    
    # Generate QR code
    qr_code = two_factor_service.generate_qr_code(user.email, secret)
    
    # Store secret temporarily in Redis (expires in 10 minutes)
    redis_client = get_redis()
    if settings.USE_REDIS and redis_client:
        key = f"2fa_setup:{user.id}"
        redis_client.setex(key, 600, secret)  # 10 minutes
    
    return TwoFactorSetup(
        secret=secret,
        qr_code=qr_code,
        manual_entry_key=secret
    )


@router.post("/2fa/enable")
async def enable_2fa(data: TwoFactorVerify, current_user: dict = Depends(get_current_admin)):
    """Enable 2FA after verifying code (Admin only)"""
    user = user_service.get_user_by_id(current_user["sub"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.two_factor_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Two-factor authentication is already enabled"
        )
    
    # Try to get secret from Redis
    secret = None
    redis_client = get_redis()
    if settings.USE_REDIS and redis_client:
        key = f"2fa_setup:{user.id}"
        secret = redis_client.get(key)
        if secret:
            secret = secret.decode('utf-8') if isinstance(secret, bytes) else secret
    
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA setup session expired. Please start setup again."
        )
    
    # Verify code
    if not two_factor_service.verify_code(secret, data.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code"
        )
    
    # Enable 2FA
    success = user_service.enable_two_factor(user.id, secret)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to enable two-factor authentication"
        )
    
    # Delete temporary secret from Redis
    redis_client = get_redis()
    if settings.USE_REDIS and redis_client:
        redis_client.delete(f"2fa_setup:{user.id}")
    
    return {"message": "Two-factor authentication enabled successfully"}


@router.post("/2fa/enable-with-secret")
async def enable_2fa_with_secret(
    secret: str,
    data: TwoFactorVerify,
    current_user: dict = Depends(get_current_user)
):
    """Enable 2FA with secret and verification code"""
    user = user_service.get_user_by_id(current_user["sub"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.two_factor_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Two-factor authentication is already enabled"
        )
    
    # Verify code
    if not two_factor_service.verify_code(secret, data.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code"
        )
    
    # Enable 2FA
    success = user_service.enable_two_factor(user.id, secret)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to enable two-factor authentication"
        )
    
    return {"message": "Two-factor authentication enabled successfully"}


@router.post("/2fa/disable")
async def disable_2fa(
    data: TwoFactorVerify,
    current_user: dict = Depends(get_current_admin)
):
    """Disable 2FA (Admin only)"""
    user = user_service.get_user_by_id(current_user["sub"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not user.two_factor_enabled or not user.two_factor_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Two-factor authentication is not enabled"
        )
    
    # Verify code before disabling
    if not two_factor_service.verify_code(user.two_factor_secret, data.code):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid 2FA code"
        )
    
    # Disable 2FA
    success = user_service.disable_two_factor(user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disable two-factor authentication"
        )
    
    return {"message": "Two-factor authentication disabled successfully"}


@router.get("/2fa/status")
async def get_2fa_status(current_user: dict = Depends(get_current_user)):
    """Get 2FA status for current user"""
    user = user_service.get_user_by_id(current_user["sub"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {
        "two_factor_enabled": user.two_factor_enabled
    }


@router.post("/lock-password/set")
async def set_lock_password(
    data: LockPasswordSet,
    current_user: dict = Depends(get_current_user)
):
    """Set or update lock password for file/folder locking"""
    if not data.lock_password or len(data.lock_password) < 4:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lock password must be at least 4 characters long"
        )
    
    if data.lock_password != data.confirm_lock_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lock passwords do not match"
        )
    
    success = user_service.set_lock_password(current_user["sub"], data.lock_password)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {"message": "Lock password set successfully"}
