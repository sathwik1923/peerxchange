# ===========================
# services/websocket_service.py - WebSocket Management
# ===========================

import json
import asyncio
from typing import Dict, List, Set, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

class WebSocketManager:
    """Enhanced WebSocket connection manager"""
    
    def __init__(self):
        # peer_id -> websocket connection
        self.active_connections: Dict[str, WebSocket] = {}
        # peer_id -> set of subscribed channels
        self.subscriptions: Dict[str, Set[str]] = {}
        # channel -> set of peer_ids
        self.channels: Dict[str, Set[str]] = {}
        # peer_id -> user info
        self.user_info: Dict[str, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket, peer_id: str, user_info: Dict[str, Any]):
        """Connect a new WebSocket client"""
        await websocket.accept()
        
        # Close existing connection if any
        await self.disconnect(peer_id)
        
        self.active_connections[peer_id] = websocket
        self.subscriptions[peer_id] = set()
        self.user_info[peer_id] = user_info
        
        logger.info(f"WebSocket connected: {user_info.get('username', peer_id)}")
        
        # Send connection confirmation
        await self._send_to_peer(peer_id, {
            "type": "connection_established",
            "peer_id": peer_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
    
    async def disconnect(self, peer_id: str):
        """Disconnect WebSocket client"""
        if peer_id in self.active_connections:
            # Remove from all channels
            for channel in self.subscriptions.get(peer_id, set()):
                if channel in self.channels:
                    self.channels[channel].discard(peer_id)
                    if not self.channels[channel]:
                        del self.channels[channel]
            
            # Clean up
            del self.active_connections[peer_id]
            self.subscriptions.pop(peer_id, None)
            user_info = self.user_info.pop(peer_id, {})
            
            logger.info(f"WebSocket disconnected: {user_info.get('username', peer_id)}")
    
    async def subscribe_to_channel(self, peer_id: str, channel: str):
        """Subscribe peer to a channel"""
        if peer_id not in self.active_connections:
            return False
        
        self.subscriptions[peer_id].add(channel)
        
        if channel not in self.channels:
            self.channels[channel] = set()
        self.channels[channel].add(peer_id)
        
        logger.info(f"Peer {peer_id} subscribed to channel {channel}")
        return True
    
    async def unsubscribe_from_channel(self, peer_id: str, channel: str):
        """Unsubscribe peer from a channel"""
        if peer_id in self.subscriptions:
            self.subscriptions[peer_id].discard(channel)
        
        if channel in self.channels:
            self.channels[channel].discard(peer_id)
            if not self.channels[channel]:
                del self.channels[channel]
        
        logger.info(f"Peer {peer_id} unsubscribed from channel {channel}")
    
    async def send_to_peer(self, peer_id: str, message: Dict[str, Any]) -> bool:
        """Send message to specific peer"""
        return await self._send_to_peer(peer_id, message)
    
    async def send_to_channel(self, channel: str, message: Dict[str, Any], exclude: Optional[Set[str]] = None):
        """Send message to all peers in a channel"""
        if channel not in self.channels:
            return
        
        exclude = exclude or set()
        peers = self.channels[channel] - exclude
        
        await asyncio.gather(
            *[self._send_to_peer(peer_id, message) for peer_id in peers],
            return_exceptions=True
        )
    
    async def broadcast_to_group(self, peer_ids: List[str], message: Dict[str, Any]):
        """Broadcast message to specific list of peers"""
        await asyncio.gather(
            *[self._send_to_peer(peer_id, message) for peer_id in peer_ids],
            return_exceptions=True
        )
    
    async def handle_message(self, peer_id: str, message: Dict[str, Any]):
        """Handle incoming WebSocket message"""
        try:
            message_type = message.get("type")
            
            if message_type == "ping":
                await self._send_to_peer(peer_id, {
                    "type": "pong",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
            
            elif message_type == "subscribe":
                channel = message.get("channel")
                if channel:
                    await self.subscribe_to_channel(peer_id, channel)
                    await self._send_to_peer(peer_id, {
                        "type": "subscribed",
                        "channel": channel
                    })
            
            elif message_type == "unsubscribe":
                channel = message.get("channel")
                if channel:
                    await self.unsubscribe_from_channel(peer_id, channel)
                    await self._send_to_peer(peer_id, {
                        "type": "unsubscribed",
                        "channel": channel
                    })
            
            elif message_type == "typing":
                # Forward typing indicator
                target = message.get("to_peer_id")
                if target:
                    await self._send_to_peer(target, {
                        "type": "typing",
                        "from_peer_id": peer_id,
                        "from_username": self.user_info.get(peer_id, {}).get("username"),
                        "is_typing": message.get("is_typing", True)
                    })
            
            elif message_type in ["webrtc_offer", "webrtc_answer", "webrtc_ice"]:
                # Forward WebRTC signaling
                target = message.get("to_peer_id")
                if target:
                    forward_message = {
                        "type": message_type,
                        "from_peer_id": peer_id,
                        "from_username": self.user_info.get(peer_id, {}).get("username")
                    }
                    
                    if message_type == "webrtc_offer":
                        forward_message["offer"] = message.get("offer")
                    elif message_type == "webrtc_answer":
                        forward_message["answer"] = message.get("answer")
                    elif message_type == "webrtc_ice":
                        forward_message["candidate"] = message.get("candidate")
                    
                    await self._send_to_peer(target, forward_message)
            
            else:
                logger.warning(f"Unknown message type: {message_type} from {peer_id}")
                
        except Exception as e:
            logger.error(f"Error handling message from {peer_id}: {e}")
            await self._send_to_peer(peer_id, {
                "type": "error",
                "message": "Failed to process message"
            })
    
    async def _send_to_peer(self, peer_id: str, message: Dict[str, Any]) -> bool:
        """Internal method to send message to peer"""
        if peer_id not in self.active_connections:
            return False
        
        try:
            websocket = self.active_connections[peer_id]
            await websocket.send_json(message)
            return True
        except Exception as e:
            logger.error(f"Failed to send message to {peer_id}: {e}")
            await self.disconnect(peer_id)
            return False
    
    def get_online_peers(self) -> List[Dict[str, Any]]:
        """Get list of currently online peers"""
        return [
            {
                "peer_id": peer_id,
                "username": info.get("username"),
                "connected_at": info.get("connected_at")
            }
            for peer_id, info in self.user_info.items()
        ]
    
    def get_channel_members(self, channel: str) -> List[str]:
        """Get list of peers subscribed to a channel"""
        return list(self.channels.get(channel, set()))
    
    def is_peer_online(self, peer_id: str) -> bool:
        """Check if peer is currently online"""
        return peer_id in self.active_connections

# Global WebSocket manager instance
websocket_manager = WebSocketManager()