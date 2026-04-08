"""
Backup Routes
API routes for backup operations
"""

from fastapi import APIRouter
from controllers.backup_controller import router as backup_controller_router

router = APIRouter()

# Include the backup controller router
router.include_router(backup_controller_router)
