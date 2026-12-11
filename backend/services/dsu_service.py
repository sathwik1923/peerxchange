from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text
from fastapi import HTTPException
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class DSUService:
    """Enhanced Disjoint Set Union service with group management"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def initialize_user(self, peer_id: str) -> bool:
        """Initialize DSU for new user"""
        try:
            # Check if user already exists in DSU
            existing = self.db.execute(
                text("SELECT peer_id FROM dsu_state WHERE peer_id = :peer_id"),
                {"peer_id": peer_id}
            ).fetchone()
            
            if existing:
                logger.info(f"DSU already initialized for peer: {peer_id}")
                return True
            
            # Initialize new user in DSU - each user starts as their own root
            self.db.execute(text("""
                INSERT INTO dsu_state (peer_id, parent_id, rank, size, group_leader, updated_at)
                VALUES (:peer_id, :peer_id, 0, 1, :peer_id, CURRENT_TIMESTAMP)
            """), {"peer_id": peer_id})
            
            self.db.commit()
            logger.info(f"Initialized DSU for peer: {peer_id}")
            return True
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to initialize DSU for {peer_id}: {e}")
            raise HTTPException(status_code=500, detail=f"DSU initialization failed: {str(e)}")
    
    def find_root(self, peer_id: str) -> str:
        """Find root of DSU with path compression - avoid using custom function"""
        try:
            # Implement path compression manually to avoid trigger conflicts
            current_id = peer_id
            path = []
            
            # Follow parent pointers to find root
            while True:
                result = self.db.execute(
                    text("SELECT parent_id FROM dsu_state WHERE peer_id = :peer_id"),
                    {"peer_id": current_id}
                ).fetchone()
                
                if not result:
                    raise HTTPException(status_code=404, detail=f"Peer {peer_id} not found in DSU")
                
                parent_id = result[0]
                path.append(current_id)
                
                if current_id == parent_id:  # Found root
                    root = current_id
                    break
                
                current_id = parent_id
            
            # Path compression - update all nodes in path to point directly to root
            if len(path) > 1:  # Only compress if path length > 1
                for node_id in path[:-1]:  # Exclude root itself
                    self.db.execute(text("""
                        UPDATE dsu_state 
                        SET parent_id = :root, updated_at = CURRENT_TIMESTAMP
                        WHERE peer_id = :node_id
                    """), {"root": root, "node_id": node_id})
            
            return root
            
        except Exception as e:
            logger.error(f"DSU find failed for {peer_id}: {e}")
            raise HTTPException(status_code=500, detail=f"DSU find failed: {str(e)}")
    
    def union_peers(self, peer1_id: str, peer2_id: str) -> Dict[str, Any]:
        """Union two peers and return group information"""
        try:
            # Find roots of both peers
            root1 = self.find_root(peer1_id)
            root2 = self.find_root(peer2_id)
            
            if root1 == root2:
                return {"already_connected": True, "group_leader": root1}
            
            # Get current ranks and sizes
            result1 = self.db.execute(
                text("SELECT rank, size FROM dsu_state WHERE peer_id = :peer_id"),
                {"peer_id": root1}
            ).fetchone()
            result2 = self.db.execute(
                text("SELECT rank, size FROM dsu_state WHERE peer_id = :peer_id"),
                {"peer_id": root2}
            ).fetchone()
            
            if not result1 or not result2:
                raise HTTPException(status_code=404, detail="DSU state not found for one or both peers")
            
            rank1, size1 = result1
            rank2, size2 = result2
            
            # Union by rank (higher rank becomes parent)
            if rank1 < rank2:
                new_root, old_root = root2, root1
                new_rank, new_size = rank2, size1 + size2
            elif rank1 > rank2:
                new_root, old_root = root1, root2
                new_rank, new_size = rank1, size1 + size2
            else:
                # Equal ranks, choose root1 arbitrarily and increment rank
                new_root, old_root = root1, root2
                new_rank, new_size = rank1 + 1, size1 + size2
            
            # Step 1: Update the old root to point to new root
            self.db.execute(text("""
                UPDATE dsu_state 
                SET parent_id = :new_root, group_leader = :new_root, updated_at = CURRENT_TIMESTAMP
                WHERE peer_id = :old_root
            """), {"new_root": new_root, "old_root": old_root})
            
            # Step 2: Update new root's rank and size
            self.db.execute(text("""
                UPDATE dsu_state
                SET rank = :rank, size = :size, group_leader = :leader, updated_at = CURRENT_TIMESTAMP
                WHERE peer_id = :peer_id
            """), {"rank": new_rank, "size": new_size, "leader": new_root, "peer_id": new_root})
            
            # Step 3: Update group_leader for all peers in both original groups
            # This is done in a separate step to avoid the trigger conflict
            self.db.execute(text("""
                UPDATE dsu_state
                SET group_leader = :new_leader, updated_at = CURRENT_TIMESTAMP
                WHERE group_leader = :old_leader OR group_leader = :new_leader_again
            """), {
                "new_leader": new_root, 
                "old_leader": old_root,
                "new_leader_again": new_root  # Handle case where new_root group members need update
            })
            
            self.db.commit()
            
            logger.info(f"Successfully united {peer1_id} and {peer2_id} under leader {new_root}")
            
            return {
                "already_connected": False,
                "group_leader": new_root,
                "group_size": new_size,
                "new_rank": new_rank
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"DSU union failed for {peer1_id} and {peer2_id}: {e}")
            raise HTTPException(status_code=500, detail=f"DSU union failed: {str(e)}")
    
    def get_group_members(self, peer_id: str) -> List[Dict[str, Any]]:
        """Get all members in the same DSU group"""
        try:
            # Find the group leader for this peer
            result = self.db.execute(
                text("SELECT group_leader FROM dsu_state WHERE peer_id = :peer_id"),
                {"peer_id": peer_id}
            ).fetchone()
            
            if not result:
                raise HTTPException(status_code=404, detail=f"Peer {peer_id} not found in DSU")
            
            group_leader = result[0]
            
            # Get all members with the same group leader
            result = self.db.execute(text("""
                SELECT u.username, u.peer_id, u.last_seen, ds.rank, ds.size,
                       CASE WHEN ds.peer_id = ds.group_leader THEN true ELSE false END as is_leader
                FROM users u
                JOIN dsu_state ds ON u.peer_id = ds.peer_id
                WHERE ds.group_leader = :group_leader
                ORDER BY ds.rank DESC, u.username ASC
            """), {"group_leader": group_leader})
            
            members = []
            for row in result.fetchall():
                members.append({
                    "username": row[0],
                    "peer_id": row[1],
                    "last_seen": row[2],
                    "rank": row[3],
                    "group_size": row[4],
                    "is_leader": bool(row[5]),
                    "status": "online" if row[2] and (datetime.now(timezone.utc) - row[2]).seconds < 300 else "offline"
                })
            
            return members
            
        except Exception as e:
            logger.error(f"Failed to get group members for {peer_id}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to get group members: {str(e)}")
    
    def get_group_stats(self, peer_id: str) -> Dict[str, Any]:
        """Get detailed group statistics"""
        try:
            members = self.get_group_members(peer_id)
            
            if not members:
                raise HTTPException(status_code=404, detail="No group found for peer")
            
            group_leader = next((m["peer_id"] for m in members if m["is_leader"]), None)
            
            # Get group creation info (earliest blockchain event for any member)
            member_ids = [f"'{m['peer_id']}'" for m in members]
            member_ids_str = ','.join(member_ids)
            
            result = self.db.execute(text(f"""
                SELECT MIN(timestamp) as created_at
                FROM blockchain_logs
                WHERE peer_id IN ({member_ids_str})
                AND action IN ('USER_REGISTERED', 'CONNECTION_REQUEST_ACCEPTED')
            """))
            
            created_at = result.scalar()
            
            online_count = sum(1 for m in members if m["status"] == "online")
            
            return {
                "group_leader": group_leader,
                "total_members": len(members),
                "online_members": online_count,
                "offline_members": len(members) - online_count,
                "created_at": created_at,
                "members": members
            }
            
        except Exception as e:
            logger.error(f"Failed to get group stats for {peer_id}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to get group stats: {str(e)}")
    
    def is_group_leader(self, peer_id: str) -> bool:
        """Check if a peer is a group leader in DSU context"""
        try:
            result = self.db.execute(text("""
                SELECT peer_id = group_leader as is_leader
                FROM dsu_state
                WHERE peer_id = :peer_id
            """), {"peer_id": peer_id}).fetchone()
            
            return bool(result[0]) if result else False
            
        except Exception as e:
            logger.error(f"Failed to check if {peer_id} is group leader: {e}")
            return False