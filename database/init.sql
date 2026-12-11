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
