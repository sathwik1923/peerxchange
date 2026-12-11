# database/config.py
import os
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import logging

# Database configuration
class DatabaseConfig:
    def __init__(self):
        self.DATABASE_URL = os.getenv(
            'DATABASE_URL', 
            'postgresql://peerxchange_user:peerxchange_pass@localhost:5432/peerxchange'
        )
        self.TEST_DATABASE_URL = os.getenv(
            'TEST_DATABASE_URL',
            'postgresql://peerxchange_user:peerxchange_pass@localhost:5432/peerxchange_test'
        )
        self.ECHO_SQL = os.getenv('ECHO_SQL', 'false').lower() == 'true'
        
    def get_engine(self, database_url=None):
        url = database_url or self.DATABASE_URL
        return create_engine(
            url,
            echo=self.ECHO_SQL,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_recycle=300
        )
    
    def get_session_factory(self, engine):
        return sessionmaker(bind=engine)

# Create global instances
db_config = DatabaseConfig()
Base = declarative_base()
