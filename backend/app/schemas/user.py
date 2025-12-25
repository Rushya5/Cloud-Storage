from pydantic import BaseModel, EmailStr
from typing import Optional


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    is_admin: bool
    email_verified: bool = False
    two_factor_enabled: bool = False
    created_at: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordReset(BaseModel):
    token: str
    new_password: str


class EmailVerification(BaseModel):
    token: str


class TwoFactorSetup(BaseModel):
    secret: str
    qr_code: str
    manual_entry_key: str


class TwoFactorVerify(BaseModel):
    code: str


class TwoFactorEnable(BaseModel):
    code: str


class TwoFactorDisable(BaseModel):
    code: str


class Login2FA(BaseModel):
    email: EmailStr
    password: str
    code: str


class LockPasswordSet(BaseModel):
    lock_password: str
    confirm_lock_password: str
