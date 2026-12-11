# ===========================
# api/groups.py - Group Management API Endpoints (FIXED)
# ===========================

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
import logging
import secrets
import uuid

# Database
from database.connection import get_db

# Services
from services.auth_service import AUTH_SERVICE, get_current_user
from services.dsu_service import DSUService
from services.blockchain_service import BlockchainService
from services.websocket_service import websocket_manager

# Utils
from utils.merkle_tree import MerkleTree

# Models
from pydantic import BaseModel, validator

logger = logging.getLogger(__name__)

router = APIRouter()

# ===========================
# HELPER FUNCTIONS
# ===========================

async def safe_websocket_send(peer_id: str, data: dict):
    """Safely send WebSocket message with error handling"""
    try:
        await websocket_manager.send_to_peer(peer_id, data)
        return True
    except Exception as e:
        logger.warning(f"WebSocket send failed to {peer_id}: {e}")
        return False

async def safe_websocket_broadcast(peer_ids: List[str], data: dict):
    """Safely broadcast WebSocket message with error handling"""
    try:
        await websocket_manager.broadcast_to_group(peer_ids, data)
        return True
    except Exception as e:
        logger.warning(f"WebSocket broadcast failed: {e}")
        return False

# ===========================
# PYDANTIC MODELS
# ===========================

class GroupMember(BaseModel):
    username: str
    peer_id: str
    last_seen: Optional[datetime]
    rank: int
    group_size: int
    is_leader: bool
    status: str

class GroupStats(BaseModel):
    group_leader: str
    total_members: int
    online_members: int
    offline_members: int
    created_at: Optional[datetime]
    members: List[GroupMember]

class GroupActivity(BaseModel):
    block_index: int
    peer_id: str
    username: str
    action: str
    details: Dict[str, Any]
    timestamp: datetime

class CreateGroupRequest(BaseModel):
    group_name: str
    description: str
    
    @validator('group_name')
    def validate_group_name(cls, v):
        if len(v) < 3 or len(v) > 50:
            raise ValueError('Group name must be between 3 and 50 characters')
        return v
    
    @validator('description')
    def validate_description(cls, v):
        if len(v) < 10 or len(v) > 500:
            raise ValueError('Description must be between 10 and 500 characters')
        return v

class GroupJoinRequest(BaseModel):
    message: Optional[str] = None
    
    @validator('message')
    def validate_message(cls, v):
        if v and len(v) > 500:
            raise ValueError('Message must be 500 characters or less')
        return v

class JoinRequestAction(BaseModel):
    action: str  # 'accepted' or 'rejected'
    message: Optional[str] = None

    @validator('action')
    def validate_action(cls, v):
        if v not in ['accepted', 'rejected']:
            raise ValueError('Action must be either accepted or rejected')
        return v

# ===========================
# GROUP ENDPOINTS
# ===========================

@router.get("/my/members")
async def get_my_group_members(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user's group members"""
    try:
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_user["peer_id"])
        
        return {
            "members": members,
            "total_members": len(members),
            "my_peer_id": current_user["peer_id"]
        }
        
    except Exception as e:
        logger.error(f"Failed to get group members for user {current_user['username']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get group members"
        )

