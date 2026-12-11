# ===========================
# utils/merkle_tree.py - Merkle Tree Implementation
# ===========================

import hashlib
from typing import List, Dict, Any, Optional, Tuple
import json
import math
import logging

logger = logging.getLogger(__name__)

class MerkleTree:
    """Merkle tree implementation for group membership proofs"""
    
    def __init__(self, data: List[str]):
        self.data = sorted(data) if data else []  # Sort for consistent tree structure
        self.tree_levels = []
        self.root = None
        self.proofs = {}
        
        if self.data:
            self._build_tree()
    
    def _build_tree(self):
        """Build the complete Merkle tree"""
        if not self.data:
            return
        
        # Start with leaf level (hash of each data item)
        current_level = [self._hash(item) for item in self.data]
        self.tree_levels.append(current_level[:])
        
        # Build tree bottom-up
        while len(current_level) > 1:
            next_level = []
            
            # Process pairs
            for i in range(0, len(current_level), 2):
                left = current_level[i]
                right = current_level[i + 1] if i + 1 < len(current_level) else left
                parent = self._hash(left + right)
                next_level.append(parent)
            
            self.tree_levels.append(next_level)
            current_level = next_level
        
        self.root = current_level[0] if current_level else None
        self._generate_proofs()
    
    def _hash(self, data: str) -> str:
        """Hash function for tree nodes"""
        return hashlib.sha256(data.encode()).hexdigest()
    
    def _generate_proofs(self):
        """Generate membership proofs for all data items"""
        if not self.data:
            return
        
        self.proofs = {}
        
        for idx, item in enumerate(self.data):
            proof = []
            current_idx = idx
            
            # Traverse from leaf to root
            for level in range(len(self.tree_levels) - 1):
                level_data = self.tree_levels[level]
                
                if current_idx % 2 == 0:  # Left node
                    if current_idx + 1 < len(level_data):
                        proof.append({
                            "hash": level_data[current_idx + 1],
                            "side": "right"
                        })
                    # If no right sibling, the proof step is implicit
                else:  # Right node
                    proof.append({
                        "hash": level_data[current_idx - 1],
                        "side": "left"
                    })
                
                current_idx //= 2
            
            self.proofs[item] = proof
    
    def get_root(self) -> Optional[str]:
        """Get Merkle root"""
        return self.root
    
    def get_proof(self, item: str) -> Optional[List[Dict[str, str]]]:
        """Get membership proof for an item"""
        return self.proofs.get(item)
    
    def verify_proof(self, item: str, proof: List[Dict[str, str]], root: str) -> bool:
        """Verify membership proof"""
        if not proof and not root:
            return True  # Empty tree case
        
        if not root:
            return False
        
        current_hash = self._hash(item)
        
        for step in proof:
            sibling_hash = step["hash"]
            side = step["side"]
            
            if side == "left":
                current_hash = self._hash(sibling_hash + current_hash)
            else:  # right
                current_hash = self._hash(current_hash + sibling_hash)
        
        return current_hash == root
    
    def add_item(self, item: str) -> bool:
        """Add new item and rebuild tree"""
        if item in self.data:
            return False
        
        self.data.append(item)
        self.data.sort()  # Maintain sorted order
        self._build_tree()
        return True
    
    def remove_item(self, item: str) -> bool:
        """Remove item and rebuild tree"""
        if item not in self.data:
            return False
        
        self.data.remove(item)
        if self.data:
            self._build_tree()
        else:
            self.tree_levels = []
            self.root = None
            self.proofs = {}
        return True
    
    def update_items(self, new_data: List[str]) -> bool:
        """Update tree with new data set"""
        old_data = self.data[:]
        self.data = sorted(new_data) if new_data else []
        
        if self.data != old_data:
            if self.data:
                self._build_tree()
            else:
                self.tree_levels = []
                self.root = None
                self.proofs = {}
            return True
        return False
    
    def get_tree_info(self) -> Dict[str, Any]:
        """Get complete tree information"""
        return {
            "root": self.root,
            "total_items": len(self.data),
            "tree_height": len(self.tree_levels),
            "items": self.data,
            "proofs": self.proofs
        }
    
    def get_tree_structure(self) -> Dict[str, Any]:
        """Get detailed tree structure for debugging"""
        return {
            "levels": self.tree_levels,
            "root": self.root,
            "items": self.data,
            "height": len(self.tree_levels)
        }
    
    def contains_item(self, item: str) -> bool:
        """Check if item exists in the tree"""
        return item in self.data
    
    def get_leaf_count(self) -> int:
        """Get number of leaf nodes"""
        return len(self.data)
    
    def get_tree_height(self) -> int:
        """Get height of the tree"""
        return len(self.tree_levels)
    
    def is_empty(self) -> bool:
        """Check if tree is empty"""
        return len(self.data) == 0
    
    @staticmethod
    def create_from_peer_ids(peer_ids: List[str]) -> 'MerkleTree':
        """Create Merkle tree from list of peer IDs"""
        return MerkleTree(peer_ids)
    
    @staticmethod
    def batch_verify_proofs(items_proofs: List[Tuple[str, List[Dict[str, str]]]], 
                           root: str) -> Dict[str, bool]:
        """Batch verify multiple proofs"""
        results = {}
        tree = MerkleTree([])  # Empty tree for verification only
        
        for item, proof in items_proofs:
            results[item] = tree.verify_proof(item, proof, root)
        
        return results
    
    @staticmethod
    def merge_trees(tree1: 'MerkleTree', tree2: 'MerkleTree') -> 'MerkleTree':
        """Merge two Merkle trees"""
        combined_data = list(set(tree1.data + tree2.data))  # Remove duplicates
        return MerkleTree(combined_data)
    
    def get_proof_size(self, item: str) -> int:
        """Get the size of proof for an item"""
        proof = self.get_proof(item)
        return len(proof) if proof else 0
    
    def validate_tree_integrity(self) -> Dict[str, Any]:
        """Validate the integrity of the tree structure"""
        errors = []
        warnings = []
        
        if not self.data:
            return {
                "is_valid": True,
                "errors": [],
                "warnings": ["Tree is empty"]
            }
        
        # Check if root exists
        if not self.root:
            errors.append("Root is missing")
        
        # Check tree levels consistency
        if not self.tree_levels:
            errors.append("Tree levels are missing")
        else:
            # Verify each level has correct number of nodes
            expected_nodes = len(self.data)
            for i, level in enumerate(self.tree_levels):
                if i == 0:  # Leaf level
                    if len(level) != expected_nodes:
                        errors.append(f"Leaf level has {len(level)} nodes, expected {expected_nodes}")
                else:
                    expected_nodes = math.ceil(expected_nodes / 2)
                    if len(level) != expected_nodes:
                        errors.append(f"Level {i} has {len(level)} nodes, expected {expected_nodes}")
        
        # Check if all data items have proofs
        for item in self.data:
            if item not in self.proofs:
                errors.append(f"Missing proof for item: {item}")
        
        # Check for extra proofs
        for item in self.proofs:
            if item not in self.data:
                warnings.append(f"Extra proof for item not in data: {item}")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def export_tree(self) -> Dict[str, Any]:
        """Export tree data for serialization"""
        return {
            "data": self.data,
            "root": self.root,
            "tree_levels": self.tree_levels,
            "proofs": self.proofs,
            "metadata": {
                "total_items": len(self.data),
                "tree_height": len(self.tree_levels),
                "created_at": None  # Could add timestamp if needed
            }
        }
    
    @classmethod
    def import_tree(cls, tree_data: Dict[str, Any]) -> 'MerkleTree':
        """Import tree from serialized data"""
        tree = cls([])  # Create empty tree
        tree.data = tree_data.get("data", [])
        tree.root = tree_data.get("root")
        tree.tree_levels = tree_data.get("tree_levels", [])
        tree.proofs = tree_data.get("proofs", {})
        return tree
    
    def __str__(self) -> str:
        """String representation of the tree"""
        return f"MerkleTree(items={len(self.data)}, height={len(self.tree_levels)}, root={self.root[:8] + '...' if self.root else None})"
    
    def __repr__(self) -> str:
        """Detailed string representation"""
        return f"MerkleTree(data={self.data}, root='{self.root}')"
    
    def __eq__(self, other) -> bool:
        """Check equality with another MerkleTree"""
        if not isinstance(other, MerkleTree):
            return False
        return (self.data == other.data and 
                self.root == other.root and 
                self.tree_levels == other.tree_levels)
    
    def __len__(self) -> int:
        """Get number of items in the tree"""
        return len(self.data)

