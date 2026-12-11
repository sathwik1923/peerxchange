# ===========================
# utils/security.py - Security Utilities
# ===========================

import secrets
import hashlib
import hmac
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta, timezone
import re
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

class SecurityUtils:
    """Security utilities and validation"""
    
    @staticmethod
    def hash_data(data: str, salt: Optional[str] = None) -> str:
        """Hash data with optional salt"""
        if salt:
            data = f"{data}{salt}"
        return hashlib.sha256(data.encode()).hexdigest()
    
    @staticmethod
    def verify_signature(data: str, signature: str, secret: str) -> bool:
        """Verify HMAC signature"""
        expected = hmac.new(
            secret.encode(),
            data.encode(),
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(signature, expected)
    
    @staticmethod
    def validate_username(username: str) -> bool:
        """Validate username format"""
        if not username or len(username) < 3 or len(username) > 50:
            return False
        
        # Allow alphanumeric and some special characters
        pattern = r'^[a-zA-Z0-9_-]+$'
        return bool(re.match(pattern, username))
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    @staticmethod
    def validate_password_strength(password: str) -> Dict[str, Any]:
        """Validate password strength"""
        errors = []
        score = 0
        
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long")
        else:
            score += 1
        
        if not re.search(r'[a-z]', password):
            errors.append("Password must contain lowercase letters")
        else:
            score += 1
        
        if not re.search(r'[A-Z]', password):
            errors.append("Password must contain uppercase letters")
        else:
            score += 1
        
        if not re.search(r'\d', password):
            errors.append("Password must contain numbers")
        else:
            score += 1
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            errors.append("Password should contain special characters")
        else:
            score += 1
        
        if len(password) >= 12:
            score += 1
        
        strength_levels = ["Very Weak", "Weak", "Fair", "Good", "Strong", "Very Strong"]
        strength = strength_levels[min(score, 5)]
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "strength": strength,
            "score": score
        }
    
    @staticmethod
    def sanitize_input(input_str: str, max_length: int = 1000) -> str:
        """Sanitize user input"""
        if not input_str:
            return ""
        
        # Remove potentially dangerous characters
        sanitized = re.sub(r'[<>"\']', '', input_str)
        
        # Limit length
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized.strip()
    
    @staticmethod
    def check_rate_limit(identifier: str, max_requests: int, window_minutes: int, 
                        storage: Dict[str, List[datetime]]) -> bool:
        """Simple in-memory rate limiting"""
        now = datetime.now(timezone.utc)
        window_start = now - timedelta(minutes=window_minutes)
        
        # Clean old entries
        if identifier in storage:
            storage[identifier] = [
                req_time for req_time in storage[identifier] 
                if req_time > window_start
            ]
        else:
            storage[identifier] = []
        
        # Check if limit exceeded
        if len(storage[identifier]) >= max_requests:
            return False
        
        # Add current request
        storage[identifier].append(now)
        return True
    
    @staticmethod
    def generate_secure_token(length: int = 32) -> str:
        """Generate cryptographically secure random token"""
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def generate_api_key() -> str:
        """Generate API key"""
        return f"px_{secrets.token_urlsafe(32)}"
    
    @staticmethod
    def generate_peer_verification_code() -> str:
        """Generate 6-digit verification code"""
        return f"{secrets.randbelow(900000) + 100000}"
    
    @staticmethod
    def mask_sensitive_data(data: str, show_chars: int = 4) -> str:
        """Mask sensitive data (e.g., email, peer_id)"""
        if not data or len(data) <= show_chars:
            return data
        
        if '@' in data:  # Email
            local, domain = data.split('@', 1)
            masked_local = local[:2] + '*' * (len(local) - 2)
            return f"{masked_local}@{domain}"
        else:  # Generic string
            return data[:show_chars] + '*' * (len(data) - show_chars)