@router.get("/stats")
async def get_group_stats(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed group statistics"""
    try:
        dsu_service = DSUService(db)
        stats = dsu_service.get_group_stats(current_user["peer_id"])
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get group stats for user {current_user['username']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get group statistics"
        )

@router.get("/members/{peer_id}")
async def get_group_members_by_peer(
    peer_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get group members for a specific peer (if in same group)"""
    try:
        dsu_service = DSUService(db)
        
        # Check if current user and target peer are in the same group
        current_root = dsu_service.find_root(current_user["peer_id"])
        target_root = dsu_service.find_root(peer_id)
        
        if current_root != target_root:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied - not in the same group"
            )
        
        members = dsu_service.get_group_members(peer_id)
        
        return {
            "members": members,
            "total_members": len(members),
            "requested_peer_id": peer_id,
            "group_leader": current_root
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get group members for peer {peer_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get group members"
        )

@router.get("/activity")
async def get_group_activity(
    days: int = 7,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get recent group activity"""
    try:
        blockchain_service = BlockchainService(db)
        activities = blockchain_service.get_group_activity(current_user["peer_id"], days)
        
        return {
            "activities": activities,
            "total_activities": len(activities),
            "period_days": days
        }
        
    except Exception as e:
        logger.error(f"Failed to get group activity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get group activity"
        )

@router.get("/merkle-tree")
async def get_group_merkle_tree(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get Merkle tree for current user's group"""
    try:
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_user["peer_id"])
        
        if not members:
            return {
                "merkle_root": None,
                "group_size": 0,
                "members": []
            }
        
        # Create Merkle tree from peer IDs
        peer_ids = [member["peer_id"] for member in members]
        merkle_tree = MerkleTree.create_from_peer_ids(peer_ids)
        
        # Get tree info
        tree_info = merkle_tree.get_tree_info()
        
        return {
            "merkle_root": tree_info["root"],
            "group_size": tree_info["total_items"],
            "tree_height": tree_info["tree_height"],
            "members": members,
            "peer_ids": peer_ids
        }
        
    except Exception as e:
        logger.error(f"Failed to get group Merkle tree: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get group Merkle tree"
        )

@router.get("/online-members")
async def get_online_group_members(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get currently online group members"""
    try:
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_user["peer_id"])
        
        # Filter online members (active in last 5 minutes)
        online_members = []
        offline_members = []
        
        for member in members:
            if member["status"] == "online":
                online_members.append(member)
            else:
                offline_members.append(member)
        
        # Also check WebSocket connections
        ws_online_peers = websocket_manager.get_online_peers()
        ws_peer_ids = [peer["peer_id"] for peer in ws_online_peers]
        
        # Update status based on WebSocket connections
        for member in online_members + offline_members:
            member["ws_connected"] = member["peer_id"] in ws_peer_ids
        
        return {
            "online_members": online_members,
            "offline_members": offline_members,
            "total_online": len(online_members),
            "total_offline": len(offline_members),
            "websocket_connected": len([m for m in online_members + offline_members if m.get("ws_connected")])
        }
        
    except Exception as e:
        logger.error(f"Failed to get online group members: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get online group members"
        )

@router.post("/broadcast-message")
async def broadcast_message_to_group(
    message: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Broadcast a message to all group members"""
    try:
        if len(message) > 1000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message too long (max 1000 characters)"
            )
        
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_user["peer_id"])
        
        if len(members) <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No group members to broadcast to"
            )
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_user["peer_id"], "GROUP_MESSAGE_BROADCAST", {
            "message_preview": message[:100] + "..." if len(message) > 100 else message,
            "group_size": len(members),
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Send to all group members except sender
        target_peer_ids = [m["peer_id"] for m in members if m["peer_id"] != current_user["peer_id"]]
        
        broadcast_data = {
            "type": "group_broadcast",
            "from_username": current_user["username"],
            "from_peer_id": current_user["peer_id"],
            "message": message,
            "group_size": len(members),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Safe WebSocket broadcast
        success = await safe_websocket_broadcast(target_peer_ids, broadcast_data)
        
        logger.info(f"Group message broadcast by {current_user['username']} to {len(target_peer_ids)} members")
        
        return {
            "message": "Message broadcast successfully",
            "sent_to": len(target_peer_ids),
            "group_size": len(members),
            "websocket_success": success
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to broadcast message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to broadcast message"
        )

@router.get("/connection-graph")
async def get_group_connection_graph(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get connection graph data for group visualization"""
    try:
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_user["peer_id"])
        
        if not members:
            return {
                "nodes": [],
                "edges": [],
                "group_size": 0
            }
        
        # Create nodes
        nodes = []
        for member in members:
            nodes.append({
                "id": member["peer_id"],
                "label": member["username"],
                "rank": member["rank"],
                "is_leader": member["is_leader"],
                "status": member["status"],
                "is_current_user": member["peer_id"] == current_user["peer_id"]
            })
        
        # Get connection history to create edges
        member_ids = [m["peer_id"] for m in members]
        placeholders = ','.join([f':peer_{i}' for i in range(len(member_ids))])
        params = {f'peer_{i}': peer_id for i, peer_id in enumerate(member_ids)}
        
        result = db.execute(text(f"""
            SELECT DISTINCT
                u1.peer_id as sender_peer_id,
                u2.peer_id as receiver_peer_id,
                cr.created_at
            FROM connection_requests cr
            JOIN users u1 ON cr.sender_id = u1.id
            JOIN users u2 ON cr.receiver_id = u2.id
            WHERE cr.status = 'accepted'
            AND (u1.peer_id IN ({placeholders}) OR u2.peer_id IN ({placeholders}))
            ORDER BY cr.created_at
        """), params)
        
        edges = []
        for row in result.fetchall():
            # Only include edges between current group members
            if row[0] in member_ids and row[1] in member_ids:
                edges.append({
                    "source": row[0],
                    "target": row[1],
                    "created_at": row[2].isoformat() if row[2] else None,
                    "type": "connection"
                })
        
        return {
            "nodes": nodes,
            "edges": edges,
            "group_size": len(members),
            "total_connections": len(edges)
        }
        
    except Exception as e:
        logger.error(f"Failed to get connection graph: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get connection graph"
        )

@router.get("/leader-info")
async def get_group_leader_info(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get information about the group leader"""
    try:
        dsu_service = DSUService(db)
        leader_id = dsu_service.find_root(current_user["peer_id"])
        
        # Get leader details
        result = db.execute(text("""
            SELECT u.username, u.peer_id, u.last_seen, u.created_at, ds.rank, ds.size
            FROM users u
            JOIN dsu_state ds ON u.peer_id = ds.peer_id
            WHERE u.peer_id = :leader_id
        """), {"leader_id": leader_id})
        
        leader_data = result.fetchone()
        if not leader_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Group leader not found"
            )
        
        # Determine leader status
        status_str = "offline"
        if leader_data[2]:  # last_seen
            time_diff = datetime.now(timezone.utc) - leader_data[2]
            if time_diff.total_seconds() < 300:  # 5 minutes
                status_str = "online"
            elif time_diff.total_seconds() < 3600:  # 1 hour
                status_str = "away"
        
        return {
            "leader_username": leader_data[0],
            "leader_peer_id": leader_data[1],
            "last_seen": leader_data[2],
            "created_at": leader_data[3],
            "rank": leader_data[4],
            "group_size": leader_data[5],
            "status": status_str,
            "is_current_user": leader_data[1] == current_user["peer_id"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get group leader info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get group leader info"
        )

@router.post("/create")
async def create_group(
    request: CreateGroupRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new group with current user as leader"""
    try:
        # Check if user is already in a group
        dsu_service = DSUService(db)
        current_root = dsu_service.find_root(current_user["peer_id"])
        
        if current_root != current_user["peer_id"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You are already part of a group"
            )
        
        # Generate UUIDs correctly
        group_uuid = uuid.uuid4()  # For database ID
        group_id = str(uuid.uuid4())  # For public group_id
        
        # Create group record with name and description
        db.execute(text("""
            INSERT INTO groups 
            (id, group_id, name, description, leader_id, group_size, is_active, created_at, updated_at)
            VALUES 
            (:id, :group_id, :name, :description, :leader_id, 1, true, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """), {
            "id": group_uuid,
            "group_id": group_id,
            "name": request.group_name,
            "description": request.description,
            "leader_id": current_user["peer_id"]
        })
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_user["peer_id"], "GROUP_CREATED", {
            "group_id": group_id,
            "group_name": request.group_name,
            "description": request.description,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        db.commit()
        
        return {
            "message": "Group created successfully",
            "group_id": group_id,
            "group_uuid": str(group_uuid),
            "group_name": request.group_name,
            "description": request.description
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create group: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create group: {str(e)}"
        )

@router.post("/join/{group_id}")
async def request_join_group(
    group_id: str,
    request: GroupJoinRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Request to join a group"""
    try:
        # Check if group exists and get leader info
        result = db.execute(text("""
            SELECT g.*, u.username, u.peer_id
            FROM groups g
            JOIN users u ON g.leader_id = u.peer_id
            WHERE g.group_id = :group_id AND g.is_active = true
        """), {"group_id": group_id})
        
        group_data = result.fetchone()
        if not group_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Group not found"
            )
        
        # Check if user is already in a group
        dsu_service = DSUService(db)
        current_root = dsu_service.find_root(current_user["peer_id"])
        if current_root != current_user["peer_id"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You are already part of a group"
            )
        
        # Check for existing pending request
        result = db.execute(text("""
            SELECT id FROM group_join_requests
            WHERE requester_peer_id = :peer_id 
            AND group_id = :group_id 
            AND status = 'pending'
        """), {
            "peer_id": current_user["peer_id"],
            "group_id": group_id
        })
        
        if result.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You already have a pending request to join this group"
            )
        
        # Create join request with UUID
        request_id = str(uuid.uuid4())
        db.execute(text("""
            INSERT INTO group_join_requests 
            (id, group_id, requester_peer_id, message, status, created_at)
            VALUES (:id, :group_id, :requester_peer_id, :message, 'pending', CURRENT_TIMESTAMP)
        """), {
            "id": request_id,
            "group_id": group_id,
            "requester_peer_id": current_user["peer_id"],
            "message": request.message
        })
        
        db.commit()
        
        # Safe WebSocket notification with proper field access
        leader_peer_id = group_data[4]  # Assuming leader_id is at index 4
        group_name = group_data[2]      # Assuming name is at index 2
        
        await safe_websocket_send(leader_peer_id, {
            "type": "group_join_request",
            "request_id": request_id,
            "group_id": group_id,
            "group_name": group_name,
            "from_username": current_user["username"],
            "from_peer_id": current_user["peer_id"],
            "message": request.message,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        return {
            "message": "Join request sent successfully",
            "request_id": request_id,
            "group_id": group_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to send group join request: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send join request: {str(e)}"
        )

@router.post("/invite/{username}")
async def invite_to_group(
    username: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Invite a user to join your group (leader only)"""
    try:
        # Get current user's group info
        result = db.execute(text("""
            SELECT id FROM groups 
            WHERE leader_id = :peer_id AND is_active = true
        """), {"peer_id": current_user["peer_id"]})
        
        if not result.fetchone():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only group leaders can send invites"
            )
        
        # Get target user info
        result = db.execute(text("""
            SELECT peer_id, username FROM users 
            WHERE username = :username AND is_active = true
        """), {"username": username})
        
        user = result.fetchone()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Check if user is already in a group
        dsu_service = DSUService(db)
        target_root = dsu_service.find_root(user[0])
        if target_root != user[0]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User is already in a group"
            )
        
        # Create group invitation with UUID
        invite_id = str(uuid.uuid4())
        db.execute(text("""
            INSERT INTO group_invitations 
            (id, leader_peer_id, invited_peer_id, status, created_at)
            VALUES (:id, :leader_id, :invited_id, 'pending', CURRENT_TIMESTAMP)
        """), {
            "id": invite_id,
            "leader_id": current_user["peer_id"],
            "invited_id": user[0]
        })
        
        db.commit()
        
        # Notify invited user
        group_info = dsu_service.get_group_stats(current_user["peer_id"])
        await safe_websocket_send(user[0], {
            "type": "group_invitation",
            "invite_id": invite_id,
            "from_username": current_user["username"],
            "from_peer_id": current_user["peer_id"],
            "group_size": group_info["total_members"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        return {
            "message": "Invitation sent successfully",  
            "invite_id": invite_id,
            "to_username": username
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to send group invitation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send invitation"
        )

@router.get("/details/{group_id}")
async def get_group_details(
    group_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get group details"""
    try:
        result = db.execute(text("""
            SELECT 
                g.id, g.group_id, g.name, g.description,
                g.leader_id, g.group_size, g.created_at,
                u.username as leader_username,
                u.last_seen as leader_last_seen
            FROM groups g
            JOIN users u ON g.leader_id = u.peer_id
            WHERE g.group_id = :group_id AND g.is_active = true
        """), {"group_id": group_id})
        
        group = result.fetchone()
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Group not found"
            )
            
        return {
            "id": str(group[0]),
            "group_id": group[1],
            "name": group[2],
            "description": group[3],
            "leader_id": group[4],
            "leader_username": group[7],
            "group_size": group[5],
            "created_at": group[6],
            "leader_status": "online" if (group[8] and 
                (datetime.now(timezone.utc) - group[8]).total_seconds() < 300) else "offline"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get group details: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get group details"
        )

@router.get("/pending-requests")
async def get_pending_requests(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all pending join requests for the group leader"""
    try:
        result = db.execute(text("""
            SELECT 
                jr.id, jr.group_id, jr.message, jr.created_at,
                u.username, u.peer_id, u.last_seen
            FROM group_join_requests jr
            JOIN users u ON jr.requester_peer_id = u.peer_id
            JOIN groups g ON jr.group_id = g.group_id
            WHERE g.leader_id = :leader_id 
            AND jr.status = 'pending'
            ORDER BY jr.created_at DESC
        """), {"leader_id": current_user["peer_id"]})
        
        requests = []
        for row in result:
            requests.append({
                "request_id": str(row[0]),
                "group_id": row[1],
                "message": row[2],
                "created_at": row[3],
                "username": row[4],
                "peer_id": row[5],
                "last_seen": row[6]
            })
            
        return {
            "pending_requests": requests,
            "total": len(requests)
        }
        
    except Exception as e:
        logger.error(f"Failed to get pending requests: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get pending requests"
        )

@router.post("/requests/{request_id}/respond")
async def respond_to_join_request(
    request_id: str,
    action: JoinRequestAction,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Accept or reject a group join request"""
    try:
        # Verify the request and leadership
        result = db.execute(text("""
            SELECT 
                jr.group_id, jr.requester_peer_id, jr.status,
                u.username, g.name as group_name
            FROM group_join_requests jr
            JOIN groups g ON jr.group_id = g.group_id
            JOIN users u ON jr.requester_peer_id = u.peer_id
            WHERE jr.id = :request_id
            AND g.leader_id = :leader_id
        """), {
            "request_id": request_id,
            "leader_id": current_user["peer_id"]
        })
        
        request_data = result.fetchone()
        if not request_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Join request not found or you're not the group leader"
            )
            
        if request_data[2] != 'pending':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Request already {request_data[2]}"
            )
        
        # Update request status
        db.execute(text("""
            UPDATE group_join_requests
            SET status = :status, responded_at = CURRENT_TIMESTAMP
            WHERE id = :request_id
        """), {
            "status": action.action,
            "request_id": request_id
        })
        
        if action.action == 'accepted':
            # Use correct DSU method
            dsu_service = DSUService(db)
            union_result = dsu_service.union_peers(current_user["peer_id"], request_data[1])
            
            # Update group size in groups table
            new_size = union_result.get('group_size', 1)
            db.execute(text("""
                UPDATE groups 
                SET group_size = :new_size, updated_at = CURRENT_TIMESTAMP
                WHERE leader_id = :leader_id
            """), {
                "new_size": new_size,
                "leader_id": current_user["peer_id"]
            })
            
            # Log blockchain event
            blockchain_service = BlockchainService(db)
            blockchain_service.log_event(current_user["peer_id"], "GROUP_MEMBER_ADDED", {
                "group_id": request_data[0],
                "new_member": request_data[3],
                "new_group_size": new_size,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        
        db.commit()
        
        # Safe WebSocket notification
        await safe_websocket_send(request_data[1], {
            "type": "group_join_response",
            "request_id": request_id,
            "group_id": request_data[0],
            "group_name": request_data[4],
            "status": action.action,
            "message": action.message,
            "from_username": current_user["username"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        return {
            "message": f"Join request {action.action} successfully",
            "request_id": request_id,
            "group_id": request_data[0],
            "status": action.action
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to handle join request: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to handle join request: {str(e)}"
        )

@router.post("/leave")
async def leave_group(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Leave current group"""
    try:
        dsu_service = DSUService(db)
        current_root = dsu_service.find_root(current_user["peer_id"])
        
        if current_root == current_user["peer_id"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You are not in a group or you are the group leader. Leaders cannot leave groups."
            )
        
        # Get current group info before leaving
        members = dsu_service.get_group_members(current_user["peer_id"])
        group_size = len(members)
        
        # Leave the group (this should reset the user to be their own parent)
        dsu_service.leave_group(current_user["peer_id"])
        
        # Update group size in groups table
        db.execute(text("""
            UPDATE groups 
            SET group_size = group_size - 1, updated_at = CURRENT_TIMESTAMP
            WHERE leader_id = :leader_id
        """), {"leader_id": current_root})
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_user["peer_id"], "GROUP_LEFT", {
            "former_group_leader": current_root,
            "former_group_size": group_size,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Notify remaining group members
        remaining_members = [m["peer_id"] for m in members if m["peer_id"] != current_user["peer_id"]]
        
        if remaining_members:
            broadcast_data = {
                "type": "group_member_left",
                "left_username": current_user["username"],
                "left_peer_id": current_user["peer_id"],
                "new_group_size": group_size - 1,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            await safe_websocket_broadcast(remaining_members, broadcast_data)
        
        db.commit()
        
        return {
            "message": "Successfully left the group",
            "former_group_leader": current_root,
            "former_group_size": group_size
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to leave group: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to leave group"
        )

@router.delete("/disband")
async def disband_group(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Disband group (leader only)"""
    try:
        # Check if user is a group leader
        result = db.execute(text("""
            SELECT id, group_id, name FROM groups 
            WHERE leader_id = :peer_id AND is_active = true
        """), {"peer_id": current_user["peer_id"]})
        
        group_data = result.fetchone()
        if not group_data:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only group leaders can disband groups"
            )
        
        # Get all group members before disbanding
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_user["peer_id"])
        member_peer_ids = [m["peer_id"] for m in members if m["peer_id"] != current_user["peer_id"]]
        
        # Disband the group in DSU (reset all members to be their own parents)
        dsu_service.disband_group(current_user["peer_id"])
        
        # Mark group as inactive
        db.execute(text("""
            UPDATE groups 
            SET is_active = false, updated_at = CURRENT_TIMESTAMP
            WHERE id = :group_id
        """), {"group_id": group_data[0]})
        
        # Update all pending requests for this group
        db.execute(text("""
            UPDATE group_join_requests
            SET status = 'cancelled', responded_at = CURRENT_TIMESTAMP
            WHERE group_id = :group_id AND status = 'pending'
        """), {"group_id": group_data[1]})
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_user["peer_id"], "GROUP_DISBANDED", {
            "group_id": group_data[1],
            "group_name": group_data[2],
            "member_count": len(members),
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Notify all former group members
        if member_peer_ids:
            broadcast_data = {
                "type": "group_disbanded",
                "group_name": group_data[2],
                "disbanded_by": current_user["username"],
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            await safe_websocket_broadcast(member_peer_ids, broadcast_data)
        
        db.commit()
        
        return {
            "message": "Group disbanded successfully",
            "group_name": group_data[2],
            "former_members": len(members)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to disband group: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disband group"
        )

@router.post("/kick/{username}")
async def kick_member(
    username: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Kick a member from group (leader only)"""
    try:
        # Check if user is a group leader
        result = db.execute(text("""
            SELECT id, group_id, name FROM groups 
            WHERE leader_id = :peer_id AND is_active = true
        """), {"peer_id": current_user["peer_id"]})
        
        group_data = result.fetchone()
        if not group_data:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only group leaders can kick members"
            )
        
        # Get target user info
        result = db.execute(text("""
            SELECT peer_id, username FROM users 
            WHERE username = :username AND is_active = true
        """), {"username": username})
        
        user = result.fetchone()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        target_peer_id = user[0]
        
        # Check if user is in the same group
        dsu_service = DSUService(db)
        current_root = dsu_service.find_root(current_user["peer_id"])
        target_root = dsu_service.find_root(target_peer_id)
        
        if current_root != target_root:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User is not in your group"
            )
        
        if target_peer_id == current_user["peer_id"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot kick yourself"
            )
        
        # Get current group info
        members = dsu_service.get_group_members(current_user["peer_id"])
        group_size = len(members)
        
        # Remove user from group
        dsu_service.leave_group(target_peer_id)
        
        # Update group size
        db.execute(text("""
            UPDATE groups 
            SET group_size = group_size - 1, updated_at = CURRENT_TIMESTAMP
            WHERE leader_id = :leader_id
        """), {"leader_id": current_user["peer_id"]})
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_user["peer_id"], "GROUP_MEMBER_KICKED", {
            "kicked_username": username,
            "kicked_peer_id": target_peer_id,
            "group_id": group_data[1],
            "new_group_size": group_size - 1,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Notify kicked user
        await safe_websocket_send(target_peer_id, {
            "type": "kicked_from_group",
            "group_name": group_data[2],
            "kicked_by": current_user["username"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Notify remaining group members
        remaining_members = [m["peer_id"] for m in members if m["peer_id"] not in [current_user["peer_id"], target_peer_id]]
        
        if remaining_members:
            broadcast_data = {
                "type": "group_member_kicked",
                "kicked_username": username,
                "kicked_by": current_user["username"],
                "new_group_size": group_size - 1,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            await safe_websocket_broadcast(remaining_members, broadcast_data)
        
        db.commit()
        
        return {
            "message": f"Successfully kicked {username} from the group",
            "kicked_username": username,
            "new_group_size": group_size - 1
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to kick member: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to kick member"
        )