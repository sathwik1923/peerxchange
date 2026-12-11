# ===========================
# services/blockchain_service.py - Fixed Blockchain Service
# ===========================

import json
import hashlib
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from fastapi import HTTPException
import logging

# Note: Import DSU service only if available, make group activity optional
logger = logging.getLogger(__name__)

class BlockchainService:
    """Enhanced blockchain service for audit logging"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_event(self, peer_id: str, action: str, details: Dict[str, Any], 
                  related_peer: Optional[str] = None) -> str:
        """Log blockchain event with enhanced features"""
        try:
            # Get last block for this peer
            result = self.db.execute(text("""
                SELECT block_index, hash FROM blockchain_logs
                WHERE peer_id = :peer_id
                ORDER BY block_index DESC, created_at DESC
                LIMIT 1
            """), {"peer_id": peer_id})
            
            last_block = result.fetchone()
            
            if last_block:
                block_index = last_block[0] + 1
                prev_hash = last_block[1]
            else:
                block_index = 0
                prev_hash = "0" * 64
            
            # Create timestamp
            timestamp = datetime.now(timezone.utc)
            
            # Add metadata to details
            enhanced_details = {
                **details,
                "timestamp": timestamp.isoformat(),
                "related_peer": related_peer,
                "block_version": "1.0"
            }
            
            # Create deterministic hash - FIXED: consistent ordering
            hash_data = f"{block_index}|{peer_id}|{action}|{json.dumps(enhanced_details, sort_keys=True)}|{prev_hash}|{timestamp.isoformat()}"
            block_hash = hashlib.sha256(hash_data.encode()).hexdigest()
            
            # Insert new block
            self.db.execute(text("""
                INSERT INTO blockchain_logs (block_index, peer_id, action, details, prev_hash, hash, timestamp, created_at)
                VALUES (:block_index, :peer_id, :action, :details, :prev_hash, :hash, :timestamp, :created_at)
            """), {
                "block_index": block_index,
                "peer_id": peer_id,
                "action": action,
                "details": json.dumps(enhanced_details),
                "prev_hash": prev_hash,
                "hash": block_hash,
                "timestamp": timestamp,
                "created_at": timestamp
            })
            
            self.db.commit()
            
            logger.info(f"Logged blockchain event: {action} for peer {peer_id}, block #{block_index}")
            return block_hash
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Blockchain logging failed for {peer_id}: {e}")
            raise HTTPException(status_code=500, detail=f"Blockchain logging failed: {str(e)}")
    
    def get_user_events(self, peer_id: str, limit: int = 50, action_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get blockchain events for a user with optional filtering"""
        try:
            query = """
                SELECT block_index, action, details, timestamp, hash, prev_hash
                FROM blockchain_logs
                WHERE peer_id = :peer_id
            """
            
            params = {"peer_id": peer_id, "limit": limit}
            
            if action_filter:
                query += " AND action = :action"
                params["action"] = action_filter
            
            query += " ORDER BY block_index DESC, timestamp DESC LIMIT :limit"
            
            result = self.db.execute(text(query), params)
            
            events = []
            for row in result.fetchall():
                try:
                    details = json.loads(row[2]) if row[2] else {}
                except json.JSONDecodeError:
                    details = {"raw_details": row[2]}
                
                events.append({
                    "block_index": row[0],
                    "action": row[1],
                    "details": details,
                    "timestamp": row[3],
                    "hash": row[4],
                    "prev_hash": row[5]
                })
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to get blockchain events for {peer_id}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to get blockchain events: {str(e)}")
    
    def verify_chain_integrity(self, peer_id: str) -> Dict[str, Any]:
        """Verify blockchain integrity for a specific peer"""
        try:
            result = self.db.execute(text("""
                SELECT block_index, peer_id, action, details, prev_hash, hash, timestamp
                FROM blockchain_logs
                WHERE peer_id = :peer_id
                ORDER BY block_index ASC, created_at ASC
            """), {"peer_id": peer_id})
            
            blocks = result.fetchall()
            is_valid = True
            errors = []
            
            for i, block in enumerate(blocks):
                # Verify previous hash reference
                expected_prev_hash = "0" * 64 if i == 0 else blocks[i-1][5]
                if block[4] != expected_prev_hash:
                    is_valid = False
                    errors.append({
                        "type": "prev_hash_mismatch",
                        "block_index": block[0],
                        "expected": expected_prev_hash,
                        "actual": block[4]
                    })
                
                # Verify block hash - FIXED: use same hash format as log_event
                try:
                    details_str = json.dumps(json.loads(block[3]), sort_keys=True) if block[3] else "{}"
                except:
                    details_str = str(block[3])
                
                hash_data = f"{block[0]}|{block[1]}|{block[2]}|{details_str}|{block[4]}|{block[6].isoformat()}"
                expected_hash = hashlib.sha256(hash_data.encode()).hexdigest()
                
                if block[5] != expected_hash:
                    is_valid = False
                    errors.append({
                        "type": "hash_mismatch",
                        "block_index": block[0],
                        "expected": expected_hash,
                        "actual": block[5]
                    })
            
            return {
                "peer_id": peer_id,
                "is_valid": is_valid,
                "total_blocks": len(blocks),
                "errors": errors,
                "verified_at": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Chain verification failed for {peer_id}: {e}")
            raise HTTPException(status_code=500, detail=f"Chain verification failed: {str(e)}")
    
    def get_group_activity(self, peer_id: str, days: int = 7) -> List[Dict[str, Any]]:
        """Get blockchain activity for entire group - FIXED parameter handling"""
        try:
            # Option 1: Get activity from users in the same groups
            result = self.db.execute(text("""
                SELECT DISTINCT gm2.peer_id
                FROM group_members gm1
                JOIN group_members gm2 ON gm1.group_id = gm2.group_id
                WHERE gm1.peer_id = :peer_id
            """), {"peer_id": peer_id})
            
            group_peers = [row[0] for row in result.fetchall()]
            
            if not group_peers:
                # If user is not in any group, return their own activity
                group_peers = [peer_id]
            
            # FIXED: Create proper parameter mapping for IN clause
            if len(group_peers) == 1:
                # Simple case with one peer
                query = """
                    SELECT bl.block_index, bl.peer_id, u.username, bl.action, bl.details, bl.timestamp
                    FROM blockchain_logs bl
                    JOIN users u ON bl.peer_id = u.peer_id
                    WHERE bl.peer_id = :peer_id
                      AND bl.timestamp >= CURRENT_TIMESTAMP - INTERVAL :days DAY
                    ORDER BY bl.timestamp DESC
                    LIMIT 100
                """
                params = {"peer_id": group_peers[0], "days": days}
            else:
                # Multiple peers - use ANY array syntax for PostgreSQL
                query = """
                    SELECT bl.block_index, bl.peer_id, u.username, bl.action, bl.details, bl.timestamp
                    FROM blockchain_logs bl
                    JOIN users u ON bl.peer_id = u.peer_id
                    WHERE bl.peer_id = ANY(:peer_ids)
                      AND bl.timestamp >= CURRENT_TIMESTAMP - INTERVAL :days DAY
                    ORDER BY bl.timestamp DESC
                    LIMIT 100
                """
                params = {"peer_ids": group_peers, "days": days}
            
            result = self.db.execute(text(query), params)
            
            activities = []
            for row in result.fetchall():
                try:
                    details = json.loads(row[4]) if row[4] else {}
                except json.JSONDecodeError:
                    details = {"raw_details": row[4]}
                
                activities.append({
                    "block_index": row[0],
                    "peer_id": row[1],
                    "username": row[2],
                    "action": row[3],
                    "details": details,
                    "timestamp": row[5]
                })
            
            return activities
            
        except Exception as e:
            logger.error(f"Failed to get group activity: {e}")
            # Fallback: return user's own activity
            try:
                user_events = self.get_user_events(peer_id, limit=50)
                result = self.db.execute(text("""
                    SELECT username FROM users WHERE peer_id = :peer_id
                """), {"peer_id": peer_id})
                username_row = result.fetchone()
                username = username_row[0] if username_row else "Unknown"
                
                for event in user_events:
                    event["username"] = username
                
                return user_events
            except:
                return []
    
    def get_network_stats(self) -> Dict[str, Any]:
        """Get overall network blockchain statistics"""
        try:
            # Total blocks across all users
            result = self.db.execute(text("""
                SELECT COUNT(*) as total_blocks,
                       COUNT(DISTINCT peer_id) as active_peers,
                       MIN(timestamp) as first_block,
                       MAX(timestamp) as last_block
                FROM blockchain_logs
            """))
            
            stats = result.fetchone()
            
            # Top actions
            result = self.db.execute(text("""
                SELECT action, COUNT(*) as count
                FROM blockchain_logs
                GROUP BY action
                ORDER BY count DESC
                LIMIT 10
            """))
            
            top_actions = {row[0]: row[1] for row in result.fetchall()}
            
            return {
                "total_blocks": stats[0] if stats else 0,
                "active_peers": stats[1] if stats else 0,
                "first_block": stats[2].isoformat() if stats and stats[2] else None,
                "last_block": stats[3].isoformat() if stats and stats[3] else None,
                "top_actions": top_actions
            }
            
        except Exception as e:
            logger.error(f"Failed to get network stats: {e}")
            return {
                "total_blocks": 0,
                "active_peers": 0,
                "first_block": None,
                "last_block": None,
                "top_actions": {}
            }