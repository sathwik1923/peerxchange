# ===========================
# api/connections.py - Connection Management API Endpoints
# ===========================

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timezone
from typing import List, Optional
import uuid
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
from uuid import UUID



logger = logging.getLogger(__name__)

router = APIRouter()

# ===========================
# PYDANTIC MODELS
# ===========================

class ConnectionRequest(BaseModel):
    receiver_username: str
    connection_type: str = "peer"
    message: Optional[str] = None
    
    @validator('connection_type')
    def validate_connection_type(cls, v):
        v = v.capitalize()
        if v not in ["Peer", "Group"]:
            raise ValueError('Connection type must be "Peer" or "Group"')
        return v
    
    @validator('message')
    def validate_message(cls, v):
        if v and len(v) > 500:
            raise ValueError('Message must be 500 characters or less')
        return v

class ConnectionResponse(BaseModel):
    request_id: str
    action: str
    
    @validator('action')
    def validate_action(cls, v):
        if v not in ["accept", "reject"]:
            raise ValueError('Action must be "accept" or "reject"')
        return v

class ConnectionRequestInfo(BaseModel):
    request_id: str
    connection_type: str
    message: Optional[str]
    created_at: datetime
    from_username: str
    to_username: str
    status: str

# ENDPOINT ANALYSIS AND ISSUES FOUND:

# 1. SEND CONNECTION REQUEST (/request) - ✅ MOSTLY GOOD
# Issues: None major, this looks correct with the schema

# 2. RESPOND TO REQUEST (/respond) - ⚠️ MISSING COLUMN
# Issue: Uses 'responded_at' column which might not exist
# Fix: Add the column or remove the reference

# 3. GET PENDING REQUESTS (/pending) - ✅ GOOD
# No issues found

# 4. GET CONNECTION HISTORY (/history) - ⚠️ MISSING COLUMN  
# Issue: Uses 'responded_at' column which might not exist
# Fix: Add the column or make it optional

# 5. CANCEL REQUEST (/cancel/{request_id}) - ⚠️ MISSING COLUMN
# Issue: Uses 'responded_at' column which might not exist
# Fix: Add the column or remove the reference

# MAIN ISSUES TO FIX:

# Issue 1: Missing 'responded_at' column
# Current schema shows connection_requests table doesn't have this column

# Issue 2: Potential constraint conflicts
# The unique constraints might still be causing issues

# Let's provide fixes:

# =============================================================================
# FIXED VERSION OF ENDPOINTS
# =============================================================================

# # OPTION 1: Add the missing column to database (RECOMMENDED)
# """
# ALTER TABLE connection_requests 
# ADD COLUMN responded_at TIMESTAMP WITH TIME ZONE;
# """

# OPTION 2: Remove responded_at references from code (if you don't want the column)

# Here are the corrected endpoints:


# ===========================
# CONNECTION ENDPOINTS
# ===========================

