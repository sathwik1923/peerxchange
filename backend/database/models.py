# database/models.py
from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, Text, BigInteger,
    ForeignKey, UniqueConstraint, CheckConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, INET
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base

import uuid
from datetime import datetime

# Define Base for declarative models
Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    peer_id = Column(String(64), unique=True, nullable=False, index=True)
    is_active = Column(Boolean, default=True, index=True)
    last_seen = Column(DateTime(timezone=True), default=func.now())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    
    # Relationships
    sent_requests = relationship("ConnectionRequest", foreign_keys="ConnectionRequest.sender_id", back_populates="sender")
    received_requests = relationship("ConnectionRequest", foreign_keys="ConnectionRequest.receiver_id", back_populates="receiver")
    dsu_state = relationship("DSUState", back_populates="user")
    blockchain_logs = relationship("BlockchainLog", back_populates="user")
    uploaded_files = relationship("File", back_populates="uploader")
    sent_messages = relationship("Message", foreign_keys="Message.sender_id", back_populates="sender")
    received_messages = relationship("Message", foreign_keys="Message.receiver_id", back_populates="receiver")
    sessions = relationship("PeerSession", back_populates="user")
    group_memberships = relationship("GroupMember", back_populates="user")

class ConnectionRequest(Base):
    __tablename__ = 'connection_requests'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sender_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    receiver_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    status = Column(String(20), default='pending')
    connection_type = Column(String(20), default='single')
    message = Column(Text)
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    
    # Relationships
    sender = relationship("User", foreign_keys=[sender_id], back_populates="sent_requests")
    receiver = relationship("User", foreign_keys=[receiver_id], back_populates="received_requests")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'accepted', 'rejected', 'cancelled')"),
        CheckConstraint("connection_type IN ('single', 'multi')"),
        UniqueConstraint('sender_id', 'receiver_id', 'status', name='unique_pending_request'),
        Index('idx_conn_req_sender', 'sender_id'),
        Index('idx_conn_req_receiver', 'receiver_id'),
        Index('idx_conn_req_status', 'status'),
    )

class DSUState(Base):
    __tablename__ = 'dsu_state'
    
    peer_id = Column(String(64), ForeignKey('users.peer_id', ondelete='CASCADE'), primary_key=True)
    parent_id = Column(String(64), nullable=False)
    rank = Column(Integer, default=0)
    size = Column(Integer, default=1)
    group_leader = Column(String(64))
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="dsu_state")
    
    # Indexes
    __table_args__ = (
        Index('idx_dsu_parent', 'parent_id'),
        Index('idx_dsu_leader', 'group_leader'),
    )

class BlockchainLog(Base):
    __tablename__ = 'blockchain_logs'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    block_index = Column(Integer, nullable=False)
    peer_id = Column(String(64), ForeignKey('users.peer_id', ondelete='CASCADE'), nullable=False)
    action = Column(String(50), nullable=False)
    details = Column(JSONB)
    prev_hash = Column(String(64))
    hash = Column(String(64), nullable=False, unique=True)
    timestamp = Column(DateTime(timezone=True), default=func.now())
    created_at = Column(DateTime(timezone=True), default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="blockchain_logs")
    
    # Indexes
    __table_args__ = (
        Index('idx_blockchain_peer', 'peer_id'),
        Index('idx_blockchain_action', 'action'),
        Index('idx_blockchain_timestamp', 'timestamp'),
        Index('idx_blockchain_hash', 'hash'),
    )

class Group(Base):
    __tablename__ = 'groups'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    group_id = Column(String(64), unique=True, nullable=False)
    leader_id = Column(String(64), ForeignKey('users.peer_id', ondelete='CASCADE'), nullable=False)
    merkle_root = Column(String(64))
    group_size = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    
    # Relationships
    leader = relationship("User")
    members = relationship("GroupMember", back_populates="group")
    group_messages = relationship("Message", back_populates="group")
    
    # Indexes
    __table_args__ = (
        Index('idx_groups_leader', 'leader_id'),
        Index('idx_groups_active', 'is_active'),
    )

class GroupMember(Base):
    __tablename__ = 'group_members'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    group_id = Column(UUID(as_uuid=True), ForeignKey('groups.id', ondelete='CASCADE'), nullable=False)
    peer_id = Column(String(64), ForeignKey('users.peer_id', ondelete='CASCADE'), nullable=False)
    merkle_proof = Column(JSONB)
    role = Column(String(20), default='member')
    joined_at = Column(DateTime(timezone=True), default=func.now())
    
    # Relationships
    group = relationship("Group", back_populates="members")
    user = relationship("User", back_populates="group_memberships")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("role IN ('leader', 'member')"),
        UniqueConstraint('group_id', 'peer_id', name='unique_group_member'),
        Index('idx_group_members_group', 'group_id'),
        Index('idx_group_members_peer', 'peer_id'),
    )

class File(Base):
    __tablename__ = 'files'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename = Column(String(255), nullable=False)
    ipfs_cid = Column(String(100), nullable=False, unique=True)
    file_size = Column(BigInteger)
    file_type = Column(String(100))
    uploaded_by = Column(String(64), ForeignKey('users.peer_id', ondelete='CASCADE'), nullable=False)
    shared_with = Column(JSONB)
    is_public = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=func.now())
    
    # Relationships
    uploader = relationship("User", back_populates="uploaded_files")
    file_messages = relationship("Message", back_populates="file")
    
    # Indexes
    __table_args__ = (
        Index('idx_files_cid', 'ipfs_cid'),
        Index('idx_files_uploader', 'uploaded_by'),
        Index('idx_files_created', 'created_at'),
    )

class Message(Base):
    __tablename__ = 'messages'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sender_id = Column(String(64), ForeignKey('users.peer_id', ondelete='CASCADE'), nullable=False)
    receiver_id = Column(String(64), ForeignKey('users.peer_id', ondelete='CASCADE'))
    group_id = Column(UUID(as_uuid=True), ForeignKey('groups.id', ondelete='CASCADE'))
    message_type = Column(String(20), default='text')
    message_hash = Column(String(64))
    file_id = Column(UUID(as_uuid=True), ForeignKey('files.id', ondelete='SET NULL'))
    is_delivered = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=func.now())
    
    # Relationships
    sender = relationship("User", foreign_keys=[sender_id], back_populates="sent_messages")
    receiver = relationship("User", foreign_keys=[receiver_id], back_populates="received_messages")
    group = relationship("Group", back_populates="group_messages")
    file = relationship("File", back_populates="file_messages")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("message_type IN ('text', 'file', 'system')"),
        CheckConstraint("(receiver_id IS NOT NULL AND group_id IS NULL) OR (receiver_id IS NULL AND group_id IS NOT NULL)"),
        Index('idx_messages_sender', 'sender_id'),
        Index('idx_messages_receiver', 'receiver_id'),
        Index('idx_messages_group', 'group_id'),
        Index('idx_messages_created', 'created_at'),
    )

class PeerSession(Base):
    __tablename__ = 'peer_sessions'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    peer_id = Column(String(64), ForeignKey('users.peer_id', ondelete='CASCADE'), nullable=False)
    session_token = Column(String(255), unique=True, nullable=False)
    ip_address = Column(INET)
    user_agent = Column(Text)
    is_active = Column(Boolean, default=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    
    # Indexes
    __table_args__ = (
        Index('idx_sessions_peer', 'peer_id'),
        Index('idx_sessions_token', 'session_token'),
        Index('idx_sessions_active', 'is_active'),
    )
