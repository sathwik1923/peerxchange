# ===========================
# config/settings.py - Application Configuration
# ===========================

import os
from typing import List
from pydantic_settings import BaseSettings
from functools import lru_cache

class IPFSConfig:
    HOST = os.getenv('IPFS_HOST', 'localhost')
    PORT = int(os.getenv('IPFS_PORT', 5001))
    PROTOCOL = os.getenv('IPFS_PROTOCOL', 'http')
    
    # Cloud service credentials
    INFURA_PROJECT_ID = os.getenv('INFURA_PROJECT_ID')
    INFURA_PROJECT_SECRET = os.getenv('INFURA_PROJECT_SECRET')
    PINATA_API_KEY = os.getenv('PINATA_API_KEY')
    PINATA_SECRET_KEY = os.getenv('PINATA_SECRET_KEY')
    
    @classmethod
    def get_connection_string(cls) -> str:
        return f"/{cls.PROTOCOL}/{cls.HOST}/tcp/{cls.PORT}/http"
    

class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Application
    app_name: str = "PeerXchange"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Server
    host: str = "localhost"
    port: int = 8000
    
    # Database
    database_url: str = "postgresql://peerxchange_user:peerxchange_pass@localhost:5432/peerxchange"
    database_echo: bool = False
    database_pool_size: int = 20
    database_max_overflow: int = 30
    database_pool_recycle: int = 3600
    test_database_url: str = "postgresql://peerxchange_user:peerxchange_pass@localhost:5432/peerxchange_test"
    echo_sql: bool = False  # You can map ECHO_SQL here
    
    # If you want to accept the env key JWT_ACCESS_TOKEN_EXPIRES, use an alias
    jwt_access_token_expires: int = 86400
    
    # File upload types
    allowed_file_types: List[str] = ["jpg", "jpeg", "png", "gif", "pdf", "doc", "docx", "txt", "mp4", "mp3", "zip"]
    
    
    # Security
    secret_key: str = "your-secret-key-change-this-in-production"
    jwt_secret_key: str = "your-jwt-secret-key-change-this-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440  # 24 hours
    
    # CORS
    cors_origins: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001"
    ]
    
    # IPFS
    ipfs_enabled: bool = True
    ipfs_host: str = "localhost"
    ipfs_port: int = 5001
    ipfs_protocol: str = "http"
    ipfs_timeout: int = 30
    
    # File Upload
    max_file_size: int = 100 * 1024 * 1024  # 100MB
    upload_dir: str = "uploads"
    temp_dir: str = "temp"
    
    # WebSocket
    websocket_ping_interval: int = 30
    websocket_ping_timeout: int = 10
    
    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # seconds
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/app.log"
    log_max_size: int = 10 * 1024 * 1024  # 10MB
    log_backup_count: int = 5
    
    # Blockchain
    blockchain_difficulty: int = 4
    blockchain_max_events_per_request: int = 100
    
    # Merkle Tree
    merkle_tree_max_members: int = 1000
    
    # Session
    session_expire_hours: int = 24
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "allow"  # Optional: allows unexpected fields without raising error

@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()

# Development settings
class DevelopmentSettings(Settings):
    debug: bool = True
    database_echo: bool = True
    log_level: str = "DEBUG"
    
    class Config:
        env_file = ".env.development"

# Production settings  
class ProductionSettings(Settings):
    debug: bool = False
    database_echo: bool = False
    log_level: str = "WARNING"
    
    # Enhanced security for production
    cors_origins: List[str] = []  # Set specific origins in production
    
    class Config:
        env_file = ".env.production"

# Testing settings
class TestingSettings(Settings):
    debug: bool = True
    database_url: str = "sqlite:///./test.db"
    database_echo: bool = False
    
    # Disable external services for testing
    ipfs_enabled: bool = False
    
    class Config:
        env_file = ".env.testing"

def get_settings_by_env() -> Settings:
    """Get settings based on environment"""
    env = os.getenv("ENVIRONMENT", "development").lower()
    
    if env == "production":
        return ProductionSettings()
    elif env == "testing":
        return TestingSettings()
    else:
        return DevelopmentSettings()