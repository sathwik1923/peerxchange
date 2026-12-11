# database/migrations.py
import logging
from sqlalchemy import text
from database.config import db_config, Base
from database.models import *

logger = logging.getLogger(__name__)

class DatabaseMigrator:
    def __init__(self, database_url=None):
        self.engine = db_config.get_engine(database_url)
        
    def create_database(self):
        """Create all tables and indexes"""
        try:
            logger.info("Creating database tables...")
            Base.metadata.create_all(self.engine)
            logger.info("Database tables created successfully")
            
            # Execute custom SQL for functions, triggers, views
            self._execute_custom_sql()
            
        except Exception as e:
            logger.error(f"Error creating database: {e}")
            raise
    
    def drop_database(self):
        """Drop all tables"""
        try:
            logger.info("Dropping database tables...")
            Base.metadata.drop_all(self.engine)
            logger.info("Database tables dropped successfully")
        except Exception as e:
            logger.error(f"Error dropping database: {e}")
            raise
    
    def _execute_custom_sql(self):
        """Execute custom SQL functions, triggers, and views"""
        # Execute each SQL statement separately to avoid parsing issues
        sql_statements = [
            # Update trigger function
            """
            CREATE OR REPLACE FUNCTION update_updated_at_column()
            RETURNS TRIGGER AS $$
            BEGIN
                NEW.updated_at = CURRENT_TIMESTAMP;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
            """,
            
            # DSU initialization function
            """
            CREATE OR REPLACE FUNCTION initialize_dsu(p_peer_id VARCHAR(64))
            RETURNS VOID AS $$
            BEGIN
                INSERT INTO dsu_state (peer_id, parent_id, rank, size, group_leader)
                VALUES (p_peer_id, p_peer_id, 0, 1, p_peer_id)
                ON CONFLICT (peer_id) DO NOTHING;
            END;
            $$ LANGUAGE plpgsql;
            """,
            
            # DSU find function with path compression
            """
            CREATE OR REPLACE FUNCTION dsu_find(p_peer_id VARCHAR(64))
            RETURNS VARCHAR(64) AS $$
            DECLARE
                current_peer VARCHAR(64);
                parent_peer VARCHAR(64);
                root_peer VARCHAR(64);
            BEGIN
                current_peer := p_peer_id;
                
                -- Find root
                LOOP
                    SELECT parent_id INTO parent_peer FROM dsu_state WHERE peer_id = current_peer;
                    IF parent_peer IS NULL OR parent_peer = current_peer THEN
                        root_peer := current_peer;
                        EXIT;
                    END IF;
                    current_peer := parent_peer;
                END LOOP;
                
                -- Path compression
                current_peer := p_peer_id;
                WHILE current_peer != root_peer LOOP
                    SELECT parent_id INTO parent_peer FROM dsu_state WHERE peer_id = current_peer;
                    UPDATE dsu_state SET parent_id = root_peer WHERE peer_id = current_peer;
                    current_peer := parent_peer;
                END LOOP;
                
                RETURN root_peer;
            END;
            $$ LANGUAGE plpgsql;
            """,
            
            # DSU union function
            """
            CREATE OR REPLACE FUNCTION dsu_union(p_peer1 VARCHAR(64), p_peer2 VARCHAR(64))
            RETURNS VOID AS $$
            DECLARE
                root1 VARCHAR(64);
                root2 VARCHAR(64);
                rank1 INTEGER;
                rank2 INTEGER;
                size1 INTEGER;
                size2 INTEGER;
            BEGIN
                root1 := dsu_find(p_peer1);
                root2 := dsu_find(p_peer2);
                
                IF root1 = root2 THEN
                    RETURN; -- Already in same set
                END IF;
                
                SELECT rank, size INTO rank1, size1 FROM dsu_state WHERE peer_id = root1;
                SELECT rank, size INTO rank2, size2 FROM dsu_state WHERE peer_id = root2;
                
                -- Union by rank
                IF rank1 < rank2 THEN
                    UPDATE dsu_state SET parent_id = root2, group_leader = root2 WHERE peer_id = root1;
                    UPDATE dsu_state SET size = size1 + size2, group_leader = root2 WHERE peer_id = root2;
                    UPDATE dsu_state SET group_leader = root2 WHERE dsu_find(peer_id) = root2;
                ELSIF rank1 > rank2 THEN
                    UPDATE dsu_state SET parent_id = root1, group_leader = root1 WHERE peer_id = root2;
                    UPDATE dsu_state SET size = size1 + size2, group_leader = root1 WHERE peer_id = root1;
                    UPDATE dsu_state SET group_leader = root1 WHERE dsu_find(peer_id) = root1;
                ELSE
                    UPDATE dsu_state SET parent_id = root2, group_leader = root2 WHERE peer_id = root1;
                    UPDATE dsu_state SET rank = rank2 + 1, size = size1 + size2, group_leader = root2 WHERE peer_id = root2;
                    UPDATE dsu_state SET group_leader = root2 WHERE dsu_find(peer_id) = root2;
                END IF;
            END;
            $$ LANGUAGE plpgsql;
            """,
            
            # Create views
            """
            CREATE OR REPLACE VIEW active_users AS
            SELECT id, username, email, peer_id, last_seen, created_at
            FROM users 
            WHERE is_active = true;
            """,
            
            """
            CREATE OR REPLACE VIEW group_details AS
            SELECT 
                g.id as group_id,
                g.group_id as group_identifier,
                g.leader_id,
                u_leader.username as leader_username,
                g.group_size,
                g.merkle_root,
                gm.peer_id as member_peer_id,
                u_member.username as member_username,
                gm.role,
                gm.joined_at
            FROM groups g
            JOIN group_members gm ON g.id = gm.group_id
            JOIN users u_leader ON g.leader_id = u_leader.peer_id
            JOIN users u_member ON gm.peer_id = u_member.peer_id
            WHERE g.is_active = true;
            """,
            
            """
            CREATE OR REPLACE VIEW recent_blockchain_activity AS
            SELECT 
                bl.id,
                bl.block_index,
                u.username,
                bl.peer_id,
                bl.action,
                bl.details,
                bl.timestamp
            FROM blockchain_logs bl
            JOIN users u ON bl.peer_id = u.peer_id
            ORDER BY bl.timestamp DESC;
            """
        ]
        
        logger.info("Executing custom SQL functions and views...")
        
        with self.engine.connect() as conn:
            # Use autocommit mode for DDL statements
            trans = conn.begin()
            try:
                for i, statement in enumerate(sql_statements):
                    if statement.strip():
                        logger.info(f"Executing SQL statement {i+1}/{len(sql_statements)}")
                        conn.execute(text(statement))
                trans.commit()
                logger.info("Custom SQL functions and views created successfully")
            except Exception as e:
                trans.rollback()
                logger.error(f"Error executing custom SQL: {e}")
                raise
    
    def seed_data(self):
        """Load seed data for testing"""
        from database.seed_data import load_seed_data
        load_seed_data(self.engine)