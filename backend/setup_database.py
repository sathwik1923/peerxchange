#!/usr/bin/env python3
"""
Database Setup Script for PeerXchange
This script initializes the database with all tables, functions, and seed data.
"""

import os
import sys
import argparse
import logging
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("database_setup")

def setup_database():
    """Set up the complete database"""
    try:
        # Import after adding to path
        from database.migrations import DatabaseMigrator
        from database.connection import db_connection
        
        logger.info("Starting database setup...")
        
        # Test connection first
        if not db_connection.test_connection():
            logger.error("Cannot connect to database. Please check your connection settings.")
            logger.error("Make sure PostgreSQL is running and DATABASE_URL is correct.")
            return False
        
        logger.info("Database connection successful")
        
        # Initialize migrator
        migrator = DatabaseMigrator()
        
        # Create all tables and functions
        migrator.create_database()
        logger.info("Database tables and functions created successfully")
        
        # Load seed data
        migrator.seed_data()
        logger.info("Seed data loaded successfully")
        
        logger.info("Database setup completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Database setup failed: {e}")
        logger.error("Please check your database configuration and try again.")
        return False

def drop_database():
    """Drop all database tables"""
    try:
        from database.migrations import DatabaseMigrator
        
        logger.info("Dropping database tables...")
        migrator = DatabaseMigrator()
        migrator.drop_database()
        logger.info("Database tables dropped successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to drop database: {e}")
        return False

def reset_database():
    """Reset database (drop and recreate)"""
    logger.info("Resetting database...")
    if drop_database() and setup_database():
        logger.info("Database reset completed successfully!")
        return True
    else:
        logger.error("Database reset failed")
        return False

def check_database():
    """Check database connection and status"""
    try:
        from database.connection import db_connection
        from sqlalchemy import text
        
        logger.info("Checking database connection...")
        
        if not db_connection.test_connection():
            logger.error("Database connection failed")
            return False
        
        # Check if tables exist
        with db_connection.engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """))
            tables = [row[0] for row in result]
            
            if tables:
                logger.info(f"Found {len(tables)} tables:")
                for table in tables:
                    logger.info(f"  - {table}")
            else:
                logger.info("No tables found in database")
        
        return True
        
    except Exception as e:
        logger.error(f"Database check failed: {e}")
        return False

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="PeerXchange Database Setup")
    parser.add_argument("--setup-db", action="store_true", help="Set up the database")
    parser.add_argument("--drop-db", action="store_true", help="Drop all database tables")
    parser.add_argument("--reset-db", action="store_true", help="Reset database (drop and recreate)")
    parser.add_argument("--check-db", action="store_true", help="Check database status")
    
    args = parser.parse_args()
    
    if args.setup_db:
        success = setup_database()
    elif args.drop_db:
        success = drop_database()
    elif args.reset_db:
        success = reset_database()
    elif args.check_db:
        success = check_database()
    else:
        parser.print_help()
        return
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()