@router.post("/request")
async def send_connection_request(
    request: ConnectionRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send connection request to another user"""
    try:
        # First, get receiver info using mappings for column name access
        result = db.execute(text("""
            SELECT id, peer_id, username FROM users 
            WHERE username = :username AND is_active = true
        """), {"username": request.receiver_username})
        
        receiver = result.mappings().fetchone()
        if not receiver:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if receiver["peer_id"] == current_user["peer_id"]:  # peer_id comparison
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot send request to yourself"
            )
        
        # Check for existing pending request (both directions)
        # This query checks for any pending requests between the two users
        result = db.execute(text("""
            SELECT id, status FROM connection_requests 
            WHERE ((sender_id = :sender_id AND receiver_id = :receiver_id) 
                   OR (sender_id = :receiver_id AND receiver_id = :sender_id))
            AND status = 'pending'
        """), {"sender_id": current_user["id"], "receiver_id": receiver["id"]})
        
        existing_request = result.fetchone()
        if existing_request:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A pending connection request already exists between you and this user"
            )
        
        # Check if already connected via DSU
        dsu_service = DSUService(db)
        sender_root = dsu_service.find_root(current_user["peer_id"])
        receiver_root = dsu_service.find_root(receiver["peer_id"])
        
        if sender_root == receiver_root:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Already connected to this user"
            )
        
        print("\nready to create connection\n")
        # Create connection request with explicit status and timestamps
        
        request_id = str(uuid.uuid4())
        db.execute(text("""
            INSERT INTO connection_requests (
                id, sender_id, receiver_id, connection_type, message, 
                status, created_at, updated_at
            )
            VALUES (
                :id, :sender_id, :receiver_id, :connection_type, :message, 
                'pending', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
        """), {
            "id": request_id,
            "sender_id": current_user["id"],
            "receiver_id": receiver["id"],
            "connection_type": request.connection_type.lower(),
            "message": request.message
        })
        print("\nconnection request created\n")
        db.commit()
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_user["peer_id"], "CONNECTION_REQUEST_SENT", {
            "to_username": request.receiver_username,
            "to_peer_id": receiver["peer_id"],
            "connection_type": request.connection_type,
            "message": request.message,
            "request_id": request_id
        })
        
        # Send WebSocket notification
        await websocket_manager.send_to_peer(receiver["peer_id"], {
            "type": "connection_request",
            "request_id": request_id,
            "from_username": current_user["username"],
            "from_peer_id": current_user["peer_id"],
            "connection_type": request.connection_type,
            "message": request.message,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        logger.info(f"Connection request sent from {current_user['username']} to {request.receiver_username}")
        
        return {
            "message": "Connection request sent successfully",
            "request_id": request_id,
            "to_username": request.receiver_username
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error details: {e}")
        db.rollback()
        logger.error(f"Failed to send connection request: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send connection request"
        )

@router.post("/respond")
async def respond_to_connection_request(
    response: ConnectionResponse,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Respond to a connection request (accept/reject)"""
    try:
        # Get the connection request
        result = db.execute(text("""
            SELECT cr.*, 
                   sender.username as sender_username, 
                   sender.peer_id as sender_peer_id,
                   receiver.username as receiver_username,
                   receiver.peer_id as receiver_peer_id
            FROM connection_requests cr
            JOIN users sender ON cr.sender_id = sender.id
            JOIN users receiver ON cr.receiver_id = receiver.id
            WHERE cr.id = :request_id AND cr.receiver_id = :user_id AND cr.status = 'pending'
        """), {
            "request_id": response.request_id,
            "user_id": current_user["id"]
        })
        
        request_data = result.mappings().fetchone()
        if not request_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection request not found or already processed"
            )
        
        # Determine the new status based on action
        new_status = "accepted" if response.action.lower() == "accept" else "rejected"
        
        # Update the request status and set responded_at timestamp
        # Check if responded_at column exists first
        try:
            db.execute(text("""
                UPDATE connection_requests 
                SET status = :status, responded_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
            """), {
                "status": new_status,
                "id": response.request_id
            })
        except Exception as e:
            # If responded_at column doesn't exist, update without it
            if "responded_at" in str(e):
                db.execute(text("""
                    UPDATE connection_requests 
                    SET status = :status, updated_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                """), {
                    "status": new_status,
                    "id": response.request_id
                })
            else:
                raise e
        
        # If accepted, update DSU (Disjoint Set Union) to connect users
        if new_status == "accepted":
            dsu_service = DSUService(db)
            dsu_service.union_peers(request_data["sender_peer_id"], request_data["receiver_peer_id"])
        
        db.commit()
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_user["peer_id"], f"CONNECTION_REQUEST_{new_status.upper()}", {
            "request_id": response.request_id,
            "from_username": request_data["sender_username"],
            "from_peer_id": request_data["sender_peer_id"],
            "connection_type": request_data["connection_type"],
            "action": response.action
        })
        
        # Send WebSocket notification to the sender
        await websocket_manager.send_to_peer(request_data["sender_peer_id"], {
            "type": "connection_response",
            "request_id": response.request_id,
            "action": response.action,
            "status": new_status,
            "from_username": current_user["username"],
            "from_peer_id": current_user["peer_id"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        logger.info(f"Connection request {response.action}ed by {current_user['username']}")
        
        return {
            "message": f"Connection request {response.action}ed successfully",
            "request_id": response.request_id,
            "status": new_status,
            "connected_to": request_data["sender_username"] if new_status == "accepted" else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error details: {e}")
        db.rollback()
        logger.error(f"Failed to respond to connection request: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to respond to connection request"
        )

@router.get("/pending")
async def get_pending_requests(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get pending connection requests (incoming and outgoing)"""
    try:
        # Incoming requests (requests TO current user)
        result = db.execute(text("""
            SELECT cr.id, cr.connection_type, cr.message, cr.created_at, u.username, u.peer_id
            FROM connection_requests cr
            JOIN users u ON cr.sender_id = u.id
            WHERE cr.receiver_id = :user_id AND cr.status = 'pending'
            ORDER BY cr.created_at DESC
        """), {"user_id": current_user["id"]})
        
        incoming = []
        for row in result.mappings().fetchall():
            incoming.append({
                "request_id": row["id"],
                "connection_type": row["connection_type"],
                "message": row["message"],
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
                "from_username": row["username"],
                "from_peer_id": row["peer_id"]
            })
        
        # Outgoing requests (requests FROM current user)
        result = db.execute(text("""
            SELECT cr.id, cr.connection_type, cr.message, cr.created_at, u.username, u.peer_id
            FROM connection_requests cr
            JOIN users u ON cr.receiver_id = u.id
            WHERE cr.sender_id = :user_id AND cr.status = 'pending'
            ORDER BY cr.created_at DESC
        """), {"user_id": current_user["id"]})
        
        outgoing = []
        for row in result.mappings().fetchall():
            outgoing.append({
                "request_id": row["id"],
                "connection_type": row["connection_type"],
                "message": row["message"],
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
                "to_username": row["username"],
                "to_peer_id": row["peer_id"]
            })
        
        return {
            "incoming": incoming,
            "outgoing": outgoing,
            "total_incoming": len(incoming),
            "total_outgoing": len(outgoing)
        }
        
    except Exception as e:
        logger.error(f"Failed to get pending requests for user {current_user['username']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get pending requests"
        )

@router.get("/history")
async def get_connection_history(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get connection request history"""
    try:
        # Check if responded_at column exists
        column_check = db.execute(text("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'connection_requests' AND column_name = 'responded_at'
        """)).fetchone()
        
        has_responded_at = column_check is not None
        
        if has_responded_at:
            result = db.execute(text("""
                SELECT 
                    cr.id, cr.connection_type, cr.message, cr.status, 
                    cr.created_at, cr.responded_at,
                    u_sender.username as sender_username,
                    u_receiver.username as receiver_username,
                    CASE 
                        WHEN cr.sender_id = :user_id THEN 'sent'
                        ELSE 'received'
                    END as direction
                FROM connection_requests cr
                JOIN users u_sender ON cr.sender_id = u_sender.id
                JOIN users u_receiver ON cr.receiver_id = u_receiver.id
                WHERE cr.sender_id = :user_id OR cr.receiver_id = :user_id
                ORDER BY cr.created_at DESC
                LIMIT 50
            """), {"user_id": current_user["id"]})
        else:
            result = db.execute(text("""
                SELECT 
                    cr.id, cr.connection_type, cr.message, cr.status, 
                    cr.created_at, cr.updated_at as responded_at,
                    u_sender.username as sender_username,
                    u_receiver.username as receiver_username,
                    CASE 
                        WHEN cr.sender_id = :user_id THEN 'sent'
                        ELSE 'received'
                    END as direction
                FROM connection_requests cr
                JOIN users u_sender ON cr.sender_id = u_sender.id
                JOIN users u_receiver ON cr.receiver_id = u_receiver.id
                WHERE cr.sender_id = :user_id OR cr.receiver_id = :user_id
                ORDER BY cr.created_at DESC
                LIMIT 50
            """), {"user_id": current_user["id"]})
        
        history = []
        for row in result.mappings().fetchall():
            history.append({
                "request_id": row["id"],
                "connection_type": row["connection_type"],
                "message": row["message"],
                "status": row["status"],
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
                "responded_at": row["responded_at"].isoformat() if row["responded_at"] else None,
                "sender_username": row["sender_username"],
                "receiver_username": row["receiver_username"],
                "direction": row["direction"]
            })
        
        return {
            "history": history,
            "total_records": len(history)
        }
        
    except Exception as e:
        logger.error(f"Failed to get connection history for user {current_user['username']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get connection history"
        )

@router.delete("/cancel/{request_id}")
async def cancel_connection_request(
    request_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel a pending connection request"""
    try:
        # Verify the request belongs to current user and is pending using mappings
        result = db.execute(text("""
            SELECT cr.*, u.username as receiver_username, u.peer_id as receiver_peer_id
            FROM connection_requests cr
            JOIN users u ON cr.receiver_id = u.id
            WHERE cr.id = :request_id AND cr.sender_id = :sender_id AND cr.status = 'pending'
        """), {"request_id": request_id, "sender_id": current_user["id"]})
        
        request_data = result.mappings().fetchone()
        if not request_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection request not found or cannot be cancelled"
            )
        
        # Update request status to cancelled
        # Check if responded_at column exists
        try:
            db.execute(text("""
                UPDATE connection_requests 
                SET status = 'cancelled', responded_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = :request_id
            """), {"request_id": request_id})
        except Exception as e:
            # If responded_at column doesn't exist, update without it
            if "responded_at" in str(e):
                db.execute(text("""
                    UPDATE connection_requests 
                    SET status = 'cancelled', updated_at = CURRENT_TIMESTAMP
                    WHERE id = :request_id
                """), {"request_id": request_id})
            else:
                raise e
        
        db.commit()
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_user["peer_id"], "CONNECTION_REQUEST_CANCELLED", {
            "to_username": request_data["receiver_username"],
            "to_peer_id": request_data["receiver_peer_id"],
            "request_id": request_id
        })
        
        # Notify receiver about cancellation
        await websocket_manager.send_to_peer(request_data["receiver_peer_id"], {
            "type": "connection_request_cancelled",
            "request_id": request_id,
            "from_username": current_user["username"],
            "from_peer_id": current_user["peer_id"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        logger.info(f"Connection request cancelled: {request_id}")
        
        return {
            "message": "Connection request cancelled successfully",
            "request_id": request_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to cancel connection request {request_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel connection request"
        )



# @router.post("/respond")
# async def respond_to_connection_request(
#     response: ConnectionResponse,
#     current_user = Depends(get_current_user),
#     db: Session = Depends(get_db)
# ):
#     """Respond to a connection request (accept/reject)"""
#     try:
#         # Get the connection request
#         result = db.execute(text("""
#             SELECT cr.*, 
#                    sender.username as sender_username, 
#                    sender.peer_id as sender_peer_id,
#                    receiver.username as receiver_username,
#                    receiver.peer_id as receiver_peer_id
#             FROM connection_requests cr
#             JOIN users sender ON cr.sender_id = sender.id
#             JOIN users receiver ON cr.receiver_id = receiver.id
#             WHERE cr.id = :request_id AND cr.receiver_id = :user_id AND cr.status = 'pending'
#         """), {
#             "request_id": response.request_id,
#             "user_id": current_user["id"]
#         })
        
#         request_data = result.mappings().fetchone()
#         if not request_data:
#             raise HTTPException(
#                 status_code=status.HTTP_404_NOT_FOUND,
#                 detail="Connection request not found or already processed"
#             )
        
#         # Determine the new status based on action
#         new_status = "accepted" if response.action.lower() == "accept" else "rejected"
        
#         # Update the request status and set responded_at timestamp
#         db.execute(text("""
#             UPDATE connection_requests 
#             SET status = :status, responded_at = CURRENT_TIMESTAMP
#             WHERE id = :id
#         """), {
#             "status": new_status,
#             "id": response.request_id
#         })
        
#         # If accepted, update DSU (Disjoint Set Union) to connect users
#         if new_status == "accepted":
#             dsu_service = DSUService(db)
#             dsu_service.union(request_data["sender_peer_id"], request_data["receiver_peer_id"])
        
#         db.commit()
        
#         # Log blockchain event
#         blockchain_service = BlockchainService(db)
#         blockchain_service.log_event(current_user["peer_id"], f"CONNECTION_REQUEST_{new_status.upper()}", {
#             "request_id": response.request_id,
#             "from_username": request_data["sender_username"],
#             "from_peer_id": request_data["sender_peer_id"],
#             "connection_type": request_data["connection_type"],
#             "action": response.action
#         })
        
#         # Send WebSocket notification to the sender
#         await websocket_manager.send_to_peer(request_data["sender_peer_id"], {
#             "type": "connection_response",
#             "request_id": response.request_id,
#             "action": response.action,
#             "status": new_status,
#             "from_username": current_user["username"],
#             "from_peer_id": current_user["peer_id"],
#             "timestamp": datetime.now(timezone.utc).isoformat()
#         })
        
#         logger.info(f"Connection request {response.action}ed by {current_user['username']}")
        
#         return {
#             "message": f"Connection request {response.action}ed successfully",
#             "request_id": response.request_id,
#             "status": new_status,
#             "connected_to": request_data["sender_username"] if new_status == "accepted" else None
#         }
        
#     except HTTPException:
#         raise
#     except Exception as e:
#         print(f"Error details: {e}")
#         db.rollback()
#         logger.error(f"Failed to respond to connection request: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="Failed to respond to connection request"
#         )
    
# @router.get("/history")
# async def get_connection_history(
#     current_user = Depends(get_current_user),
#     db: Session = Depends(get_db)
# ):
#     """Get connection request history"""
#     try:
#         result = db.execute(text("""
#             SELECT 
#                 cr.id, cr.connection_type, cr.message, cr.status, 
#                 cr.created_at, cr.responded_at,
#                 u_sender.username as sender_username,
#                 u_receiver.username as receiver_username,
#                 CASE 
#                     WHEN cr.sender_id = :user_id THEN 'sent'
#                     ELSE 'received'
#                 END as direction
#             FROM connection_requests cr
#             JOIN users u_sender ON cr.sender_id = u_sender.id
#             JOIN users u_receiver ON cr.receiver_id = u_receiver.id
#             WHERE cr.sender_id = :user_id OR cr.receiver_id = :user_id
#             ORDER BY cr.created_at DESC
#             LIMIT 50
#         """), {"user_id": current_user["id"]})
        
#         history = []
#         for row in result.mappings().fetchall():
#             history.append({
#                 "request_id": row["id"],
#                 "connection_type": row["connection_type"],
#                 "message": row["message"],
#                 "status": row["status"],
#                 "created_at": row["created_at"].isoformat() if row["created_at"] else None,
#                 "responded_at": row["responded_at"].isoformat() if row["responded_at"] else None,
#                 "sender_username": row["sender_username"],
#                 "receiver_username": row["receiver_username"],
#                 "direction": row["direction"]
#             })
        
#         return {
#             "history": history,
#             "total_records": len(history)
#         }
        
#     except Exception as e:
#         logger.error(f"Failed to get connection history for user {current_user['username']}: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="Failed to get connection history"
#         )

# @router.delete("/cancel/{request_id}")
# async def cancel_connection_request(
#     request_id: str,
#     current_user = Depends(get_current_user),
#     db: Session = Depends(get_db)
# ):
#     """Cancel a pending connection request"""
#     try:
#         # Verify the request belongs to current user and is pending using mappings
#         result = db.execute(text("""
#             SELECT cr.*, u.username as receiver_username, u.peer_id as receiver_peer_id
#             FROM connection_requests cr
#             JOIN users u ON cr.receiver_id = u.id
#             WHERE cr.id = :request_id AND cr.sender_id = :sender_id AND cr.status = 'pending'
#         """), {"request_id": request_id, "sender_id": current_user["id"]})
        
#         request_data = result.mappings().fetchone()
#         if not request_data:
#             raise HTTPException(
#                 status_code=status.HTTP_404_NOT_FOUND,
#                 detail="Connection request not found or cannot be cancelled"
#             )
        
#         # Update request status to cancelled
#         db.execute(text("""
#             UPDATE connection_requests SET status = 'cancelled', responded_at = CURRENT_TIMESTAMP
#             WHERE id = :request_id
#         """), {"request_id": request_id})
        
#         db.commit()
        
#         # Log blockchain event
#         blockchain_service = BlockchainService(db)
#         blockchain_service.log_event(current_user["peer_id"], "CONNECTION_REQUEST_CANCELLED", {
#             "to_username": request_data["receiver_username"],
#             "to_peer_id": request_data["receiver_peer_id"],
#             "request_id": request_id
#         })
        
#         # Notify receiver about cancellation
#         await websocket_manager.send_to_peer(request_data["receiver_peer_id"], {
#             "type": "connection_request_cancelled",
#             "request_id": request_id,
#             "from_username": current_user["username"],
#             "from_peer_id": current_user["peer_id"],
#             "timestamp": datetime.now(timezone.utc).isoformat()
#         })
        
#         logger.info(f"Connection request cancelled: {request_id}")
        
#         return {
#             "message": "Connection request cancelled successfully",
#             "request_id": request_id
#         }
        
#     except HTTPException:
#         raise
#     except Exception as e:
#         db.rollback()
#         logger.error(f"Failed to cancel connection request {request_id}: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="Failed to cancel connection request"
#         )
    