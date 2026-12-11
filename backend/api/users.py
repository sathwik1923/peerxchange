# ===========================
# api/users.py - User Management API Endpoints
# ===========================

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timezone
from typing import List, Optional, Type as TypeList
import logging

# Database
from database.connection import get_db

# Services
from services.auth_service import AUTH_SERVICE,get_current_user
from services.blockchain_service import BlockchainService

# Models
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter()

# ===========================
# PYDANTIC MODELS
# ===========================

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    peer_id: str
    is_active: bool
    last_seen: Optional[datetime]
    created_at: datetime

class UserSearchResult(BaseModel):
    username: str
    peer_id: str
    last_seen: Optional[datetime]
    created_at: datetime
    status: str

class UserProfile(BaseModel):
    username: str
    email: str
    peer_id: str
    is_active: bool
    last_seen: Optional[datetime]
    created_at: datetime
    total_connections: int
    total_files_shared: int
    total_messages_sent: int

class UserList(BaseModel):
    users: List[UserSearchResult]  # Changed from TypeList to List
    total: int
    page: int
    per_page: int
    has_next: bool

# ===========================
# USER ENDPOINTS
# ===========================

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user = Depends(get_current_user)):
    """Get current user information"""
    try:
        # If created_at is missing, try to get it from database
        if current_user.get("created_at") is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="User record missing created_at"
            )
            
        # Handle string or datetime for created_at
        created_at = current_user["created_at"]
        if isinstance(created_at, str):
            from dateutil.parser import parse
            created_at = parse(created_at)
            
        return UserResponse(
            id=current_user["id"],
            username=current_user["username"],
            email=current_user["email"],
            peer_id=current_user["peer_id"],
            is_active=current_user["is_active"],
            last_seen=current_user["last_seen"],
            created_at=created_at
        )
    except Exception as e:
        logger.error(f"Failed to get user info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.get("/profile", response_model=UserProfile)
async def get_user_profile(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed user profile with statistics"""
    try:
        # Get connection count
        result = db.execute(text("""
            SELECT COUNT(*) FROM connection_requests 
            WHERE (sender_id = :user_id OR receiver_id = :user_id) 
            AND status = 'accepted'
        """), {"user_id": current_user["id"]})
        total_connections = result.scalar() or 0
        
        # Get files shared count
        result = db.execute(text("""
            SELECT COUNT(*) FROM files WHERE uploaded_by = :peer_id
        """), {"peer_id": current_user["peer_id"]})
        total_files_shared = result.scalar() or 0
        
        # Get messages sent count
        result = db.execute(text("""
            SELECT COUNT(*) FROM messages WHERE sender_id = :peer_id
        """), {"peer_id": current_user["peer_id"]})
        total_messages_sent = result.scalar() or 0
        
        return UserProfile(
            username=current_user["username"],
            email=current_user["email"],
            peer_id=current_user["peer_id"],
            is_active=current_user["is_active"],
            last_seen=current_user["last_seen"],
            created_at=current_user["created_at"],
            total_connections=total_connections,
            total_files_shared=total_files_shared,
            total_messages_sent=total_messages_sent
        )
        
    except Exception as e:
        logger.error(f"Failed to get user profile for {current_user['username']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user profile"
        )

@router.get("/search", response_model=dict)
async def search_users(
    username: str = Query(..., min_length=1, max_length=50),
    limit: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search for users by username with partial matching"""
    try:
        # Split search term into parts
        search_parts = username.lower().split()
        
        # Base query with proper parameter binding and COALESCE for created_at
        query = """
            SELECT 
                u.username,
                u.peer_id,
                u.last_seen,
                COALESCE(u.created_at, NOW()) as created_at,
                u.is_active,
                CASE 
                    WHEN u.last_seen >= NOW() - INTERVAL '5 minutes' THEN 'online'
                    WHEN u.last_seen >= NOW() - INTERVAL '1 hour' THEN 'away'
                    ELSE 'offline'
                END as status
            FROM users u
            WHERE u.is_active = true 
            AND u.username != :current_user
            AND (
                u.username ILIKE :search_pattern 
                OR u.username = :exact_match
                OR u.username ILIKE :starts_with
            )
            ORDER BY 
                CASE 
                    WHEN u.username = :exact_match THEN 0
                    WHEN u.username ILIKE :starts_with THEN 1
                    ELSE 2 
                END,
                u.last_seen DESC NULLS LAST,
                u.username
            LIMIT :limit
        """
        
        # Execute search with parameters
        result = db.execute(text(query), {
            "current_user": current_user["username"],
            "search_pattern": f"%{username}%",
            "exact_match": username,
            "starts_with": f"{username}%",
            "limit": limit
        })
        
        users = []
        for row in result.fetchall():
            # Handle potential NULL created_at
            created_at = row[3] if row[3] else datetime.now(timezone.utc)
            
            users.append(UserSearchResult(
                username=row[0],
                peer_id=row[1],
                last_seen=row[2],
                created_at=created_at,
                status=row[5]
            ))
        
        logger.info(f"User search for '{username}' returned {len(users)} results")
        
        return {
            "users": users,
            "total_found": len(users),
            "search_term": username
        }
        
    except Exception as e:
        logger.error(f"User search failed for term '{username}': {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"User search failed: {str(e)}"
        )

@router.get("/by-peer-id/{peer_id}")
async def get_user_by_peer_id(
    peer_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user information by peer ID"""
    try:
        result = db.execute(text("""
            SELECT username, peer_id, last_seen, created_at, is_active
            FROM users 
            WHERE peer_id = :peer_id AND is_active = true
        """), {"peer_id": peer_id})
        
        user_data = result.fetchone()
        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Determine status
        status_str = "offline"
        if user_data[2]:  # last_seen
            time_diff = datetime.now(timezone.utc) - user_data[2]
            if time_diff.total_seconds() < 300:  # 5 minutes
                status_str = "online"
            elif time_diff.total_seconds() < 3600:  # 1 hour
                status_str = "away"
        
        return {
            "username": user_data[0],
            "peer_id": user_data[1],
            "last_seen": user_data[2],
            "created_at": user_data[3],
            "is_active": user_data[4],
            "status": status_str
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get user by peer_id {peer_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )

@router.put("/update-status")
async def update_user_status(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user's last seen timestamp"""
    try:
        db.execute(text("""
            UPDATE users SET last_seen = CURRENT_TIMESTAMP 
            WHERE peer_id = :peer_id
        """), {"peer_id": current_user["peer_id"]})
        
        db.commit()
        
        return {
            "message": "Status updated",
            "last_seen": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to update status for user {current_user['username']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update status"
        )

@router.get("/online")
async def get_online_users(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get list of currently online users"""
    try:
        # Consider users online if they were active in the last 5 minutes
        result = db.execute(text("""
            SELECT username, peer_id, last_seen
            FROM users 
            WHERE is_active = true 
            AND last_seen > (CURRENT_TIMESTAMP - INTERVAL '5 minutes')
            AND username != :current_user
            ORDER BY last_seen DESC
        """), {"current_user": current_user["username"]})
        
        online_users = []
        for row in result.fetchall():
            online_users.append({
                "username": row[0],
                "peer_id": row[1],
                "last_seen": row[2],
                "status": "online"
            })
        
        return {
            "online_users": online_users,
            "total_online": len(online_users)
        }
        
    except Exception as e:
        logger.error(f"Failed to get online users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get online users"
        )

@router.get("/activity-stats")
async def get_user_activity_stats(
    days: int = Query(7, ge=1, le=30),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user activity statistics for the last N days"""
    try:
        # Get activity from blockchain logs
        result = db.execute(text("""
            SELECT 
                DATE(timestamp) as activity_date,
                action,
                COUNT(*) as count
            FROM blockchain_logs 
            WHERE peer_id = :peer_id 
            AND timestamp >= CURRENT_TIMESTAMP - INTERVAL ':days days'
            GROUP BY DATE(timestamp), action
            ORDER BY activity_date DESC, action
        """), {"peer_id": current_user["peer_id"], "days": days})
        
        activity_data = {}
        for row in result.fetchall():
            date_str = row[0].isoformat()
            if date_str not in activity_data:
                activity_data[date_str] = {}
            activity_data[date_str][row[1]] = row[2]
        
        return {
            "activity_data": activity_data,
            "period_days": days,
            "peer_id": current_user["peer_id"]
        }
        
    except Exception as e:
        logger.error(f"Failed to get activity stats for user {current_user['username']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get activity statistics"
        )

@router.get("/list", response_model=UserList)
async def list_users(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None, enum=["online", "away", "offline"]),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get paginated list of users with optional status filter"""
    try:
        # Calculate offset
        offset = (page - 1) * per_page
        
        # Build query with COALESCE for created_at
        query = """
            SELECT 
                u.username,
                u.peer_id,
                u.last_seen,
                COALESCE(u.created_at, NOW()) as created_at,
                u.is_active,
                CASE 
                    WHEN u.last_seen >= NOW() - INTERVAL '5 minutes' THEN 'online'
                    WHEN u.last_seen >= NOW() - INTERVAL '1 hour' THEN 'away'
                    ELSE 'offline'
                END as status
            FROM users u
            WHERE u.is_active = true 
            AND u.username != :current_user
        """
        
        params = {"current_user": current_user["username"]}
        
        # Add status filter if provided
        if status:
            if status == "online":
                query += " AND u.last_seen >= NOW() - INTERVAL '5 minutes'"
            elif status == "away":
                query += """ 
                    AND u.last_seen >= NOW() - INTERVAL '1 hour'
                    AND u.last_seen < NOW() - INTERVAL '5 minutes'
                """
            else:  # offline
                query += " AND (u.last_seen < NOW() - INTERVAL '1 hour' OR u.last_seen IS NULL)"
        
        # Add ordering and pagination
        query += """
            ORDER BY 
                CASE 
                    WHEN u.last_seen >= NOW() - INTERVAL '5 minutes' THEN 1
                    WHEN u.last_seen >= NOW() - INTERVAL '1 hour' THEN 2
                    ELSE 3 
                END,
                u.last_seen DESC NULLS LAST,
                u.username
            LIMIT :limit OFFSET :offset
        """
        
        params.update({
            "limit": per_page + 1,  # Get one extra to check if there's more
            "offset": offset
        })
        
        # Execute query
        result = db.execute(text(query), params)
        
        # Process results with null check
        users = []
        has_next = False
        
        for i, row in enumerate(result.fetchall()):
            if i < per_page:
                created_at = row[3] if row[3] else datetime.now(timezone.utc)
                users.append(UserSearchResult(
                    username=row[0],
                    peer_id=row[1],
                    last_seen=row[2],
                    created_at=created_at,
                    status=row[5]
                ))
            else:
                has_next = True
                break
        
        # Get total count
        count_result = db.execute(text("""
            SELECT COUNT(*) FROM users u 
            WHERE u.is_active = true 
            AND u.username != :current_user
        """), {"current_user": current_user["username"]})
        total = count_result.scalar() or 0
        
        return UserList(
            users=users,
            total=total,
            page=page,
            per_page=per_page,
            has_next=has_next
        )
        
    except Exception as e:
        logger.error(f"Failed to list users: {e}")
        from fastapi import status  # Add this import here
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list users: {str(e)}"
        )