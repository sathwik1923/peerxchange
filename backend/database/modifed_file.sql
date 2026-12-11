-- Database Schema Optimizations for File Management
-- These optimizations will improve query performance significantly

-- 1. Add missing indexes for better query performance
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_shared_with_gin 
ON files USING GIN (shared_with);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_public 
ON files (is_public) WHERE is_public = true;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_filename_search 
ON files USING GIN (to_tsvector('english', filename));

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_file_type 
ON files (file_type);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_file_size 
ON files (file_size);

-- 2. Add composite indexes for common query patterns
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_uploader_created 
ON files (uploaded_by, created_at DESC);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_public_created 
ON files (is_public, created_at DESC) WHERE is_public = true;

-- 3. Add file extension extraction for category filtering
-- Create a computed column for file extension
ALTER TABLE files ADD COLUMN IF NOT EXISTS file_extension VARCHAR(10) 
GENERATED ALWAYS AS (LOWER(SUBSTRING(filename FROM '\.([^.]+)$'))) STORED;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_extension 
ON files (file_extension);

-- 4. Add file category computed column for better performance
ALTER TABLE files ADD COLUMN IF NOT EXISTS file_category VARCHAR(20)
GENERATED ALWAYS AS (
    CASE 
        WHEN LOWER(SUBSTRING(filename FROM '\\.([^.]+)$')) = ANY (ARRAY['jpg','jpeg','png','gif','webp','svg']) THEN 'image'
        WHEN LOWER(SUBSTRING(filename FROM '\\.([^.]+)$')) = ANY (ARRAY['pdf','doc','docx','txt','md','rtf']) THEN 'document'
        WHEN LOWER(SUBSTRING(filename FROM '\\.([^.]+)$')) = ANY (ARRAY['mp4','avi','mov','wmv','flv','webm']) THEN 'video'
        WHEN LOWER(SUBSTRING(filename FROM '\\.([^.]+)$')) = ANY (ARRAY['mp3','wav','flac','aac','ogg']) THEN 'audio'
        WHEN LOWER(SUBSTRING(filename FROM '\\.([^.]+)$')) = ANY (ARRAY['zip','rar','7z','tar','gz']) THEN 'archive'
        WHEN LOWER(SUBSTRING(filename FROM '\\.([^.]+)$')) = ANY (ARRAY['py','js','html','css','json','xml','sql']) THEN 'code'
        ELSE 'other'
    END
) STORED;


CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_category 
ON files (file_category);

-- 5. Add file metadata JSONB column for extensibility
ALTER TABLE files ADD COLUMN IF NOT EXISTS metadata JSONB DEFAULT '{}';

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_metadata_gin 
ON files USING GIN (metadata);

-- 6. Create materialized view for file statistics (for better performance)
CREATE MATERIALIZED VIEW IF NOT EXISTS file_stats_by_user AS
SELECT 
    uploaded_by,
    file_category,
    COUNT(*) as file_count,
    SUM(file_size) as total_size,
    AVG(file_size) as avg_size,
    MIN(created_at) as first_upload,
    MAX(created_at) as last_upload
FROM files
GROUP BY uploaded_by, file_category;

CREATE UNIQUE INDEX IF NOT EXISTS idx_file_stats_user_category 
ON file_stats_by_user (uploaded_by, file_category);

-- 7. Add trigger to refresh materialized view
CREATE OR REPLACE FUNCTION refresh_file_stats()
RETURNS TRIGGER AS $
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY file_stats_by_user;
    RETURN NULL;
END;
$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trigger_refresh_file_stats ON files;
CREATE TRIGGER trigger_refresh_file_stats
    AFTER INSERT OR UPDATE OR DELETE ON files
    FOR EACH STATEMENT
    EXECUTE FUNCTION refresh_file_stats();

-- 8. Add partial indexes for common filters
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_active_public 
ON files (created_at DESC) 
WHERE is_public = true AND file_size > 0;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_files_recent 
ON files (created_at DESC) 
WHERE created_at > NOW() - INTERVAL '30 days';

-- 9. Add constraint to ensure file size is positive
ALTER TABLE files ADD CONSTRAINT IF NOT EXISTS chk_file_size_positive 
CHECK (file_size > 0);

-- 10. Add constraint to ensure filename is not empty
ALTER TABLE files ADD CONSTRAINT IF NOT EXISTS chk_filename_not_empty 
CHECK (LENGTH(TRIM(filename)) > 0);

-- 11. Create view for file sharing information
CREATE OR REPLACE VIEW file_sharing_info AS
SELECT 
    f.id,
    f.filename,
    f.uploaded_by,
    u.username as uploader_name,
    f.is_public,
    f.shared_with,
    CASE 
        WHEN f.is_public THEN 'public'
        WHEN f.shared_with IS NOT NULL AND jsonb_array_length(f.shared_with) > 0 THEN 'shared'
        ELSE 'private'
    END as sharing_status,
    COALESCE(jsonb_array_length(f.shared_with), 0) as shared_count,
    f.created_at
FROM files f
LEFT JOIN users u ON f.uploaded_by = u.peer_id;

