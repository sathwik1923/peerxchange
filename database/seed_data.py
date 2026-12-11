# database/seed_data.py
import hashlib
import bcrypt
from sqlalchemy.orm import sessionmaker
from database.models import *
import json

def generate_peer_id(username, email):
    """Generate peer ID from username and email"""
    return hashlib.sha256(f"{username}{email}".encode()).hexdigest()

def hash_password(password):
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def load_seed_data(engine):
    """Load seed data into database"""
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # Create test users
        users_data = [
            {'username': 'alice', 'email': 'alice@example.com', 'password': 'password123'},
            {'username': 'bob', 'email': 'bob@example.com', 'password': 'password123'},
            {'username': 'charlie', 'email': 'charlie@example.com', 'password': 'password123'},
            {'username': 'diana', 'email': 'diana@example.com', 'password': 'password123'},
            {'username': 'eve', 'email': 'eve@example.com', 'password': 'password123'},
        ]
        
        users = []
        for user_data in users_data:
            user = User(
                username=user_data['username'],
                email=user_data['email'],
                password_hash=hash_password(user_data['password']),
                peer_id=generate_peer_id(user_data['username'], user_data['email'])
            )
            session.add(user)
            users.append(user)
        
        session.commit()
        
        # Initialize DSU state for each user
        for user in users:
            dsu_state = DSUState(
                peer_id=user.peer_id,
                parent_id=user.peer_id,
                rank=0,
                size=1,
                group_leader=user.peer_id
            )
            session.add(dsu_state)
        
        session.commit()
        
        # Create connection requests
        alice = session.query(User).filter_by(username='alice').first()
        bob = session.query(User).filter_by(username='bob').first()
        charlie = session.query(User).filter_by(username='charlie').first()
        
        conn_req = ConnectionRequest(
            sender_id=alice.id,
            receiver_id=bob.id,
            status='accepted',
            connection_type='single',
            message='Hi Bob, let\'s connect!'
        )
        session.add(conn_req)
        
        # Create some blockchain logs
        blockchain_logs = [
            BlockchainLog(
                block_index=0,
                peer_id=alice.peer_id,
                action='USER_REGISTERED',
                details={'username': 'alice', 'email': 'alice@example.com'},
                prev_hash='0' * 64,
                hash=hashlib.sha256(f"0{alice.peer_id}".encode()).hexdigest()
            ),
            BlockchainLog(
                block_index=0,
                peer_id=bob.peer_id,
                action='USER_REGISTERED',
                details={'username': 'bob', 'email': 'bob@example.com'},
                prev_hash='0' * 64,
                hash=hashlib.sha256(f"0{bob.peer_id}".encode()).hexdigest()
            )
        ]
        
        for log in blockchain_logs:
            session.add(log)
        
        session.commit()
        print("Seed data loaded successfully!")
        
    except Exception as e:
        session.rollback()
        print(f"Error loading seed data: {e}")
        raise
    finally:
        session.close()
