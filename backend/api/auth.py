# ===========================
# api/auth.py - Authentication API Endpoints
# ===========================

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone
import secrets
import logging

# Database
from database.connection import get_db

# Services
from services.auth_service import AUTH_SERVICE, get_current_user, verify_simple_token, get_current_user_simple

from services.blockchain_service import BlockchainService


# Models
from pydantic import BaseModel, EmailStr, validator

logger = logging.getLogger(__name__)

router = APIRouter()

# ===========================
# PYDANTIC MODELS
# ===========================

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    
    @validator('username')
    def validate_username(cls, v):
        if len(v) < 3 or len(v) > 50:
            raise ValueError('Username must be between 3 and 50 characters')
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Username can only contain letters, numbers, underscores, and hyphens')
        return v.lower()
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: dict

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    peer_id: str
    is_active: bool
    last_seen: datetime = None
    created_at: datetime

# ===========================
# AUTHENTICATION ENDPOINTS
# ===========================

@router.post("/register", response_model=Token)
async def register(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    try:
        # Check if username or email already exists
        result = db.execute(
            text("SELECT id FROM users WHERE username = :username OR email = :email"), 
            {"username": user.username, "email": user.email}
        )
        
        if result.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username or email already exists"
            )
        
        # Generate peer ID and hash password
        peer_id = AUTH_SERVICE.generate_peer_id(user.username, user.email, user.password)
        password_hash = AUTH_SERVICE.hash_password(user.password)
        
        # Insert user
        user_id = str(secrets.token_hex(16))
        db.execute(text("""
            INSERT INTO users (id, username, email, password_hash, peer_id, is_active, created_at)
            VALUES (:id, :username, :email, :password_hash, :peer_id, :is_active, CURRENT_TIMESTAMP)
        """), {
            "id": user_id,
            "username": user.username,
            "email": user.email,
            "password_hash": password_hash,
            "peer_id": peer_id,
            "is_active": True
        })
        
        # Initialize DSU
        db.execute(
            text("SELECT initialize_dsu(:peer_id)"), 
            {"peer_id": peer_id}
        )
        
        db.commit()
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(peer_id, "USER_REGISTERED", {
            "username": user.username,
            "email": user.email,
            "registration_timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Create JWT token
        token_data = {
            "sub": user.username,
            "peer_id": peer_id,
            "user_id": user_id
        }
        token = AUTH_SERVICE.create_access_token(token_data)
        
        # Get complete user data
        result = db.execute(
            text("SELECT * FROM users WHERE peer_id = :peer_id"), 
            {"peer_id": peer_id}
        )
        user_data = result.fetchone()
        
        logger.info(f"User registered successfully: {user.username}")
        
        return Token(
            access_token=token,
            token_type="bearer",
            expires_in=86400,  # 24 hours
            user={
                "id": user_data[0],
                "username": user_data[1],
                "email": user_data[2],
                "peer_id": user_data[4],
                "is_active": user_data[5],
                "last_seen": user_data[6],
                "created_at": user_data[7].isoformat() if user_data[7] else None
            }
        )
        
    except HTTPException:
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already exists"
        )
    except Exception as e:
        db.rollback()
        logger.error(f"Registration failed for {user.username}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )

@router.post("/login", response_model=Token)
async def login(user_credentials: UserLogin, db: Session = Depends(get_db)):
    """User login"""
    try:
        # Always lowercase username for authentication
        username = user_credentials.username.lower()
        user = AUTH_SERVICE.authenticate_user(db, username, user_credentials.password)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        # Update last seen
        db.execute(
            text("UPDATE users SET last_seen = CURRENT_TIMESTAMP WHERE peer_id = :peer_id"), 
            {"peer_id": user["peer_id"]}
        )
        db.commit()
        
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(user["peer_id"], "USER_LOGIN", {
            "username": user["username"],
            "login_timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Create JWT token
        token_data = {
            "sub": user["username"],
            "peer_id": user["peer_id"],
            "user_id": user["id"]
        }
        token = AUTH_SERVICE.create_access_token(token_data)
        
        logger.info(f"User logged in successfully: {user['username']}")
        
        return Token(
            access_token=token,
            token_type="bearer",
            expires_in=86400,  # 24 hours
            user={
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "peer_id": user["peer_id"],
                "is_active": user["is_active"],
                "last_seen": user["last_seen"].isoformat() if user["last_seen"] else None,
                "created_at": user["created_at"].isoformat() if user["created_at"] else None
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login failed for {user_credentials.username}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )

@router.post("/logout")
async def logout(current_user = Depends(get_current_user), db: Session = Depends(get_db)):
    """User logout"""
    try:
        # Log blockchain event
        blockchain_service = BlockchainService(db)
        blockchain_service.log_event(current_user["peer_id"], "USER_LOGOUT", {
            "username": current_user["username"],
            "logout_timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        logger.info(f"User logged out: {current_user['username']}")
        
        return {"message": "Logged out successfully"}
        
    except Exception as e:
        logger.error(f"Logout failed for user {current_user['username']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Logout failed"
        )

@router.get("/verify")
async def verify_token(current_user = Depends(get_current_user)):
    """Verify JWT token and return user info"""
    return {
        "valid": True,
        "user": {
            "id": current_user["id"],
            "username": current_user["username"],
            "email": current_user["email"],
            "peer_id": current_user["peer_id"],
            "is_active": current_user["is_active"],
            "last_seen": current_user["last_seen"].isoformat() if current_user["last_seen"] else None,
            "created_at": current_user["created_at"].isoformat() if current_user["created_at"] else None
        }
    }

@router.post("/refresh")
async def refresh_token(current_user = Depends(get_current_user)):
    """Refresh JWT token"""
    try:
        # Create new token
        token_data = {
            "sub": current_user["username"],
            "peer_id": current_user["peer_id"],
            "user_id": current_user["id"]
        }
        new_token = AUTH_SERVICE.create_access_token(token_data)
        
        return {
            "access_token": new_token,
            "token_type": "bearer",
            "expires_in": 86400
        }
        
    except Exception as e:
        logger.error(f"Token refresh failed for user {current_user['username']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )