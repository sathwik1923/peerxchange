# setup_database.py
#!/usr/bin/env python3
"""
PeerXchange Database Setup Script
Run this to initialize the database with schema and seed data
"""

import os
import sys
import logging
import argparse
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from database.migrations import DatabaseMigrator
from database.config import db_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def setup_database(drop_existing=False, load_seed=True):
    """Setup database with schema and optional seed data"""
    try:
        migrator = DatabaseMigrator()
        
        if drop_existing:
            logger.info("Dropping existing database...")
            migrator.drop_database()
        
        logger.info("Creating database schema...")
        migrator.create_database()
        
        if load_seed:
            logger.info("Loading seed data...")
            migrator.seed_data()
        
        logger.info("Database setup completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Database setup failed: {e}")
        return False

def create_env_file():
    """Create .env file with database configuration"""
    env_content = """# PeerXchange Environment Configuration

# Database Configuration
DATABASE_URL=postgresql://peerxchange_user:peerxchange_pass@localhost:5432/peerxchange
TEST_DATABASE_URL=postgresql://peerxchange_user:peerxchange_pass@localhost:5432/peerxchange_test

# Database Settings
ECHO_SQL=false

# Application Settings
SECRET_KEY=your-secret-key-change-this-in-production
JWT_SECRET_KEY=your-jwt-secret-key-change-this-in-production
JWT_ACCESS_TOKEN_EXPIRES=86400

# IPFS Configuration
IPFS_HOST=localhost
IPFS_PORT=5001
IPFS_PROTOCOL=http

# WebRTC Configuration
STUN_SERVERS=["stun:stun.l.google.com:19302"]
TURN_SERVERS=[]

# Server Configuration
HOST=localhost
PORT=8000
DEBUG=true

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/peerxchange.log

# CORS
CORS_ORIGINS=["http://localhost:3000", "http://127.0.0.1:3000"]
"""
    
    env_file = project_root / '.env'
    
    if not env_file.exists():
        with open(env_file, 'w') as f:
            f.write(env_content)
        logger.info(f"Created .env file at {env_file}")
    else:
        logger.info(".env file already exists")

def create_directory_structure():
    """Create necessary directories"""
    directories = [
        'logs',
        'uploads',
        'temp',
        'database/backups',
        'tests',
        'backend/api',
        'backend/services',
        'backend/utils',
        'frontend/src/components',
        'frontend/src/services',
        'frontend/src/utils',
        'frontend/public'
    ]
    
    for directory in directories:
        dir_path = project_root / directory
        dir_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Created directory: {directory}")

