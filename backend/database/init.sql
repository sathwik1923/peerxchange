-- PeerXchange Database Initialization
-- This script runs when PostgreSQL container starts

-- Create database if not exists
SELECT 'CREATE DATABASE peerxchange'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'peerxchange');

-- Create test database
SELECT 'CREATE DATABASE peerxchange_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'peerxchange_test');

-- Create extensions
\c peerxchange;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

\c peerxchange_test;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Drop existing table if it exists
DROP TABLE IF EXISTS group_join_requests;

-- Create group join requests table with correct columns
CREATE TABLE group_join_requests (
    id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    group_id VARCHAR(64) NOT NULL,
    requester_peer_id VARCHAR(64) NOT NULL REFERENCES users(peer_id) ON DELETE CASCADE,
    message TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    responded_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT valid_status CHECK (status IN ('pending', 'accepted', 'rejected'))
);

-- Add indexes
CREATE INDEX idx_group_requests_group ON group_join_requests(group_id);
CREATE INDEX idx_group_requests_requester ON group_join_requests(requester_peer_id);
CREATE INDEX idx_group_requests_status ON group_join_requests(status);