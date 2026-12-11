# ===========================
# api/merkle.py - Fixed Merkle Tree API Endpoints
# ===========================

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import logging
import datetime
# Database
from database.connection import get_db

# Services
from services.auth_service import AUTH_SERVICE,get_current_user
from services.dsu_service import DSUService
from services.blockchain_service import BlockchainService

# Utils
from utils.merkle_tree import MerkleTree, MerkleProofValidator

# Models
from pydantic import BaseModel, validator

logger = logging.getLogger(__name__)

router = APIRouter()

# ===========================
# PYDANTIC MODELS
# ===========================

class MerkleProofRequest(BaseModel):
    peer_id: str
    merkle_root: str
    proof: List[Dict[str, str]]
    
    @validator('proof')
    def validate_proof_format(cls, v):
        for step in v:
            if not isinstance(step, dict):
                raise ValueError("Each proof step must be a dictionary")
            if "hash" not in step or "side" not in step:
                raise ValueError("Each proof step must have 'hash' and 'side' fields")
            if step["side"] not in ["left", "right"]:
                raise ValueError("Proof step 'side' must be 'left' or 'right'")
        return v

class MerkleProofResponse(BaseModel):
    peer_id: str
    merkle_root: str
    proof: List[Dict[str, str]]
    group_size: int
    is_valid: bool

class MerkleTreeInfo(BaseModel):
    merkle_root: str
    tree_height: int
    total_items: int
    group_members: List[str]

# ===========================
# MERKLE TREE ENDPOINTS
# ===========================

@router.get("/proof/{peer_id}")
async def get_merkle_proof(
    peer_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get Merkle proof for peer membership in group"""
    try:
        dsu_service = DSUService(db)
        
        # FIXED: Use dict keys instead of tuple indices
        current_peer_id = current_user["peer_id"]
        current_username = current_user["username"]
        
        # Check if current user and target peer are in the same group
        current_root = dsu_service.find_root(current_peer_id)
        target_root = dsu_service.find_root(peer_id)
        
        if current_root != target_root:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Peer not in same group - access denied"
            )
        
        # Get group members
        members = dsu_service.get_group_members(current_peer_id)
        peer_ids = [member["peer_id"] for member in members]
        
        if peer_id not in peer_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Peer not found in group"
            )
        
        # Create Merkle tree
        merkle_tree = MerkleTree.create_from_peer_ids(peer_ids)
        
        # Get proof for the specific peer
        proof = merkle_tree.get_proof(peer_id)
        if proof is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proof not found for peer"
            )
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_peer_id, "MERKLE_PROOF_REQUESTED", {
            "target_peer_id": peer_id,
            "group_size": len(peer_ids),
            "merkle_root": merkle_tree.get_root()
        })
        
        logger.info(f"Merkle proof generated for {peer_id} by {current_username}")
        
        return MerkleProofResponse(
            peer_id=peer_id,
            merkle_root=merkle_tree.get_root(),
            proof=proof,
            group_size=len(peer_ids),
            is_valid=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get Merkle proof for {peer_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get Merkle proof"
        )

@router.post("/verify")
async def verify_merkle_proof(
    proof_request: MerkleProofRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Verify Merkle proof for peer membership"""
    try:
        # FIXED: Use dict keys
        current_peer_id = current_user["peer_id"]
        current_username = current_user["username"]
        
        # Validate proof format first
        validator = MerkleProofValidator()
        format_validation = validator.validate_proof_format(proof_request.proof)
        
        if not format_validation["is_valid"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid proof format: {format_validation['errors']}"
            )
        
        # Create empty tree for verification
        merkle_tree = MerkleTree([])
        
        # Verify the proof
        is_valid = merkle_tree.verify_proof(
            proof_request.peer_id,
            proof_request.proof,
            proof_request.merkle_root
        )
        
        # Compute root from proof for additional verification
        computed_root = validator.compute_root_from_proof(
            proof_request.peer_id,
            proof_request.proof
        )
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_peer_id, "MERKLE_PROOF_VERIFIED", {
            "target_peer_id": proof_request.peer_id,
            "expected_root": proof_request.merkle_root,
            "computed_root": computed_root,
            "is_valid": is_valid,
            "proof_steps": len(proof_request.proof)
        })
        
        logger.info(f"Merkle proof verification: {proof_request.peer_id} -> {is_valid}")
        
        return {
            "peer_id": proof_request.peer_id,
            "is_valid": is_valid,
            "expected_root": proof_request.merkle_root,
            "computed_root": computed_root,
            "proof_steps": len(proof_request.proof),
            "verified_by": current_username,
            "verified_at": datetime.datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to verify Merkle proof: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify Merkle proof"
        )

