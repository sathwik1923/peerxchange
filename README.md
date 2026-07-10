# PeerXchange - Decentralized P2P Communication Platform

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

0. make installtion in windows step : https://leangaurav.medium.com/how-to-setup-install-gnu-make-on-windows-324480f1da69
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
