# ===========================
# api/blockchain.py - Fixed Blockchain API Endpoints
# ===========================

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import logging

# Database
from database.connection import get_db

# Services
from services.auth_service import AUTH_SERVICE, get_current_user
from services.blockchain_service import BlockchainService

# Models
from pydantic import BaseModel, field_validator

logger = logging.getLogger(__name__)

router = APIRouter()

# ===========================
# PYDANTIC MODELS
# ===========================

class BlockchainEvent(BaseModel):
    action: str
    details: Dict[str, Any]
    related_peer: Optional[str] = None
    
    @field_validator('action')
    @classmethod
    def validate_action(cls, v):
        allowed_actions = [
            "USER_REGISTERED", "USER_LOGIN", "USER_LOGOUT",
            "CONNECTION_REQUEST_SENT", "CONNECTION_REQUEST_ACCEPTED", "CONNECTION_REQUEST_REJECTED",
            "MESSAGE_SENT", "FILE_UPLOADED", "FILE_DOWNLOADED", "FILE_SHARED",
            "GROUP_CREATED", "GROUP_JOINED", "GROUP_LEFT",
            "MERKLE_PROOF_REQUESTED", "MERKLE_PROOF_VERIFIED", "MERKLE_BATCH_VERIFICATION",
            "CUSTOM_EVENT", "TEST_ACTION"
        ]
        if v not in allowed_actions:
            raise ValueError(f'Action must be one of: {", ".join(allowed_actions)}')
        return v

class BlockchainEventResponse(BaseModel):
    block_index: int
    peer_id: str
    action: str
    details: Dict[str, Any]
    timestamp: datetime
    hash: str
    prev_hash: str

class BlockchainVerification(BaseModel):
    peer_id: str
    is_valid: bool
    total_blocks: int
    errors: List[Dict[str, Any]]
    verified_at: str

# ===========================
# BLOCKCHAIN ENDPOINTS
# ===========================

