from typing import Dict, Set
from fastapi import WebSocket
import json
import asyncio


class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.user_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.user_connections[user_id] = websocket
        # Only log successful connections (not expired token rejections)
        print(f"WebSocket connected for user: {user_id}")
    
    def disconnect(self, user_id: str):
        if user_id in self.user_connections:
            del self.user_connections[user_id]
            # Only log intentional disconnections (not expired token closes)
            # print(f"WebSocket disconnected for user: {user_id}")
    
    async def send_personal_message(self, message: dict, user_id: str):
        if user_id in self.user_connections:
            try:
                await self.user_connections[user_id].send_text(json.dumps(message))
            except Exception as e:
                print(f"Error sending message to {user_id}: {e}")
                self.disconnect(user_id)
    
    async def broadcast(self, message: dict):
        disconnected_users = []
        for user_id, connection in self.user_connections.items():
            try:
                await connection.send_text(json.dumps(message))
            except Exception as e:
                print(f"Error broadcasting to {user_id}: {e}")
                disconnected_users.append(user_id)
        
        for user_id in disconnected_users:
            self.disconnect(user_id)
    
    async def notify_lock_acquired(self, file_id: str, user_id: str, user_email: str):
        await self.broadcast({
            "type": "lock_acquired",
            "file_id": file_id,
            "user_id": user_id,
            "user_email": user_email,
            "timestamp": str(asyncio.get_event_loop().time())
        })
    
    async def notify_lock_released(self, file_id: str, user_id: str):
        await self.broadcast({
            "type": "lock_released",
            "file_id": file_id,
            "user_id": user_id,
            "timestamp": str(asyncio.get_event_loop().time())
        })
    
    async def notify_upload_progress(self, file_id: str, user_id: str, progress: float):
        await self.send_personal_message({
            "type": "upload_progress",
            "file_id": file_id,
            "progress": progress,
            "timestamp": str(asyncio.get_event_loop().time())
        }, user_id)
    
    async def notify_unauthorized_write_attempt(self, file_id: str, user_id: str, user_email: str, action: str):
        """Notify admin users about unauthorized write attempts"""
        # Find all admin users and send them the alert
        from ..services.user_service import user_service
        all_users = user_service.get_all_users()
        admin_user_ids = [u.id for u in all_users if u.is_admin]
        
        message = {
            "type": "unauthorized_write_attempt",
            "file_id": file_id,
            "user_id": user_id,
            "user_email": user_email,
            "action": action,
            "timestamp": str(asyncio.get_event_loop().time())
        }
        
        for admin_id in admin_user_ids:
            await self.send_personal_message(message, admin_id)


ws_manager = WebSocketManager()