def create_requirements_files():
    """Create requirements.txt files"""
    
    # Backend requirements
    backend_requirements = """# PeerXchange Backend Requirements

# Web Framework
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6

# Database
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
alembic==1.12.1

# Authentication & Security
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6

# WebSocket & Real-time
websockets==12.0

# HTTP Client
httpx==0.25.2
requests==2.31.0

# Data Processing
pydantic==2.5.0
pydantic-settings==2.1.0

# Utilities
python-dotenv==1.0.0
click==8.1.7

# IPFS Integration
ipfshttpclient==0.8.0a2

# Cryptography
cryptography==41.0.8
hashlib-compat==1.0.1

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0

# Development
black==23.11.0
flake8==6.1.0
mypy==1.7.1

# Monitoring
prometheus-client==0.19.0
"""

    # Frontend requirements (package.json content)
    frontend_package = """{
  "name": "peerxchange-frontend",
  "version": "1.0.0",
  "description": "PeerXchange P2P Communication Frontend",
  "main": "src/index.js",
  "scripts": {
    "start": "react-scripts start",
    "build": "react-scripts build",
    "test": "react-scripts test",
    "eject": "react-scripts eject",
    "dev": "npm start"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.8.0",
    "react-scripts": "5.0.1",
    "@headlessui/react": "^1.7.17",
    "@heroicons/react": "^2.0.18",
    "tailwindcss": "^3.3.6",
    "autoprefixer": "^10.4.16",
    "postcss": "^8.4.32",
    "axios": "^1.6.2",
    "socket.io-client": "^4.7.4",
    "ipfs-http-client": "^60.0.1",
    "simple-peer": "^9.11.1",
    "js-sha256": "^0.10.1",
    "react-hot-toast": "^2.4.1",
    "react-hook-form": "^7.48.2",
    "date-fns": "^2.30.0"
  },
  "devDependencies": {
    "@testing-library/jest-dom": "^5.16.5",
    "@testing-library/react": "^13.4.0",
    "@testing-library/user-event": "^13.5.0",
    "web-vitals": "^2.1.4"
  },
  "browserslist": {
    "production": [
      ">0.2%",
      "not dead",
      "not op_mini all"
    ],
    "development": [
      "last 1 chrome version",
      "last 1 firefox version",
      "last 1 safari version"
    ]
  }
}
"""

    # Docker requirements
    docker_compose = """version: '3.8'

services:
  # PostgreSQL Database
  postgres:
    image: postgres:15-alpine
    container_name: peerxchange_postgres
    environment:
      POSTGRES_DB: peerxchange
      POSTGRES_USER: peerxchange_user
      POSTGRES_PASSWORD: peerxchange_pass
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./database/init.sql:/docker-entrypoint-initdb.d/init.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U peerxchange_user -d peerxchange"]
      interval: 30s
      timeout: 10s
      retries: 3

  # IPFS Node
  ipfs:
    image: ipfs/go-ipfs:latest
    container_name: peerxchange_ipfs
    ports:
      - "4001:4001"
      - "5001:5001"
      - "8080:8080"
    volumes:
      - ipfs_data:/data/ipfs
    environment:
      - IPFS_PROFILE=server

  # Redis (for session storage and caching)
  redis:
    image: redis:7-alpine
    container_name: peerxchange_redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  ipfs_data:
  redis_data:
"""

    # Write requirements files
    requirements_file = project_root / 'requirements.txt'
    with open(requirements_file, 'w') as f:
        f.write(backend_requirements)
    logger.info("Created requirements.txt")

    # Create frontend directory and package.json
    frontend_dir = project_root / 'frontend'
    frontend_dir.mkdir(exist_ok=True)
    
    package_json_file = frontend_dir / 'package.json'
    with open(package_json_file, 'w') as f:
        f.write(frontend_package)
    logger.info("Created frontend/package.json")

    # Create docker-compose.yml
    docker_file = project_root / 'docker-compose.yml'
    with open(docker_file, 'w') as f:
        f.write(docker_compose)
    logger.info("Created docker-compose.yml")

def create_database_init_script():
    """Create database initialization script for Docker"""
    init_sql = """-- PeerXchange Database Initialization
-- This script runs when PostgreSQL container starts

-- Create database if not exists
SELECT 'CREATE DATABASE peerxchange'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'peerxchange');

-- Create test database
SELECT 'CREATE DATABASE peerxchange_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'peerxchange_test');

-- Create extensions
\\c peerxchange;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

\\c peerxchange_test;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
"""
    
    db_dir = project_root / 'database'
    db_dir.mkdir(exist_ok=True)
    
    init_file = db_dir / 'init.sql'
    with open(init_file, 'w') as f:
        f.write(init_sql)
    logger.info("Created database/init.sql")

