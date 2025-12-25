from typing import Optional, Dict
from datetime import datetime, timedelta, UTC
from ..core.config import settings
from ..core.security import generate_token
from ..utils.redis_client import get_redis
import json


class TokenService:
    def __init__(self):
        self.tokens: Dict[str, dict] = {}  # In-memory fallback
    
    def _get_key(self, token_type: str, token: str) -> str:
        """Get Redis key for token"""
        return f"token:{token_type}:{token}"
    
    def create_verification_token(self, user_id: str, email: str) -> str:
        """Create email verification token"""
        token = generate_token()
        expires_at = datetime.now(UTC) + timedelta(hours=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS)
        
        token_data = {
            "user_id": user_id,
            "email": email,
            "type": "email_verification",
            "expires_at": expires_at.isoformat()
        }
        
        redis_client = get_redis()
        if settings.USE_REDIS and redis_client:
            key = self._get_key("verification", token)
            redis_client.setex(
                key,
                settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS * 3600,
                json.dumps(token_data)
            )
        else:
            self.tokens[token] = token_data
        
        return token
    
    def create_password_reset_token(self, user_id: str, email: str) -> str:
        """Create password reset token"""
        token = generate_token()
        expires_at = datetime.now(UTC) + timedelta(hours=settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS)
        
        token_data = {
            "user_id": user_id,
            "email": email,
            "type": "password_reset",
            "expires_at": expires_at.isoformat()
        }
        
        redis_client = get_redis()
        if settings.USE_REDIS and redis_client:
            key = self._get_key("password_reset", token)
            redis_client.setex(
                key,
                settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS * 3600,
                json.dumps(token_data)
            )
        else:
            self.tokens[token] = token_data
        
        return token
    
    def verify_token(self, token: str, token_type: str) -> Optional[dict]:
        """Verify and retrieve token data"""
        redis_client = get_redis()
        if settings.USE_REDIS and redis_client:
            key = self._get_key(token_type, token)
            data = redis_client.get(key)
            if data:
                token_data = json.loads(data)
                expires_at = datetime.fromisoformat(token_data["expires_at"])
                if datetime.now(UTC) < expires_at:
                    return token_data
                else:
                    redis_client.delete(key)
            return None
        else:
            token_data = self.tokens.get(token)
            if token_data and token_data.get("type") == token_type:
                expires_at = datetime.fromisoformat(token_data["expires_at"])
                if datetime.now(UTC) < expires_at:
                    return token_data
                else:
                    del self.tokens[token]
            return None
    
    def delete_token(self, token: str, token_type: str) -> bool:
        """Delete a token"""
        redis_client = get_redis()
        if settings.USE_REDIS and redis_client:
            key = self._get_key(token_type, token)
            return redis_client.delete(key) > 0
        else:
            if token in self.tokens:
                del self.tokens[token]
                return True
            return False


token_service = TokenService()