class MerkleProofValidator:
    """Standalone validator for Merkle proofs"""
    
    @staticmethod
    def validate_proof_format(proof: List[Dict[str, str]]) -> Dict[str, Any]:
        """Validate proof format"""
        errors = []
        
        if not isinstance(proof, list):
            errors.append("Proof must be a list")
            return {"is_valid": False, "errors": errors}
        
        for i, step in enumerate(proof):
            if not isinstance(step, dict):
                errors.append(f"Proof step {i} must be a dictionary")
                continue
            
            if "hash" not in step:
                errors.append(f"Proof step {i} missing 'hash' field")
            elif not isinstance(step["hash"], str):
                errors.append(f"Proof step {i} 'hash' must be a string")
            elif len(step["hash"]) != 64:  # SHA256 hex length
                errors.append(f"Proof step {i} 'hash' must be 64 characters (SHA256 hex)")
            
            if "side" not in step:
                errors.append(f"Proof step {i} missing 'side' field")
            elif step["side"] not in ["left", "right"]:
                errors.append(f"Proof step {i} 'side' must be 'left' or 'right'")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }
    
    @staticmethod
    def compute_root_from_proof(item: str, proof: List[Dict[str, str]]) -> Optional[str]:
        """Compute root hash from item and proof"""
        try:
            current_hash = hashlib.sha256(item.encode()).hexdigest()
            
            for step in proof:
                sibling_hash = step["hash"]
                side = step["side"]
                
                if side == "left":
                    current_hash = hashlib.sha256((sibling_hash + current_hash).encode()).hexdigest()
                else:  # right
                    current_hash = hashlib.sha256((current_hash + sibling_hash).encode()).hexdigest()
            
            return current_hash
        except Exception as e:
            logger.error(f"Error computing root from proof: {e}")
            return None