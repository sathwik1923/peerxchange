# api/websocket.py - Fixed WebSocket API Endpoints with Proper JWT
# ===========================

import os
import json
import logging
from pathlib import Path
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Query, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

# Load environment variables from .env file located one directory above this file
from dotenv import load_dotenv

env_path = Path(__file__).parent.parent / '.env'  # adjust path as needed
load_dotenv(dotenv_path=env_path)

# FIXED: Import PyJWT correctly with proper error handling
try:
    import jwt
    from jwt.exceptions import ExpiredSignatureError, InvalidTokenError, DecodeError
except ImportError as e:
    logging.error(f"JWT import error: {e}")
    raise ImportError("PyJWT is required. Install with: pip install PyJWT")

# Database import
from database.connection import get_db

# Services import
from services.websocket_service import websocket_manager
from services.blockchain_service import BlockchainService

# Auth Configuration - using prioritized environment variables for JWT secret
JWT_SECRET = os.getenv("JWT_SECRET") or os.getenv("JWT_SECRET_KEY") or os.getenv("SECRET_KEY")
if not JWT_SECRET:
    raise ValueError("JWT_SECRET environment variable is required")

JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

logger = logging.getLogger(__name__)

router = APIRouter()


def verify_websocket_token(token: str) -> dict:
    """Verify JWT token for WebSocket connection"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        # Optional: verify required claims like 'peer_id' and 'sub'
        if 'peer_id' not in payload or 'sub' not in payload:
            raise HTTPException(status_code=401, detail="Token missing required claims")
        return payload
    except ExpiredSignatureError:
        logger.warning("Token expired")
        raise HTTPException(status_code=401, detail="Token expired")
    except (InvalidTokenError, DecodeError) as e:
        logger.warning(f"Invalid token: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")
    except Exception as e:
        logger.error(f"JWT decode error: {e}")
        raise HTTPException(status_code=401, detail="Token validation failed")


# FIXED: Token validation endpoint for testing
@router.get("/ws/test-auth/{peer_id}")
async def test_websocket_auth(peer_id: str, token: str = Query(...), db: Session = Depends(get_db)):
    """Test endpoint to validate WebSocket authentication"""
    try:
        # Verify token
        token_payload = verify_websocket_token(token)
        token_peer_id = token_payload.get("peer_id")
        username = token_payload.get("sub")
        
        # Check peer_id match
        if token_peer_id != peer_id:
            return {
                "valid": False,
                "error": "Peer ID mismatch",
                "details": {
                    "token_peer_id": token_peer_id,
                    "url_peer_id": peer_id
                }
            }
        
        # Check user exists in database
        result = db.execute(text("""
            SELECT username, email, is_active FROM users 
            WHERE peer_id = :peer_id AND is_active = true
        """), {"peer_id": peer_id})
        
        user_data = result.fetchone()
        if not user_data:
            return {
                "valid": False,
                "error": "User not found or inactive",
                "peer_id": peer_id
            }
        
        # Check username match
        if user_data[0] != username:
            return {
                "valid": False,
                "error": "Username mismatch",
                "details": {
                    "token_username": username,
                    "db_username": user_data[0]
                }
            }
        
        return {
            "valid": True,
            "user": {
                "username": user_data[0],
                "email": user_data[1],
                "peer_id": peer_id
            },
            "token_info": {
                "sub": username,
                "peer_id": token_peer_id,
                "exp": token_payload.get("exp"),
                "iat": token_payload.get("iat")
            }
        }
        
    except HTTPException as e:
        return {
            "valid": False,
            "error": e.detail,
            "status_code": e.status_code
        }
    except Exception as e:
        logger.error(f"Auth test error: {e}")
        return {
            "valid": False,
            "error": f"Unexpected error: {str(e)}"
        }


# ===========================
# WEBSOCKET ENDPOINTS
# ===========================

@router.websocket("/ws/{peer_id}")
async def websocket_endpoint(
    websocket: WebSocket, 
    peer_id: str, 
    token: str = Query(...)
):
    """Main WebSocket endpoint for real-time communication with proper authentication"""
    logger.info(f"WebSocket connection attempt for peer_id: {peer_id}")
    
    db = None
    try:
        # Get database session
        db_gen = get_db()
        db = next(db_gen)
        
        # IMPORTANT: Accept the WebSocket connection FIRST
        await websocket.accept()
        logger.info(f"WebSocket connection accepted for {peer_id}")
        
        # Then verify the JWT token
        try:
            token_payload = verify_websocket_token(token)
            token_peer_id = token_payload.get("peer_id")
            username = token_payload.get("sub")
            
            logger.info(f"Token verified for user: {username}, peer_id: {token_peer_id}")
            
            # Verify the peer_id matches the token
            if token_peer_id != peer_id:
                logger.warning(f"Peer ID mismatch: token={token_peer_id}, url={peer_id}")
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid peer_id in token"
                })
                await websocket.close(code=1008, reason="Invalid peer_id in token")
                return
                
        except HTTPException as auth_error:
            logger.warning(f"WebSocket auth failed for {peer_id}: {auth_error.detail}")
            await websocket.send_json({
                "type": "error", 
                "message": f"Authentication failed: {auth_error.detail}"
            })
            await websocket.close(code=1008, reason=f"Authentication failed: {auth_error.detail}")
            return
        except Exception as auth_error:
            logger.error(f"WebSocket auth error for {peer_id}: {auth_error}")
            await websocket.send_json({
                "type": "error",
                "message": "Authentication error"
            })
            await websocket.close(code=1008, reason="Authentication error")
            return
        
        # Verify peer_id exists and get user info from database
        result = db.execute(text("""
            SELECT username, email, is_active FROM users 
            WHERE peer_id = :peer_id AND is_active = true
        """), {"peer_id": peer_id})
        
        user_data = result.fetchone()
        if not user_data:
            logger.warning(f"User not found or inactive: {peer_id}")
            await websocket.send_json({
                "type": "error",
                "message": "Invalid peer_id or inactive user"
            })
            await websocket.close(code=1008, reason="Invalid peer_id or inactive user")
            return
        
        # Verify username matches token
        if user_data[0] != username:
            logger.warning(f"Username mismatch: token={username}, db={user_data[0]}")
            await websocket.send_json({
                "type": "error",
                "message": "Username mismatch"
            })
            await websocket.close(code=1008, reason="Username mismatch")
            return
        
        user_info = {
            "username": user_data[0],
            "email": user_data[1],
            "peer_id": peer_id,
            "connected_at": datetime.now(timezone.utc).isoformat()
        }
        
        # FIXED: Connect to WebSocket manager WITHOUT accepting again
        # Modify this call to not call websocket.accept() again
        websocket_manager.active_connections[peer_id] = websocket
        websocket_manager.user_info[peer_id] = user_info
        
        # Send success message to client
        await websocket.send_json({
            "type": "connected",
            "message": "Successfully connected",
            "user": {
                "username": user_data[0],
                "peer_id": peer_id
            }
        })
        
        # Update user's last seen
        db.execute(text("""
            UPDATE users SET last_seen = CURRENT_TIMESTAMP 
            WHERE peer_id = :peer_id
        """), {"peer_id": peer_id})
        db.commit()
        
        # Log connection event
        try:
            blockchain_service = BlockchainService(db)
            blockchain_service.log_event(peer_id, "WEBSOCKET_CONNECTED", {
                "username": user_data[0],
                "connection_time": datetime.now(timezone.utc).isoformat()
            })
        except Exception as log_error:
            logger.warning(f"Failed to log connection event: {log_error}")
        
        logger.info(f"WebSocket successfully connected: {user_data[0]} ({peer_id})")
        
        try:
            while True:
                # Receive message from client
                try:
                    data = await websocket.receive_json()
                    logger.debug(f"Received message from {peer_id}: {data}")
                    
                    # Handle message (you can customize this)
                    await websocket.send_json({
                        "type": "echo",
                        "message": "Message received",
                        "original": data,
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    })
                    
                    # Update last seen on activity
                    db.execute(text("""
                        UPDATE users SET last_seen = CURRENT_TIMESTAMP 
                        WHERE peer_id = :peer_id
                    """), {"peer_id": peer_id})
                    db.commit()
                    
                except json.JSONDecodeError as json_err:
                    logger.warning(f"Invalid JSON from {peer_id}: {json_err}")
                    await websocket.send_json({
                        "type": "error",
                        "message": "Invalid JSON format"
                    })
                except Exception as msg_error:
                    logger.error(f"Message handling error for {peer_id}: {msg_error}")
                    await websocket.send_json({
                        "type": "error",
                        "message": "Failed to process message"
                    })
                
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected normally: {user_data[0]} ({peer_id})")
        except Exception as e:
            logger.error(f"WebSocket error for {peer_id}: {e}")
        finally:
            # Cleanup
            if peer_id in websocket_manager.active_connections:
                del websocket_manager.active_connections[peer_id]
            if peer_id in websocket_manager.user_info:
                del websocket_manager.user_info[peer_id]
            
            # Log disconnection event
            try:
                blockchain_service = BlockchainService(db)
                blockchain_service.log_event(peer_id, "WEBSOCKET_DISCONNECTED", {
                    "username": user_data[0],
                    "disconnection_time": datetime.now(timezone.utc).isoformat()
                })
            except Exception as log_error:
                logger.warning(f"Failed to log disconnection for {peer_id}: {log_error}")
            
    except Exception as e:
        logger.error(f"WebSocket endpoint error for {peer_id}: {e}")
        try:
            if websocket.client_state.name != "DISCONNECTED":
                await websocket.send_json({
                    "type": "error",
                    "message": "Internal server error"
                })
                await websocket.close(code=1011, reason="Internal server error")
        except Exception as close_error:
            logger.error(f"Error closing WebSocket: {close_error}")
    finally:
        if db:
            try:
                db.close()
            except Exception as db_error:
                logger.error(f"Error closing database connection: {db_error}")

@router.get("/ws/status")
async def get_websocket_status():
    """Get WebSocket server status and connected clients"""
    try:
        online_peers = websocket_manager.get_online_peers()
        
        return {
            "status": "active",
            "total_connections": len(websocket_manager.active_connections),
            "online_peers": online_peers,
            "channels": {
                channel: len(peers) 
                for channel, peers in websocket_manager.channels.items()
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get WebSocket status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get WebSocket status")


# Simple test WebSocket without authentication for debugging
@router.websocket("/ws-test")
async def test_websocket(websocket: WebSocket):
    """Simple test WebSocket without authentication"""
    try:
        await websocket.accept()
        logger.info("Test WebSocket connected (no auth)")
        await websocket.send_json({"type": "test_connection", "message": "Connected successfully"})
        
        while True:
            data = await websocket.receive_json()
            logger.info(f"Test WebSocket received: {data}")
            await websocket.send_json({"type": "echo", "data": data})
            
    except WebSocketDisconnect:
        logger.info("Test WebSocket disconnected")
    except Exception as e:
        logger.error(f"Test WebSocket error: {e}")


@router.post("/ws/broadcast")
async def broadcast_message(
    message: dict,
    target_peers: list = None,
    db: Session = Depends(get_db)
):
    """Administrative endpoint to broadcast messages"""
    try:
        # This would typically require admin authentication
        # For now, we'll implement a basic version
        
        if target_peers:
            # Send to specific peers
            await websocket_manager.broadcast_to_group(target_peers, {
                "type": "admin_broadcast",
                "message": message,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        else:
            # Send to all connected peers
            all_peers = list(websocket_manager.active_connections.keys())
            await websocket_manager.broadcast_to_group(all_peers, {
                "type": "admin_broadcast",
                "message": message,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        
        return {
            "message": "Broadcast sent",
            "target_count": len(target_peers) if target_peers else len(websocket_manager.active_connections)
        }
        
    except Exception as e:
        logger.error(f"Failed to broadcast message: {e}")
        raise HTTPException(status_code=500, detail="Failed to broadcast message")


@router.get("/ws/channels")
async def get_active_channels():
    """Get information about active WebSocket channels"""
    try:
        channels_info = {}
        
        for channel, peer_set in websocket_manager.channels.items():
            channels_info[channel] = {
                "member_count": len(peer_set),
                "members": list(peer_set)
            }
        
        return {
            "channels": channels_info,
            "total_channels": len(websocket_manager.channels)
        }
        
    except Exception as e:
        logger.error(f"Failed to get channel info: {e}")
        raise HTTPException(status_code=500, detail="Failed to get channel information")


@router.post("/ws/channel/{channel_name}/message")
async def send_channel_message(
    channel_name: str,
    message: dict,
    exclude_peers: list = None
):
    """Send message to all peers in a specific channel"""
    try:
        exclude_set = set(exclude_peers) if exclude_peers else set()
        
        await websocket_manager.send_to_channel(channel_name, {
            "type": "channel_message",
            "channel": channel_name,
            "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }, exclude=exclude_set)
        
        member_count = len(websocket_manager.channels.get(channel_name, set()))
        
        return {
            "message": f"Message sent to channel {channel_name}",
            "channel": channel_name,
            "member_count": member_count
        }
        
    except Exception as e:
        logger.error(f"Failed to send channel message: {e}")
        raise HTTPException(status_code=500, detail="Failed to send channel message")


@router.delete("/ws/disconnect/{peer_id}")
async def force_disconnect_peer(peer_id: str):
    """Force disconnect a specific peer (admin function)"""
    try:
        if peer_id in websocket_manager.active_connections:
            await websocket_manager.disconnect(peer_id)
            return {"message": f"Peer {peer_id} disconnected"}
        else:
            raise HTTPException(status_code=404, detail="Peer not connected")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to disconnect peer {peer_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to disconnect peer")


@router.get("/ws/peer/{peer_id}/status")
async def get_peer_connection_status(peer_id: str):
    """Get connection status for a specific peer"""
    try:
        is_connected = websocket_manager.is_peer_online(peer_id)
        
        connection_info = {
            "peer_id": peer_id,
            "is_connected": is_connected,
            "connection_time": None,
            "subscribed_channels": []
        }
        
        if is_connected:
            user_info = websocket_manager.user_info.get(peer_id, {})
            connection_info["connection_time"] = user_info.get("connected_at")
            connection_info["username"] = user_info.get("username")
            connection_info["subscribed_channels"] = list(
                websocket_manager.subscriptions.get(peer_id, set())
            )
        
        return connection_info
        
    except Exception as e:
        logger.error(f"Failed to get peer status for {peer_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get peer status")