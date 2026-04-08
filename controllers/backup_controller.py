"""
Backup Controller
Handles backup-related API endpoints
"""

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
import io
from utils.backup_manager import backup_manager
from dependencies.rbac_dependencies import require_resource_permission

router = APIRouter(prefix="/api/backup", tags=["backup"])


@router.get("/download")
async def download_backup(current_user: dict = Depends(require_resource_permission("backup", "manage"))):
    """
    Download a backup of the current database
    Generates backup on-the-fly and streams it to client
    Requires: backup/manage permission
    
    Returns:
        StreamingResponse: ZIP file download
    """
    try:
        backup_bytes, filename = backup_manager.create_backup_bytes()
        
        # Create BytesIO object for streaming
        bytes_io = io.BytesIO(backup_bytes)
        
        return StreamingResponse(
            iter([bytes_io.getvalue()]),
            media_type="application/zip",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create backup: {str(e)}"
        )


@router.post("/cleanup")
async def cleanup_backups(days_to_keep: int = 7, current_user: dict = Depends(require_resource_permission("backup", "manage"))):
    """
    Clean up old automated backups
    Requires: backup/manage permission
    
    Args:
        days_to_keep: Number of days of backups to keep (default: 7)
        
    Returns:
        dict: Status message
    """
    try:
        backup_manager.cleanup_old_backups(days_to_keep)
        return {
            "status": "success",
            "message": f"Cleaned up backups older than {days_to_keep} days"
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Cleanup failed: {str(e)}"
        )


@router.get("/status")
async def get_backup_status(current_user: dict = Depends(require_resource_permission("backup", "read"))):
    """
    Get backup system status and last backup info
    Requires: backup/read permission
    
    Returns:
        dict: Backup status information
    """
    try:
        import os
        from pathlib import Path
        
        backup_files = list(Path("backups").glob("heft-db-backup-*.zip"))
        backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        last_backup = None
        if backup_files:
            last_file = backup_files[0]
            last_backup = {
                "filename": last_file.name,
                "size_mb": round(last_file.stat().st_size / (1024 * 1024), 2),
                "timestamp": last_file.stat().st_mtime
            }
        
        return {
            "status": "operational",
            "automated_backup_time": "02:00 AM daily",
            "last_backup": last_backup,
            "total_backups": len(backup_files)
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get backup status: {str(e)}"
        )
