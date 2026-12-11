# ===========================
# services/auth_service.py - Complete Authentication Service (FIXED)
# ===========================

import os
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import text
from pathlib import Path

# Load environment variables from .env file
from dotenv import load_dotenv

env_path = Path(__file__).parent.parent / '.env'  # adjust path as needed
load_dotenv(dotenv_path=env_path)

# Import database connection
import sys
sys.path.append(str(Path(__file__).parent.parent))
from database.connection import get_db

# HTTP Bearer security scheme
security = HTTPBearer()

class AuthService:
    """Authentication and authorization service"""
    
    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        return self.pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def generate_peer_id(self, username: str, email: str, password: str) -> str:
        """Generate unique peer ID using SHA256"""
        data = f"{username}{email}{password}{secrets.token_hex(8)}"
        return hashlib.sha256(data.encode()).hexdigest()
    
    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token with proper iat and exp claims"""
        to_encode = data.copy()
        
        # Get current UTC time
        now = datetime.now(timezone.utc)
        
        if expires_delta:
            expire = now + expires_delta
        else:
            expire = now + timedelta(hours=24)
        
        # Add standard JWT claims - FIXED: Added iat (issued at)
        to_encode.update({
            "iat": int(now.timestamp()),      # ← ADDED: issued at timestamp
            "exp": int(expire.timestamp()),   # ← FIXED: use integer timestamp
            "nbf": int(now.timestamp()),      # ← ADDED: not before (optional)
        })
        
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError:
            return None
    
    def authenticate_user(self, db: Session, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user with username and password"""
        username = username.lower()  
        result = db.execute(
            text("SELECT * FROM users WHERE username = :username AND is_active = true"),
            {"username": username}
        )
        user = result.fetchone()
        
        if not user or not self.verify_password(password, user[3]):  # password_hash
            return None
        
        return {
            "id": str(user[0]),
            "username": user[1],
            "email": user[2],
            "peer_id": user[4],
            "is_active": user[5],
            "last_seen": user[6],
            "created_at": user[7]
        }
    
    def create_session(self, db: Session, peer_id: str, ip_address: str, user_agent: str) -> str:
        """Create user session"""
        session_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
        
        db.execute(text("""
            INSERT INTO peer_sessions (peer_id, session_token, ip_address, user_agent, expires_at)
            VALUES (:peer_id, :token, :ip, :agent, :expires)
            ON CONFLICT (peer_id) DO UPDATE SET
            session_token = EXCLUDED.session_token,
            expires_at = EXCLUDED.expires_at,
            is_active = true
        """), {
            "peer_id": peer_id,
            "token": session_token,
            "ip": ip_address,
            "agent": user_agent,
            "expires": expires_at
        })
        
        db.commit()
        return session_token
    
    def validate_session(self, db: Session, session_token: str) -> Optional[str]:
        """Validate session token and return peer_id"""
        result = db.execute(text("""
            SELECT peer_id FROM peer_sessions
            WHERE session_token = :token AND is_active = true AND expires_at > CURRENT_TIMESTAMP
        """), {"token": session_token})
        
        session = result.fetchone()
        return session[0] if session else None
    
    def revoke_session(self, db: Session, session_token: str):
        """Revoke user session"""
        db.execute(text("""
            UPDATE peer_sessions SET is_active = false
            WHERE session_token = :token
        """), {"token": session_token})
        db.commit()


# FIXED: Read JWT configuration from environment variables (same as websocket.py)
JWT_SECRET = os.getenv("JWT_SECRET") or os.getenv("JWT_SECRET_KEY") or os.getenv("SECRET_KEY")
if not JWT_SECRET:
    raise ValueError("JWT_SECRET environment variable is required")

JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

# Create global auth service instance with environment variables
AUTH_SERVICE = AuthService(
    secret_key=JWT_SECRET,  # ← NOW USES ENVIRONMENT VARIABLE!
    algorithm=JWT_ALGORITHM
)

# Dependency function for FastAPI
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """Get current authenticated user from JWT token"""
    
    # Extract token from credentials
    token = credentials.credentials
    
    # Verify token
    payload = AUTH_SERVICE.verify_token(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get username from token payload
    username = payload.get("sub")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    username = username.lower()  # Ensure lowercase

    # Get user from database
    result = db.execute(
        text("SELECT * FROM users WHERE username = :username AND is_active = true"),
        {"username": username}
    )
    user = result.fetchone()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Convert tuple to dict
    return {
        "id": str(user[0]),
        "username": user[1],
        "email": user[2],
        "peer_id": user[4],
        "is_active": user[5],
        "last_seen": user[6],
        "created_at": user[7]  # Make sure this index exists
    }

# Alternative simple token verification (for the main.py approach)
def verify_simple_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify simple base64 token (for compatibility with main.py)"""
    try:
        import base64
        import json
        
        # Decode base64 token
        decoded_data = base64.b64decode(token.encode()).decode()
        token_data = json.loads(decoded_data)
        
        # Check expiration
        if token_data.get("exp", 0) < datetime.now(timezone.utc).timestamp():
            return None
        
        return token_data
    except Exception:
        return None

# Alternative dependency for simple token approach
async def get_current_user_simple(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """Get current user using simple token approach (compatible with main.py)"""
    
    token = credentials.credentials
    payload = verify_simple_token(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    username = payload.get("sub")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    username = username.lower()  # Ensure lowercase

    # Get user from database
    result = db.execute(
        text("SELECT * FROM users WHERE username = :username AND is_active = true"),
        {"username": username}
    )
    user = result.fetchone()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user