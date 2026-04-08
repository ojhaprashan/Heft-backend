"""
Inventory API Routes
Endpoints for product catalog management
"""
from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Dict, Any
from controllers.inventory_controller import InventoryController
from dependencies.rbac_dependencies import require_resource_permission, get_current_user

router = APIRouter(prefix="/api/inventory", tags=["inventory"])
controller = InventoryController()


@router.get("/")
async def get_inventory(
    category: str = Query(None, description="Filter by category"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: dict = Depends(require_resource_permission("inventory", "read"))
):
    """
    Get all inventory items (Requires inventory/read permission)
    
    Query Parameters:
        - category: Optional category filter
        - skip: Number of items to skip (pagination)
        - limit: Number of items to return
    
    Returns:
        - data: List of inventory items
        - count: Total items returned
    """
    try:
        result = await controller.get_all_items(
            category=category,
            skip=skip,
            limit=limit
        )
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["error"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/import")
async def import_items(
    payload: Dict[str, Any],
    current_user: dict = Depends(require_resource_permission("inventory", "import"))
):
    """
    Import items from Zoho to Product Catalog (Requires inventory/import permission)
    
    Body:
        {
            "items": [
                {
                    "name": "item name",
                    "price": 100,
                    "stock": 50,
                    "zohoItemId": "zoho_id_123",
                    ...
                }
            ]
        }
    
    Returns:
        - success: Boolean
        - message: Status message
        - count: Number of items imported
    """
    try:
        items = payload.get("items", [])
        
        if not items:
            raise HTTPException(status_code=400, detail="No items provided")
        
        result = await controller.import_items(items)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync")
async def sync_inventory(
    current_user: dict = Depends(require_resource_permission("inventory", "import"))
):
    """
    Sync inventory with Zoho (Requires inventory/import permission)
    Updates prices, stock, and names for items with Zoho IDs
    
    Returns:
        - success: Boolean
        - message: Status message
        - synced_count: Number of items synced
    """
    try:
        result = await controller.sync_inventory()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
