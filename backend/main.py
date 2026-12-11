# ===========================
# main.py - FastAPI Application Entry Point (FIXED)
# ===========================

import os
import sys
import logging
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# FastAPI and dependencies
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime, timezone
from contextlib import asynccontextmanager
import uvicorn

# Configuration
from config.settings import get_settings

# Database
from database.connection import db_connection, get_db
from sqlalchemy import text

# API Routes
from api.auth import router as auth_router
from api.users import router as users_router
from api.connections import router as connections_router
from api.groups import router as groups_router
from api.files import router as files_router
from api.messages import router as messages_router
from api.blockchain import router as blockchain_router
from api.merkle import router as merkle_router
from api.websocket import router as websocket_router

# Services (for startup initialization)
from services.websocket_service import websocket_manager

# Load settings
settings = get_settings()

# Configure logging with UTF-8 encoding for Windows
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("peerxchange")

# ===========================
# LIFESPAN EVENT HANDLER
# ===========================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup and shutdown"""
    # Startup
    logger.info("PeerXchange Backend Starting...")
    
    # Create necessary directories
    os.makedirs("logs", exist_ok=True)
    os.makedirs("temp", exist_ok=True)
    os.makedirs("uploads", exist_ok=True)
    
    # Test database connection
    try:
        # Use the correct engine from db_connection
        with db_connection.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection successful")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        # Don't exit - let the app start but mark as degraded
    
    logger.info("PeerXchange Backend Ready!")
    
    yield  # App runs here
    
    # Shutdown
    logger.info("PeerXchange Backend Shutting Down...")
    # Cleanup WebSocket connections
    for peer_id in list(websocket_manager.active_connections.keys()):
        await websocket_manager.disconnect(peer_id)
    logger.info("Shutdown complete")

# ===========================
# CREATE FASTAPI APPLICATION
# ===========================

app = FastAPI(
    title="PeerXchange API",
    description="Decentralized P2P Messaging and File Sharing Platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan
)

# ===========================
# MIDDLEWARE CONFIGURATION
# ===========================

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=settings.cors_origins,
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# app.add_middleware(
#     TrustedHostMiddleware,
#     allowed_hosts=["localhost", "127.0.0.1", "0.0.0.0", "*"]
# )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or ["http://localhost:3000"] for specific frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===========================
# ROUTE REGISTRATION
# ===========================

# Register API routes
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users_router, prefix="/api/users", tags=["Users"])
app.include_router(connections_router, prefix="/api/connections", tags=["Connections"])
app.include_router(groups_router, prefix="/api/groups", tags=["Groups"])
app.include_router(files_router, prefix="/api/files", tags=["Files"])
app.include_router(messages_router, prefix="/api/messages", tags=["Messages"])
app.include_router(blockchain_router, prefix="/api/blockchain", tags=["Blockchain"])
app.include_router(merkle_router, prefix="/api/merkle", tags=["Merkle Tree"])

# FIXED: Include WebSocket router with /api prefix to match your client URL
app.include_router(websocket_router, prefix="/api", tags=["WebSocket"])

# Alternative: Simple test WebSocket for debugging (no auth required)
@app.websocket("/test-ws")
async def test_websocket_endpoint(websocket):
    """Simple test WebSocket without authentication"""
    await websocket.accept()
    logger.info("Test WebSocket connected")
    try:
        await websocket.send_json({"type": "connection_test", "message": "Connected successfully"})
        while True:
            data = await websocket.receive_json()
            logger.info(f"Test WebSocket received: {data}")
            await websocket.send_json({"type": "echo", "data": data})
    except Exception as e:
        logger.info(f"Test WebSocket disconnected: {e}")

# ===========================
# HEALTH CHECK ENDPOINT
# ===========================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Test database connection using the correct engine
        with db_connection.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "disconnected"
    
    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "services": {
            "database": db_status,
            "websocket": "active",
            "api": "active"
        },
        "version": "1.0.0"
    }

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "PeerXchange API Server",
        "version": "1.0.0",
        "docs": "/api/docs",
        "health": "/health"
    }

# WebSocket status endpoint for debugging
@app.get("/api/ws-debug")
async def websocket_debug():
    """Debug endpoint to check WebSocket manager status"""
    return {
        "active_connections": len(websocket_manager.active_connections),
        "connected_peers": list(websocket_manager.active_connections.keys()),
        "channels": {channel: len(peers) for channel, peers in websocket_manager.channels.items()},
        "subscriptions": {peer: list(subs) for peer, subs in websocket_manager.subscriptions.items()}
    }

# ===========================
# GLOBAL EXCEPTION HANDLER
# ===========================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )

# ===========================
# MAIN ENTRY POINT
# ===========================

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info",
        access_log=True
    )