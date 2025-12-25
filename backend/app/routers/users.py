from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional
from pydantic import BaseModel
from ..schemas.user import UserResponse
from ..services.user_service import user_service
from ..core.security import get_current_admin
from ..core.security import generate_token

router = APIRouter(prefix="/users", tags=["users"])


class PasskeyRequest(BaseModel):
    user_id: str
    passkey: Optional[str] = None  # None to clear passkey


class PasskeyResponse(BaseModel):
    user_id: str
    passkey: Optional[str] = None
    message: str


@router.get("/", response_model=List[UserResponse])
async def list_users(current_user: dict = Depends(get_current_admin)):
    """Get list of all users (admin only)"""
    users = user_service.get_all_users()
    return [UserResponse(**user.to_dict()) for user in users]


@router.post("/{user_id}/passkey", response_model=PasskeyResponse)
async def set_user_passkey(
    user_id: str,
    request: PasskeyRequest,
    current_user: dict = Depends(get_current_admin)
):
    """Generate or set a write passkey for a user (admin only)"""
    user = user_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Generate passkey if not provided
    if request.passkey is None and user.write_passkey is None:
        # Generate a secure random passkey (8 characters)
        passkey = generate_token()[:8].upper()
    elif request.passkey:
        passkey = request.passkey
    else:
        # Clear passkey
        passkey = None
    
    success = user_service.set_user_passkey(user_id, passkey)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to set passkey")
    
    return PasskeyResponse(
        user_id=user_id,
        passkey=passkey,
        message="Passkey set successfully" if passkey else "Passkey cleared successfully"
    )


@router.get("/{user_id}/passkey")
async def get_user_passkey(
    user_id: str,
    current_user: dict = Depends(get_current_admin)
):
    """Get a user's write passkey (admin only)"""
    user = user_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "user_id": user_id,
        "email": user.email,
        "has_passkey": user.write_passkey is not None,
        "passkey": user.write_passkey  # Return passkey for admin to view
    }

