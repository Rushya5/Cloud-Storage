from typing import Optional, Dict, List
import uuid
import secrets
from datetime import datetime, UTC, timedelta
from ..models.share import Share, Permission


class SharingService:
    def __init__(self):
        self.shares: Dict[str, Share] = {}
        self.file_shares: Dict[str, List[str]] = {}  # file_id -> [share_id, ...]
    
    def create_share(
        self,
        file_id: str,
        shared_by_id: str,
        shared_by_email: str,
        shared_with_id: Optional[str] = None,
        shared_with_email: Optional[str] = None,
        permission: Permission = Permission.READ,
        is_public: bool = False,
        expires_in_days: Optional[int] = None
    ) -> Share:
        share_id = str(uuid.uuid4())
        share_token = secrets.token_urlsafe(32) if is_public else None
        
        expires_at = None
        if expires_in_days:
            expires_at = datetime.now(UTC) + timedelta(days=expires_in_days)
        
        share = Share(
            id=share_id,
            file_id=file_id,
            shared_by_id=shared_by_id,
            shared_by_email=shared_by_email,
            shared_with_id=shared_with_id,
            shared_with_email=shared_with_email,
            permission=permission,
            share_token=share_token,
            is_public=is_public,
            expires_at=expires_at
        )
        
        self.shares[share_id] = share
        
        # Track shares per file
        if file_id not in self.file_shares:
            self.file_shares[file_id] = []
        self.file_shares[file_id].append(share_id)
        
        return share
    
    def get_share(self, share_id: str) -> Optional[Share]:
        share = self.shares.get(share_id)
        if share and share.is_expired():
            self.delete_share(share_id)
            return None
        return share
    
    def get_share_by_token(self, token: str) -> Optional[Share]:
        for share in self.shares.values():
            if share.share_token == token and not share.is_expired():
                return share
        return None
    
    def get_file_shares(
        self,
        file_id: str,
        user_id: Optional[str] = None
    ) -> List[Share]:
        share_ids = self.file_shares.get(file_id, [])
        shares = [self.shares[sid] for sid in share_ids if sid in self.shares]
        shares = [s for s in shares if not s.is_expired()]
        
        # Filter by user if specified
        if user_id:
            shares = [
                s for s in shares
                if s.shared_with_id == user_id or s.is_public
            ]
        
        return shares
    
    def get_shared_files(self, user_id: str) -> List[str]:
        """Get list of file IDs shared with user"""
        shared_file_ids = []
        for share in self.shares.values():
            if share.is_expired():
                continue
            if share.shared_with_id == user_id or share.is_public:
                shared_file_ids.append(share.file_id)
        return list(set(shared_file_ids))
    
    def get_user_share_permission(self, file_id: str, user_id: str) -> Optional[Permission]:
        """Get the permission level for a user on a shared file"""
        shares = self.get_file_shares(file_id, user_id)
        if not shares:
            return None
        
        # Get all permissions for this user
        user_permissions = [s.permission for s in shares if s.shared_with_id == user_id or s.is_public]
        if not user_permissions:
            return None
        
        # Return the highest permission level
        permission_levels = {
            Permission.READ: 1,
            Permission.WRITE: 2,
            Permission.DELETE: 3
        }
        
        max_permission = max(user_permissions, key=lambda p: permission_levels[p])
        return max_permission
    
    def check_permission(
        self,
        file_id: str,
        user_id: str,
        required_permission: Permission
    ) -> bool:
        """Check if user has required permission on file"""
        shares = self.get_file_shares(file_id, user_id)
        if not shares:
            return False
        
        # Check for highest permission level
        user_permissions = [s.permission for s in shares if s.shared_with_id == user_id or s.is_public]
        if not user_permissions:
            return False
        
        # Permission hierarchy: read < write < delete
        permission_levels = {
            Permission.READ: 1,
            Permission.WRITE: 2,
            Permission.DELETE: 3
        }
        
        max_user_level = max(permission_levels[p] for p in user_permissions)
        required_level = permission_levels[required_permission]
        
        return max_user_level >= required_level
    
    def delete_share(self, share_id: str, user_id: Optional[str] = None) -> bool:
        share = self.shares.get(share_id)
        if not share:
            return False
        
        if user_id and share.shared_by_id != user_id:
            raise ValueError("Only the share creator can delete the share")
        
        # Remove from file_shares tracking
        if share.file_id in self.file_shares:
            self.file_shares[share.file_id] = [
                sid for sid in self.file_shares[share.file_id]
                if sid != share_id
            ]
        
        del self.shares[share_id]
        return True
    
    def delete_file_shares(self, file_id: str):
        """Delete all shares for a file (when file is deleted)"""
        share_ids = self.file_shares.get(file_id, [])
        for share_id in share_ids[:]:  # Copy list to avoid modification during iteration
            self.delete_share(share_id)


sharing_service = SharingService()