def create_gitignore():
    """Create .gitignore file"""
    gitignore_content = """# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# Virtual Environment
venv/
ENV/
env/
.venv/

# Environment Variables
.env
.env.local
.env.production
.env.test

# Database
*.db
*.sqlite3
database/backups/

# Logs
logs/
*.log

# Temporary files
temp/
uploads/
*.tmp

# IDE
.vscode/
.idea/
*.swp
*.swo

# Node.js (Frontend)
frontend/node_modules/
frontend/build/
frontend/dist/
frontend/.env.local
frontend/.env.production.local
frontend/.env.test.local

# Package managers
npm-debug.log*
yarn-debug.log*
yarn-error.log*
package-lock.json
yarn.lock

# Docker
.dockerignore

# OS
.DS_Store
Thumbs.db

# Testing
.coverage
htmlcov/
.pytest_cache/
.tox/

# MyPy
.mypy_cache/
.dmypy.json
dmypy.json
"""
    
    gitignore_file = project_root / '.gitignore'
    with open(gitignore_file, 'w') as f:
        f.write(gitignore_content)
    logger.info("Created .gitignore")

def create_readme():
    """Create README.md file"""
    readme_content = """# PeerXchange - Decentralized P2P Communication Platform

A decentralized peer-to-peer messaging and file sharing system with blockchain audit logs and Merkle tree group membership proofs.

## Features

- **Decentralized Architecture**: No central server required for peer communication
- **Multi-Sign Contracts**: Create single or group connections using DSU (Disjoint Set Union)
- **File Sharing**: IPFS-based distributed file storage and sharing
- **Real-time Messaging**: WebRTC and WebSocket-based communication
- **Blockchain Audit**: Immutable event logging for transparency
- **Group Management**: Merkle tree-based membership proofs
- **End-to-End Security**: Encrypted communications and secure authentication

## Architecture

### Core Components

1. **Backend (Python FastAPI)**
   - User authentication and management
   - DSU-based group formation
   - Blockchain event logging
   - RESTful API endpoints
   - WebSocket for real-time notifications

2. **Frontend (React.js)**
   - Modern responsive UI
   - WebRTC peer connections
   - IPFS file integration
   - Real-time messaging interface

3. **Database (PostgreSQL)**
   - User data and peer relationships
   - DSU state management
   - Blockchain logs
   - Group and membership data

4. **IPFS Integration**
   - Distributed file storage
   - Content-addressed file sharing
   - Peer-to-peer file retrieval

## Quick Start

### Prerequisites

- Python 3.9+
- Node.js 16+
- PostgreSQL 13+
- Docker & Docker Compose (optional)

### Setup with Docker (Recommended)

1. **Clone and Setup**
   ```bash
   git clone <repository-url>
   cd peerxchange
   python setup_database.py --full-setup
   ```

2. **Start Services**
   ```bash
   docker-compose up -d
   ```

3. **Initialize Database**
   ```bash
   python setup_database.py --setup-db
   ```

4. **Start Backend**
   ```bash
   pip install -r requirements.txt
   python -m backend.main
   ```

5. **Start Frontend**
   ```bash
   cd frontend
   npm install
   npm start
   ```

### Manual Setup

1. **Database Setup**
   ```bash
   # Install PostgreSQL and create database
   createdb peerxchange
   
   # Run setup script
   python setup_database.py --setup-db --load-seed
   ```

2. **IPFS Setup**
   ```bash
   # Install IPFS
   # Start IPFS daemon
   ipfs daemon
   ```

3. **Backend Setup**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   pip install -r requirements.txt
   
   # Configure environment
   cp .env.example .env
   # Edit .env with your configuration
   
   # Start backend
   python -m backend.main
   ```

4. **Frontend Setup**
   ```bash
   cd frontend
   npm install
   npm start
   ```

## Usage

### Basic Workflow

1. **Register/Login**: Create account or login with existing credentials
2. **Search Peers**: Find other users by username
3. **Send Connection Request**: Request single or multi-sign contract
4. **Form Groups**: Accept requests to form DSU-based peer groups
5. **Share Files**: Upload files to IPFS and share CIDs via P2P
6. **Send Messages**: Real-time messaging through WebRTC channels
7. **View Audit Log**: Check blockchain logs for all activities

### API Endpoints

- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login
- `GET /api/users/search/<username>` - Search users
- `POST /api/connections/request` - Send connection request
- `POST /api/connections/accept` - Accept connection request
- `GET /api/groups/<peer_id>` - Get group members
- `POST /api/files/upload` - Upload file to IPFS
- `GET /api/blockchain/logs` - Get audit logs

## Development

### Project Structure

```
peerxchange/
├── backend/
│   ├── api/          # API endpoints
│   ├── services/     # Business logic
│   ├── utils/        # Utilities
│   └── main.py       # Application entry point
├── frontend/
│   └── src/
│       ├── components/  # React components
│       ├── services/    # API clients
│       └── utils/       # Frontend utilities
├── database/
│   ├── models.py        # SQLAlchemy models
│   ├── migrations.py    # Database migrations
│   └── seed_data.py     # Test data
├── tests/               # Test files
└── docker-compose.yml   # Docker services
```

### Running Tests

```bash
# Backend tests
pytest tests/

# Frontend tests
cd frontend
npm test
```

### Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## Security Considerations

- All passwords are hashed using bcrypt
- JWT tokens for secure authentication
- End-to-end encryption for P2P communications
- Input validation and sanitization
- SQL injection prevention with parameterized queries
- CORS protection for web interface

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue on GitHub
- Check the documentation in `/docs`
- Review the API documentation at `/api/docs` when server is running
"""
    
    readme_file = project_root / 'README.md'
    with open(readme_file, 'w') as f:
        f.write(readme_content)
    logger.info("Created README.md")

