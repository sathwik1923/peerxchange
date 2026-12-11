# database/connection.py
from contextlib import contextmanager
from database.config import db_config
import logging

logger = logging.getLogger(__name__)

class DatabaseConnection:
    def __init__(self):
        self.engine = db_config.get_engine()
        self.SessionFactory = db_config.get_session_factory(self.engine)
        logger.info("DatabaseConnection initialized with engine")
    
    @contextmanager
    def get_session(self):
        """Get database session with automatic cleanup"""
        session = self.SessionFactory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def execute_query(self, query, params=None):
        """Execute raw SQL query"""
        with self.engine.connect() as conn:
            result = conn.execute(query, params or {})
            conn.commit()
            return result
    
    def test_connection(self):
        """Test database connection"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute("SELECT 1")
                return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False

# Initialize global database connection
db_connection = DatabaseConnection()

def get_db():
    """Dependency for FastAPI to get database session"""
    with db_connection.get_session() as session:
        yield session