from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from ..services.websocket_service import ws_manager
from ..core.security import settings
from jose import JWTError, jwt

router = APIRouter(tags=["websocket"])


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    # Decode JWT token first before accepting connection
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as e:
        error_msg = str(e)
        # Only log if it's not an expired token (to reduce log noise)
        if "expired" not in error_msg.lower():
            print(f"WebSocket JWT error: {error_msg}")
        # Accept connection to send error message, then close immediately
        try:
            await websocket.accept()
            # Send error message before closing
            if "expired" in error_msg.lower():
                await websocket.send_json({
                    "type": "error",
                    "message": "Token expired. Please refresh your session.",
                    "code": "TOKEN_EXPIRED"
                })
                await websocket.close(code=1008, reason="Token expired")
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid token",
                    "code": "INVALID_TOKEN"
                })
                await websocket.close(code=1008, reason="Invalid token")
        except Exception:
            # Connection might already be closed, ignore
            pass
        return
    
    user_id = payload.get("sub")
    if not user_id:
        await websocket.accept()
        await websocket.send_json({
            "type": "error",
            "message": "Missing user ID in token",
            "code": "INVALID_TOKEN"
        })
        await websocket.close(code=1008, reason="Missing user ID")
        return
    
    # ws_manager.connect() will accept the connection
    try:
        await ws_manager.connect(websocket, user_id)
        
        # Send connection success message
        await websocket.send_json({
            "type": "connected",
            "user_id": user_id,
            "message": "WebSocket connected successfully"
        })
        
        # Keep connection alive by waiting for messages
        try:
            while True:
                # Wait for either text or disconnect
                message = await websocket.receive()
                
                if message.get("type") == "websocket.disconnect":
                    break
                elif message.get("type") == "websocket.receive":
                    if "text" in message:
                        data = message["text"]
                        # Handle text messages here if needed
                        # For now, just keep the connection alive
                    elif "bytes" in message:
                        # Handle binary messages if needed
                        pass
        except WebSocketDisconnect:
            # Normal disconnect
            pass
        except Exception as e:
            print(f"WebSocket receive error: {e}")
        finally:
            ws_manager.disconnect(user_id)
    except Exception as e:
        print(f"WebSocket connection error: {e}")
        import traceback
        traceback.print_exc()
        try:
            if hasattr(websocket, 'client_state') and websocket.client_state.name == "CONNECTED":
                await websocket.send_json({
                    "type": "error",
                    "message": "Internal server error",
                    "code": "INTERNAL_ERROR"
                })
                await websocket.close(code=1011, reason="Internal error")
        except:
            pass
