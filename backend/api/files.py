# ===========================
# api/files.py - Clean IPFS-Integrated File API
# ===========================

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
from typing import List, Optional
import logging
import json
import os

# Database
from database.connection import get_db

# Services
from services.auth_service import get_current_user
from services.file_service import FileService

# Models
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter()

# IPFS Configuration
IPFS_CONFIG = {
    'host': os.getenv('IPFS_HOST', 'localhost'),
    'port': int(os.getenv('IPFS_PORT', 5001)),
    'protocol': os.getenv('IPFS_PROTOCOL', 'http')
}

# Initialize file service with IPFS client
def get_file_service(db: Session = Depends(get_db)):
    """Initialize FileService with IPFS client"""
    return FileService(db, ipfs_client=None, ipfs_config=IPFS_CONFIG)

# ===========================
# PYDANTIC MODELS
# ===========================

class FileShareRequest(BaseModel):
    file_id: str
    target_peer_ids: List[str]

class IPFSStatusResponse(BaseModel):
    connected: bool
    node_info: Optional[dict]
    peers: int
    repo_stats: Optional[dict]
    error: Optional[str]

# ===========================
# CORE FILE ENDPOINTS
# ===========================

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    shared_with: Optional[str] = Form(None),
    is_public: bool = Form(False),
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Upload a file to IPFS and store metadata"""
    try:
        # Validate file size before reading
        if file.size and file.size > 100 * 1024 * 1024:  # 100MB
            raise HTTPException(
                status_code=413, 
                detail="File too large. Maximum size: 100MB"
            )
        
        # Read file content
        file_content = await file.read()
        
        # Parse shared_with list
        shared_with_list = []
        if shared_with:
            try:
                shared_with_list = json.loads(shared_with)
                if not isinstance(shared_with_list, list):
                    shared_with_list = [shared_with]
            except json.JSONDecodeError:
                shared_with_list = [shared_with] if shared_with else []
        
        # Upload file to IPFS
        result = await file_service.upload_file(
            file_content=file_content,
            filename=file.filename,
            uploader_peer_id=current_user["peer_id"],
            shared_with=shared_with_list,
            is_public=is_public
        )
        
        logger.info(f"File uploaded to IPFS: {file.filename} -> {result['ipfs_cid']} by {current_user['username']}")
        
        return {
            "success": True,
            "message": "File uploaded successfully to IPFS",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File upload failed"
        )

@router.get("/{file_id}/download")
async def download_file(
    file_id: str,
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Download file content from IPFS"""
    try:
        file_content, filename, file_type = await file_service.download_file(
            file_id, current_user["peer_id"]
        )
        
        return Response(
            content=file_content,
            media_type=file_type,
            headers={
                "Content-Disposition": f"attachment; filename=\"{filename}\"",
                "Content-Length": str(len(file_content)),
                "X-IPFS-Download": "true"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File download failed for {file_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File download failed"
        )

@router.get("/{file_id}/info")
async def get_file_info(
    file_id: str,
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Get file information with IPFS details"""
    try:
        file_info = file_service.get_file_info(file_id, current_user["peer_id"])
        return {
            "success": True,
            "data": file_info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get file info for {file_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get file information"
        )

@router.get("/my/list")
async def list_my_files(
    category: Optional[str] = Query(None, description="Filter by file category"),
    limit: int = Query(50, ge=1, le=100, description="Number of files per page"),
    offset: int = Query(0, ge=0, description="Number of files to skip"),
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """List files uploaded by current user with pagination"""
    try:
        result = file_service.list_user_files(
            current_user["peer_id"], 
            category=category,
            limit=limit,
            offset=offset
        )
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Failed to list user files: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list files"
        )

@router.get("/shared/list")
async def list_shared_files(
    limit: int = Query(50, ge=1, le=100, description="Number of files per page"),
    offset: int = Query(0, ge=0, description="Number of files to skip"),
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """List files shared with current user"""
    try:
        result = file_service.list_shared_files(
            current_user["peer_id"],
            limit=limit,
            offset=offset
        )
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Failed to list shared files: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list shared files"
        )

@router.post("/share")
async def share_file(
    share_request: FileShareRequest,
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Share file with additional users"""
    try:
        # Validate target peer IDs
        if not share_request.target_peer_ids:
            raise HTTPException(
                status_code=400,
                detail="At least one target peer ID is required"
            )
        
        success = file_service.share_file(
            share_request.file_id,
            current_user["peer_id"],
            share_request.target_peer_ids
        )
        
        if success:
            return {
                "success": True,
                "message": "File shared successfully",
                "data": {
                    "file_id": share_request.file_id,
                    "shared_with": share_request.target_peer_ids,
                    "shared_by": current_user["username"]
                }
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to share file"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to share file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to share file"
        )

@router.delete("/{file_id}")
async def delete_file(
    file_id: str,
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Delete file"""
    try:
        success = file_service.delete_file(file_id, current_user["peer_id"])
        
        if success:
            return {
                "success": True,
                "message": "File deleted successfully",
                "data": {
                    "file_id": file_id,
                    "deleted_by": current_user["username"]
                }
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to delete file"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete file {file_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete file"
        )

# ===========================
# IPFS-SPECIFIC ENDPOINTS
# ===========================

@router.get("/ipfs/status")
async def get_ipfs_status(
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Get IPFS node status and connectivity information"""
    try:
        status = file_service.get_ipfs_status()
        
        return {
            "success": True,
            "data": status
        }
        
    except Exception as e:
        logger.error(f"Failed to get IPFS status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get IPFS status"
        )

@router.post("/{file_id}/pin")
async def pin_file(
    file_id: str,
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Pin file to IPFS to prevent garbage collection"""
    try:
        success = file_service.pin_file(file_id, current_user["peer_id"])
        
        if success:
            return {
                "success": True,
                "message": "File pinned to IPFS successfully",
                "data": {
                    "file_id": file_id,
                    "pinned": True
                }
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to pin file to IPFS"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to pin file {file_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to pin file"
        )

@router.post("/{file_id}/unpin")
async def unpin_file(
    file_id: str,
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Unpin file from IPFS to allow garbage collection"""
    try:
        success = file_service.unpin_file(file_id, current_user["peer_id"])
        
        if success:
            return {
                "success": True,
                "message": "File unpinned from IPFS successfully",
                "data": {
                    "file_id": file_id,
                    "pinned": False
                }
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to unpin file from IPFS"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to unpin file {file_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to unpin file"
        )

@router.get("/{file_id}/ipfs-info")
async def get_file_ipfs_info(
    file_id: str,
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Get IPFS-specific information about a file"""
    try:
        file_info = file_service.get_file_info(file_id, current_user["peer_id"])
        
        # Add IPFS gateway URLs
        ipfs_cid = file_info.get("ipfs_cid")
        if ipfs_cid:
            gateway_urls = [
                f"https://ipfs.io/ipfs/{ipfs_cid}",
                f"https://gateway.pinata.cloud/ipfs/{ipfs_cid}",
                f"https://cloudflare-ipfs.com/ipfs/{ipfs_cid}",
                f"http://localhost:8080/ipfs/{ipfs_cid}"  # Local gateway
            ]
            
            file_info["ipfs_gateways"] = gateway_urls
            file_info["ipfs_explorer_url"] = f"https://explore.ipld.io/#/explore/{ipfs_cid}"
        
        return {
            "success": True,
            "data": file_info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get IPFS info for file {file_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get file IPFS information"
        )

# ===========================
# UTILITY ENDPOINTS
# ===========================

@router.get("/search")
async def search_files(
    query: str = Query(..., min_length=1, description="Search query"),
    category: Optional[str] = Query(None, description="Filter by category"),
    include_shared: bool = Query(True, description="Include shared files in search"),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search files by filename"""
    try:
        from sqlalchemy import text
        
        # Base search query
        base_where = """
            (uploaded_by = :peer_id OR 
             (shared_with ? :peer_id OR is_public = true)) AND
            LOWER(filename) LIKE LOWER(:query)
        """
        
        params = {
            "peer_id": current_user["peer_id"],
            "query": f"%{query}%",
            "limit": limit
        }
        
        # Add category filter if specified
        category_filter = ""
        if category:
            extensions_map = {
                'image': ['jpg','jpeg','png','gif','webp','svg'],
                'document': ['pdf','doc','docx','txt','md','rtf'],
                'video': ['mp4','avi','mov','wmv','flv','webm'],
                'audio': ['mp3','wav','flac','aac','ogg'],
                'archive': ['zip','rar','7z','tar','gz'],
                'code': ['py','js','html','css','json','xml','sql']
            }
            
            if category in extensions_map:
                extensions = "', '".join(extensions_map[category])
                category_filter = f" AND LOWER(SUBSTRING(filename FROM '\\.([^.]+)$')) IN ('{extensions}')"
        
        # Exclude shared files if requested
        if not include_shared:
            base_where = "uploaded_by = :peer_id AND LOWER(filename) LIKE LOWER(:query)"
        
        search_query = f"""
            SELECT f.id, f.filename, f.ipfs_cid, f.file_size, f.file_type, 
                   f.created_at, f.uploaded_by, f.is_public,
                   u.username as uploader_username,
                   CASE 
                     WHEN LOWER(SUBSTRING(f.filename FROM '\\.([^.]+)$')) IN ('jpg','jpeg','png','gif','webp','svg') THEN 'image'
                     WHEN LOWER(SUBSTRING(f.filename FROM '\\.([^.]+)$')) IN ('pdf','doc','docx','txt','md','rtf') THEN 'document'
                     WHEN LOWER(SUBSTRING(f.filename FROM '\\.([^.]+)$')) IN ('mp4','avi','mov','wmv','flv','webm') THEN 'video'
                     WHEN LOWER(SUBSTRING(f.filename FROM '\\.([^.]+)$')) IN ('mp3','wav','flac','aac','ogg') THEN 'audio'
                     WHEN LOWER(SUBSTRING(f.filename FROM '\\.([^.]+)$')) IN ('zip','rar','7z','tar','gz') THEN 'archive'
                     WHEN LOWER(SUBSTRING(f.filename FROM '\\.([^.]+)$')) IN ('py','js','html','css','json','xml','sql') THEN 'code'
                     ELSE 'other'
                   END as file_category
            FROM files f
            LEFT JOIN users u ON f.uploaded_by = u.peer_id
            WHERE {base_where}{category_filter}
            ORDER BY f.created_at DESC
            LIMIT :limit
        """
        
        result = db.execute(text(search_query), params)
        
        files = []
        for row in result.fetchall():
            files.append({
                "file_id": row[0],
                "filename": row[1],
                "ipfs_cid": row[2],
                "file_size": row[3],
                "file_type": row[4],
                "file_category": row[9],
                "created_at": row[5].isoformat() if row[5] else None,
                "uploaded_by": row[6],
                "uploader_username": row[8] or "Unknown",
                "is_public": row[7],
                "is_own_file": row[6] == current_user["peer_id"]
            })
        
        return {
            "success": True,
            "data": {
                "files": files,
                "query": query,
                "category": category,
                "total_results": len(files),
                "include_shared": include_shared
            }
        }
        
    except Exception as e:
        logger.error(f"File search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File search failed"
        )

@router.post("/{file_id}/toggle-public")
async def toggle_file_public_status(
    file_id: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Toggle file public/private status"""
    try:
        from sqlalchemy import text
        
        # Check if user owns the file
        result = db.execute(text("""
            SELECT uploaded_by, is_public, filename FROM files WHERE id = :file_id
        """), {"file_id": file_id})
        
        file_data = result.fetchone()
        if not file_data:
            raise HTTPException(status_code=404, detail="File not found")
        
        if file_data[0] != current_user["peer_id"]:
            raise HTTPException(status_code=403, detail="Only file owner can change visibility")
        
        # Toggle public status
        new_status = not file_data[1]
        
        db.execute(text("""
            UPDATE files SET is_public = :new_status WHERE id = :file_id
        """), {"file_id": file_id, "new_status": new_status})
        
        db.commit()
        
        return {
            "success": True,
            "message": f"File is now {'public' if new_status else 'private'}",
            "data": {
                "file_id": file_id,
                "filename": file_data[2],
                "is_public": new_status
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to toggle file visibility: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update file visibility"
        )

@router.get("/stats")
async def get_file_stats(
    current_user: dict = Depends(get_current_user),
    file_service: FileService = Depends(get_file_service)
):
    """Get file statistics with IPFS information"""
    try:
        stats = file_service.get_file_stats(current_user["peer_id"])
        
        # Add IPFS status
        ipfs_status = file_service.get_ipfs_status()
        
        return {
            "success": True,
            "data": {
                **stats,
                "user": current_user["username"],
                "ipfs_connected": ipfs_status["connected"],
                "ipfs_peers": ipfs_status["peers"],
                "ipfs_mock_mode": ipfs_status.get("mock_mode", False)
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get file stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get file statistics"
        )

@router.get("/categories")
async def get_file_categories():
    """Get available file categories"""
    categories = [
        {
            "name": "image", 
            "extensions": ["jpg", "jpeg", "png", "gif", "webp", "svg"],
            "description": "Image files"
        },
        {
            "name": "document", 
            "extensions": ["pdf", "doc", "docx", "txt", "md", "rtf"],
            "description": "Document files"
        },
        {
            "name": "video", 
            "extensions": ["mp4", "avi", "mov", "wmv", "flv", "webm"],
            "description": "Video files"
        },
        {
            "name": "audio", 
            "extensions": ["mp3", "wav", "flac", "aac", "ogg"],
            "description": "Audio files"
        },
        {
            "name": "archive", 
            "extensions": ["zip", "rar", "7z", "tar", "gz"],
            "description": "Archive files"
        },
        {
            "name": "code", 
            "extensions": ["py", "js", "html", "css", "json", "xml", "sql"],
            "description": "Code files"
        },
        {
            "name": "other", 
            "extensions": [],
            "description": "Other file types"
        }
    ]
    
    return {
        "success": True,
        "data": {
            "categories": categories,
            "total_categories": len(categories)
        }
    }