
# database/connection.py
from contextlib import contextmanager
from database.config import db_config

class DatabaseConnection:
    def __init__(self):
        self.engine = db_config.get_engine()
        self.SessionFactory = db_config.get_session_factory(self.engine)
    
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

# Initialize global database connection
db_connection = DatabaseConnection()