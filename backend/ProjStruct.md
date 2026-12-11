# PeerXchange Backend - Complete Architecture

## 🏗️ Project Structure

```
backend/
├── main.py                    # FastAPI application entry point
├── requirements.txt           # Python dependencies
├── config/
│   └── settings.py           # Application configuration
├── api/                      # API endpoint modules
│   ├── __init__.py
│   ├── auth.py              # Authentication endpoints
│   ├── users.py             # User management
│   ├── connections.py       # Connection requests
│   ├── groups.py            # Group management
│   ├── files.py             # File upload/download
│   ├── messages.py          # Messaging system
│   ├── blockchain.py        # Blockchain logging
│   ├── merkle.py            # Merkle tree operations
│   └── websocket.py         # WebSocket management
├── services/                # Business logic services
│   ├── auth_service.py      # Authentication service
│   ├── blockchain_service.py # Blockchain operations
│   ├── dsu_service.py       # Disjoint Set Union
│   ├── file_service.py      # File management
│   └── websocket_service.py # WebSocket management
├── utils/                   # Utility modules
│   ├── merkle_tree.py       # Merkle tree implementation
│   └── security.py         # Security utilities
├── database/                # Database configuration
│   ├── connection.py        # Database connection
│   ├── models.py           # SQLAlchemy models
│   └── migrations.py       # Database migrations
└── logs/                   # Application logs
```

## 🚀 Getting Started

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables

Create a `.env` file:

```env
DATABASE_URL=postgresql://peerxchange_user:peerxchange_pass@localhost:5432/peerxchange
SECRET_KEY=your-secret-key-change-this-in-production
JWT_SECRET_KEY=your-jwt-secret-key-change-this-in-production
DEBUG=true
IPFS_HOST=localhost
IPFS_PORT=5001
```

### 3. Run the Application

```bash
python main.py
```

The server will start at `http://localhost:8000`

## 📚 API Documentation

### Authentication Endpoints (`/api/auth`)

- `POST /register` - User registration
- `POST /login` - User login
- `POST /logout` - User logout
- `GET /verify` - Verify JWT token
- `POST /refresh` - Refresh JWT token

### User Management (`/api/users`)

- `GET /me` - Get current user info
- `GET /profile` - Get detailed user profile
- `GET /search` - Search users by username
- `GET /by-peer-id/{peer_id}` - Get user by peer ID
- `PUT /update-status` - Update user status
- `GET /online` - Get online users
- `GET /activity-stats` - Get user activity statistics

### Connection Management (`/api/connections`)

- `POST /request` - Send connection request
- `POST /respond` - Accept/reject connection request
- `GET /pending` - Get pending requests
- `GET /history` - Get connection history
- `DELETE /cancel/{request_id}` - Cancel connection request

### Group Management (`/api/groups`)

- `GET /my/members` - Get current user's group members
- `GET /stats` - Get group statistics
- `GET /members/{peer_id}` - Get group members by peer
- `GET /activity` - Get group activity
- `GET /merkle-tree` - Get group Merkle tree
- `GET /online-members` - Get online group members
- `POST /broadcast-message` - Broadcast to group
- `GET /connection-graph` - Get connection graph
- `GET /leader-info` - Get group leader info

### File Management (`/api/files`)

- `POST /upload` - Upload file to IPFS
- `GET /{file_id}/info` - Get file information
- `GET /{file_id}/download` - Download file
- `GET /my/list` - List user's files
- `GET /shared/list` - List shared files
- `POST /share` - Share file with users
- `DELETE /{file_id}` - Delete file
- `GET /categories` - Get file categories
- `GET /stats` - Get file statistics

### Messaging (`/api/messages`)

- `POST /send` - Send message
- `GET /history/{peer_id}` - Get message history
- `GET /group-history` - Get group message history
- `GET /conversations` - Get conversation list
- `GET /stats` - Get message statistics
- `DELETE /{message_id}` - Delete message

### Blockchain (`/api/blockchain`)

- `POST /log` - Log blockchain event
- `GET /logs` - Get blockchain logs
- `GET /verify` - Verify blockchain integrity
- `GET /stats` - Get blockchain statistics
- `GET /group-activity` - Get group blockchain activity
- `GET /export` - Export blockchain data
- `GET /search` - Search blockchain events
- `GET /actions` - Get available actions

### Merkle Tree (`/api/merkle`)

- `GET /proof/{peer_id}` - Get Merkle proof
- `POST /verify` - Verify Merkle proof
- `GET /tree` - Get group Merkle tree
- `GET /tree/structure` - Get detailed tree structure
- `POST /batch-verify` - Batch verify proofs
- `GET /validate-tree` - Validate tree integrity
- `GET /proof-size/{peer_id}` - Get proof size