@router.post("/log")
async def log_blockchain_event(
    event: BlockchainEvent,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Log a custom blockchain event"""
    try:
        blockchain_service = BlockchainService(db)
        block_hash = blockchain_service.log_event(
            current_user["peer_id"],  # FIXED: Use dict key
            event.action,
            event.details,
            event.related_peer
        )
        
        logger.info(f"Blockchain event logged: {event.action} for {current_user['username']}")
        
        return {
            "message": "Event logged successfully",
            "block_hash": block_hash,
            "action": event.action,
            "peer_id": current_user["peer_id"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to log blockchain event: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to log blockchain event"
        )

@router.get("/logs", response_model=List[BlockchainEventResponse])
async def get_blockchain_logs(
    limit: int = Query(50, ge=1, le=200),
    action_filter: Optional[str] = Query(None),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get blockchain logs for current user"""
    try:
        blockchain_service = BlockchainService(db)
        events = blockchain_service.get_user_events(
            current_user["peer_id"],  # FIXED: Use dict key
            limit=limit, 
            action_filter=action_filter
        )
        
        return [
            BlockchainEventResponse(
                block_index=event["block_index"],
                peer_id=current_user["peer_id"],
                action=event["action"],
                details=event["details"],
                timestamp=event["timestamp"],
                hash=event["hash"],
                prev_hash=event["prev_hash"]
            )
            for event in events
        ]
        
    except Exception as e:
        logger.error(f"Failed to get blockchain logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get blockchain logs"
        )

@router.get("/verify", response_model=BlockchainVerification)
async def verify_blockchain_integrity(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Verify blockchain integrity for current user"""
    try:
        blockchain_service = BlockchainService(db)
        verification_result = blockchain_service.verify_chain_integrity(current_user["peer_id"])
        
        return BlockchainVerification(**verification_result)
        
    except Exception as e:
        logger.error(f"Failed to verify blockchain integrity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify blockchain integrity"
        )

@router.get("/stats")
async def get_blockchain_stats(
    days: int = Query(7, ge=1, le=30),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get blockchain statistics for current user"""
    try:
        from sqlalchemy import text
        
        # FIXED: SQL injection vulnerability - use proper parameterization
        result = db.execute(text("""
            SELECT action, COUNT(*) as count
            FROM blockchain_logs
            WHERE peer_id = :peer_id
            AND timestamp >= CURRENT_TIMESTAMP - INTERVAL :days DAY
            GROUP BY action
            ORDER BY count DESC
        """), {"peer_id": current_user["peer_id"], "days": days})
        
        action_counts = {}
        total_events = 0
        
        for row in result.fetchall():
            action_counts[row[0]] = row[1]
            total_events += row[1]
        
        # FIXED: SQL injection vulnerability
        result = db.execute(text("""
            SELECT DATE(timestamp) as event_date, COUNT(*) as count
            FROM blockchain_logs
            WHERE peer_id = :peer_id
            AND timestamp >= CURRENT_TIMESTAMP - INTERVAL :days DAY
            GROUP BY DATE(timestamp)
            ORDER BY event_date DESC
        """), {"peer_id": current_user["peer_id"], "days": days})
        
        daily_activity = {}
        for row in result.fetchall():
            daily_activity[row[0].isoformat()] = row[1]
        
        # Get first and last event timestamps
        result = db.execute(text("""
            SELECT MIN(timestamp) as first_event, MAX(timestamp) as last_event
            FROM blockchain_logs
            WHERE peer_id = :peer_id
        """), {"peer_id": current_user["peer_id"]})
        
        timestamps = result.fetchone()
        
        return {
            "period_days": days,
            "total_events": total_events,
            "action_counts": action_counts,
            "daily_activity": daily_activity,
            "first_event": timestamps[0].isoformat() if timestamps[0] else None,
            "last_event": timestamps[1].isoformat() if timestamps[1] else None,
            "peer_id": current_user["peer_id"],
            "username": current_user["username"]
        }
        
    except Exception as e:
        logger.error(f"Failed to get blockchain stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get blockchain statistics"
        )

@router.get("/group-activity")
async def get_group_blockchain_activity(
    days: int = Query(7, ge=1, le=30),
    limit: int = Query(100, ge=1, le=500),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get blockchain activity for entire group"""
    try:
        blockchain_service = BlockchainService(db)
        activities = blockchain_service.get_group_activity(current_user["peer_id"], days)
        
        # Limit results
        limited_activities = activities[:limit]
        
        return {
            "activities": limited_activities,
            "total_activities": len(activities),
            "shown_activities": len(limited_activities),
            "period_days": days,
            "has_more": len(activities) > limit
        }
        
    except Exception as e:
        logger.error(f"Failed to get group blockchain activity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get group blockchain activity"
        )

from fastapi.responses import JSONResponse, StreamingResponse
import csv
import io

@router.get("/export")
async def export_blockchain_data(
    format: str = Query("json", pattern="^(json|csv)$"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Export blockchain data for current user"""
    try:
        blockchain_service = BlockchainService(db)
        events = blockchain_service.get_user_events(current_user["peer_id"], limit=10000)

        if format == "json":
            return JSONResponse(
                content={
                    "peer_id": current_user["peer_id"],
                    "username": current_user["username"],
                    "export_timestamp": datetime.now(timezone.utc).isoformat(),
                    "total_events": len(events),
                    "events": events
                },
                headers={
                    "Content-Disposition": f"attachment; filename=blockchain_export_{current_user['username']}.json"
                }
            )

        elif format == "csv":
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=[
                "block_index", "peer_id", "action", "details",
                "timestamp", "hash", "prev_hash"
            ])
            writer.writeheader()
            for event in events:
                writer.writerow({
                    "block_index": event["block_index"],
                    "peer_id": current_user["peer_id"],
                    "action": event["action"],
                    "details": str(event["details"]),
                    "timestamp": event["timestamp"].isoformat() if hasattr(event["timestamp"], 'isoformat') else str(event["timestamp"]),
                    "hash": event["hash"],
                    "prev_hash": event["prev_hash"]
                })

            output.seek(0)
            return StreamingResponse(
                io.BytesIO(output.getvalue().encode()),
                media_type="text/csv",
                headers={
                    "Content-Disposition": f"attachment; filename=blockchain_export_{current_user['username']}.csv"
                }
            )

        # Should never hit this due to pattern validation
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid export format specified."
        )

    except Exception as e:
        logger.error(f"Failed to export blockchain data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export blockchain data"
        )

@router.get("/network-stats")
async def get_network_stats(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get network-wide blockchain statistics"""
    try:
        blockchain_service = BlockchainService(db)
        stats = blockchain_service.get_network_stats()
        
        return {
            "network_stats": stats,
            "requested_by": current_user["username"],
            "requested_at": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get network stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get network statistics"
        )

@router.get("/recent-events")
async def get_recent_events(
    hours: int = Query(24, ge=1, le=168),  # Max 1 week
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get recent blockchain events across the network"""
    try:
        from sqlalchemy import text
        
        # Build interval string manually for PostgreSQL
        interval_str = f"{hours} hours"

        result = db.execute(text("""
            SELECT bl.block_index, bl.peer_id, u.username, bl.action, 
                   bl.details, bl.timestamp, bl.hash
            FROM blockchain_logs bl
            JOIN users u ON bl.peer_id = u.peer_id
            WHERE bl.timestamp >= CURRENT_TIMESTAMP - CAST(:interval AS INTERVAL)
            AND bl.action IN ('USER_REGISTERED', 'GROUP_CREATED', 'GROUP_JOINED', 
                             'FILE_SHARED', 'CONNECTION_REQUEST_ACCEPTED')
            ORDER BY bl.timestamp DESC
            LIMIT 50
        """), {"interval": interval_str})
        
        events = []
        for row in result.fetchall():
            try:
                import json
                details = json.loads(row[4]) if row[4] else {}
            except:
                details = {"raw_details": row[4]}
                
            events.append({
                "block_index": row[0],
                "peer_id": row[1],
                "username": row[2],
                "action": row[3],
                "details": details,
                "timestamp": row[5].isoformat() if hasattr(row[5], 'isoformat') else str(row[5]),
                "hash": row[6]
            })
        
        return {
            "recent_events": events,
            "period_hours": hours,
            "total_events": len(events),
            "requested_by": current_user["username"]
        }
        
    except Exception as e:
        logger.error(f"Failed to get recent events: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get recent events"
        )

@router.delete("/logs/{block_index}")
async def delete_blockchain_event(
    block_index: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a specific blockchain event (admin only or own events)"""
    try:
        from sqlalchemy import text
        
        # Check if the event exists and belongs to current user
        result = db.execute(text("""
            SELECT peer_id, action FROM blockchain_logs
            WHERE peer_id = :peer_id AND block_index = :block_index
        """), {"peer_id": current_user["peer_id"], "block_index": block_index})
        
        event = result.fetchone()
        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Blockchain event not found or access denied"
            )
        
        # Delete the event
        db.execute(text("""
            DELETE FROM blockchain_logs
            WHERE peer_id = :peer_id AND block_index = :block_index
        """), {"peer_id": current_user["peer_id"], "block_index": block_index})
        
        db.commit()
        
        logger.info(f"Blockchain event deleted: block {block_index} by {current_user['username']}")
        
        return {
            "message": "Blockchain event deleted successfully",
            "deleted_block": block_index,
            "deleted_action": event[1],
            "deleted_by": current_user["username"],
            "deleted_at": datetime.now(timezone.utc).isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete blockchain event: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete blockchain event"
        )