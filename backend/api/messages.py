# ===========================
# api/messages.py - Messaging API Endpoints (FIXED)
# ===========================

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timezone
from typing import List, Optional
import hashlib
import secrets
import logging

# Database
from database.connection import get_db

# Services
from services.auth_service import AUTH_SERVICE,get_current_user
from services.blockchain_service import BlockchainService
from services.dsu_service import DSUService
from services.websocket_service import websocket_manager

# Models
from pydantic import BaseModel, validator

logger = logging.getLogger(__name__)

router = APIRouter()

# ===========================
# PYDANTIC MODELS
# ===========================

class MessageSend(BaseModel):
    receiver_id: Optional[str] = None
    group_id: Optional[str] = None
    message_type: str = "text"
    content: str
    file_id: Optional[str] = None
    
    @validator('content')
    def validate_content(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Message content cannot be empty')
        if len(v) > 10000:
            raise ValueError('Message content too long (max 10000 characters)')
        return v.strip()
    
    @validator('message_type')
    def validate_message_type(cls, v):
        if v not in ["text", "file", "image", "video", "audio", "system"]:
            raise ValueError('Invalid message type')
        return v

class MessageResponse(BaseModel):
    message_id: str
    sender_id: str
    sender_username: str
    receiver_id: Optional[str]
    group_id: Optional[str]
    message_type: str
    content_hash: str
    file_id: Optional[str]
    created_at: datetime
    is_sent: bool

class MessageHistory(BaseModel):
    messages: List[MessageResponse]
    total_messages: int
    has_more: bool

# ===========================
# MESSAGE ENDPOINTS
# ===========================

@router.post("/send")
async def send_message(
    message: MessageSend,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a message to a peer or group"""
    try:
        # Validate recipient
        if message.receiver_id and message.group_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot specify both receiver_id and group_id"
            )
        
        if not message.receiver_id and not message.group_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Must specify either receiver_id or group_id"
            )
        
        # Verify receiver exists if specified
        if message.receiver_id:
            result = db.execute(text("""
                SELECT username FROM users WHERE peer_id = :peer_id AND is_active = true
            """), {"peer_id": message.receiver_id})
            
            receiver_data = result.fetchone()
            if not receiver_data:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Receiver not found"
                )
        
        # Create message hash
        message_content = f"{message.content}{datetime.now(timezone.utc).isoformat()}"
        message_hash = hashlib.sha256(message_content.encode()).hexdigest()
        
        # Store message metadata - Generate UUID for id
        message_id = secrets.token_hex(16)
        
        # FIXED: Use current_user dictionary keys instead of tuple indices
        db.execute(text("""
            INSERT INTO messages (id, sender_id, receiver_id, group_id, message_type, message_hash, file_id, created_at)
            VALUES (gen_random_uuid(), :sender, :receiver, :group_uuid, :type, :hash, :file_uuid, CURRENT_TIMESTAMP)
        """), {
            "sender": current_user["peer_id"],  # Use dictionary key instead of current_user[4]
            "receiver": message.receiver_id,
            "group_uuid": message.group_id if message.group_id else None,
            "type": message.message_type,
            "hash": message_hash,
            "file_uuid": message.file_id if message.file_id else None
        })
        
        # Get the actual message ID that was created
        result = db.execute(text("""
            SELECT id FROM messages 
            WHERE sender_id = :sender AND message_hash = :hash 
            ORDER BY created_at DESC LIMIT 1
        """), {
            "sender": current_user["peer_id"],
            "hash": message_hash
        })
        
        actual_message_id = result.fetchone()[0]
        db.commit()
        
        # Log blockchain event
        try:
            blockchain_service = BlockchainService(db)
            blockchain_service.log_event(current_user["peer_id"], "MESSAGE_SENT", {
                "message_id": str(actual_message_id),
                "to": message.receiver_id or str(message.group_id),
                "type": message.message_type,
                "content_hash": message_hash,
                "file_id": str(message.file_id) if message.file_id else None
            })
        except Exception as e:
            logger.warning(f"Blockchain logging failed: {e}")
        
        # Prepare WebSocket message
        websocket_message = {
            "type": "message",
            "message_id": str(actual_message_id),
            "from_username": current_user["username"],  # Use dictionary key instead of current_user[1]
            "from_peer_id": current_user["peer_id"],
            "content": message.content,
            "message_type": message.message_type,
            "file_id": str(message.file_id) if message.file_id else None,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Send via WebSocket
        try:
            if message.receiver_id:
                # Direct message
                await websocket_manager.send_to_peer(message.receiver_id, websocket_message)
                
            elif message.group_id:
                # Group message - send to all group members
                dsu_service = DSUService(db)
                members = dsu_service.get_group_members(current_user["peer_id"])
                target_peer_ids = [m["peer_id"] for m in members if m["peer_id"] != current_user["peer_id"]]
                
                websocket_message["type"] = "group_message"
                websocket_message["group_size"] = len(members)
                
                await websocket_manager.broadcast_to_group(target_peer_ids, websocket_message)
        except Exception as e:
            logger.warning(f"WebSocket delivery failed: {e}")
        
        logger.info(f"Message sent by {current_user['username']} to {message.receiver_id or 'group'}")
        
        return {
            "message_id": str(actual_message_id),
            "status": "sent",
            "content_hash": message_hash,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to send message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send message: {str(e)}"
        )

@router.get("/history/{peer_id}")
async def get_message_history(
    peer_id: str,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get message history with a specific peer"""
    try:
        # Verify peer exists
        result = db.execute(text("""
            SELECT username FROM users WHERE peer_id = :peer_id AND is_active = true
        """), {"peer_id": peer_id})
        
        peer_data = result.fetchone()
        if not peer_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Peer not found"
            )
        
        # Get message history - FIXED: Use dictionary keys
        result = db.execute(text("""
            SELECT m.id, m.sender_id, m.message_type, m.message_hash, m.file_id, m.created_at,
                   u.username as sender_username
            FROM messages m
            JOIN users u ON m.sender_id = u.peer_id
            WHERE (m.sender_id = :current_peer AND m.receiver_id = :peer_id)
               OR (m.sender_id = :peer_id AND m.receiver_id = :current_peer)
            AND m.created_at IS NOT NULL
            ORDER BY m.created_at DESC
            LIMIT :limit OFFSET :offset
        """), {
            "current_peer": current_user["peer_id"],  # Use dictionary key
            "peer_id": peer_id,
            "limit": limit,
            "offset": offset
        })
        
        messages = []
        for row in result.fetchall():
            messages.append(MessageResponse(
                message_id=str(row[0]),
                sender_id=row[1],
                sender_username=row[6],
                receiver_id=peer_id if row[1] == current_user["peer_id"] else current_user["peer_id"],
                group_id=None,
                message_type=row[2],
                content_hash=row[3],
                file_id=str(row[4]) if row[4] else None,
                created_at=row[5],
                is_sent=row[1] == current_user["peer_id"]
            ))
        
        # Get total count
        count_result = db.execute(text("""
            SELECT COUNT(*) FROM messages m
            WHERE (m.sender_id = :current_peer AND m.receiver_id = :peer_id)
               OR (m.sender_id = :peer_id AND m.receiver_id = :current_peer)
        """), {
            "current_peer": current_user["peer_id"],
            "peer_id": peer_id
        })
        
        total_count = count_result.scalar() or 0
        has_more = (offset + len(messages)) < total_count
        
        return MessageHistory(
            messages=messages,
            total_messages=total_count,
            has_more=has_more
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get message history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get message history: {str(e)}"
        )

@router.get("/group-history")
async def get_group_message_history(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get group message history for current user's group"""
    try:
        # Get group members to determine group messages
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_user["peer_id"])  # Use dictionary key
        member_peer_ids = [m["peer_id"] for m in members]
        
        if len(member_peer_ids) <= 1:
            return MessageHistory(messages=[], total_messages=0, has_more=False)
        
        # Create placeholders for SQL IN clause
        placeholders = ','.join([f':peer_{i}' for i in range(len(member_peer_ids))])
        params = {f'peer_{i}': peer_id for i, peer_id in enumerate(member_peer_ids)}
        params.update({"limit": limit, "offset": offset})
        
        # Get group messages (messages between any group members)
        result = db.execute(text(f"""
            SELECT m.id, m.sender_id, m.receiver_id, m.message_type, m.message_hash, 
                   m.file_id, m.created_at, u.username as sender_username
            FROM messages m
            JOIN users u ON m.sender_id = u.peer_id
            WHERE m.sender_id IN ({placeholders})
            AND (m.receiver_id IN ({placeholders}) OR m.group_id IS NOT NULL)
            AND m.created_at IS NOT NULL
            ORDER BY m.created_at DESC
            LIMIT :limit OFFSET :offset
        """), params)
        
        messages = []
        for row in result.fetchall():
            messages.append(MessageResponse(
                message_id=str(row[0]),
                sender_id=row[1],
                sender_username=row[7],
                receiver_id=row[2],
                group_id="group",  # Mark as group message
                message_type=row[3],
                content_hash=row[4],
                file_id=str(row[5]) if row[5] else None,
                created_at=row[6],
                is_sent=row[1] == current_user["peer_id"]
            ))
        
        # Get total count
        count_result = db.execute(text(f"""
            SELECT COUNT(*) FROM messages m
            WHERE m.sender_id IN ({placeholders})
            AND (m.receiver_id IN ({placeholders}) OR m.group_id IS NOT NULL)
        """), {f'peer_{i}': peer_id for i, peer_id in enumerate(member_peer_ids)})
        
        total_count = count_result.scalar() or 0
        has_more = (offset + len(messages)) < total_count
        
        return MessageHistory(
            messages=messages,
            total_messages=total_count,
            has_more=has_more
        )
        
    except Exception as e:
        logger.error(f"Failed to get group message history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get group message history: {str(e)}"
        )

@router.get("/conversations")
async def get_conversations(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get list of conversations (recent message partners)"""
    try:
        result = db.execute(text("""
            WITH recent_messages AS (
                SELECT 
                    CASE 
                        WHEN sender_id = :current_peer THEN receiver_id
                        ELSE sender_id
                    END as other_peer_id,
                    MAX(created_at) as last_message_time,
                    COUNT(*) as message_count
                FROM messages
                WHERE (sender_id = :current_peer OR receiver_id = :current_peer)
                AND receiver_id IS NOT NULL  -- Exclude group messages
                AND created_at IS NOT NULL
                GROUP BY other_peer_id
            )
            SELECT rm.other_peer_id, rm.last_message_time, rm.message_count,
                   u.username, u.last_seen
            FROM recent_messages rm
            JOIN users u ON rm.other_peer_id = u.peer_id
            WHERE u.is_active = true
            ORDER BY rm.last_message_time DESC
            LIMIT 50
        """), {"current_peer": current_user["peer_id"]})  # Use dictionary key
        
        conversations = []
        for row in result.fetchall():
            # Determine status
            status_str = "offline"
            if row[4]:  # last_seen
                time_diff = datetime.now(timezone.utc) - row[4]
                if time_diff.total_seconds() < 300:  # 5 minutes
                    status_str = "online"
                elif time_diff.total_seconds() < 3600:  # 1 hour
                    status_str = "away"
            
            conversations.append({
                "peer_id": row[0],
                "username": row[3],
                "last_message_time": row[1],
                "message_count": row[2],
                "status": status_str,
                "is_online": websocket_manager.is_peer_online(row[0])
            })
        
        return {
            "conversations": conversations,
            "total_conversations": len(conversations)
        }
        
    except Exception as e:
        logger.error(f"Failed to get conversations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get conversations: {str(e)}"
        )

@router.get("/stats")
async def get_message_stats(
    days: int = Query(7, ge=1, le=30),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get message statistics for current user"""
    try:
        # FIXED: Use INTERVAL with proper PostgreSQL syntax
        result = db.execute(text("""
            SELECT 
                COUNT(CASE WHEN sender_id = :peer_id THEN 1 END) as sent_count,
                COUNT(CASE WHEN receiver_id = :peer_id THEN 1 END) as received_count,
                COUNT(*) as total_count
            FROM messages
            WHERE (sender_id = :peer_id OR receiver_id = :peer_id)
            AND created_at >= CURRENT_TIMESTAMP - INTERVAL '%s days'
            AND created_at IS NOT NULL
        """ % days), {"peer_id": current_user["peer_id"]})  # Use dictionary key
        # Note: Using string formatting for INTERVAL as SQLAlchemy parameter binding doesn't work well with it
        
        counts = result.fetchone()
        
        # Get message types breakdown
        result = db.execute(text("""
            SELECT message_type, COUNT(*) as count
            FROM messages
            WHERE sender_id = :peer_id
            AND created_at >= CURRENT_TIMESTAMP - INTERVAL '%s days'
            AND created_at IS NOT NULL
            GROUP BY message_type
        """ % days), {"peer_id": current_user["peer_id"]})
        
        types_breakdown = {}
        for row in result.fetchall():
            types_breakdown[row[0]] = row[1]
        
        return {
            "period_days": days,
            "sent_messages": counts[0] or 0,
            "received_messages": counts[1] or 0,
            "total_messages": counts[2] or 0,
            "message_types": types_breakdown
        }
        
    except Exception as e:
        logger.error(f"Failed to get message stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get message statistics: {str(e)}"
        )

@router.delete("/{message_id}")
async def delete_message(
    message_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a message (soft delete - mark as deleted)"""
    try:
        # Verify message belongs to current user
        result = db.execute(text("""
            SELECT sender_id FROM messages WHERE id = :message_id
        """), {"message_id": message_id})
        
        message_data = result.fetchone()
        if not message_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Message not found"
            )
        
        if message_data[0] != current_user["peer_id"]:  # Use dictionary key
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Can only delete your own messages"
            )
        
        # Check if deleted_at column exists, if not use a different approach
        try:
            # Try to add deleted_at timestamp
            db.execute(text("""
                ALTER TABLE messages ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP WITH TIME ZONE
            """))
            db.commit()
            
            # Soft delete - add deleted flag
            db.execute(text("""
                UPDATE messages SET deleted_at = CURRENT_TIMESTAMP 
                WHERE id = :message_id
            """), {"message_id": message_id})
        except Exception:
            # If ALTER fails, just mark with a flag or delete entirely
            db.execute(text("""
                DELETE FROM messages WHERE id = :message_id
            """), {"message_id": message_id})
        
        db.commit()
        
        # Log blockchain event
        try:
            blockchain_service = BlockchainService(db)
            blockchain_service.log_event(current_user["peer_id"], "MESSAGE_DELETED", {
                "message_id": message_id,
                "deleted_at": datetime.now(timezone.utc).isoformat()
            })
        except Exception as e:
            logger.warning(f"Blockchain logging failed: {e}")
        
        return {
            "message": "Message deleted successfully",
            "message_id": message_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete message {message_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete message: {str(e)}"
        )