class InputValidator:
    """Input validation utilities"""
    
    @staticmethod
    def validate_peer_id(peer_id: str) -> bool:
        """Validate peer ID format (64-char hex)"""
        return bool(re.match(r'^[a-f0-9]{64}$', peer_id))
    
    @staticmethod
    def validate_ipfs_cid(cid: str) -> bool:
        """Validate IPFS CID format"""
        # Basic CID validation (could be more comprehensive)
        return (bool(re.match(r'^Qm[a-zA-Z0-9]{44}$', cid)) or 
                bool(re.match(r'^ba[a-z0-9]{57}$', cid)))
    
    @staticmethod
    def validate_file_extension(filename: str, allowed_extensions: List[str]) -> bool:
        """Validate file extension"""
        if not filename:
            return False
        
        ext = filename.lower().split('.')[-1]
        return ext in [e.lower() for e in allowed_extensions]
    
    @staticmethod
    def validate_json_structure(data: Any, required_fields: List[str]) -> Dict[str, Any]:
        """Validate JSON structure has required fields"""
        errors = []
        
        if not isinstance(data, dict):
            return {"is_valid": False, "errors": ["Data must be a JSON object"]}
        
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
            elif data[field] is None:
                errors.append(f"Field '{field}' cannot be null")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }
    
    @staticmethod
    def validate_hex_string(hex_str: str, expected_length: Optional[int] = None) -> bool:
        """Validate hexadecimal string"""
        if not hex_str:
            return False
        
        # Check if it's valid hex
        try:
            int(hex_str, 16)
        except ValueError:
            return False
        
        # Check length if specified
        if expected_length and len(hex_str) != expected_length:
            return False
        
        return True
    
    @staticmethod
    def validate_message_content(content: str, max_length: int = 10000) -> Dict[str, Any]:
        """Validate message content"""
        errors = []
        
        if not content:
            errors.append("Message content cannot be empty")
        
        if len(content) > max_length:
            errors.append(f"Message content too long (max {max_length} characters)")
        
        # Check for potentially malicious content
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'vbscript:',
            r'onload\s*=',
            r'onerror\s*=',
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                errors.append("Message contains potentially dangerous content")
                break
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "sanitized_content": SecurityUtils.sanitize_input(content, max_length)
        }

class EncryptionUtils:
    """Simple encryption utilities"""
    
    @staticmethod
    def generate_key() -> bytes:
        """Generate encryption key"""
        return secrets.token_bytes(32)
    
    @staticmethod
    def encrypt_data(data: str, key: bytes) -> str:
        """Simple XOR encryption (for demo purposes only)"""
        data_bytes = data.encode('utf-8')
        encrypted = bytearray()
        
        for i, byte in enumerate(data_bytes):
            encrypted.append(byte ^ key[i % len(key)])
        
        return encrypted.hex()
    
    @staticmethod
    def decrypt_data(encrypted_hex: str, key: bytes) -> str:
        """Simple XOR decryption (for demo purposes only)"""
        try:
            encrypted_bytes = bytes.fromhex(encrypted_hex)
            decrypted = bytearray()
            
            for i, byte in enumerate(encrypted_bytes):
                decrypted.append(byte ^ key[i % len(key)])
            
            return decrypted.decode('utf-8')
        except Exception:
            return ""
    
    @staticmethod
    def hash_with_salt(data: str, salt_length: int = 16) -> str:
        """Hash data with random salt"""
        salt = secrets.token_hex(salt_length)
        hash_value = hashlib.sha256((data + salt).encode()).hexdigest()
        return f"{hash_value}:{salt}"
    
    @staticmethod
    def verify_hash_with_salt(data: str, hash_with_salt: str) -> bool:
        """Verify data against hash with salt"""
        try:
            hash_value, salt = hash_with_salt.split(':', 1)
            expected_hash = hashlib.sha256((data + salt).encode()).hexdigest()
            return hmac.compare_digest(hash_value, expected_hash)
        except ValueError:
            return False