### WebSocket (`/ws`)

- `WebSocket /ws/{peer_id}` - Real-time communication
- `GET /ws/status` - Get WebSocket status
- `POST /ws/broadcast` - Broadcast message
- `GET /ws/channels` - Get active channels
- `POST /ws/channel/{channel}/message` - Send channel message
- `DELETE /ws/disconnect/{peer_id}` - Force disconnect
- `GET /ws/peer/{peer_id}/status` - Get peer status

## 🔧 Core Services

### AuthService

- JWT token generation and validation
- Password hashing and verification
- User authentication and session management
- Peer ID generation

### BlockchainService

- Immutable event logging
- Chain integrity verification
- Group activity tracking
- Event search and export

### DSUService

- Disjoint Set Union operations
- Group membership management
- Union by rank optimization
- Path compression

### FileService

- IPFS integration
- File upload/download
- Permission management
- File sharing and metadata

### WebSocketService

- Real-time communication
- Connection management
- Channel subscriptions
- Message broadcasting

## 🛡️ Security Features

- JWT-based authentication
- Password hashing with bcrypt
- Input validation and sanitization
- Rate limiting
- CORS protection
- SQL injection prevention
- XSS protection

## 🔍 Key Features

### Blockchain Logging

Every action is logged in an immutable blockchain for audit trails:

- User registration/login
- Connection requests and responses
- File uploads and downloads
- Message sending
- Group operations

### Merkle Tree Membership

Groups use Merkle trees for efficient membership proofs:

- O(log n) proof size
- Cryptographic verification
- Tamper detection
- Efficient batch verification

### DSU Group Management

Disjoint Set Union for optimal group operations:

- Union by rank
- Path compression
- O(α(n)) amortized time
- Automatic leader selection

### Real-time Communication

WebSocket-based real-time features:

- Instant messaging
- Connection notifications
- Typing indicators
- Online status
- WebRTC signaling

## 📊 Database Schema

### Core Tables

- `users` - User accounts and credentials
- `dsu_state` - Disjoint Set Union state
- `connection_requests` - Connection requests
- `messages` - Message metadata
- `files` - File information and IPFS CIDs
- `blockchain_logs` - Immutable event log

### Indexes

- User peer_id and username
- Message sender/receiver
- File uploader and CID
- Blockchain peer_id and timestamp
- DSU parent and rank

## 🚦 Error Handling

- Comprehensive HTTP status codes
- Detailed error messages
- Request validation
- Database transaction rollback
- Logging and monitoring
- Graceful degradation

## 📈 Performance Optimizations

- Database connection pooling
- Query optimization with indexes
- Pagination for large datasets
- Caching for frequently accessed data
- Efficient WebSocket management
- Background task processing

## 🔄 Development Workflow

1. **Database Setup** - Run migrations and seed data
2. **Service Development** - Implement business logic
3. **API Development** - Create REST endpoints
4. **WebSocket Integration** - Add real-time features
5. **Security Hardening** - Add authentication and validation
6. **Testing** - Unit and integration tests
7. **Deployment** - Container and orchestration setup

## 🧪 Testing

- Unit tests for services and utilities
- Integration tests for API endpoints
- WebSocket connection testing
- Database transaction testing
- Blockchain integrity verification
- Merkle tree proof validation

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test module
pytest tests/test_auth_service.py
```

## 🐳 Docker Setup

### Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "main.py"]
```

### Docker Compose

```yaml
version: "3.8"
services:
  backend:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/peerxchange
      - IPFS_HOST=ipfs
    depends_on:
      - db
      - ipfs

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=peerxchange
      - POSTGRES_USER=peerxchange_user
      - POSTGRES_PASSWORD=peerxchange_pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

  ipfs:
    image: ipfs/go-ipfs:latest
    ports:
      - "5001:5001"
    volumes:
      - ipfs_data:/data/ipfs

volumes:
  postgres_data:
  ipfs_data:
```

## 🔐 Environment Configuration

### Development (.env.development)

```env
DEBUG=true
DATABASE_URL=postgresql://peerxchange_user:peerxchange_pass@localhost:5432/peerxchange
DATABASE_ECHO=true
LOG_LEVEL=DEBUG
CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]
```

### Production (.env.production)

```env
DEBUG=false
DATABASE_URL=postgresql://user:pass@prod-db:5432/peerxchange
DATABASE_ECHO=false
LOG_LEVEL=WARNING
SECRET_KEY=complex-production-key
JWT_SECRET_KEY=complex-jwt-production-key
CORS_ORIGINS=["https://peerxchange.com"]
```

## 📝 Configuration Options

### Application Settings

- `APP_NAME` - Application name
- `DEBUG` - Debug mode toggle
- `HOST` - Server host
- `PORT` - Server port