def main():
    """Main setup function"""
    parser = argparse.ArgumentParser(description='PeerXchange Database Setup')
    parser.add_argument('--drop', action='store_true', help='Drop existing database')
    parser.add_argument('--no-seed', action='store_true', help='Skip loading seed data')
    parser.add_argument('--setup-db', action='store_true', help='Setup database only')
    parser.add_argument('--full-setup', action='store_true', help='Full project setup')
    
    args = parser.parse_args()
    
    if args.full_setup:
        logger.info("Starting full project setup...")
        create_directory_structure()
        create_env_file()
        create_requirements_files()
        create_database_init_script()
        create_gitignore()
        create_readme()
        logger.info("Full project setup completed!")
        return
    
    if args.setup_db or not any(vars(args).values()):
        logger.info("Setting up database...")
        success = setup_database(
            drop_existing=args.drop,
            load_seed=not args.no_seed
        )
        
        if success:
            logger.info("Database setup completed successfully!")
            logger.info("You can now start the backend server")
        else:
            logger.error("Database setup failed!")
            sys.exit(1)

if __name__ == '__main__':
    main()

# Makefile for easy commands
MAKEFILE_CONTENT = """# PeerXchange Makefile

.PHONY: help setup clean test run-backend run-frontend docker-up docker-down

help:
	@echo "PeerXchange Development Commands"
	@echo "================================"
	@echo "setup          - Full project setup"
	@echo "setup-db       - Setup database only"
	@echo "clean          - Clean temporary files"
	@echo "test           - Run all tests"
	@echo "run-backend    - Start backend server"
	@echo "run-frontend   - Start frontend server"
	@echo "docker-up      - Start Docker services"
	@echo "docker-down    - Stop Docker services"

setup:
	python setup_database.py --full-setup
	python setup_database.py --setup-db

setup-db:
	python setup_database.py --setup-db

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -name "*.pyc" -delete
	rm -rf logs/*.log
	rm -rf temp/*

test:
	pytest tests/ -v
	cd frontend && npm test

run-backend:
	python -m backend.main

run-frontend:
	cd frontend && npm start

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

install-backend:
	pip install -r requirements.txt

install-frontend:
	cd frontend && npm install

dev: docker-up
	@echo "Starting development environment..."
	@echo "Backend will be available at http://localhost:8000"
	@echo "Frontend will be available at http://localhost:3000"
	@echo "IPFS will be available at http://localhost:5001"
"""