@router.get("/tree")
async def get_group_merkle_tree(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get complete Merkle tree information for current user's group"""
    try:
        # FIXED: Use dict keys
        current_peer_id = current_user["peer_id"]
        
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_peer_id)
        
        if not members:
            return MerkleTreeInfo(
                merkle_root="",
                tree_height=0,
                total_items=0,
                group_members=[]
            )
        
        # Create Merkle tree
        peer_ids = [member["peer_id"] for member in members]
        merkle_tree = MerkleTree.create_from_peer_ids(peer_ids)
        
        # Get tree information
        tree_info = merkle_tree.get_tree_info()
        
        return MerkleTreeInfo(
            merkle_root=tree_info["root"],
            tree_height=tree_info["tree_height"],
            total_items=tree_info["total_items"],
            group_members=tree_info["items"]
        )
        
    except Exception as e:
        logger.error(f"Failed to get group Merkle tree: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get group Merkle tree"
        )

@router.get("/tree/structure")
async def get_merkle_tree_structure(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed Merkle tree structure for debugging/visualization"""
    try:
        # FIXED: Use dict keys
        current_peer_id = current_user["peer_id"]
        
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_peer_id)
        
        if not members:
            return {
                "levels": [],
                "root": None,
                "items": [],
                "height": 0
            }
        
        # Create Merkle tree
        peer_ids = [member["peer_id"] for member in members]
        merkle_tree = MerkleTree.create_from_peer_ids(peer_ids)
        
        # Get detailed structure
        structure = merkle_tree.get_tree_structure()
        
        return structure
        
    except Exception as e:
        logger.error(f"Failed to get Merkle tree structure: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get Merkle tree structure"
        )

@router.post("/batch-verify")
async def batch_verify_proofs(
    proofs: List[MerkleProofRequest],
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Batch verify multiple Merkle proofs"""
    try:
        # FIXED: Use dict keys
        current_peer_id = current_user["peer_id"]
        current_username = current_user["username"]
        
        if len(proofs) > 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Maximum 100 proofs allowed per batch"
            )
        
        results = {}
        
        for proof_request in proofs:
            try:
                # Validate proof format
                validator = MerkleProofValidator()
                format_validation = validator.validate_proof_format(proof_request.proof)
                
                if not format_validation["is_valid"]:
                    results[proof_request.peer_id] = {
                        "is_valid": False,
                        "error": f"Invalid format: {format_validation['errors']}"
                    }
                    continue
                
                # Verify proof
                merkle_tree = MerkleTree([])
                is_valid = merkle_tree.verify_proof(
                    proof_request.peer_id,
                    proof_request.proof,
                    proof_request.merkle_root
                )
                
                results[proof_request.peer_id] = {
                    "is_valid": is_valid,
                    "merkle_root": proof_request.merkle_root,
                    "proof_steps": len(proof_request.proof)
                }
                
            except Exception as e:
                results[proof_request.peer_id] = {
                    "is_valid": False,
                    "error": str(e)
                }
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_peer_id, "MERKLE_BATCH_VERIFICATION", {
            "total_proofs": len(proofs),
            "valid_proofs": sum(1 for r in results.values() if r.get("is_valid", False)),
            "invalid_proofs": sum(1 for r in results.values() if not r.get("is_valid", False))
        })
        
        logger.info(f"Batch verification completed: {len(proofs)} proofs by {current_username}")
        
        return {
            "results": results,
            "total_proofs": len(proofs),
            "valid_count": sum(1 for r in results.values() if r.get("is_valid", False)),
            "invalid_count": sum(1 for r in results.values() if not r.get("is_valid", False))
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to batch verify proofs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to batch verify proofs"
        )

@router.get("/validate-tree")
async def validate_tree_integrity(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Validate the integrity of current group's Merkle tree"""
    try:
        # FIXED: Use dict keys
        current_peer_id = current_user["peer_id"]
        
        dsu_service = DSUService(db)
        members = dsu_service.get_group_members(current_peer_id)
        
        if not members:
            return {
                "is_valid": True,
                "errors": [],
                "warnings": ["Group is empty"]
            }
        
        # Create Merkle tree
        peer_ids = [member["peer_id"] for member in members]
        merkle_tree = MerkleTree.create_from_peer_ids(peer_ids)
        
        # Validate tree integrity
        validation_result = merkle_tree.validate_tree_integrity()
        
        return validation_result
        
    except Exception as e:
        logger.error(f"Failed to validate tree integrity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to validate tree integrity"
        )

@router.get("/proof-size/{peer_id}")
async def get_proof_size(
    peer_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get the size of proof required for a specific peer"""
    try:
        # FIXED: Use dict keys
        current_peer_id = current_user["peer_id"]
        
        dsu_service = DSUService(db)
        
        # Verify access
        current_root = dsu_service.find_root(current_peer_id)
        target_root = dsu_service.find_root(peer_id)
        
        if current_root != target_root:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Peer not in same group"
            )
        
        # Get group members and create tree
        members = dsu_service.get_group_members(current_peer_id)
        peer_ids = [member["peer_id"] for member in members]
        
        merkle_tree = MerkleTree.create_from_peer_ids(peer_ids)
        proof_size = merkle_tree.get_proof_size(peer_id)
        
        return {
            "peer_id": peer_id,
            "proof_size": proof_size,
            "group_size": len(peer_ids),
            "tree_height": merkle_tree.get_tree_height()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get proof size for {peer_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get proof size"
        )