### Database Settings

- `DATABASE_URL` - PostgreSQL connection string
- `DATABASE_ECHO` - SQL query logging
- `DATABASE_POOL_SIZE` - Connection pool size
- `DATABASE_MAX_OVERFLOW` - Max overflow connections

### Security Settings

- `SECRET_KEY` - Application secret key
- `JWT_SECRET_KEY` - JWT signing key
- `JWT_ALGORITHM` - JWT algorithm (HS256)
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` - Token expiry

### IPFS Settings

- `IPFS_ENABLED` - Enable IPFS integration
- `IPFS_HOST` - IPFS node host
- `IPFS_PORT` - IPFS API port
- `IPFS_TIMEOUT` - Request timeout

### File Upload Settings

- `MAX_FILE_SIZE` - Maximum file size (bytes)
- `UPLOAD_DIR` - Upload directory
- `TEMP_DIR` - Temporary files directory

## 🔄 API Response Formats

### Success Response

```json
{
  "status": "success",
  "data": {...},
  "message": "Operation completed successfully",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### Error Response

```json
{
  "status": "error",
  "error": "ERROR_CODE",
  "message": "Human readable error message",
  "details": {...},
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### Paginated Response

```json
{
  "status": "success",
  "data": [...],
  "pagination": {
    "total": 100,
    "page": 1,
    "per_page": 20,
    "pages": 5,
    "has_next": true,
    "has_prev": false
  }
}
```

## 📊 Monitoring & Logging

### Application Logs

- Request/response logging
- Error tracking and stack traces
- Performance metrics
- Security events

### Health Checks

- Database connectivity
- IPFS node status
- WebSocket server status
- Service dependencies

### Metrics Collection

- API endpoint usage
- Response times
- Error rates
- Active connections
- Resource utilization

## 🔧 Maintenance Tasks

### Database Maintenance

```bash
# Create database backup
pg_dump peerxchange > backup_$(date +%Y%m%d).sql

# Run migrations
python database/migrations.py

# Optimize database
VACUUM ANALYZE;
```

### Log Rotation

```bash
# Rotate application logs
logrotate /etc/logrotate.d/peerxchange

# Clean old log files
find logs/ -name "*.log" -mtime +30 -delete
```

### IPFS Maintenance

```bash
# Garbage collection
ipfs repo gc

# Pin important files
ipfs pin add QmHash

# Check node status
ipfs swarm peers
```

## 🚀 Deployment Guide

### 1. Server Requirements

- Python 3.11+
- PostgreSQL 15+
- IPFS node
- Redis (optional, for caching)
- Nginx (reverse proxy)

### 2. Installation Steps

```bash
# Clone repository
git clone https://github.com/your-org/peerxchange-backend.git
cd peerxchange-backend

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.production .env
# Edit .env with production values

# Run database migrations
python database/migrations.py

# Start application
python main.py
```

### 3. Nginx Configuration

```nginx
server {
    listen 80;
    server_name api.peerxchange.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /ws/ {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### 4. Systemd Service

```ini
[Unit]
Description=PeerXchange Backend
After=network.target

[Service]
Type=simple
User=peerxchange
WorkingDirectory=/opt/peerxchange
Environment=PATH=/opt/peerxchange/venv/bin
ExecStart=/opt/peerxchange/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

## 🔍 Troubleshooting

### Common Issues

#### Database Connection Failed

```bash
# Check PostgreSQL status
systemctl status postgresql

# Test connection
psql -h localhost -U peerxchange_user -d peerxchange

# Check logs
tail -f /var/log/postgresql/postgresql-15-main.log
```

#### IPFS Node Unreachable

```bash
# Start IPFS daemon
ipfs daemon

# Check API endpoint
curl http://localhost:5001/api/v0/version

# Restart IPFS service
systemctl restart ipfs
```

#### WebSocket Connection Issues

```bash
# Check port availability
netstat -tulpn | grep :8000

# Test WebSocket connection
wscat -c ws://localhost:8000/ws/test-peer-id

# Check firewall rules
ufw status
```

#### High Memory Usage

```bash
# Monitor memory usage
htop

# Check database connections
SELECT count(*) FROM pg_stat_activity;

# Restart application
systemctl restart peerxchange
```

## 📚 Additional Resources

### Documentation

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [IPFS Documentation](https://docs.ipfs.io/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)

### Development Tools

- [Postman Collection](./docs/postman_collection.json)
- [API Schema](./docs/openapi.json)
- [Database ERD](./docs/database_schema.png)
- [Architecture Diagram](./docs/architecture.png)

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

### License

MIT License - see [LICENSE](./LICENSE) file for details.

---

**Ready to run!** This modular architecture ensures scalability, maintainability, and follows best practices for production deployment.