-- 12. Create function for efficient file search with ranking
CREATE OR REPLACE FUNCTION search_files(
    user_peer_id TEXT,
    search_query TEXT,
    include_shared BOOLEAN DEFAULT true,
    category_filter TEXT DEFAULT NULL,
    result_limit INTEGER DEFAULT 20
)
RETURNS TABLE (
    file_id UUID,
    filename VARCHAR,
    ipfs_cid VARCHAR,
    file_size BIGINT,
    file_type VARCHAR,
    file_category VARCHAR,
    created_at TIMESTAMPTZ,
    uploaded_by VARCHAR,
    uploader_username VARCHAR,
    is_public BOOLEAN,
    is_own_file BOOLEAN,
    search_rank REAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        f.id,
        f.filename,
        f.ipfs_cid,
        f.file_size,
        f.file_type,
        f.file_category,
        f.created_at,
        f.uploaded_by,
        COALESCE(u.username, 'Unknown') AS uploader_username,
        f.is_public,
        (f.uploaded_by = user_peer_id) AS is_own_file,
        ts_rank(to_tsvector('english', f.filename), plainto_tsquery('english', search_query)) AS search_rank
    FROM files f
    LEFT JOIN users u ON f.uploaded_by = u.peer_id
    WHERE
        ts_rank(to_tsvector('english', f.filename), plainto_tsquery('english', search_query)) > 0
        AND (
            include_shared = true AND (
                f.uploaded_by = user_peer_id OR 
                f.shared_with ? user_peer_id OR 
                f.is_public = true
            )
            OR include_shared = false AND f.uploaded_by = user_peer_id
        )
        AND (
            category_filter IS NULL OR f.file_category = category_filter
        )
    ORDER BY search_rank DESC, f.created_at DESC
    LIMIT result_limit;
END;
$$ LANGUAGE plpgsql;


-- 13. Create function to get user file statistics efficiently
CREATE OR REPLACE FUNCTION get_user_file_stats(user_peer_id TEXT)
RETURNS TABLE (
    category VARCHAR,
    file_count BIGINT,
    total_size BIGINT,
    avg_size BIGINT,
    latest_upload TIMESTAMPTZ
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        f.file_category,
        COUNT(*) AS file_count,
        COALESCE(SUM(f.file_size), 0) AS total_size,
        COALESCE(AVG(f.file_size)::BIGINT, 0) AS avg_size,
        MAX(f.created_at) AS latest_upload
    FROM files f
    WHERE f.uploaded_by = user_peer_id
    GROUP BY f.file_category
    ORDER BY file_count DESC;
END;
$$ LANGUAGE plpgsql;


-- 14. Add cleanup function for old files (optional)
CREATE OR REPLACE FUNCTION cleanup_old_files(days_old INTEGER DEFAULT 365)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    -- Count files older than given days, private, and not shared
    SELECT COUNT(*) INTO deleted_count
    FROM files
    WHERE created_at < NOW() - INTERVAL '1 day' * days_old
      AND is_public = false
      AND (shared_with IS NULL OR jsonb_array_length(shared_with) = 0);

    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- 15. Performance monitoring views
CREATE OR REPLACE VIEW file_performance_metrics AS
SELECT 
    'total_files' as metric,
    COUNT(*)::TEXT as value,
    'Number of files in system' as description
FROM files
UNION ALL
SELECT 
    'total_storage',
    pg_size_pretty(SUM(file_size)::BIGINT)::TEXT,
    'Total storage used'
FROM files
UNION ALL
SELECT 
    'avg_file_size',
    pg_size_pretty(AVG(file_size)::BIGINT)::TEXT,
    'Average file size'
FROM files
UNION ALL
SELECT 
    'public_files',
    COUNT(*)::TEXT,
    'Number of public files'
FROM files WHERE is_public = true
UNION ALL
SELECT 
    'shared_files',
    COUNT(*)::TEXT,
    'Number of shared files'
FROM files WHERE shared_with IS NOT NULL AND jsonb_array_length(shared_with) > 0;

-- 16. Index maintenance recommendations
-- Run these periodically to maintain performance
-- REINDEX INDEX CONCURRENTLY idx_files_filename_search;
-- ANALYZE files;
-- REFRESH MATERIALIZED VIEW CONCURRENTLY file_stats_by_user;

-- 17. Sample queries to test performance

-- Test query 1: Get user files with pagination
-- SELECT * FROM files 
-- WHERE uploaded_by = 'user_peer_id' 
-- ORDER BY created_at DESC 
-- LIMIT 20 OFFSET 0;

-- Test query 2: Search files
-- SELECT * FROM search_files('user_peer_id', 'document', true, 'document', 10);

-- Test query 3: Get file statistics
-- SELECT * FROM get_user_file_stats('user_peer_id');

-- Test query 4: Get shared files
-- SELECT * FROM files 
-- WHERE (shared_with ? 'user_peer_id' OR is_public = true) 
-- AND uploaded_by != 'user_peer_id' 
-- ORDER BY created_at DESC;

COMMENT ON TABLE files IS 'Optimized file storage table with computed columns and indexes';
COMMENT ON COLUMN files.file_category IS 'Auto-computed file category based on extension';
COMMENT ON COLUMN files.file_extension IS 'Auto-extracted file extension for efficient filtering';
COMMENT ON COLUMN files.metadata IS 'Extensible JSON metadata for future features';
COMMENT ON MATERIALIZED VIEW file_stats_by_user IS 'Pre-computed file statistics for performance';
COMMENT ON FUNCTION search_files IS 'Full-text search function with ranking';
COMMENT ON FUNCTION get_user_file_stats IS 'Efficient user statistics computation';